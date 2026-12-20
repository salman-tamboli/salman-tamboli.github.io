# Script rules: Hindi, no jargon, for shop owners

## The viewer
A kirana, clothing, salon, clinic, CA, coaching or restaurant owner. Uses WhatsApp every day and has heard "AI" but finds it scary or "not for me". Watches on a phone, often with the sound on. They want **customers, time and money**, not technology.

## Language
- Write the `say` lines in **Devanagari**. Keep English only for words shop owners already say in English: customer, rate, order, delivery, bill, stock, list, page, second, message, video, comment, ChatGPT, WhatsApp, Google.
- Speak to them as **"आप"** in explanations and use friendly commands ("सोचो", "मान लो", "देखो"). Never talk down to them.
- Keep sentences to 12 words or fewer, with one idea each. Write numbers in words in `say` (it sounds natural) and as digits on screen.

## Jargon budget: exactly 0 or 1 term
- At most **one** tech term per episode (put it in `jargon_term`). Name it **only after** the analogy has landed: "...इसी को ___ कहते हैं।"
- Never: model, LLM, token, prompt engineering, embedding, vector, API, algorithm, neural, training data, automation workflow, integration, SaaS, cloud, dashboard.
- Swaps that work:
| Instead of | Say (shop analogy) |
|---|---|
| AI chatbot / assistant | 24 घंटे का helper / मुंशी जो कभी नहीं सोता |
| Prompt | AI को काम समझाना, जैसे नए helper को समझाते हो |
| Training / data | AI को अपनी दुकान की diary पढ़ाना |
| RAG / retrieval | सही page ढूंढकर ही जवाब देना |
| Automation | रोज़ का एक ही काम, अपने-आप |
| Hallucination | AI कभी-कभी अंदाज़ा लगा देता है, इसलिए एक बार check करो |
| Analytics | कौन सी चीज़ ज़्यादा बिकती है, ये गिनना |
| CRM | customers का register |

## Story order (fixed; this is what keeps the brand consistent)
1. **Hook, 0–8 s** (`chat`): a real shop moment as a WhatsApp chat or a customer question. Something is on screen from frame 0. No "नमस्ते दोस्तों".
2. **Pain** (`meter`): ₹ lost or hours wasted, as 1–2 counters. Start with "मान लो" so the numbers are clearly an example, not a claim.
3. **Simple idea** (`big`): the one analogy, plus the jargon term if any.
4. **How, in 3 steps** (`steps` ×3, `steps` = three 1–2 word verbs): the rail lights up 1 → 2 → 3, and the same example runs through all three.
5. **Before / after** (`compare`): पहले vs अब.
6. **Do this tomorrow** (`cards`): 2–3 tiny actions with free tools they already have (ChatGPT, WhatsApp Business, Google).
7. **Question CTA** (`cta`): ask about *their* shop, so the comments become your next episode ideas.

Length is 40–60 s, about 130–170 words. If it runs long, cut words; don't speed the voice up.

## Honesty
- Only promise what the free or common tools really do today. Add "एक बार check कर लो" wherever AI could get something wrong (prices, medicine, legal, tax).
- Pain numbers are examples ("मान लो") and are never presented as statistics.
- Don't name a paid product as the answer unless the user asks to.
