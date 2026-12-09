# Day 1: Calling an LLM API from Python

**Date:** 8 December 2026

**Goal:** Send a prompt to Google's Gemini model from Python with Google's official `google-genai` SDK, and print the reply.

**Result:** [hello_llm.py](hello_llm.py) asks `gemini-3.5-flash` to explain Java Spring Boot in simple words, then prints the answer and how many tokens the call used, including the hidden "thinking" tokens.

## Day 1 in short

- With an SDK, an LLM call takes three steps: create a client, call `generate_content`, and read `response.text`.
- The API key belongs in a `.env` file that git ignores, never in the code. `python-dotenv` loads it.
- SDK methods are grouped. The call is `client.models.generate_content(...)`, not `client.generate_content(...)`. Guessing method names gave me `AttributeError`.
- Models get retired. `gemini-2.5-flash` returned `404 NOT_FOUND`, and the error message named a model to use instead.
- The total token count can be far bigger than input plus output, because the model "thinks" before it answers.
- Git basics: `.gitignore`, commits, pushing to GitHub, and rewriting a commit that's already pushed.

## Contents

1. [How to run](#how-to-run)
2. [The script, step by step](#the-script-step-by-step)
3. [What I learned](#what-i-learned)
4. [Proof: terminal output](#proof-terminal-output)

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

## The script, step by step

### 1. Load the API key

```python
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
```

- `load_dotenv()` reads the `.env` file and puts each `NAME=value` line into the environment. It looks in the script's folder first, then in the folders above it.
- It doesn't overwrite a variable that's already set, so a real environment variable wins over the `.env` file.
- `os.getenv("GEMINI_API_KEY")` returns the key, or `None` if it isn't set anywhere.

### 2. Create the client

```python
client = genai.Client(api_key=api_key)
```

The client holds the API key and knows where Google's servers are. Every call goes through it.

### 3. Send one prompt

```python
response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Explain what Java Spring Boot is in simple words."
)
```

| Argument | Meaning |
|---|---|
| `model` | Which Gemini model answers |
| `contents` | The prompt. A plain string is enough for one message. It can also be a list of messages for a conversation, or mix text with images |

`client.models` groups everything to do with models, such as generating content, counting tokens and listing models.

### 4. Print the reply

```python
print(response.text)
```

`response.text` is a shortcut to the answer's text. Without it I'd have to dig it out of `response.candidates[0].content.parts[0].text`.

### 5. Print token usage

```python
usage = response.usage_metadata
print("Input tokens:", usage.prompt_token_count)
print("Output tokens:", usage.candidates_token_count)
print("Thinking tokens:", usage.thoughts_token_count)
print("Total tokens:", usage.total_token_count)
```

| Field | Meaning | My run |
|---|---|---|
| `prompt_token_count` | Tokens in my prompt | 11 |
| `candidates_token_count` | Tokens in the visible answer | 383 |
| `thoughts_token_count` | Hidden "thinking" tokens before answering | 1,000 |
| `total_token_count` | All of the above added together | 1,394 |

## What I learned

### 1. An SDK wraps an HTTP request

Underneath, an LLM call is still an HTTP POST request with a JSON body, and the reply is JSON too. The traceback in [proof 3](#3-right-method-retired-model-404-not_found) shows it: the SDK calls `self._api_client.request('post', ...)`. The SDK saves me from building the URL and the JSON body and from digging through the JSON reply myself.

### 2. Keep the API key secret

- The key lives in `.env`, and `.gitignore` stops git from ever committing that file.
- `.env.example` shows other people the format without revealing my key.
- Before my first commit I searched the staged files for the key to make sure it wasn't in any of them.

### 3. SDK methods live in groups

My first two tries guessed the method name (see [proof 1](#1-guessed-method-name-attributeerror) and [proof 2](#2-second-guess-still-attributeerror)):

| What I wrote | What happened |
|---|---|
| `client.generate_text(...)` | `AttributeError: 'Client' object has no attribute 'generate_text'` |
| `client.generate_content(...)` | `AttributeError: 'Client' object has no attribute 'generate_content'` |
| `client.models.generate_content(...)` | Works |

`AttributeError` means "this object has no attribute or method with that name". The method existed, but on `client.models`, not on `client`. Lesson: check the SDK's quickstart instead of guessing. `dir(client)` also lists what an object has.

### 4. Reading a traceback

- **The last line** is the actual error, for example `AttributeError: 'Client' object has no attribute 'generate_text'`.
- **The first line inside my own file** shows where my code was when it failed: `hello_llm.py, line 12`, the call to Gemini.
- The lines in between are inside libraries (`google.genai`, `tenacity`), and I usually don't need to read them.

### 5. Models get retired, so read the error message

- With the right method, the call failed with `404 NOT_FOUND`: *"This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite"*.
- `gemini-2.5-flash` still appears in `client.models.list()`, but a real call to it returns 404. So **the only sure check is a real request**.
- I switched to `gemini-3.5-flash`, and it answered.

### 6. HTTP status codes

| Code | Meaning | Retry? |
|---|---|---|
| 200 | OK: the answer is in the body | Not needed |
| 404 | Not Found: here, the model is retired or the name is wrong | No: it will never work, so change the model |
| 429 | Too Many Requests: rate limit or quota reached | Yes, after waiting |
| 503 | Service Unavailable: the model is overloaded | Yes, after waiting, or switch models |

A rule of thumb: **4xx** codes mean something is wrong with my request, so I need to change it. **5xx** codes mean the problem is on the server, so trying again later can work. The SDK raises `google.genai.errors.ClientError` for 4xx codes and `ServerError` for 5xx codes.

### 7. Tokens, and the hidden cost of thinking

A token is a chunk of text, often a short word or a piece of a longer one. Models read and write tokens, and usage is counted in tokens.

At first my script printed only input, output and total tokens, and they didn't add up: input 11 plus output 412 was far less than the total of 1,556. The missing 1,133 were thinking tokens. The model reasons before it answers, and `usage.thoughts_token_count` counts that reasoning, so I added it to the output.

In my final run, thinking was 1,000 of the 1,394 tokens, **72% of all the tokens** in the call. They count toward usage even though I never see them, so a short answer can cost far more than its length suggests.

### 8. Python pieces I used

| Tool | What it did |
|---|---|
| `from dotenv import load_dotenv` | Load the `.env` file into the environment |
| `os.getenv("NAME")` | Read an environment variable, or get `None` if it's missing |
| `from google import genai` | Google's `google-genai` SDK |
| `genai.Client(api_key=...)` | Create the client that every call goes through |
| `client.models.generate_content(...)` | Send a prompt and get the answer |
| `response.text` | The answer as plain text |
| `response.usage_metadata` | Token counts for the call |

I also used a virtual environment (`.venv`), which keeps a project's packages separate from other projects. `pip install -r requirements.txt` installs the two packages this script needs. `.venv` is left out of git because it's large and specific to my machine.

### 9. Git and GitHub

- **Setting up:** `git init -b main` creates the repo, `git add` stages files, and `git commit` saves a snapshot. `git remote add origin <url>` and `git push -u origin main` upload it to GitHub.
- **`.gitignore`:** lists files git should never track, here `.env`, `.venv/` and Python caches. Checking `git diff --cached --name-only` before the first commit shows exactly what will be uploaded.
- **Repo names:** GitHub doesn't allow spaces in repository names, so "AI Engineer" became `AI-Engineer`.
- **Public or private:** a public repo is visible to anyone, which makes it a good portfolio. That's why checking for secrets before pushing matters so much.
- **Contributors come from commit messages:** every `Co-Authored-By:` line in a commit message adds that person to the repo's Contributors list.
- **Changing a commit that's already pushed:** `git commit --amend` rewrites the last commit, and `git push --force-with-lease` replaces it on GitHub. Unlike `--force`, `--force-with-lease` refuses if someone else has pushed in the meantime.
- **A force-push isn't a full erase:** GitHub keeps the old commit reachable by its hash for a while, and the Contributors box on the repo page is cached. Deleting and recreating the repo was the quick way to start completely clean.

## Proof: terminal output

All output below is copied from my terminal. Long parts are trimmed and marked with `...`.

### 1. Guessed method name: `AttributeError`

```text
Traceback (most recent call last):
  File "E:\Practical AI\Day 1\hello_llm.py", line 12, in <module>
    response = client.generate_text(
               ^^^^^^^^^^^^^^^^^^^^
AttributeError: 'Client' object has no attribute 'generate_text'
```

### 2. Second guess: still `AttributeError`

```text
Traceback (most recent call last):
  File "E:\Practical AI\Day 1\hello_llm.py", line 12, in <module>
    response = client.generate_content(
               ^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'Client' object has no attribute 'generate_content'
```

### 3. Right method, retired model: `404 NOT_FOUND`

```text
...
  File "E:\Practical AI\Day 1\.venv\Lib\site-packages\google\genai\models.py", line 4582, in _generate_content
    response = self._api_client.request(
        'post', path, request_dict, http_options
    )
...
google.genai.errors.ClientError: 404 NOT_FOUND. {'error': {'code': 404, 'message': 'This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite for the latest features and improvements. We recommend you to use the Interactions API (https://aistudio.google.com/docs/get-started).', 'status': 'NOT_FOUND'}}
```

### 4. Final version with `gemini-3.5-flash`: it works

```text
--- GEMINI RESPONSE ---
Imagine you want to build a modern, fully furnished house. 

* **Java** is the basic material—like the wood, bricks, and concrete. You can build anything with it, but doing it entirely from scratch takes a long time.
* **Spring** is like a massive box of tools and blueprints. It makes building the house much easier, but you still have to spend hours setting up the tools, connecting the pipes, and wiring the electricity before you can actually start living in it.
* **Spring Boot** is a **fully furnished, ready-to-move-in apartment**. The lights work, the plumbing is connected, and the Wi-Fi is already set up. You just move in and start adding your own personal decorations.

---

### In plain tech terms:

**Java Spring Boot** is a popular tool (a "framework") that helps software developers build web applications and microservices **quickly and easily** using the Java programming language.

...

--- TOKEN USAGE ---
Input tokens: 11
Output tokens: 383
Thinking tokens: 1000
Total tokens: 1394
```
