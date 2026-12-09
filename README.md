# AI Engineer

My day-by-day log of learning to build with AI. Each day has its own folder with working code, notes on what I learned, and real terminal output as proof.

| Day | Topic | What I built |
|---|---|---|
| [Day 1](Day-01/README.md) | Calling an LLM API | A Python script that sends one prompt to Google Gemini with the `google-genai` SDK and prints the answer and token usage |
| [Day 2](Day-02/README.md) | `requests` and Pydantic | A script that fetches Meerut's weather from Open-Meteo, validates it with a Pydantic model, saves it to JSON and loads it back |
| [Day 3](Day-03/README.md) | Tokens and `tiktoken` | A script that tokenizes the same sentence in English, Hindi, Python and emojis and compares how many tokens each costs |
| [Day 4](Day-04/sampling_lab.py) | Temperature and `top_p` | A script that sends the same prompts to Gemini 5 times at each temperature and `top_p` setting and compares how varied, fast and accurate the answers are |
| [Day 5](Day-05/model_compare.py) | One client, many providers | A model arena that sends 5 prompts to Groq, OpenRouter and Gemini models through one OpenAI client and logs latency and tokens to a CSV |
| [Day 6](Day-06/chat_cli.py) | Streaming and chat history | A terminal chat with Gemini that streams replies, keeps the conversation, retries on errors, and can save the chat and show token usage |
| [Day 7](Day-07/README.md) | Streamlit UI (Mini-Project 1) | A multi-model chat web app for Groq, Gemini and OpenRouter with streaming, a model picker, and tokens and cost per answer |
