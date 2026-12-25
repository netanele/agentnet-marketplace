# Holy names and verses (copied from ~/.claude/rules/song-lyric-videos.md, plus details)


When making a lyric video (or any text) for the user's songs, verses from Tanakh (פסוקים) follow these rules:

- **Holy names exactly as in the Masoretic source of that verse.** Look up each verse and write the name as written there, not as the user typed it (the user often types אֲדֹנָי as a reading substitute):
  - where the verse has the Tetragrammaton read Adonai: write **יְהֹוָה** (e.g. ישעיהו מג טז, עמוס ח יא "אֵת דִּבְרֵי יְהֹוָה", דברים כח נח, תהלים פו יא, מלכים א ט ג);
  - where the verse has אדני followed by the Tetragrammaton (read Elohim): write **אֲדֹנָי יֱהֹוִה** (e.g. עמוס ח יא "נְאֻם אֲדֹנָי יֱהֹוִה");
  - אֱלֹהִים / אֱלֹהֶיךָ stay as in the verse.
- No punctuation (commas, semicolons, colons, periods) inside verse lines. The song's own non-verse lines keep the user's punctuation.
- Each verse's source goes in parentheses on its own line right after the verse's last line, e.g. (עמוס ח, יא).
- Keep the user's approved wording changes (e.g. "אֲשֶׁר בָּנִתָה" in מלכים א ט ג).
- Title and end screens: song name + "נכתב ע״י נתנאל אלבז". The first frame is the title (no fade-in), so the WhatsApp thumbnail isn't black.
- Audio is the original MP3, untouched (-c:a copy into .mov).

## Details from past songs
- Only inside quoted Tanakh verses. The song's own words keep the user's wording, e.g. "מוֹדֶה אֲנִי לְךָ, הַשֵּׁם" stays as typed.
- The user often types אֲדֹנָי or הַשֵּׁם as a reading substitute. Inside a verse, write what the Masoretic text has (יְהֹוָה or אֲדֹנָי יֱהֹוִה).
- Look up every verse (Sefaria API: https://www.sefaria.org/api/v3/texts/<Ref>?version=hebrew, or mechon-mamre), never from memory. Compare word by word; report any other difference to the user instead of fixing it silently.
- refs.json maps the exact text of the verse's LAST line on screen to "ספר פרק, פסוק" (Hebrew numerals, e.g. "ישעיהו מג, טז"). render.py draws it in parentheses on its own line under that line.
- A long verse may be split over two lines/screens. Its source goes only under the last part.
- Example (בית בליבי): {"וּבְמַיִם עַזִּים נְתִיבָה":"ישעיהו מג, טז","אֵת דִּבְרֵי יְהֹוָה":"עמוס ח, יא","אֵת יְהֹוָה אֱלֹהֶיךָ":"דברים כח, נח","לְיִרְאָה שְׁמֶךָ":"תהלים פו, יא","כָּל הַיָּמִים":"מלכים א ט, ג"}

- Exception: when the whole song is one psalm / one Tanakh chapter, show no sources at all (no refs.json) and no "נכתב ע״י נתנאל אלבז" credit (song.json "credit": ""). (User's instruction, תהלים מ״ו, 2026-11-25.)
