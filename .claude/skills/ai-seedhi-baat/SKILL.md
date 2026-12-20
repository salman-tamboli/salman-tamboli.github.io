---
name: ai-seedhi-baat
description: Make a 40–60 s vertical Hindi reel that explains one AI idea to small business owners with no jargon, in the fixed "AI सीधी बात" brand (warm marigold on dark, 3-step rail, word-by-word Devanagari captions, ElevenLabs Hindi voice). Use when the user asks for an AI explainer or education reel or short for shop owners, small businesses, dukaan or MSMEs, or says "AI सीधी बात" or "seedhi baat".
---

# AI सीधी बात: Hindi AI explainer reels for shop owners

The design is a hybrid of two reference reels (see `references/analysis.md`): a code-rendered template with a
3-step rail, chapter tags and spoken/upcoming captions from a Hindi system-design reel, plus the single growing
metaphor and "one action to take" ending from an English GitHub explainer.
Every episode uses the same template, so the brand stays consistent without extra work.

Files (paths relative to this skill folder):
- `brand/brand.json`: name, handle, series, colours, voice, pace. **The only place to rebrand.**
- `references/script-rules.md`: audience, language, the jargon budget, the fixed 7-part story order. **Read before writing.**
- `templates/reel.html`: scene engine (scene types: chat, meter, big, steps, cards, compare, cta).
- `scripts/voice.py`: ElevenLabs Hindi voice plus word timings. `scripts/render.mjs`: Playwright frames → MP4.
- `examples/ep01-rate-list/script.json`: a complete reference episode. Copy its shape.

Needs python3, node, ffmpeg and Playwright with Chromium; the ElevenLabs key is supplied by the environment.

## Steps (pause for the user's OK after 1 and 3)
1. **Topic → angle.** Turn the topic into one shop moment (who, what went wrong, what it cost). Propose the analogy and the single
   `jargon_term` (or none). Give 2 alternatives if the topic is broad.
2. **Script.** Write `script.json` in a new folder `episodes/epNN-<slug>/` (in the user's project, or the scratchpad if they have none),
   following the story order in `script-rules.md`: chat → meter → big → steps×3 → compare → cards → cta.
   - `say` in Devanagari; on-screen text short (≤ 6 words per line); set `highlight` to the 1–2 words to underline.
   - Check the script: ≤ 1 tech term, no banned words, 130–170 words, every pain number starts with "मान लो".
3. **Show the script** to the user as a table (scene · on screen · voice) and wait for an OK or edits.
4. **Layout preview (no API cost):**
   `python3 scripts/voice.py <script.json> <out> --dry && node scripts/render.mjs <script.json> <out> --preview`
   Look at `<out>/contact.jpg`: nothing overflows, text is readable at phone size, and the rail lights up in order. Fix the script and repeat.
5. **Voice:** `python3 scripts/voice.py <script.json> <out>`. Read the warnings: the target is 40–60 s and ≤ 3.2 words/s.
   Optionally send `<out>/voice.mp3` to ElevenLabs speech-to-text and compare with the script to catch mispronounced words
   (if one is wrong, respell it in Devanagari in `say`; screen text stays as is).
6. **Render:** `node scripts/render.mjs <script.json> <out>` → `<out>/reel.mp4` (about 1.5 min for 55 s).
   Check 6–8 frames from the MP4 (hook at 1 s, each scene's middle, the end card), then send the MP4 and a suggested caption
   with 5 Hindi/English hashtags.

## Brand rules (don't change them per episode)
- Colours, fonts, header, progress bar, captions, handle and end card come from `brand.json` and the template. Don't add one-off styles.
- One accent colour (marigold). Red only for loss or pain, green only for the fix.
- Voice: the brand voice in `brand.json` for every episode. Never mix voices within a series.
- Episode number goes up by 1 each time (`episode` in `script.json`).
- Want a new scene type? Add it to `templates/reel.html` so every later episode can use it, and keep the same card, radius and font scale.

## Rebrand once
Edit `brand/brand.json`: `name` (the first word is shown in the accent colour), `name_latin`, `series`, `handle`, `voice.voice_id`
(other Hindi voices on the account: Raghav = calm/confident, Taksh = calm/serious, Rudra = documentary).
