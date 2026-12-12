"""Day 5: Model Arena - send the same 5 prompts to several models and compare them."""
import csv
import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # loads GROQ_API_KEY, OPENROUTER_API_KEY and GEMINI_API_KEY from .env
GROQ = "https://api.groq.com/openai/v1"
OPENROUTER = "https://openrouter.ai/api/v1"
GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"
PROVIDERS = {  # name -> (base_url, api_key, model)
    "groq-llama-8b": (GROQ, os.getenv("GROQ_API_KEY"), "llama-3.1-8b-instant"),
    "groq-llama-70b": (GROQ, os.getenv("GROQ_API_KEY"), "llama-3.3-70b-versatile"),
    "groq-gpt-oss-120b": (GROQ, os.getenv("GROQ_API_KEY"), "openai/gpt-oss-120b"),
    "openrouter-glm-5.3": (OPENROUTER, os.getenv("OPENROUTER_API_KEY"), "z-ai/glm-5.3:free"),
    "gemini-3.8-flash": (GEMINI, os.getenv("GEMINI_API_KEY"), "gemini-3.8-flash"),
}
PROMPTS = {
    "reasoning": "Five runners finished a race with no ties. Dev beat Ben. Ben beat Asha. Ella was neither first nor "
    "last. Chitra finished right after Asha. Exactly one runner finished between Dev and Ella. What was the order?",
    "coding": "Write a Python function parse_duration(text) that turns strings like '1h 30m', '45s' or '2h5m10s' into "
    "total seconds. Raise ValueError for bad input such as '', '10' or '5x'. Reply with only the code.",
    "summary": "Summarize in exactly 3 bullet points of at most 12 words each: Cities are often several degrees "
    "warmer than the countryside. Asphalt and dark roofs store heat by day and release it at night, buildings block "
    "cooling winds, and cars and ACs add waste heat. This raises power use and pollution and endangers the elderly.",
    "creative": "Write a 4-line poem about monsoon chai. Lines start with R, A, I, N; never use the word 'rain'.",
    "factual": "When did Chandrayaan-3 land on the Moon, what were its lander and rover called, and near which pole?",
}
COLUMNS = ["model", "prompt", "latency_s", "input_tokens", "output_tokens", "total_tokens", "quality_1_to_5", "error"]

with open("answers.md", "w", encoding="utf-8") as answers, open("results.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=COLUMNS)  # quality_1_to_5 stays empty: you score each answer later
    writer.writeheader()
    for prompt_name, prompt in PROMPTS.items():
        for name, (base_url, api_key, model) in PROVIDERS.items():
            if not api_key:
                continue  # no key in .env, so skip this model
            client = OpenAI(base_url=base_url, api_key=api_key)  # the same client class for every provider
            row = {"model": name, "prompt": prompt_name}
            start = time.perf_counter()
            try:
                reply = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}])
                row.update(latency_s=round(time.perf_counter() - start, 2), input_tokens=reply.usage.prompt_tokens,
                           output_tokens=reply.usage.completion_tokens, total_tokens=reply.usage.total_tokens)
                answers.write(f"## {prompt_name} - {name}\n\n{reply.choices[0].message.content}\n\n")
            except Exception as error:  # one broken model should not stop the whole arena
                row["error"] = str(error)[:200]
            print(row)
            writer.writerow(row)
