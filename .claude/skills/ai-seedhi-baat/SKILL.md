---
name: ai-seedhi-baat
description: Make a 45–65 s vertical Hindi reel that explains how one AI idea works to small business owners, following the Algo Reels RAG-reel pattern (hook question → one-line answer → Problem समझो → 3 named steps → recap triad → twist question) in the fixed "AI सीधी बात" brand (warm marigold on dark, 3-step rail, word-by-word Devanagari captions, ElevenLabs eleven_v4 Hindi voice). Use when the user asks for an AI explainer or education reel or short for shop owners, small businesses, dukaan or MSMEs, or says "AI सीधी बात" or "seedhi baat".
---

# AI सीधी बात: Hindi AI explainer reels for shop owners

The story pattern and the way of explaining follow the Hindi Algo Reels RAG reel (see `references/analysis.md`):
hook question → one-line answer + "इसी को ___ कहते हैं" → "Problem समझो" → 3 verb steps on one running example →
"ढूंढो, जोड़ो, लिखो, यही है ___" + payoff number → "पर अगर…?" twist question. Only the examples change: shop moments.
Every episode uses the same template, so the brand stays consistent without extra work.

Files (paths relative to this skill folder):
- `brand/brand.json`: name, handle, series, colours, voice, pace. **The only place to rebrand.**
- `references/script-rules.md`: the fixed 8-scene RAG-reel story order, how to explain, the pronunciation rules. **Read before writing.**
- `templates/reel.html`: scene engine (scene types: chat, meter, big, steps, cards, compare, cta).
- `scripts/voice.py`: ElevenLabs Hindi voice plus word timings. `scripts/render.mjs`: Playwright frames → MP4.
- `examples/ep01-rate-list/script.json`: a complete reference episode. Copy its shape.

Needs python3, node, ffmpeg and Playwright with Chromium; the ElevenLabs key is supplied by the environment.

## Steps (pause for the user's OK after 1 and 3)
1. **Topic → angle.** Turn the topic into one shop moment (who, what went wrong, what it cost). Propose the analogy and the single
   `jargon_term` (or none). Give 2 alternatives if the topic is broad.
2. **Script.** Write `script.json` in a new folder `episodes/epNN-<slug>/` (in the user's project, or the scratchpad if they have none),
   following the story order in `script-rules.md`: chat → big → meter → steps×3 → big (recap + stamp) → cta.
   - `say`: Hindi in Devanagari, English words in Latin, numbers in Hindi words; on-screen text short (≤ 6 words per line);
     set `highlight` to the 1–2 words to underline.
   - Check the script: one main term named after the explanation, the same example throughout, 140–170 words, pain numbers start with "मान लो".
3. **Show the script** to the user as a table (scene · on screen · voice) and wait for an OK or edits.
4. **Layout preview (no API cost):**
   `python3 scripts/voice.py <script.json> <out> --dry && node scripts/render.mjs <script.json> <out> --preview`
   Look at `<out>/contact.jpg`: nothing overflows, text is readable at phone size, and the rail lights up in order. Fix the script and repeat.
5. **Voice:** `python3 scripts/voice.py <script.json> <out>`. Read the warnings: the target is 45–65 s and ≤ 3.4 words/s.
   **Always** check pronunciation: send `<out>/voice.mp3` to ElevenLabs speech-to-text (`scribe_v1`, `language_code=hin`) and compare
   with the script. Every word must match and none may be below logprob −0.5. If one is wrong, respell it in Devanagari in `say`.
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
(tested alternatives with eleven_v4: Raghav 4BoDaQ6aygOP6fpsUmJe = calm/confident, Raunak M oHxj8sUpVpscBK7Mmroq = viral reel voice,
Mayank 39m7C2CL9vJqXNRnEBUD = energetic explainer). Keep `model_id` eleven_v4 + `language_code` hi: multilingual_v2 had Hindi pronunciation problems.
