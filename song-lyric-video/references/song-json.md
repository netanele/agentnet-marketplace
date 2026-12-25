# song.json (one per work dir)

```json
{
 "title": "אִמָּא שֶׁלָּנוּ",            // with niqqud as the user writes it; the file name drops niqqud
 "audio": "/abs/path/song.mp3",         // set by setup.py; the ORIGINAL file, never re-encoded
 "dur": 172.0,                          // set by setup.py
 "theme": "peach",                      // gold (religious/father) | peach (mother) | pink (daughter) | sky
 "theme_override": {"cur": "#ffd9b0"},  // optional: cur, glow ("r,g,b"), title, orn
 "ornament": "✦",                       // ✦ ♥ ✿ ✡ ...
 "credit": "נכתב ע״י נתנאל אלבז",        // default
 "title_px": 150,                       // title font size before auto-fit (130 for long titles)
 "mid_title_gap": 10,                   // title again when an instrumental gap is longer than this
 "text_top": 540,                       // vertical centre of the text block (489 for the heart)
 "fit": "rect",                         // or {"heart": "heart.txt"} from heart_bg.py
 "bg_lead": 0.6,                        // background cut = first line of the section minus this
 "bg_cuts": null,                       // optional manual cuts: [[0,"intro"],[41.1,"chorus"],...]
 "bg": {
   "intro":  {"src": "bg/100.jpg"},
   "home":   {"src": "bg/100.jpg"},                       // same src as the section before = no cut
   "canada": {"src": "bg/7.jpg", "y": 0.3},                // x/y 0..1: crop position (move people away from the centred text)
   "busy":   {"src": "bg/102.jpg", "dark": 0.45},          // busier photo -> darker (default 0.58)
   "dad":    {"src": "bg/dad.png", "composed": true, "layout": "right", "zoom": 0.03},
   "temple": {"src": "bg/heart.png", "composed": true}
 },
 "preview": [                                             // for preview.py (approval sheet)
   {"sec": "intro", "tag": "1. פתיחה – ...", "title": true},
   {"sec": "canada", "tag": "2. פזמון – קנדה", "lines": ["...", "...", "..."], "cur": 1},
   {"sec": "temple", "tag": "3. פסוק", "lines": ["..."], "cur": 0, "ref": "ישעיהו מג, טז"}
 ]
}
```
(JSON has no comments: they are only explanations here.)

Other keys per bg entry: "blur" (2.5), "zoom" (0.05, or 0.03 when composed), "zoom_dir": "out".

## lyrics.txt
```
[intro]
אִמָּא שֶׁלָּנוּ

[home]
מֵאָז הָיִינוּ קְטַנִּים,
...
[+synagogue2]        <- "+" = same screen goes on, only the background changes
...
```
- Every [name] header starts a new screen (stanza). The screen shows all of its lines; the current line is bigger and colored.
- The name chooses the background from song.json "bg". Repeated choruses can use different names, e.g. [canada] and [israel], to get different backgrounds.
- Write each line exactly as the user wrote it, plus approved fixes. Include sung lines that are missing from the lyrics, such as intro and outro repeats, because they are sung.
- One sung line per text line. Split very long lines in two.

## lines.json (align.py output, then hand-fixed)
[{"text","sec","stanza","matched","start","end"}]. Fix start/end by hand where align.py flags them. You can add lines that whisper missed, such as outro repeats: give them the next stanza number and a sec.
