# Day 7: Multi-Model Chat with Streamlit

**Date:** 16 December 2026

**Goal:** Ship my first AI app with a real UI: a chat app where I can switch between models from three providers, set the temperature and system prompt, watch the reply stream in, and see the tokens and cost of every answer.

**Result:** [app.py](app.py) is a Streamlit web app that chats with 7 models on **Groq, Gemini and OpenRouter** through one OpenAI client. Replies stream in word by word, and every answer shows its token count and estimated cost.

## Day 7 in short

- Streamlit turns a Python script into a web app, and **reruns the whole script on every click or message**. Anything stored in `st.session_state` survives those reruns, so the chat history lives there.
- One `OpenAI` client works with all three providers: only `base_url` and the API key change (same idea as Day 5).
- The model remembers nothing between calls. Its "memory" is the whole history, **sent again with every message**, so input tokens (and cost) grow every turn.
- Reasoning models think before they answer, and you pay for it. `gpt-oss-20b` used **262 output tokens to say hi in 3 words: 250 of them were hidden thinking**.
- Model names expire. The Groq Llama model I used on Day 5 had been retired and now returns `404 model_not_found`.

## Contents

1. [Features](#features)
2. [How to run](#how-to-run)
3. [Models and prices](#models-and-prices)
4. [How I built it, step by step](#how-i-built-it-step-by-step)
5. [5 findings](#5-findings)

## Features

- **Sidebar:** pick a provider, then one of its models. Temperature slider (0 to 1), system-prompt box and a *Clear chat* button.
- **Streaming:** the answer appears word by word as the model writes it.
- **Tokens and cost per answer:** a grey line under each answer, such as `openai/gpt-oss-20b · 96 in + 56 out tokens · ≈ $0.000036`.
- **Chat totals:** the sidebar adds up the tokens and estimated cost of the whole chat.
- **Friendly errors:** a busy model (429) or a wrong model name shows a short message instead of a crash, and the failed question isn't saved to the history.
- **Switch models mid-chat:** the new model gets the full history, so it knows what you talked about with the previous one.

## How to run

You need Python 3.10 or newer (I used Python 3.14, Streamlit 1.68 and openai 2.44) and an API key from at least one provider. All three have a free tier.

```powershell
cd Day-07
pip install -r requirements.txt
Copy-Item .env.example .env    # then paste your keys into .env
streamlit run app.py
```

The app opens at http://localhost:8501. Get keys here: [Groq](https://console.groq.com/keys), [Gemini](https://aistudio.google.com/apikey), [OpenRouter](https://openrouter.ai/settings/keys).

## Models and prices

Paid-tier prices in USD per 1 million tokens, checked on 16 December 2026. On the free tiers you pay $0 until you hit their limits, so the app shows what each message *would* cost on a paid plan.

| Provider | Model | Input | Output | Notes |
|---|---|---|---|---|
| Groq | `openai/gpt-oss-20b` | $0.17 | $0.36 | Default. Fast (~1 s) |
| Groq | `openai/gpt-oss-120b` | $0.33 | $0.71 | Bigger, still fast |
| Groq | `qwen/qwen3.8-27b` | $0.80 | $4.00 | |
| Gemini | `gemini-3.5-flash-lite` | $0.30 | $2.50 | Fast (~1 s) |
| Gemini | `gemini-3.8-flash` | $0.75 | $3.75 | 46 to 77 s per reply in my tests. Price doubles on 1 Jan 2027 |
| OpenRouter | `nvidia/nemotron-3.5-lightning:free` | $0 | $0 | |
| OpenRouter | `z-ai/glm-5.3:free` | $0 | $0 | Usually busy (429) |

Sources: [Groq models](https://console.groq.com/docs/models), [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [OpenRouter models](https://openrouter.ai/models). Prices and model names change, so they all live in one `PROVIDERS` dictionary at the top of `app.py`.

## How I built it, step by step

I built the app in 5 small steps and ran it after each one.

### 1. Learn the rerun model

```python
normal_counter = 0
if "clicks" not in st.session_state:
    st.session_state.clicks = 0
if st.button("Click me"):
    normal_counter += 1
    st.session_state.clicks += 1
```

After 3 clicks, `normal_counter` showed **1** and `st.session_state.clicks` showed **3**. Every click reruns the script from the top, which sets `normal_counter` back to 0. `st.session_state` is kept between reruns.

### 2. A chat UI that keeps the history

```python
for message in st.session_state.messages:      # redraw the old messages on every rerun
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask anything"):   # text on the rerun after Enter, else None
    ...
```

Messages are stored as `{"role": ..., "content": ...}`, the same format the chat API expects.

### 3. Stream from a real model

```python
def stream_reply(messages, usage):
    stream = client.chat.completions.create(model=model, messages=messages, temperature=temperature,
                                            stream=True, stream_options={"include_usage": True})
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
        ...

reply = st.write_stream(stream_reply(api_messages, usage))
```

`stream_reply` is a generator: `yield` hands back each piece of text as it arrives. `st.write_stream` draws each piece and returns the full text at the end.

### 4. Sidebar, system prompt and errors

- `with st.sidebar:` holds the widgets. The model list depends on the chosen provider.
- The system prompt is put at the start of every API call but not saved in the history, so changing it applies from the next message.
- `except openai.RateLimitError` and `except openai.APIError` show a message in the chat. The question and answer are saved only if the call worked, so a failed call never leaves a question without an answer in the history.

### 5. Tokens and cost

- `stream_options={"include_usage": True}` makes the API send token counts at the end of the stream.
- `st.write_stream` only returns the text, so I pass an empty `usage` dict into the generator and it fills in the counts.
- Output tokens = `total_tokens - prompt_tokens`, so hidden thinking tokens are counted too.
- Cost = `(input_tokens × input price + output_tokens × output price) / 1,000,000`.
- Each answer is saved with its model, tokens and cost, but only `role` and `content` are sent back to the API.

## 5 findings

1. **Model names expire.** `llama-3.1-8b-instant`, which I used on Day 5, returned `404 model_not_found` today: Groq has retired all its Llama models. `client.models.list()` shows which models your key can use right now.

2. **You pay for thinking you never see.** Asked to *"Say hi in 3 words"*:

   | Model | Output tokens | Of which hidden thinking |
   |---|---|---|
   | `gpt-oss-20b` | 262 | 250 |
   | `nemotron-3.5-lightning` | 546 | 541 |
   | `gemini-3.5-flash-lite` | 6 | 0 |

3. **Every message resends the whole chat.** *"And of Japan?"* used **117** input tokens against **96** for the first, longer question, because the first question and answer were sent again. In a 100-message chat the last message carries all 99 before it, so long chats get expensive fast.

4. **Free models are often busy.** `glm-5.3:free` and `gemma-4:free` on OpenRouter returned `429` (rate-limited upstream) every time I tried them, and a few quick test calls used up Gemini's free quota for a while. A real app has to expect 429s, which is why the app shows a message instead of crashing.

5. **Newer and bigger isn't always better for chat.** `gemini-3.8-flash` took 46 to 77 seconds to answer a one-line question, while `gemini-3.5-flash-lite` and Groq's models answered in about 1 second. For a chat app, speed matters as much as quality.
