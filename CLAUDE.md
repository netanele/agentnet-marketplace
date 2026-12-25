# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`agentnet-marketplace` is a **Claude Code plugin marketplace** — not an application. It has no
build, lint, or test tooling; its "source code" is Markdown skill definitions consumed by Claude
Code itself. The repo currently registers seven plugins in the marketplace manifest (the last three, `song-lyric-video`, `deeper` and `hebrew-docx`, are described in their sections below): `planex`, which
orchestrates multi-agent work via the `Agent`/`SendMessage`/`TaskStop` tools rather than executing
anything itself; `session-terminal-replay`, which renders a session transcript as an HTML replay;
`tech-deep-dive-artifact`, which writes deep technical explainer pages as local HTML files; and
`live-demo-animation`, which builds an animated demo (Claude Code IDE replica, or a concept diagram). One
more plugin, `bmad-autopilot`, still lives in the repo but is unregistered from the marketplace
(see below).

## Structure

- `.claude-plugin/marketplace.json` — the marketplace manifest. Every plugin must be registered
  here with `name`, `source` (relative path), `description`, `category`, `tags`. This is the file
  Claude Code reads to discover what's installable from this marketplace.
- `<plugin-name>/.claude-plugin/plugin.json` — the plugin's own manifest (`name`, `version`,
  `description`, `author`). It is what lets the plugin be saved to a claude.ai account; bump its
  `version` when the plugin changes.
- `<plugin-name>/SKILL.md` — each plugin's entry point (YAML frontmatter with `name`,
  `description`, optionally `disable-model-invocation` and `argument-hint`, followed by the
  instructions Claude follows when the skill is invoked).
- `<plugin-name>/references/*.md` — detailed instructions loaded on demand by the SKILL.md (kept
  out of the main file to save context until actually needed).
- `<plugin-name>/scripts/` — helper scripts a skill runs (e.g. Python stdlib).
- `<plugin-name>/evals/` — skill-creator eval definitions (not loaded at runtime).
- `<plugin-name>/assets/` — non-Markdown supporting files shipped with a plugin (e.g. a
  standalone HTML dashboard).

There is no shared code between plugins; each is self-contained under its own top-level directory.

## The plugins

### `bmad-autopilot` (unregistered — not currently in the marketplace)

Removed from `.claude-plugin/marketplace.json` because it's not currently relevant; the plugin
directory and its instructions are left intact in case it's re-registered later. Do not treat it
as installable via this marketplace unless its entry is restored.

Autonomous orchestrator for the BMAD Phase-4 story-implementation cycle. Assumes
`/bmad-sprint-planning` and `/bmad-sprint-status` already ran. Acts as a lead agent that asks
exactly one startup question (TEA vs QA quality-assurance mode), then loops through every
epic/story, spawning **one teammate at a time** (never more) via `Agent`, communicating over
`SendMessage`, and logging every step to `{project-root}/BMAD-Autopilot/phase4-trace.md`. The lead
never implements or runs workflows itself — only teammates do.

- `references/initialization.md` — run-lock acquisition, quality-mode question, trace log
  bootstrap, sprint-status resume logic.
- `references/execution-loop.md` — the epic/story loop, teammate spawn/report/shutdown protocol,
  hang detection (10/5/kill), code-review retry loop, commit/push logic, completion summary.
- `assets/autopilot-dashboard.html` — a standalone HTML viewer copied into the project's
  `BMAD-Autopilot/` folder on first run; the human drops `phase4-trace.md` onto it for a visual
  dashboard.
- Critical invariants (see the skill's "Critical Rules" / "Anti-Patterns" sections before editing
  this plugin): one teammate at a time, lead never does implementation work, all lead↔teammate
  communication is `SendMessage` (plain text does not cross agents), trace file is append-only,
  the run lock (`BMAD-Autopilot/autopilot.lock`) prevents concurrent autopilot runs, timestamps
  are Israel time via `TZ='Asia/Jerusalem' date ...`.

### `planex`

Plan-then-execute engine for large engineering efforts (migrations, rewrites, big features), with
explicit invocation only (`disable-model-invocation: true`). Mode is detected from the argument:

- **Planning mode** (`/planex <description>`) — research via parallel `Explore` subagents,
  interview the user in rounds using `AskUserQuestion`, then write three linked documents to
  `docs/implementations/<slug>/`: `plan.md` (the what), `execution-plan.md` (the how — team
  roster, model assignments, review gates), `tasks.md` (the tracker). Stops for explicit approval
  before executing.
- **Execution mode** (`/planex <path/to/plan.md>`) — becomes the team lead: creates the
  `planex/<slug>` integration branch and a `.planex/<effort-slug>` worktree, spawns one named,
  persistent **sonnet** worker per lane in its own worktree (`isolation: "worktree"`), gates every
  merge with a sonnet task-reviewer (`references/task-reviewer.md`, with a security checklist on
  `PT`-tagged tasks), runs a sonnet `security-review` sweep at each milestone, and finishes with
  one **opus** `code-review` + one **opus** `security-review` pass over the whole effort before
  cutover. The task tracker (`tasks.md`, committed on the integration branch) is the single
  source of truth and only the lead edits it.
- `references/discovery-checklist.md` — dimensions to walk with the user during planning
  (sequencing, platforms, data/continuity, interfaces, security, performance, quality, packaging,
  operations, people/process).
- `references/plan-template.md`, `references/execution-plan-template.md`,
  `references/tasks-template.md` — the three document templates; read the relevant one before
  writing that file.
- `references/task-reviewer.md` — the per-task merge-gate reviewer prompt template.
- Effort isolation: everything is namespaced by the effort's slug — branch
  `task/<effort-slug>/<id>-<task-slug>`, integration branch `planex/<slug>`, milestone tags
  `planex/<slug>/M<n>`, worktree `.planex/<slug>` — so several efforts can run concurrently in one
  repo without colliding. Never touch a branch/worktree outside the current effort's namespace.

### `session-terminal-replay`

Model-invocable skill that reads the current session's JSONL transcript (plus each subagent's
`agent-<id>.jsonl`) from `~/.claude/projects/<slug>/` and writes an animated terminal replay into a
`session-replay/` folder in the project root. It shows only what the real terminal shows (no raw
tool JSON or harness plumbing).

- `scripts/build_replay.py` — stdlib-only Python: finds, parses, and renders the transcript.
- `assets/replay-template.html` — the player template the script fills in.

### `tech-deep-dive-artifact`

Model-invocable skill that explains a list of technical topics at engineering depth (real fields,
payloads, configs, limits, traps) as a local, RavTech-themed HTML file written to the project root.

- `assets/ravtech-base.html` — the themed page shell the file is built on.
- `references/components.md` — the component patterns to use inside that shell.
- `evals/evals.json` — skill-creator evals for the skill.

### `live-demo-animation`

Model-invocable skill that runs `tech-deep-dive-artifact` for the topic's facts (and its local
deep-dive HTML), then storyboards and builds an animated demo in one of two forms — it asks the
user which (`AskUserQuestion`) unless they named one:

- **IDE animation** (`<slug>-ide-animation.html`) — plays inside a pixel-matched replica of the
  Claude Code desktop IDE (sidebar file tree · main pane that switches between the Claude Code
  terminal and a file viewer · bottom shell). Files and command output come from a real project
  directory at build time. The "how do I do it" form.
- **Concept animation** (`<slug>-concept-animation.html`) — a RavTech-themed 1280×720 stage of
  panels (config, script, session, state), highlights, arrows, payload cards, badges and a recap
  card. The "what happens inside" form; source may be abridged but must say so.

Output is a local file in the project root, next to the deep-dive file it links to — not a
published artifact.

- `assets/ide-template.html` — the IDE replica + player (play/pause/step/scrub, caption strip,
  `📄 Deep dive ↗` link, `?t=<ms>&paused=1` QA URLs). Colours/metrics were matched against real
  screenshots (`assets/reference/*.png`) — change them only against a new screenshot.
- `assets/concept-base.html` — the concept stage + scene engine; authors edit only its
  `<script id="conceptConfig">` block (`?step=N&noanim=1` QA URLs; config errors show as a banner).
- `scripts/build_demo.py` — stdlib Python: timeline JSON + `--project-root` → `--out file.html`
  (IDE form; reads the real tree and files, validates events, reports `problems`).
- `scripts/check_concept.py` — validator for the concept form: parses the config block via node,
  checks stage geometry, arrow endpoints, line ranges, card/line keys, the deep-dive link; prints
  QA URLs.
- `scripts/claude_stream_to_events.py` — converts a real `claude -p --output-format stream-json`
  run (or a session `.jsonl`) into `claude.*` timeline events in the terminal's own conventions.
- `references/timeline-schema.md` — every IDE event type, its fields and defaults.
- `references/ide-look.md` — the IDE fidelity checklist used when QA-ing screenshots.
- `references/concept-animation.md` — the concept `CONFIG` vocabulary, layouts, truth rules, QA.
- `evals/evals.json` — skill-creator evals.

### `song-lyric-video`

Model-invocable skill that makes a Hebrew lyric video for a song from an audio file plus pasted
lyrics, and renders a .mov with the original audio. It has a mandatory approval gate before any
rendering. Written for one author's songs and one Mac: work files live in `~/song-videos-work/`,
and it expects ffmpeg, Playwright and an mlx-whisper venv there.

- `scripts/*.py` — the pipeline (setup, transcribe, compare, align, backgrounds, render, compose).
  The skill runs them from `<this-skill-dir>/scripts`.
- `references/song-json.md` — the song.json config and the lyrics.txt format.
- `references/holy-names-and-verses.md` — the rules for holy names and verse sources.

### `deeper`

Explicit-invocation skill (`disable-model-invocation: true`), a single SKILL.md. It answers four
questions about how a top professional would handle the task, rewrites the request, and stops for
the go-ahead; it does no work on the task itself.

### `hebrew-docx`

Model-invocable skill for Hebrew right-to-left Word documents built with docx-js.

- `scripts/build.js.template` — the build script to copy and fill in (sample content only); it
  takes the output path as its first argument and adds the section-level `<w:bidi/>` after packing.
- `references/recipe.md` — the helpers, fonts and mixed-language rules.
- `references/pitfalls.md` — symptoms and fixes for RTL rendering problems.

### `hebrew-rtl`

Model-invocable skill for right-to-left documents in every Office format, PDF and print HTML. Unlike
the other plugins here it has its own manifest and the standard layout: `.claude-plugin/plugin.json`
and `skills/hebrew-rtl/` (SKILL.md, `references/` per format, `scripts/rtl_enforce.py`,
`scripts/check_rtl.py`, `scripts/rtl_xlsx.py`, `assets/rtl_template.html`). It is registered in the
manifest in addition to the seven plugins counted above.

### `agentnet-ide` (source in another repository)

The only entry whose `source` is not a folder here: it points at the private GitHub repository
`netanele/AgentNet-IDE`, where the plugin (a mod with function hooks, tests and docs) is
developed. Nothing of it lives in this repo; change it there. It is registered in the manifest too.

## Working on this repo

- Changes here are prompt-engineering changes, not code changes: there's nothing to compile, and
  validation means re-reading the instructions for internal consistency and, where feasible,
  actually invoking the skill against a scratch project to see how Claude follows it.
- Adding a new plugin means: create `<plugin-name>/SKILL.md` (+ `references/`/`assets/` as
  needed) and `<plugin-name>/.claude-plugin/plugin.json`, then register it in `.claude-plugin/marketplace.json`.
- Keep `SKILL.md` lean and push detail into `references/*.md` — the whole point of the split is
  that references only load into context when the skill actually needs them.
