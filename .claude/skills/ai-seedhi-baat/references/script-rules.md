# Script rules: the RAG-reel pattern, in Hindi, for shop owners

The pattern and the way of explaining come straight from the Algo Reels "500 page PDF, 2 second answer" reel
(see `analysis.md`). Only the example changes: a shop moment instead of an interview question.

## The viewer
A kirana, clothing, salon, clinic, CA, coaching or restaurant owner. Uses WhatsApp every day and has heard "AI" but
doesn't know how it works. Watches on a phone. They should come away **understanding how it works**, not
just hearing that "AI can do it".

## The fixed story order (8 scenes, 45–65 s)
| # | Beat (RAG reel line it copies) | Scene type | What to write |
|---|---|---|---|
| 1 | **Hook question**: "Interviewer ने पूछा … 2 second में, कैसे?" | `chat` | A real shop moment where AI did something surprising, ending in "कैसे?". The chat shows the result. |
| 2 | **One-line answer + name**: "वो पूरी PDF पढ़ता ही नहीं, बस सही page। इसी को RAG कहते हैं।" | `big` | The whole trick in one plain sentence, then "इसी को ___ कहते हैं।" |
| 3 | **Problem समझो**: "ज़्यादातर AI एक बार में इतना पढ़ ही नहीं पाते … time भी, पैसा भी" | `meter` | Start with the words "Problem समझो।" Show why the obvious way is slow or costly, with 1–2 counters (start with "मान लो"). |
| 4–6 | **Solution, step by step**: "पहले PDF को छोटे टुकड़ों में काटो … इन्हें chunks कहते हैं" | `steps` ×3 | "तो ___ में तीन काम होते हैं।" Each step is a 1-word verb (`steps`), explained with **the same example** from scene 1. |
| 7 | **Recap triad + payoff number**: "ढूंढो, जोड़ो, लिखो। यही है RAG। 500 नहीं, 3 pages, इसलिए 2 second।" | `big` + `stamp` | The three verbs, "यही है ___।", then the before → after number in the stamp. |
| 8 | **Twist question + save**: "पर अगर जवाब दो chunks के बीच कट गया तो? कैसे fix करोगे? Comment करो और save कर लो, interview में काम आएगा।" | `cta` | An "पर अगर…?" edge case from *their* shop, then "Comment में बताओ, और save कर लो, दुकान में काम आएगा।" |

## How to explain (the RAG reel's way)
- **Explain first, then name it**: always "…इसी को ___ कहते हैं।" Never open with a term.
- **One running example** from the hook to the recap (the same customer, the same product, the same price).
- **Steps are verbs** a shop owner already uses: ढूंढो, जोड़ो, लिखो, गिनो, भेजो, याद रखो, छांटो, मिलाओ.
- **Make it concrete with numbers**: 300 चीज़ें → 1 line; 8 सेकंड → 2 सेकंड; ₹ saved.
- Terms: **one main concept name** (RAG, chatbot, prompt…), named after the explanation. You may add one or two step
  names in the RAG reel's style only if each is explained first and shown on screen. Never stack terms.
- Never use: model, LLM, token, embedding, vector, API, algorithm, neural, training data, integration, SaaS.

## Language and voice (pronunciation)
- Write `say` with **Hindi in Devanagari and English words in Latin script**, exactly how the RAG reel's own
  transcript looks: "Problem समझो। हर message पे AI पूरी list पढ़े…". This is what the brand voice (eleven_v4 + Hindi) pronounces best.
- Write numbers **in Hindi words** in `say` (ग्यारह, तीन सौ, दो second) and as digits on screen.
- Use **आप** for the viewer, plus the RAG reel's friendly commands: समझो, मान लो, देखो, सोचो.
- Keep sentences to 12 words or fewer. Use commas where you want a pause; the voice follows them.
- About 140–170 words. If it runs long, cut words; don't raise the tempo.
- Check pronunciation: run the voice through ElevenLabs speech-to-text. Every word must come back right and none should be
  low-confidence (logprob < −0.5). If a word is wrong, respell it in Devanagari in `say` only.

## Honesty
- Pain numbers are examples ("मान लो") and are never presented as statistics.
- Explain how it really works; don't overpromise. Where AI can get something wrong (prices, medicine, tax), say "एक बार check कर लो".
