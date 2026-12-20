---
name: ai-seedhi-baat
description: Make a 30 s or 45–60 s vertical Hindi "do it on your phone" AI tutorial for small shop owners (kirana, medical, salon, local services) with low formal schooling. Teaches one voice-first task on free tools they already have (Meta AI in WhatsApp, ChatGPT voice, Google Lens), shown on a phone screen with taps, in the fixed "AI सीधी बात" brand (warm marigold on dark, 3-step rail, Devanagari captions, ElevenLabs eleven_v4 Hindi voice, AI-voice label, WhatsApp channel CTA). Use when the user asks for an AI reel, short or tutorial for shop owners, small businesses, dukaan or MSMEs, or says "AI सीधी बात" or "seedhi baat".
---

# AI सीधी बात: Hindi phone-first AI tutorials for shop owners

**Viewer:** a shop owner who runs the business from a smartphone, lives in WhatsApp, learns "how-to" on YouTube, prefers
Hindi, doesn't type much and hasn't tried AI (see `references/audience.md`). Every episode teaches **one task they can do
today, on their phone, by speaking**, not how AI works inside.

Story: the RAG reel's skeleton (hook question → steps on a rail → payoff number → question CTA), but the steps are
**taps on a real phone screen** (see `references/analysis.md`). Every episode uses the same template, so the brand stays consistent.

Files (paths relative to this skill folder):
- `brand/brand.json`: name, handle, series, colours, voice, AI-voice label, end-card pills. **The only place to rebrand.**
- `references/script-rules.md`: the formats (30 s / 60 s), scene order, language and pronunciation rules. **Read before writing.**
- `references/audience.md`: who the viewer is and what follows from it (platforms, topics, honesty, compliance).
- `templates/reel.html`: scene engine. Scene types: `chat`, `tut` (phone tutorial), `big`, `meter`, `steps`, `cards`, `compare`, `cta`.
- `scripts/voice.py`: ElevenLabs Hindi voice plus word timings. `scripts/render.mjs`: Playwright frames → MP4.
- `examples/ep02-bolkar-jawab/script.json`: **the reference episode** (30 s, task format). `examples/ep01-rate-list` is
  an older concept-style episode, kept only as a sample of the `steps`/`meter` scenes.

Needs python3, node, ffmpeg and Playwright with Chromium; the ElevenLabs key is supplied by the environment.

## Steps (pause for the user's OK after 1 and 3)
1. **Task → angle.** Choose one task from `audience.md` (or the user's topic) and turn it into a shop moment.
   Name the tool (one they already have, free) and the 3 tap steps. **Check the steps are true today** on the current app
   (menus change; Meta AI or voice input may not be on every phone or in every region); if unsure, tell the user to check on their phone.
2. **Script.** Write `script.json` in `episodes/epNN-<slug>/` (in the user's project, or the scratchpad if they have none),
   following the format in `script-rules.md`. The 30 s order: chat → tut×3 → big (payoff + stamp) → cta.
3. **Show the script** to the user as a table (scene · phone screen · voice) and wait for an OK or edits.
   Ask whether they have **screen recordings** for the steps (see "Real screen recordings" below); otherwise use the mock screens.
4. **Layout preview (no API cost):**
   `python3 scripts/voice.py <script.json> <out> --dry && node scripts/render.mjs <script.json> <out> --preview`
   Check `<out>/contact.jpg`. The tap circles must land on the right button; tap `x`/`y` are % of the phone screen.
5. **Voice:** `python3 scripts/voice.py <script.json> <out>`. The target comes from `target_seconds` in the script
   (30 s format: 25–35). Then **always** check pronunciation: send `<out>/voice.mp3` to ElevenLabs speech-to-text
   (`scribe_v1`, `language_code=hin`). Every word must match and none may be below logprob −0.5; if one is wrong, respell it in Devanagari in `say`.
6. **Render:** `node scripts/render.mjs <script.json> <out>` → `<out>/reel.mp4` (about 1 min for 30 s).
   Check frames from the MP4 at every tap, the mic recording, the AI reply and the end card. Then send:
   the MP4, a caption (Hindi, the task in the first line, 5 hashtags, "AI आवाज़ का इस्तेमाल" disclosure, `#ad` if sponsored),
   and a reminder to post the same file to **YouTube Shorts** with a searchable Hindi title.

## The `tut` scene (phone tutorial)
- Mock screen (default): `list` (WhatsApp chat list rows; `meta: true` gives the Meta AI ring; `hl` highlights a row), `app`, `placeholder`,
  and `events` with `at` as a fraction of the scene's duration:
  `screen` (list|chat) · `tap` {x, y, hold} · `rec` {dur} (mic recording bar) · `bubble` {from: me|ai, text | voice:"0:06", copy}
  · `typing` (shown until the next bubble).
- Real screen recordings: add `"clip": "rec/step2.mp4"` (path relative to `script.json`). The recording replaces the mock screen;
  `tap` events still draw on top. Record on the phone in Hindi, portrait, with nothing private visible, one clip per step,
  each about as long as that step's voice line.

## Brand rules (don't change them per episode)
- Colours, fonts, header, progress bar, captions, handle, AI-voice label and end card come from `brand.json` and the template.
- On screen: one big thing per scene. Words on screen should be ≤ 6 per line. The voice carries the explanation.
- Brand voice for every episode; never mix voices within a series. The episode number goes up by 1 each time.
- Keep the `disclosure` label on (IT Rules, Feb 2026). Paid mentions get `#ad` in the caption.
- Want a new scene type? Add it to `templates/reel.html` so later episodes can use it.

## Rebrand once
Edit `brand/brand.json`: `name` (the first word is shown in the accent colour), `series`, `handle`, `end_card.pills`,
`end_card.whatsapp_channel_url`, `voice.voice_id` (tested with eleven_v4: Rahul = the default, Raghav 4BoDaQ6aygOP6fpsUmJe = calm,
Raunak M oHxj8sUpVpscBK7Mmroq = viral reel voice, Mayank 39m7C2CL9vJqXNRnEBUD = energetic). Keep `model_id` eleven_v4 + `language_code` hi.
