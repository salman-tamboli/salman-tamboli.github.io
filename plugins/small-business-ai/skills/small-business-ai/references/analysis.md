# Why this skill looks the way it does: analysis of the two reference reels

Both reels: 1080×1920, about 1 minute, dark background, one bright accent colour, word-by-word captions, a voiceover from start to finish, no presenter on camera.

## Reel A: "What actually is GitHub" (Jesse Rurka, English, 54.6 s, 60 fps)
- **Format:** a mix of 3D renders (a laptop on a desk, a field of lime bars for "93.63 %") and recreated screens (Claude Code terminal, Finder, GitHub). Probably made in After Effects or Blender.
- **Captions:** 1–3 words at a time at the **top** of the frame. Key word in lime with an underline.
- **Teaching device:** a single **metaphor that keeps building**. A commit is a dot on a timeline. The timeline grows, gets pushed online, splits into a branch, merges back and gets a tag. One drawing carries the whole lesson.
- **Pace:** 3.8 words/s, fast, with new visuals every 1–2 s.
- **Ending:** one action to take ("tell Claude to commit and push"), then follow.
- **Strengths:** premium, cinematic, one visual idea that grows.
- **Weak for us:** English; hard to make every week (3D work, a big screen recording); assumes you already build apps.

## Reel B: "500 page PDF, 2 second answer" (Algo Reels / System Design 101, Hinglish, 71.5 s, 30 fps)
- **Format:** flat UI cards, fully code-rendered (HTML/Remotion style). The same layout in every frame: a brand + series + episode number header, a **segmented progress bar**, and a **chapter tag pill** (INTERVIEW QUESTION → PROBLEM → SOLUTION · R-A-G → TUM BATAO).
- **Captions:** at the bottom centre. Words already spoken are white, words still to come are grey.
- **Teaching device:** a **named 3-step rail** (Retrieval · Augmented · Generation → "dhoondho, jodo, likho") that stays on screen and lights up step by step. One example the whole way through (a biology PDF and "photosynthesis kya hai?"). Numbers you can feel: an "8 s / ₹20" meter for the problem, "500 → 3 pages" for the payoff.
- **Explain, then name:** "...isi ko context window kehte hain". The idea comes first and the jargon is only a label after it.
- **Pace:** 3.5 words/s.
- **Ending:** an open question ("kaise fix karoge? comment karo") plus "save kar lo, kaam aayega", which drives comments and saves.
- **Strengths:** Hindi, a tight story order, every episode looks the same (a template), and cheap to make every week.
- **Weak for us:** still about 6 English tech terms (chunks, embedding, vector database...), a developer audience, a cold hacker-green palette.

## Verdict: follow Reel B's pattern and way of explaining
After seeing the first draft, the decision is to follow **Reel B (the RAG reel)** for both the story order and the
way it builds understanding, with only the examples changed to shop moments:

| Element | From Reel B | Our version |
|---|---|---|
| Hook | "Interviewer ने पूछा … कैसे?" | "एक दुकानदार ने पूछा … कैसे?" with the result in a WhatsApp chat |
| Instant answer | "पूरी PDF पढ़ता ही नहीं, बस सही page। इसी को RAG कहते हैं" | Same line, shop version ("पूरी rate list नहीं, बस सही line") |
| Problem | "Problem समझो" + time and ₹ meter | Same |
| Solution | 3 named steps on a persistent rail, one running example | Same: "ढूंढो, जोड़ो, लिखो" |
| Recap | "ढूंढो, जोड़ो, लिखो। यही है RAG। 500 नहीं, 3 pages" | Same, with a stamp "300 ✕ → 1 line ✓" |
| Ending | "पर अगर…? कैसे fix करोगे? Comment + save" | Same, with an edge case from the shop |
| Look | Code template, header, progress bar, tags, captions | Same template; warm marigold palette instead of hacker green |
| Voice | Natural Hinglish narrator, ~3.5 words/s | ElevenLabs eleven_v4 + Hindi, "Rahul" Hinglish voice, about 3 words/s |

Only one thing is kept from Reel A: a single accent colour with the key word underlined in captions.
Dropped from the first draft: the "before/after" and "do this tomorrow" scenes, which Reel B doesn't have.

## Voice test (10 combinations, same line)
eleven_multilingual_v2 (first draft) had Hindi pronunciation problems the user heard. eleven_v4 with `language_code: hi` transcribed back
perfectly for every voice; Rahul (K0JkRcnnqtJOP749opMo) had the highest confidence and the most natural pace,
so he's the brand voice. eleven_v4 ignores `speed`, so `tempo` in brand.json speeds the audio (pitch kept).

## Update: switched to a phone-tutorial format for the target audience
The audience research (see `audience.md`) showed the viewers are smartphone-first shop owners with low formal schooling
who learn "how-to" on YouTube and act in WhatsApp. A concept explainer (how RAG works) teaches them something they will
never use. So the skill now teaches **one voice-first task per episode, shown as taps on a phone** (`tut` scene), and keeps
the RAG reel's skeleton: hook → 3 steps on a rail → payoff number → question CTA. Added: the "AI आवाज़" label, a WhatsApp
share-on-WhatsApp + save CTA, almost no on-screen reading, and no AI terms.
