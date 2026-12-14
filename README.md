# قناة القرآن الكريم مع مشاهد الطبيعة

خط إنتاج شبه آلي لفيديوهات تلاوة مع مشاهد طبيعة حقيقية.

## المبدأ الثابت
نص القرآن والتلاوة لا يتغيران. كل فيديو يمر بتحقق آلي قبل اعتماده:
- النص مطابق حرفاً بحرف بين مصدرين (Tanzil و Quran.com).
- النص المرسوم على الشاشة يُقرأ مرة ثانية بعد الرسم ويُقارن بالمرجع.
- الخط فيه كل الحروف والعلامات المستخدمة.
- كلمات «المعاني» تُسحب من النص المرجعي برقم موضعها (لا تُكتب يدوياً)، والمعنى منقول حرفياً من التفسير الميسر.
- الصوت في الفيديو يُقارن بموجة التلاوة الأصلية في كل جزء (يكشف أي قص أو إضافة)، ومفيش أي صوت قبلها أو بعدها.

## التشغيل
```
python3 scripts/build.py episodes/093_duha_test.json
```

## المصادر
- نص القرآن: Tanzil Project (tanzil.net) — نسخة حرفية بدون تعديل.
- التوقيتات والتلاوة: Quran.com API / QuranicAudio.
- المعاني: التفسير الميسر (عبر Quran.com API).
- الخط: Amiri Quran (رخصة OFL).
- المشاهد (التجربة): Wikimedia Commons — راجع `episodes/*.json` للرخصة لكل مشهد.

## Thumbnail (approved)
`scripts/thumb_title.py` defaults = the approved design (v6 #2): Reem Kufi for both "سورة" and the surah name,
transparent girih band blended under the text, duration auto from `--video` with a small clock, then tagline · reciter.

## Long-video TV styles (approved)
- `"style": "majd"` + `"layout": "arch"` — PRIMARY: gold arch window with the real scene, side rosettes, full-width ayah band.
- `"style": "majd"` + `"layout": "star"` — secondary, used less: eight-point star window, notched ribbon.
- `"layout": "page"` (light manuscript page) — rejected, do not use.

## Scene library (raw/clips/library.json)
Every clip: file, license (CC0 / public domain / CC BY only), source page, artist, tags, and where it was used.
Scenes in a spec may give `"tags": [...]` instead of a clip: the least-used clip with a free stretch is picked.
Builds with `--final` record the stretches used; a final video can never reuse a stretch another final video used,
a clip never appears twice in one video, and a clip is used in at most 3 videos. `python3 scripts/library.py` shows the table.
Series dropped by the user: Quran stories.

Only the catalog is kept (raw/clips/library.json + rejected.json); clip files are downloaded when a video needs them
(`library.ensure_file`) and normalized to 1080p h264. New Pixabay clips: `scripts/pixabay_fetch.py "<query>" tags` adds
them to the catalog unreviewed; `scripts/review_sheet.py DIR` shows thumbnails; `library.review()` approves/rejects.
Pixabay key: ~/.config/quran/pixabay_key (outside the repo).

## Daily schedule (agreed)
- 07:00 khatma: one juz a day (khatma style)
- afternoon: one short
- 21:00 sleep video (~1h, rotating surahs)
- twice a week: tahfiz
- Friday: Al-Kahf in the TV (majd arch) style
