---
name: song-lyric-video
description: Make a Hebrew lyric video (קליפ מילים) for one of Netanel Elbaz's songs from an audio file (mp3 from Suno) plus the pasted lyrics. It transcribes and double-checks the lyrics, fixes holy names in Tanakh verses, gets the design and backgrounds approved, then renders a .mov with the original audio into ~/Downloads. Use whenever the user sends a song/mp3 with lyrics and asks for a lyric video, a clip, "וידאו למילים", "קליפ מילים", "סרטון עם המילים", or asks to fix or redo such a video.
---

# Song lyric video (קליפ מילים)

Input: an audio file path plus the lyrics, pasted. Output: ~/Downloads/"<song name> - קליפ מילים.mov" (1920x1080, 25 fps, H.264, audio copied untouched).
Work on **one song at a time**. Talk to the user in short, plain Hebrew.

## Tools and paths
- Scripts: `S=<this-skill-dir>/scripts` (the `scripts` folder next to this file; use its absolute path). Run them with `python3 -I $S/<x>.py` (system python has playwright and numpy). Only **tx.py** runs with the venv: `~/song-videos-work/venv/bin/python $S/tx.py` (mlx-whisper, model mlx-community/ivrit-ai-whisper-large-v3-turbo-mlx, cached). Every script has --help.
- Work dir: **~/song-videos-work/<slug>/**. Keep every work file there, never in the scratchpad (it gets wiped). Past songs (ima, avigail, aba, beit) are examples: read them, don't modify them.
- ffmpeg here has **no drawtext/subtitles**. Text is drawn as transparent PNGs with Playwright (Frank Ruhl Libre) and laid over the video with the concat demuxer.
- Keep each command under the 10-minute limit. Split the work into stages: background segments (run in parallel), then xfade, then render, then compose. Run independent heavy steps at the same time (e.g. transcribe while you search for photos).
- If you type ffmpeg by hand in zsh or a $ template, quote '[v]', otherwise you get a glob error.
- Details: references/song-json.md (config, lyrics.txt format) and references/holy-names-and-verses.md (full rules).

## Steps
1. **Setup.** Run `python3 -I $S/setup.py <audio> <slug> --title "<name with niqqud>"`. It creates song.json (audio, dur, tags) and mono.f32. Suno files often carry the lyrics in a tag (e.g. lyrics-eng): use that as a second reference. Write lyrics.txt with [section] headers (format in references/song-json.md).
2. **Transcribe.** Run `venv/bin/python $S/tx.py <audio> <W>/tx.json` (about 1 minute).
3. **Double-check the lyrics.** Run `python3 -I $S/compare.py <W>`. It lists sung runs that are not in the lyrics (intro or outro repeats: add them, because they are sung), lyric lines that are not heard, and word differences. Whisper mishears often, so judge each item. If the outro is unclear, transcribe only the tail (`tx.py <audio> <W>/tail.json --from <sec>`) before you decide. **Never change the user's wording silently.** Ask about grammar or niqqud doubts (e.g. וּרוּחוֹת or וְרוּחוֹת?). Report the differences briefly.
4. **Holy names and verses.** Look up every Tanakh verse in its Masoretic source (Sefaria) and write the name exactly as it is there:
   - the Tetragrammaton is written **יְהֹוָה**;
   - אדני followed by the Tetragrammaton is written **אֲדֹנָי יֱהֹוִה**;
   - אֱלֹהִים / אֱלֹהֶיךָ stay as they are.

   The user often types אֲדֹנָי or הַשֵּׁם as a reading substitute. Replace it **inside verses only**: the song's own words (e.g. "מוֹדֶה אֲנִי לְךָ, הַשֵּׁם") stay as typed. Verse lines have **no punctuation**, and the song's own lines keep the user's punctuation. The source goes in parentheses on its own line under the verse's last line, through refs.json (`{"last line text": "עמוס ח, יא"}`). A long verse can be split over two screens. Keep any wording change the user approved (e.g. "אֲשֶׁר בָּנִתָה").
   - **A whole psalm (or any song that is entirely one Tanakh chapter):** no source in parentheses at all (no refs.json), and no "נכתב ע״י נתנאל אלבז" on the title/end screens (song.json `"credit": ""`). The title is just the song name.
5. **APPROVAL GATE (mandatory, before any rendering).** Propose the design and the backgrounds:
   - Each section gets a background that fits its meaning (one per section; repeated choruses can change scene).
   - Search for candidates with `wiki.py search <W> <tag> <english query>` (several queries in parallel), then `wiki.py sheet <W>`. Look at cand.png yourself and pick about 6.
   - Download the full-size files with `wiki.py get <W> <id> bg/<name>.jpg`. This uses the API's 3840px thumburl; never edit thumb URLs by hand.
   - Fill song.json: theme, ornament, bg per section, preview scenes. Then run `preview.py <W>` and `open <W>/preview.jpg`.
   - List the scenes in plain Hebrew: number, section, what the picture shows, and the color.
   - Ask whether the user has personal photos. A parent's photo goes in a gold frame on the left, with the text in the right half (`frame_photo.py`, bg entry `"composed": true, "layout": "right"`). For a heart-shaped scene, use `heart_bg.py`.
   - **STOP and wait for an explicit approval.** Apply any changes and preview again.
6. **Align.** Run `python3 -I $S/align.py <W>`, then REVIEW the table it prints:
   - `!!` means no word matched. render.py refuses to run until you fix it.
   - `?` means 1–2 matched words, a very short duration, a big gap, or the line starts out of order.

   For each flagged line, inspect the tx.json words around it and run `peak.py <W> <from> <to>` (flux/RMS: a jump marks a sung onset). Fix start and end by hand in lines.json. A line lights up only when it **starts being sung** (start-0.05), not when the previous line ends.
7. **Background.** Run `bg.py <W> --dry-run` to check the cuts. Then run `bg.py <W> --only segs` and `bg.py <W> --only xfade` (each segment ffmpeg runs in parallel).
   - Photo pipeline: 4608x2592 crop → gblur 2.5 (stops grain shimmer) → darken .58 (.45 for busy photos) → vignette → zoompan 1→1.05 **at 3840x2160, then lanczos to 1080**. A zoompan straight to 1080 flickered.
   - **Encoder flicker (main cause):** default x264 pulses quality every few frames on smooth/dark images, which looks like flicker. Every libx264 encode (segments, xfade, final) must use `-bf 0 -x264-params ipratio=1.0:pbratio=1.0:aq-mode=0` (crf 14 for backgrounds, 17 for the final). QA: `tblend=all_mode=difference,signalstats` over a 1s static stretch must show ~0 everywhere, with no periodic spikes.
   - Cuts fall about 0.6s before the section's first line, with a 1.5s fade. The total length equals the audio.
   - Move people away from the centred text with x/y.
8. **Overlays.** Run `render.py <W>`. It draws the current stanza centred, with the current line bigger and in the theme color (gold #ffe08a religious, peach #ffd9b0 mother, pink #ffc9de daughter), and auto-fits the text to a safe rectangle or the heart.
   - Title screen = name + ornament + "נכתב ע״י נתנאל אלבז". It shows **from frame 0 with no fade-in** (so the WhatsApp thumbnail is the title), again in any instrumental gap over 10s, and at the end.
   - Check 2–3 ov/*.png files.
9. **Compose.** Run `compose.py <W>`. It writes final.mov: the overlay plus a 2.2s fade-out, the original audio with `-c:a copy` in a **.mov** (QuickTime plays MP3-in-.mp4 with no sound), and an audio MD5 check against the source.
10. **QA.** Look at <W>/sheet.jpg: is the text readable, are faces clear, is the right line highlighted, are the titles there? Then run `compose.py <W> --sheet-only --deliver`: it quits QuickTime (overwriting an open file looks "stuck"), moves the file to ~/Downloads/"<name> - קליפ מילים.mov" and opens it.
   - Report in a few lines: the path, what was done, and any lyric differences or doubts.
   - Mention that the Wikimedia images are CC-licensed (attribution if posted publicly, see bg/credits.json) only if it is relevant.
11. **Corrections loop.** Edit lyrics.txt (then re-run align and re-apply your hand fixes), lines.json, refs.json or song.json bg. Re-render only what changed: text → render + compose; one background → `bg.py --seg i` + xfade + compose.
