#!/usr/bin/env python3
"""Convert a REAL Claude Code run into timeline `claude.*` events.

Input: either
  * the stdout of  `claude -p "<prompt>" --output-format stream-json --verbose`
    (one JSON object per line), or
  * a session transcript `~/.claude/projects/<slug>/<session-id>.jsonl`.

Output: a JSON array of events you paste into a timeline's `events` list,
rendered with the same conventions the real terminal uses (short head line
per tool, `Read N lines` / `Updated (+a -b lines)` result lines, collapsed
output with a `+N more lines` tail). Absolute paths under the run's cwd are
shortened to project-relative, as the terminal shows them.

    python3 claude_stream_to_events.py --input run.jsonl --prompt "the prompt you sent" > events.json
    python3 claude_stream_to_events.py --input run.jsonl --prompt "…" --project-root /path/to/post-edit/copy

Extras:
  * Subagents — records that carry `parent_tool_use_id` (the Agent/Task tool's
    own tool calls) are grouped under the parent tool event as `sub` rows,
    and its result becomes `Done (N tool uses · Xs)` (seconds only when the
    records carry timestamps, as a session .jsonl does).
  * Edit diffs — with `--project-root` pointing at the tree AFTER the run, an
    Edit's `old_string`/`new_string` are located in the file and emitted as
    `diff` rows (1 context row before/after, `del` rows with the old line
    numbers, `add` rows with the new ones) — what the terminal's Update() view
    shows. Without `--project-root` no diff rows are emitted.

Why this exists: the most realistic Claude turn is one Claude actually
produced. Author the shell and file parts of a demo from real captures, and
when the Claude turn matters, capture that too instead of writing it.
"""
import argparse, json, os, sys
from datetime import datetime

RESULT_PREVIEW_LINES = 8
ARG_MAX = 90


def short(s, n=ARG_MAX):
    s = str(s or "").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def line_count(text):
    return 0 if not text else text.count("\n") + (0 if text.endswith("\n") else 1)


def preview(text, n=RESULT_PREVIEW_LINES):
    lines = (text or "").rstrip("\n").split("\n")
    if len(lines) <= n:
        return "\n".join(lines)
    return "\n".join(lines[:n]) + f"\n… +{len(lines) - n} lines"


def find_arg(tool_input):
    if not isinstance(tool_input, dict):
        return short(tool_input)
    for k in ("file_path", "command", "pattern", "url", "query", "description", "prompt", "skill", "path"):
        if k in tool_input and tool_input[k]:
            return short(tool_input[k])
    return ""


def result_text(block):
    c = block.get("content")
    if isinstance(c, list):
        return "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    return str(c or "")


def parse_ts(o):
    """Record timestamp as epoch seconds, or None (stream-json carries none; a session .jsonl does)."""
    ts = o.get("timestamp")
    if isinstance(ts, (int, float)):
        return ts / 1000 if ts > 1e11 else ts
    if isinstance(ts, str) and ts:
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


def agent_result(n_tools, secs):
    parts = [f"{n_tools} tool use{'s' if n_tools != 1 else ''}"] if n_tools else []
    if secs is not None:
        parts.append(f"{secs}s" if secs < 60 else f"{secs // 60}m {secs % 60}s")
    return f"Done ({' · '.join(parts)})" if parts else "Done"


def summarize(name, tool_input, res, is_error):
    # find_arg() already tolerates non-dict input; ti is only for the
    # dict-specific .get() lookups below, so a malformed tool_input still
    # falls through to find_arg's own arg instead of losing it.
    ti = tool_input if isinstance(tool_input, dict) else {}
    status = "warn" if is_error else None
    if name == "Read" and not is_error:
        return find_arg(tool_input), f"Read {line_count(res)} lines", None
    if name == "Write" and not is_error:
        return find_arg(tool_input), f"Wrote {line_count(ti.get('content', ''))} lines", None
    if name in ("Edit", "NotebookEdit") and not is_error:
        a = line_count(ti.get("new_string", "")); r = line_count(ti.get("old_string", ""))
        return find_arg(tool_input), f"Updated (+{a} -{r} lines)", None
    if name == "Skill":
        return ti.get("skill") or find_arg(tool_input), "", None
    if name in ("Agent", "Task"):
        # the sub-tool count and timing are filled in by the caller from the grouped records
        return short(ti.get("description") or ti.get("prompt", "")), "Done", "ok"
    return find_arg(tool_input), preview(res) if res else ("Error." if is_error else ""), status


def edit_diff(path_candidates, old_string, new_string):
    """Diff rows for an Edit, computed from the post-edit file: locate new_string, widen to whole
    lines, and rebuild the old block by putting old_string back. Returns None when it can't."""
    if not isinstance(new_string, str) or not new_string or not isinstance(old_string, str):
        return None
    content = None
    for p in path_candidates:
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            break
        except OSError:
            continue
    if content is None:
        return None
    off = content.find(new_string)
    if off < 0:
        return None
    ls = content.rfind("\n", 0, off) + 1
    e = off + len(new_string)
    le = content.find("\n", e)
    if le < 0:
        le = len(content)
    new_block = content[ls:le]
    old_block = content[ls:off] + old_string + content[e:le]
    first = content.count("\n", 0, ls) + 1          # 1-based line number of the block (same in old and new)
    old_lines, new_lines = old_block.split("\n"), new_block.split("\n")
    rows = []
    if first > 1:
        prev = content[:ls - 1].split("\n")[-1]
        rows.append({"t": "ctx", "old": first - 1, "new": first - 1, "text": prev})
    for k, ln in enumerate(old_lines):
        rows.append({"t": "del", "old": first + k, "text": ln})
    for k, ln in enumerate(new_lines):
        rows.append({"t": "add", "new": first + k, "text": ln})
    if le < len(content):
        nxt_end = content.find("\n", le + 1)
        nxt = content[le + 1: nxt_end if nxt_end >= 0 else len(content)]
        rows.append({"t": "ctx", "old": first + len(old_lines), "new": first + len(new_lines), "text": nxt})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="stream-json stdout or a session .jsonl")
    ap.add_argument("--prompt", default=None, help="the human prompt to emit first as claude.type; "
                     "also the switch that adds the opening claude.status and closing claude.done "
                     "bookends around the captured tool/text events — omit only if you're splicing "
                     "these events into a turn whose bookends you're authoring yourself")
    ap.add_argument("--status", default="Baking", help="spinner verb while tools run")
    ap.add_argument("--cwd", default=None, help="project root to strip from absolute paths (defaults to the run's own cwd from its init event)")
    ap.add_argument("--project-root", default=None, help="the project tree AFTER the run (e.g. the capture copy); enables diff rows for Edit tools")
    args = ap.parse_args()

    objs = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                objs.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    cwd = args.cwd
    for o in objs:  # stream-json puts cwd on the system/init line; session .jsonl puts it on every record
        if not cwd and isinstance(o.get("cwd"), str) and o["cwd"]:
            cwd = o["cwd"]
    project_root = os.path.abspath(args.project_root) if args.project_root else None

    def rel(a):
        if cwd and isinstance(a, str) and a.startswith(cwd.rstrip("/") + "/"):
            return a[len(cwd.rstrip("/")) + 1:]
        return a

    events = []
    if args.prompt:
        events.append({"t": "claude.type", "text": args.prompt})
        events.append({"t": "claude.status", "text": args.status, "ms": 900})

    pending = {}  # tool_use_id -> event dict (result filled later)
    duration_ms = None
    skipped_diffs = []
    for o in objs:
        typ = o.get("type")
        msg = o.get("message") if isinstance(o.get("message"), dict) else None
        parent = o.get("parent_tool_use_id")
        if parent and msg:
            # a subagent's own records: its tool calls become `sub` rows of the parent Agent/Task event;
            # its prose and tool results never show in the parent transcript
            pev = pending.get(parent)
            if pev is None:
                continue
            if typ == "assistant":
                for b in msg.get("content", []) or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        pev.setdefault("sub", []).append({"name": b.get("name", "Tool"), "arg": rel(find_arg(b.get("input", {})))})
            continue
        if typ == "assistant" and msg:
            for b in msg.get("content", []) or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    events.append({"t": "claude.text", "text": b["text"].strip()})
                elif b.get("type") == "tool_use":
                    ev = {"t": "claude.tool", "name": b.get("name", "Tool"), "arg": rel(find_arg(b.get("input", {}))), "result": ""}
                    ev["_input"] = b.get("input", {})
                    ev["_ts"] = parse_ts(o)
                    pending[b.get("id")] = ev
                    events.append(ev)
        elif typ == "user" and msg:
            for b in msg.get("content", []) or []:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    ev = pending.pop(b.get("tool_use_id"), None)
                    if ev is None:
                        continue
                    tool_input = ev.pop("_input", {})
                    t_start = ev.pop("_ts", None)
                    arg, body, status = summarize(ev["name"], tool_input, result_text(b), bool(b.get("is_error")))
                    ev["arg"] = rel(arg); ev["result"] = body
                    if status:
                        ev["status"] = status
                    if ev["name"] in ("Agent", "Task") and not b.get("is_error"):
                        t_end = parse_ts(o)
                        secs = int(round(t_end - t_start)) if (t_start is not None and t_end is not None) else None
                        ev["result"] = agent_result(len(ev.get("sub") or []), secs)
                    if ev["name"] == "Edit" and project_root and not b.get("is_error") and isinstance(tool_input, dict):
                        fp = tool_input.get("file_path") or ""
                        cands = [os.path.join(project_root, rel(fp))] + ([fp] if os.path.isabs(fp) else [])
                        rows = edit_diff(cands, tool_input.get("old_string"), tool_input.get("new_string"))
                        if rows:
                            ev["diff"] = rows
                        else:
                            skipped_diffs.append(rel(fp))
        elif typ == "result":
            duration_ms = o.get("duration_ms")
    for ev in events:
        ev.pop("_input", None); ev.pop("_ts", None)
    if args.prompt:
        events.append({"t": "claude.done", "secs": round((duration_ms or 12000) / 1000)})
    if skipped_diffs:
        print(f"note: no diff rows for Edit on {', '.join(skipped_diffs)} — new_string not found under --project-root (file changed again later, or wrong root)", file=sys.stderr)
    json.dump(events, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
