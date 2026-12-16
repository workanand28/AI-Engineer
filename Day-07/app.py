"""Step 5: show the tokens used and an estimated cost under every answer."""
import os

import openai
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # reads GROQ_API_KEY, GEMINI_API_KEY and OPENROUTER_API_KEY from .env

# Every provider in one place. Each model maps to its paid-tier price:
# (USD per 1M input tokens, USD per 1M output tokens), checked on 2026-12-16 at
# console.groq.com/docs/models, ai.google.dev/gemini-api/docs/pricing and openrouter.ai/models.
# Prices and model names change, so check those pages when something looks off.
PROVIDERS = {
    "Groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_name": "GROQ_API_KEY",
        "models": {
            "openai/gpt-oss-20b": (0.17, 0.36),
            "openai/gpt-oss-120b": (0.33, 0.71),
            "qwen/qwen3.8-27b": (0.80, 4.00),
        },
    },
    "Gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_name": "GEMINI_API_KEY",
        "models": {
            "gemini-3.5-flash-lite": (0.30, 2.50),
            "gemini-3.8-flash": (0.75, 3.75),  # smarter but much slower; doubles to 1.50 / 7.50 on 2027-01-01
        },
    },
    "OpenRouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "key_name": "OPENROUTER_API_KEY",
        "models": {
            "nvidia/nemotron-3.5-lightning:free": (0.0, 0.0),  # ":free" models cost nothing but are often busy
            "z-ai/glm-5.3:free": (0.0, 0.0),
        },
    },
}

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Settings")
    provider = st.selectbox("Provider", list(PROVIDERS))
    model = st.selectbox("Model", list(PROVIDERS[provider]["models"]))  # list(dict) = its keys
    temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.5, step=0.1,
                            help="Low = focused and repeatable. High = more varied and creative (Day 4).")
    system_prompt = st.text_area("System prompt", "You are a helpful assistant. Keep answers clear and short.")
    if st.button("Clear chat"):
        st.session_state.messages = []

st.title("Multi-Model Chat")
st.caption(f"Talking to **{model}** on {provider}")

api_key = os.getenv(PROVIDERS[provider]["key_name"])
if not api_key:
    st.error(f"{PROVIDERS[provider]['key_name']} is missing from .env, so {provider} can't be used.")
    st.stop()

client = OpenAI(base_url=PROVIDERS[provider]["base_url"], api_key=api_key)


def show_usage(message):
    """Draw the small grey line under an answer: model, tokens and estimated cost."""
    cost = "free" if message["cost"] == 0 else f"≈ ${message['cost']:.6f}"
    st.caption(f"{message['model']} · {message['input_tokens']:,} in + "
               f"{message['output_tokens']:,} out tokens · {cost}")


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "cost" in message:  # only assistant answers carry usage
            show_usage(message)


def stream_reply(messages, usage):
    """Yield the reply text piece by piece, and fill the `usage` dict once the token counts arrive."""
    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        stream=True,
        stream_options={"include_usage": True},  # ask the API to add token counts to the stream
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
        if chunk.usage:  # comes near the end (Gemini sends it more than once, so keep the latest)
            usage["input"] = chunk.usage.prompt_tokens
            # total - input also counts hidden "thinking" tokens, which are billed as output
            usage["output"] = chunk.usage.total_tokens - chunk.usage.prompt_tokens


if prompt := st.chat_input("Ask anything"):
    with st.chat_message("user"):
        st.markdown(prompt)

    # Send only role + content: the API doesn't know our extra fields (model, tokens, cost).
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    api_messages = (
        [{"role": "system", "content": system_prompt}]
        + history
        + [{"role": "user", "content": prompt}]
    )

    with st.chat_message("assistant"):
        usage = {}  # empty now; stream_reply fills it in while write_stream reads the stream
        try:
            reply = st.write_stream(stream_reply(api_messages, usage))
        except openai.RateLimitError:
            st.error("Rate limited (429): this model is busy or your free quota is used up. "
                     "Wait a minute or pick another model.")
        except openai.APIError as error:  # wrong model name, bad key, network trouble...
            st.error(f"{provider} returned an error: {error}")
        else:  # runs only if there was no error
            price_in, price_out = PROVIDERS[provider]["models"][model]
            answer = {
                "role": "assistant",
                "content": reply,
                "model": model,
                "input_tokens": usage.get("input", 0),
                "output_tokens": usage.get("output", 0),
            }
            answer["cost"] = (answer["input_tokens"] * price_in + answer["output_tokens"] * price_out) / 1_000_000
            show_usage(answer)
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.messages.append(answer)

# Drawn at the very end, so the totals already include the answer above.
total_tokens = sum(m.get("input_tokens", 0) + m.get("output_tokens", 0) for m in st.session_state.messages)
total_cost = sum(m.get("cost", 0) for m in st.session_state.messages)
st.sidebar.divider()
st.sidebar.metric("Tokens this chat", f"{total_tokens:,}")
st.sidebar.metric("Estimated cost", f"${total_cost:.6f}")
st.sidebar.caption("Estimated at paid-tier prices. Free tiers cost $0 until you hit their limits.")
