---
name: small-business-ai
description: Turn the user's topic, hook and Hindi script into a finished, ready-to-post 9:16 Hindi AI tutorial reel (30 s or 45–60 s) for small shop owners (phone-screen tap steps, ElevenLabs eleven_v4 Hindi voice, Devanagari captions, fixed "AI सीधी बात" brand, AI-voice label), plus a post caption and a YouTube Shorts title. Use when the user shares a topic, hook and script for a small-business AI reel, or says "small business ai", "AI सीधी बात" or "seedhi baat".
---

# small-business-ai: from topic + hook + script to a finished reel

**The deal with the user:** they send **topic, hook, script**. You deliver a **finished MP4** they can download and post,
plus a caption and a Shorts title. Don't ask for approval between steps. Stop and ask only for the blockers listed under
"When to stop and ask". Paths below are relative to this skill's base directory.

**Viewer:** smartphone-first shop owners with low formal schooling who live in WhatsApp (see `references/audience.md`).
**Format:** one voice-first task per episode, shown as taps on a phone (see `references/script-rules.md`).
**Reference episode:** `examples/ep02-bolkar-jawab/script.json`. Copy its shape.

Needs python3, node, ffmpeg, Playwright with Chromium, and ElevenLabs access (in Claude cloud sessions the key is supplied
by the environment; elsewhere set `ELEVENLABS_API_KEY`).

## 1. Read the input (no pause)
- **Topic** → the task and the app (Meta AI in WhatsApp, the ChatGPT app, Google Lens, WhatsApp Business…).
- **Hook** → scene 1 (`chat` with the customer's message, or `big`). Keep the user's wording.
- **Script** → split it into scenes in the order from `script-rules.md`: hook → 3 steps (`tut`) → payoff (`big` + `stamp`) → `cta`.
  Under 90 words → 30 s format (`"target_seconds": [25, 35]`); longer → 45–60 s format.
- **Keep the user's words.** Change only what's needed for the voice: Roman Hindi → Devanagari, English words stay in Latin,
  numbers into Hindi words ("20 kilo" → "बीस किलो"). Never rewrite their content; list any change you made in the delivery note.
- Pick the 3 rail verbs from the script (खोलो · बोलो · भेजो, खींचो · पूछो · भेजो…). The episode number is one more than the last
  one in the user's `small-business-ai-videos/` folder (start at 3 if there's none; 1–2 were demos).

## 2. Build the phone screens
- Write each `tut` scene's `events` from what the script says to tap or say (see "The `tut` scene" below).
- The AI reply shown on screen must be what the tool would really write for those spoken words, in Hindi.
- If the user sent **screen recordings**, use `"clip"` for those steps instead of the mock screens.

## 3. Check before rendering
Run `python3 scripts/voice.py <script.json> <out> --dry && node scripts/render.mjs <script.json> <out> --preview`
and look at `<out>/contact.jpg`: nothing overflows, the tap circles sit on the right button, and the rail lights up in order.

## 4. Voice + pronunciation check
`python3 scripts/voice.py <script.json> <out>`, then send `<out>/voice.mp3` to ElevenLabs speech-to-text
(`POST https://api.elevenlabs.io/v1/speech-to-text`, `model_id=scribe_v1`, `language_code=hin`). Every word must come back right
and none may be below logprob −0.5. If one is wrong, respell it in Devanagari in `say` and redo the voice (at most 3 tries; then tell the user).
If the length is outside the target, say so in the delivery note; don't change the speed or cut their lines on your own.

## 5. Render + QA
`node scripts/render.mjs <script.json> <out>` → `<out>/reel.mp4`. Extract frames from the MP4 at the hook (1 s), every tap,
the mic recording, the AI reply, the payoff and the end card, and look at them. Fix and re-render if anything is off.

## 6. Deliver
- Copy the MP4 to `small-business-ai-videos/epNN-<slug>.mp4` **inside the user's primary working directory** (files elsewhere can't
  be opened or downloaded), save the `script.json` next to it as `epNN-<slug>.json`, and send the MP4 with SendUserFile
  (`display: "render"`). If the working directory is a git repo, commit both on the session branch and push so they survive the session.
- In the reply, give:
  1. **Instagram caption**: the task in the first line in Hindi, 2–3 short lines, "WhatsApp पे दोस्तों को भेजो 📲", "🎙️ इस video में AI आवाज़ का इस्तेमाल हुआ है",
     5 hashtags (mix of Hindi and English, e.g. #दुकान #SmallBusiness #AIहिंदी #WhatsAppTips #MetaAI), and `#ad` if anything is sponsored.
  2. **YouTube Shorts title** (Hindi, searchable, ≤ 60 characters) with the same file.
  3. A short note: length, any wording you changed, and anything they should check on a real phone (see below).

## When to stop and ask
- The script teaches a step you can't confirm works on the free app today (a menu that may not exist, or a feature that may not be in
  India yet): render anyway, but put the doubt in the delivery note. Ask **before** rendering only if the whole video depends on it.
- The script promises something false or risky (medicine, tax, guaranteed results), or names a real person, shop or brand as an example:
  ask first.
- ElevenLabs is unreachable or the quota is used up: say so; don't fall back to another voice.

## The `tut` scene (phone tutorial)
Mock screen fields: `list` (WhatsApp chat rows: `name`, `avatar` emoji, `last`, `meta: true` for the Meta AI ring, `hl` to highlight),
`app` {name, avatar, meta}, `placeholder` (the input box text), and `events`, where `at` is a fraction of the scene's duration:
- `screen` {screen: list|chat}
- `tap` {x, y, hold}: % of the phone screen. Known spots: list row 1/2/3/4 → y 26/41/56/72 (x 28); mic button → x 90, y 93;
  Copy chip → depends on the reply length, so confirm it in the preview.
- `rec` {dur}: the mic recording bar (seconds)
- `bubble` {from: me|ai, text | voice:"0:06", copy}
- `typing`: shown until the next bubble

Real screen recordings: `"clip": "rec/step2.mp4"` (relative to `script.json`). It replaces the mock screen; taps still draw on top.

## Brand (fixed; never change per episode)
Colours, fonts, header, progress bar, captions, handle, AI-voice label and end card come from `brand/brand.json` and
`templates/reel.html`. Voice: Rahul on eleven_v4 with `language_code` hi for every episode. On screen: one big thing per scene, ≤ 6 words a line.
To rebrand, edit only `brand/brand.json` (name, series, handle, end-card pills, voice).
