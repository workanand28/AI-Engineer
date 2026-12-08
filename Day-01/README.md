# Day 1: Calling an LLM API from Python

**Date:** 8 December 2026

**Goal:** Send a prompt to Google's Gemini model from Python with Google's official `google-genai` SDK, and print the reply.

**Result:** [hello_llm.py](hello_llm.py) asks `gemini-3.5-flash` to explain Java Spring Boot in simple words, then prints the answer and how many tokens the call used, including the hidden "thinking" tokens.

## How to run

You need Python 3.10 or newer (I used 3.14).

```powershell
cd Day-01
python -m venv .venv               # a separate environment for this project
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt    # google-genai and python-dotenv
copy .env.example .env             # then paste your Gemini API key into .env
python hello_llm.py
```

You can get an API key from [Google AI Studio](https://aistudio.google.com).

## How the script works

1. `load_dotenv()` loads `GEMINI_API_KEY` from the `.env` file.
2. `genai.Client(api_key=api_key)` creates the client that every call goes through.
3. `client.models.generate_content(model=..., contents=...)` sends the prompt.
4. `response.text` holds the answer.
5. `response.usage_metadata` holds the token counts: input, output, thinking and total.

## What I learned

### 1. An SDK makes an LLM call a few lines

Underneath, the call is an HTTP POST request with JSON. The `google-genai` SDK builds the request and reads the reply for me, so the whole call is a client and one method.

### 2. Keep the API key out of the code

The key lives in `.env`, which `.gitignore` keeps out of git. `.env.example` shows the format without revealing my key.

### 3. SDK methods live in groups

`client.generate_text(...)` and `client.generate_content(...)` both failed with `AttributeError`. The method is `client.models.generate_content(...)`.

### 4. Models get retired, so read the error message

`gemini-2.5-flash` returned `404 NOT_FOUND`: *"This model models/gemini-2.5-flash is no longer available to new users."* The message also named a model to use instead. I switched to `gemini-3.5-flash`.

### 5. Hidden "thinking" tokens can be most of the cost

Input plus output tokens didn't add up to the total. The rest were thinking tokens, which the model uses before it answers, so the script prints `thoughts_token_count` too. In my final run, thinking was 1,000 of the 1,394 tokens.

## Proof: terminal output

All output below is copied from my terminal. Long parts are trimmed and marked with `...`.

### 1. Retired model: `404 NOT_FOUND`

```text
...
google.genai.errors.ClientError: 404 NOT_FOUND. {'error': {'code': 404, 'message': 'This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite for the latest features and improvements. We recommend you to use the Interactions API (https://aistudio.google.com/docs/get-started).', 'status': 'NOT_FOUND'}}
```

### 2. Final version with `gemini-3.5-flash`: it works

```text
--- GEMINI RESPONSE ---
Imagine you want to build a modern, fully furnished house. 

* **Java** is the basic material—like the wood, bricks, and concrete. You can build anything with it, but doing it entirely from scratch takes a long time.
* **Spring** is like a massive box of tools and blueprints. It makes building the house much easier, but you still have to spend hours setting up the tools, connecting the pipes, and wiring the electricity before you can actually start living in it.
* **Spring Boot** is a **fully furnished, ready-to-move-in apartment**. The lights work, the plumbing is connected, and the Wi-Fi is already set up. You just move in and start adding your own personal decorations.

...

--- TOKEN USAGE ---
Input tokens: 11
Output tokens: 383
Thinking tokens: 1000
Total tokens: 1394
```
