# Timeline schema

The build script turns one JSON file into the animation. Everything the viewer sees comes from
here plus the real project directory (tree + file contents are read from disk at build time).

```json
{
  "meta": { … },
  "files": { "path/in/project": "inline content (optional override)" },
  "images": { "graph-ui": "course/syllabus/assets/live-demo/graph-ui.jpg" },
  "events": [ { "t": "…", … }, … ]
}
```

## `meta`

| key | default | what it drives |
| --- | --- | --- |
| `title` | `Live demo` | `<title>` and the label in the player bar (the label is hidden below 1440 px when the deck has chapters — the picker already names the chapter) |
| `project` | basename of `--project-root` | root row of the tree, the cyan name in the status line and the shell prompt |
| `model`, `effort` | `Fable 5.1`, `high` | the magenta `[Fable 5.1 · high]` pill in the status line — keep it on the current model, students read it off the slide |
| `contextPct`, `sessionPct`, `resets`, `limitLabel` | `29`, `4`, `3h`, `Session (5hr)` | the green context bar (solid fill + hatched remainder) and the `· Session (5hr) 4% (resets 3h)` segment, as the app prints them; `weeklyPct` switches the label to `Weekly (7d)` |
| `artifactsRow` | — | a third status row `⧉ <text>` (the app shows one when the session has artifacts, e.g. `+2 more · index · deep-dive · /artifacts to see all`) |
| `mode`, `modeGlyph`, `modeColor` | `auto mode on`, by mode, — | the mode line. Glyph defaults per mode: `▶▶` auto · `⏸ plan mode on` · `⏵⏵ accept edits on` / `bypass permissions on`. Colour: yellow for auto (from the reference shot); plan = teal, accept edits = lavender, bypass = red are **inferred** — pass `modeColor` (any CSS colour) once a real screenshot says otherwise |
| `clock` | — | the `done 10:49 AM` time used by `claude.done` when the event gives none |
| `gitBranch`, `gitDirty` | —, `true` | when set, the shell prompt and status line read `project git:(main) ✗` exactly as the app shows a git repo (`gitDirty:false` drops the ✗ and the root row's orange dot) |
| `terminalTab` | `zsh` | name of the first terminal tab before any command runs |
| `expanded` | `[]` | tree folders that start open |
| `tabs` | `false` | the real app shows **no** tab strip above an open file, so this stays off; `true` adds one (`App.tsx ×`) and lets `file.close` click its × |
| `welcome` | `true` | Claude Code's startup banner in the empty pane (`cwd`, `version`, `plan` fill it); `claude.clear` hides it |
| `deepDive` | — | `{"href":"hooks-deep-dive.html","label":"Deep dive"}` — renders a `📄 Deep dive ↗` link in the player bar. Give the deep-dive file's name **relative to the demo file** (both live in the project root); the build script flags a target that doesn't exist. |
| `deck` | — | `{"href":"RavTech-All-Sessions-Combined.html","label":"Slide"}` — a per-chapter `📑 Slide 14 ↗` link in the player bar (`href#<chapter.slide>`, any fragment already on `href` is replaced). When the player was opened by the deck (`window.opener`), clicking it posts `{type:'rtDeck.goto', slide}` to the opener instead of loading a second copy; otherwise it opens the deck in a window named `rtDeck`. Wins over `deepDive` when both are set. Checked for existence like `deepDive` (fragment stripped). |
| `pauseAtChapterEnd` | `true` when chapters exist | auto-pause on a chapter's last frame; Space (or `]`) plays on |
| `typeMs`, `streamMs` | `58`, `9` | ms per character for human typing / Claude's streamed prose |
| `autoplay` | `true` | start playing on load |

All status-line keys (`contextPct`, `sessionPct`, `weeklyPct`, `limitLabel`, `resets`, `model`,
`effort`, `mode`, `modeGlyph`, `modeColor`, `gitBranch`, `gitDirty`, `artifactsRow`) only **seed**
the status line — `status.set` events change it mid-demo.

## `images`

A map `name → image` used by `browser.open`. Each value is a path **relative to `--project-root`**,
an absolute path, or a `data:` URI. The build embeds every image as a base64 data URI (the demo
stays one file): a missing file is a **problem**, a file above **400 KB** a warning (use JPEG q80,
1280-wide frames). `browser.open.image` may also be a direct path — it is registered under its own
name.

## Events

Every event has `t` (type) and an optional `ms` that overrides its default duration. Pointer
movement, the click blip and the pane switch are all implied by the event — you never script the
mouse directly.

### Narration and structure

| event | fields | what happens |
| --- | --- | --- |
| `caption` | `text` (supports `**bold**` and `` `code` ``) | sets the caption strip under the IDE; empty text hides it. Zero duration. |
| `wait` | `ms` (800) | holds the frame — nothing else in the engine pauses, so without a `wait` the next event starts the instant the previous one ends |
| `pointer.hide` | — | hides the mouse pointer |
| `chapter` | `n`, `title`, `id` (optional stable key, kebab-case), `slide` (optional int: the deck slide it belongs to) | a zero-duration marker: the chapter runs from here to the next `chapter` (or the end). `n` starts at 1 and strictly increases; `id`s are unique. Once a timeline has one chapter, **every** event must come after the first marker (the build rejects orphan beats). Put a `caption` right after it — that caption is what the presenter sees when the player is parked on the chapter's first frame. |

### Sidebar and file viewer

| event | fields | what happens |
| --- | --- | --- |
| `tree.expand` / `tree.collapse` | `path` | pointer travels to the folder's chevron, clicks, folder opens/closes |
| `file.open` | `path`, `line` (1), `content` (optional) | pointer travels to the row, clicks; the main pane becomes the file viewer scrolled to `line`, the composer chip becomes `[⧉ In <file>]`. Content is read from `--project-root` unless given. Parent folders auto-expand. Closes an open browser window. |
| `file.scroll` | `line` | smooth-scrolls the viewer so `line` is near the top |
| `file.highlight` | `from`, `to` (=from), `scroll` (true) | tints lines `from..to`; scrolls them into view unless `scroll:false`. Send `from:null` to clear. |
| `file.write` | `path`, `content` **or** `fromPath` | the file appears / changes (adds it to the tree if new). Use after a `claude.tool` Write/Update so the viewer can open the result. `fromPath` is an **absolute** path read at build time (typically the file in the post-run capture copy) — the content is inlined into the built demo, so nobody pastes file bodies into JSON. |
| `file.close` | — | pointer clicks the tab's ×; the main pane returns to Claude Code |
| `claude.show` | — | same as `file.close` without the click (use when the presenter "switches back") |

Line numbers are 1-based and must match the real file — verify with `grep -n` before authoring; the build script rejects a `line`/`from`/`to` outside the opened file.

**Caps the build applies (it warns when they bite):** an opened file is cut at **600 lines** (a marker line is appended) and a directory shows at most **80 entries** (dirs first, then files) — hide noise with `--ignore` if a needed file falls off.

### Claude Code pane

| event | fields | what happens |
| --- | --- | --- |
| `claude.type` | `text`, `keepFile` (false) | the prompt is typed into the composer character by character, then Enter: it becomes a `❯` message. If a file viewer or a browser window is open, this also switches the main pane back to Claude first (same as `claude.show`) unless `keepFile:true` — a file must be closed (via `file.close`/`claude.show`, or left implicitly by this event) before the composer is visible. Also closes every open `claude.ui` card that has `dismiss:true`. |
| `claude.status` | `text` (Thinking), `secs`, `secsFrom` (0), `ms` (1200), `keep` (true) | the spinner line `✻ Baking… (3s · esc to interrupt)`; `secsFrom` sets the counter's starting value; it stays on screen through the following tool events until `claude.done`, or clears early if `keep:false` |
| `claude.tool` | `name`, `arg`, `result`, `status` (`ok`/`warn`), `diff`, `sub` | `⏺ Name(arg)` then, half-way through, `⎿ result`. `diff` is a list of `{t:"ctx"|"add"|"del", old, new, text}` rows rendered like the real Update() view. `sub` is a list of `{name, arg}` rows — a subagent's own tool calls — rendered dim under the head (`⎿ Read(src/lib/format.ts)`), revealed one by one **before** the result (`Done (6 tool uses · 41s)`); default duration grows by 350 ms per row. No sub-pane: this is exactly what the real transcript shows for an Agent call. |
| `claude.text` | `text` (markdown-lite: `**bold**`, `` `code` ``, `# heading`) | Claude's prose streams in with a `●` bullet |
| `claude.notice` | `text`, `pink` (true) | a background notification line (pink dot), e.g. a hook's message or a background task result |
| `claude.right` | `text` | a right-aligned green line (`✔ Update installed · Restart to update`) |
| `claude.done` | `secs`, `time`, `verb` (Worked) | removes the spinner and prints `❋ Worked for 9s · done 10:49 AM` |
| `claude.clear` | `ms` (400) | what `/clear` does: empties the pane (messages, spinner, the welcome box) and the composer. Also the way to keep a long, many-chapter pane short. Type `/clear` with `claude.type` first, then this. |
| `claude.ui` | `title`, `lines[]`, `hint`, `dismiss` (false), `ms` (600 + 40 × lines) | an in-session UI card — `/context`, `/doctor`, `/model`, `/effort`, `/help`, `/memory`, `/mcp`, the plan-approval dialog: a dark rounded panel (`#1a1a1a`, `#3a3a3a` border) with an optional bold `title` + `×` at the top-right, the `lines` revealed one by one, and an optional dim `hint` line at the bottom once all lines are in. Lines are **pre-rendered HTML strings** in monospace with whitespace preserved (`white-space:pre`, horizontal overflow hidden) — escape `<` and `&` in text. The card stays in the transcript like any message unless `dismiss:true`, in which case the next `claude.type` removes it (the way a picker closes on Enter/Esc). `claude.clear` removes every card. |
| `claude.ui.close` | `ms` (300) | explicitly closes the most recent open card, whatever its `dismiss` flag (e.g. the `/model` picker closing after a selection, before a `status.set` changes the pill) |

**`claude.ui` colour classes** (the contract with the capture pipeline that converts real tmux
ANSI captures): `c-0`…`c-15` are the 16 ANSI colours (0 black, 1 red, 2 green, 3 yellow, 4 blue,
5 magenta, 6 cyan, 7 white, 8–15 the bright variants — `c-8` is the usual dim grey), `b` bold,
`d` dim, `i` italic, `u` underline, `inv` reverse video (swaps fg/bg: a selected row). The older
`ok`/`err`/`dim`/`cyan`/`yellow`/`bold` names also work, plus `sel` for the clay `❯` row of a
picker. Classes combine: `<span class="c-2 b">`.

```json
{"t":"claude.ui","title":"Select model","dismiss":true,
 "lines":["<span class=\"sel\">❯ 1. Default (recommended)</span>  <span class=\"c-8\">Opus 5.5</span>",
          "  2. Sonnet                   <span class=\"c-8\">Sonnet 5.5</span>"],
 "hint":"Enter to confirm · Esc to exit"}
```

Result-line conventions (these are what the real terminal prints — copy them):
`Read 120 lines` · `Wrote 34 lines` · `Updated (+3 -1 lines)` · the first ~8 lines of Bash output then `… +N lines` · `Done (6 tool uses · 41s)` for an agent (the converter counts the sub rows and derives the seconds when the records carry timestamps) · a hook block shows `PreToolUse:Bash hook error: [<command>]: <stderr>` verbatim with `status:"warn"`.

### Status line

| event | fields | what happens |
| --- | --- | --- |
| `status.set` | any subset of `contextPct`, `sessionPct`, `weeklyPct`, `limitLabel`, `resets`, `model`, `effort`, `mode`, `modeGlyph`, `modeColor`, `gitBranch`, `gitDirty`, `artifactsRow`; `ms` (300) | mutates the status line (the bar animates). Covers Shift+Tab cycling (`mode:"plan mode on"` — glyph and colour follow the mode, `modeGlyph`/`modeColor` override), `/model` (`model`), `/effort`, `/compact` (`contextPct` drops), the "watch the count grow" beat (`contextPct` up after a turn), and a dirtied/cleaned repo (`gitDirty` also flips the root row's dot and the shell prompt's ✗). Nothing is typed: for Shift+Tab, pair it with a caption, not a `claude.type`. |

### Browser window

| event | fields | what happens |
| --- | --- | --- |
| `browser.open` | `url`, `title`, `image` (key into `images`, or a path), `ms` (1200) | a macOS Chrome window (traffic lights, tab strip, `‹ › ↻` + omnibox pill with the URL, white page) is drawn **over the main pane only** — sidebar and terminal stay; the pointer travels to the omnibox, clicks, and the page image appears top-aligned at full width (a tall image scrolls). `claude.type` and `file.open` close it implicitly. |
| `browser.close` | `ms` (600) | pointer clicks the tab's ×; the main pane returns to whatever was under it (an open file, else Claude Code) |

### Terminal panel

| event | fields | what happens |
| --- | --- | --- |
| `term.cmd` | `cmd`, `out`, `html` (false), `keepTab` (false) | pointer clicks into the terminal, the command is typed, Enter, output lines appear one by one; the tab is renamed to the command's first word (as the app does) unless `keepTab`. A shorter `ms` than the natural length just plays it faster (the build warns) |
| `term.tab` | `name` | pointer clicks `+`, a new tab opens and is selected |
| `term.clear` | — | clears the output |

`out` is plain text. If you need colour (a test runner's green `ok`), set `html:true` and write
`<span class="ok">ok</span>` / `err` / `dim` / `cyan` / `yellow` / `bold` spans yourself — escape `<` and `&`.

## Playback

Keys: Space play/pause · ←/→ previous/next step · `[` / `]` previous/next chapter (`[` restarts the
current chapter when more than 1.5 s into it) · C captions · R restart · F fullscreen.

Player bar: when the timeline has chapters a `⏮ <chapter select> ⏭` picker appears after the step
buttons and the step label reads `Ch 14/29 · 3/9` (chapter-relative); without chapters it stays
`N / M` and the picker is hidden. With `meta.pauseAtChapterEnd` (default on) playback parks on the
chapter's last frame; Space or `]` continues.

URL: `?t=<ms>&paused=1` — the build prints one per event in `qa_urls`, so you never compute these
by hand. `?step=N` is the Nth event with nonzero duration (an event, not a storyboard beat) and
`&frac=0.5` pairs with it for a mid-event frame. `?paused=1` alone just pauses on load.
`?chapter=<n|id>` parks on that chapter's first frame (`&play=1` autoplays from there, `&end=1`
parks on its last frame — the build prints both per chapter in `qa_urls_chapters`); `?slide=N`
resolves to the chapter whose `slide` is N (what a deck sends).

Messages: `window.postMessage({type:'rtDemo.chapter', chapter:<n|id>, play:<bool>}, '*')` re-seeks
an already-open player without a reload (the deck's `D` key uses this). The player posts
`{type:'rtDeck.goto', slide}` to its opener when the deck link is clicked.

`window.__demo` exposes `beats`, `total`, `seek(ms)`, `state()`, `chapters`, `seekChapter(n|id, play)`,
`pauseAtChapterEnd` and `current()` → `{chapter, id, slide, step, t, playing}` for QA scripts.
