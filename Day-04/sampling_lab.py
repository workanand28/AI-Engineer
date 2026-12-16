import time
import requests
from dotenv import dotenv_values

URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
HEADERS = {"x-goog-api-key": dotenv_values()["GEMINI_API_KEY"]}  # the key comes from the .env file
TAGLINE = "Write a tagline for a coffee shop. Reply with the tagline only."
YEARS = {"Battle of Plassey": "1757", "Treaty of Westphalia signed": "1648", "Discovery of Neptune": "1846",
         "First ascent of K2": "1954", "Partition of Bengal": "1905", "Tata Group founded": "1868",
         "University of Mumbai founded": "1857", "Howrah Bridge opened": "1943"}
FACTS = "Give the year of each event, one line each as 'Event: YEAR', nothing else.\n" + "\n".join(YEARS)
SETTINGS = [  # (name, prompt, sampling settings). Gemini calls top_p "topP".
    ("T=0", TAGLINE, {"temperature": 0}),
    ("T=0.7", TAGLINE, {"temperature": 0.7}),
    ("T=1.5", TAGLINE, {"temperature": 1.5}),
    ("T=1, top_p=0.1", TAGLINE, {"temperature": 1, "topP": 0.1}),
    ("T=1, top_p=0.9", TAGLINE, {"temperature": 1, "topP": 0.9}),
    ("Facts, T=0", FACTS, {"temperature": 0}),
    ("Facts, T=2", FACTS, {"temperature": 2}),
]


def ask(prompt, settings):
    """Send one prompt. Retry if the model is busy (503), rate-limited (429) or the connection drops."""
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {**settings, "maxOutputTokens": 200}}
    for attempt in range(5):
        try:
            response = requests.post(URL, headers=HEADERS, json=body, timeout=60)
            if response.status_code not in (429, 503):
                response.raise_for_status()  # any other error stops the script
                data = response.json()
                reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                usage = data["usageMetadata"]  # elapsed = time from sending the request to getting the reply
                return reply, response.elapsed.total_seconds(), usage["promptTokenCount"], usage["candidatesTokenCount"]
        except (requests.ConnectionError, requests.Timeout):
            pass  # the connection dropped: wait, then try again
        time.sleep(2 ** attempt)  # wait 1, 2, 4, 8, 16 seconds
    raise SystemExit("The model is too busy. Try again in a few minutes.")


rows = ["| Setting | Unique answers | Avg latency | Input tokens | Avg output tokens | Facts right |", "|---|---|---|---|---|---|"]
for name, prompt, settings in SETTINGS:
    calls = [ask(prompt, settings) for _ in range(5)]  # the same prompt, 5 times
    for reply, seconds, tokens_in, tokens_out in calls:
        print(f"{name:<15} {seconds:.2f}s  in={tokens_in}  out={tokens_out}  {reply!r}")
    replies, times, ins, outs = zip(*calls)  # 5 (reply, seconds, in, out) tuples -> 4 lists of 5 values
    unique = len({reply.lower().strip(' ."') for reply in replies})  # ignore capitals, quotes, a final full stop
    right = f"{sum(year in reply for reply in replies for year in YEARS.values())}/40" if prompt == FACTS else "-"
    rows.append(f"| {name} | {unique}/5 | {sum(times) / 5:.2f}s | {sum(ins) / 5:g} | {sum(outs) / 5:g} | {right} |")
print("\n" + "\n".join(rows))
