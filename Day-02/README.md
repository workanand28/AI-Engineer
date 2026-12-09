# Day 2: Weather data with `requests` and Pydantic

**Date:** 9 December 2026

**Goal:** Call a free weather API for my city, check the reply against a Pydantic model, save it to a JSON file and read it back.

**Result:** [Practice/weather.py](Practice/weather.py) fetches the current weather for Delhi from [Open-Meteo](https://open-meteo.com), validates it into a `Forecast` model (time, temperature, wind speed), saves it to [Practice/forecast.json](Practice/forecast.json), reads the file back and confirms that the two copies are identical.

## Day 2 in short

- Open-Meteo is free and needs no API key, but it wants **coordinates**, not a city name. A second API, the geocoding API, turns a name into coordinates.
- A `200 OK` doesn't mean the search found anything. An empty geocoding result is still a 200.
- `requests` makes HTTP calls much shorter than Day 1's `urllib`: a `params` dictionary builds the URL, and `.json()` parses the reply.
- Look at the real JSON before writing code that reads it. I guessed a key name (`current_weather`) and a unit (`m/s`), and both were wrong.
- A Pydantic model describes what the data should look like. Bad data fails right away with a clear `ValidationError` instead of causing a confusing bug later.
- `model_dump_json()` and `model_validate_json()` save a model to a JSON file and load it back, `datetime` included.
- Python runs the file **on disk**. If an edit isn't saved, Python doesn't see it.

## Contents

1. [How to run](#how-to-run)
2. [The script, step by step](#the-script-step-by-step)
3. [What I learned](#what-i-learned)
4. [Other practice files](#other-practice-files)
5. [Proof: terminal output](#proof-terminal-output)

## How to run

You need Python 3.10 or newer (I used Python 3.14, `requests` 2.34 and `pydantic` 2.14). No API key is needed.

```powershell
cd Day-02\Practice
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install requests pydantic
python weather.py
```

Run it from inside `Practice`. The script writes `forecast.json` to the folder you run it **from**, not to the folder the script is in.

## The script, step by step

### 1. Describe the data with a Pydantic model

```python
class Forecast(BaseModel):
    time: datetime
    temperature_2m: float
    wind_speed_10m: float
```

- Each line is a field name plus the type it must have.
- The names must match the JSON keys **exactly** (`temperature_2m`, not `temperature`), or Pydantic won't find the values.
- `time` arrives as the text `"2026-12-09T19:00"`. Because the field type is `datetime`, Pydantic turns that text into a real date and time.

### 2. Ask Open-Meteo for the current weather

```python
url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 28.65195,
    "longitude": 77.23149,
    "current": "temperature_2m,wind_speed_10m",
    "timezone": "Asia/Kolkata",
}

response = requests.get(url, params=params, timeout=10)
```

| Parameter | Meaning |
|---|---|
| `latitude`, `longitude` | Where. These are Delhi's coordinates, from the geocoding API |
| `current` | Which current values I want, separated by commas |
| `timezone` | Give times in Indian time instead of GMT |

`requests` turns the `params` dictionary into `?latitude=28.65195&longitude=...` for me. `timeout=10` is a setting for `requests.get()` itself, not part of the URL. It stops the script from waiting more than 10 seconds.

### 3. Validate the `current` block

```python
if response.status_code == 200:
    data = response.json()
    forecast = Forecast(**data["current"])
```

- `response.text` is the raw JSON as one long string. `response.json()` turns it into a Python dictionary.
- The values I want are inside the `"current"` part of the reply.
- `**` unpacks the dictionary into keyword arguments, so this is the same as `Forecast(time=..., temperature_2m=..., ...)`. `Forecast.model_validate(data["current"])` does the same job.

### 4. Save to a file and read it back

```python
with open("forecast.json", "w", encoding="utf-8") as f:
    f.write(forecast.model_dump_json(indent=2))

with open("forecast.json", "r", encoding="utf-8") as f:
    loaded_forecast = Forecast.model_validate_json(f.read())

print(f"Same as original? {forecast == loaded_forecast}")
```

- `model_dump_json(indent=2)` turns the model into neatly indented JSON text. The `datetime` becomes the string `"2026-12-09T19:00:00"`.
- `model_validate_json(...)` does the reverse: it checks the text and builds a `Forecast` again, with `time` as a `datetime` once more.
- `with open(...)` closes the file by itself, even if something goes wrong. In [learning.py](learning.py) I still called `.close()` by hand.
- `"w"` creates the file, or **overwrites** it if it already exists.
- `True` at the end means the saved and reloaded copies are identical.

The saved file:

```json
{
  "time": "2026-12-09T19:00:00",
  "temperature_2m": 19.1,
  "wind_speed_10m": 4.8
}
```

## What I learned

### 1. Coordinates first: the geocoding API

Open-Meteo's forecast API only takes latitude and longitude. To find them, I used its geocoding API:

```
https://geocoding-api.open-meteo.com/v1/search?name=Delhi&count=1&language=en&format=json
```

It returns a `results` list with the latitude, longitude, country, state (`admin1`), time zone and population for each match. `count=5` lists more matches, which helps when several places share a name.

### 2. `200 OK` isn't the same as "found it"

My first search returned only this:

```json
{ "generationtime_ms": 0.09453297 }
```

The status was 200, but there was no `results` key at all, because nothing matched. A successful request and a useful answer aren't the same thing. Code should check that the data is there, not only that the status is 200.

### 3. `requests` compared with Day 1's `urllib`

| Task | Day 1: `urllib` (built in) | Day 2: `requests` (installed with pip) |
|---|---|---|
| Send a GET request | `urllib.request.urlopen(...)` | `requests.get(url, params=..., timeout=...)` |
| Query string | Build the `?a=1&b=2` string by hand | Pass a `params` dictionary |
| Read JSON | `json.loads(response.read().decode("utf-8"))` | `response.json()` |
| Error status | Raises `HTTPError` automatically | Doesn't raise; check `status_code` or call `raise_for_status()` |

### 4. A setting in the wrong place fails silently

My first version had `& timeout=10` **inside** the URL string. That sent a parameter called ` timeout` to the server, which ignored it, and the request had no timeout at all. Nothing crashed, so the mistake was easy to miss. Settings for `requests.get()` go outside the URL, as separate arguments.

### 5. The API adjusts what you ask for

- I asked for `28.65195, 77.23149` and the reply said `28.646748, 77.2748`. Open-Meteo works on a grid and moved my point to the nearest grid cell.
- `current` has `"interval": 900`: the current values are updated every 900 seconds (15 minutes). That's why the time was `18:45` on one run and `19:00` on a later one.
- Without `timezone`, the times are in GMT.

### 6. Read the real JSON before writing code

Two mistakes came from guessing instead of looking at the reply:

- **Wrong key:** I used `data["current_weather"]` and got `KeyError: 'current_weather'`. That's the name in an older version of this API. The reply I actually got calls it `current`.
- **Wrong unit:** I printed wind speed as `m/s`, but `current_units` in the reply says `km/h`. The number was right and the label was wrong, which is harder to spot than a crash.

### 7. What Pydantic does for me

| Situation | What happens |
|---|---|
| Correct data | Builds the object; I use `forecast.temperature_2m` instead of `data["current"]["temperature_2m"]` |
| Text that looks like a number (`"19.1"`) | Converted to the float `19.1` |
| ISO date text (`"2026-12-09T19:00"`) | Converted to a `datetime` |
| Extra keys the model doesn't list (`interval`) | Ignored by default |
| Wrong data (`"hot"` as a temperature) | Raises `ValidationError`, naming the field, the reason and the bad value |

The error for `"hot"`:

```text
1 validation error for Forecast
temperature_2m
  Input should be a valid number, unable to parse string as a number [type=float_parsing, input_value='hot', input_type=str]
```

Without the model, `"hot"` would have been passed along until some later calculation failed, far from where the bad data came in.

### 8. Saving models to JSON

- `model_dump_json()` gives JSON text and handles `datetime`.
- `model_dump()` gives a Python dictionary. Passing it to the standard `json.dumps()` fails with `TypeError: Object of type datetime is not JSON serializable`, unless I use `model_dump(mode="json")`.
- `encoding="utf-8"` is a good habit on Windows, where the default encoding isn't always UTF-8.
- A bare filename like `"forecast.json"` is relative to the folder I run Python from.

### 9. Editor and Windows gotchas

- **Save before running.** I edited `weather.py`, ran it, and got the old error twice, because the changes weren't saved. VS Code shows a **●** on the tab of an unsaved file. *File → Auto Save* prevents this.
- **Don't name a script after a library.** A file called `requests.py` or `json.py` would be imported instead of the real library.
- **`°C` may show as `�C`.** Some Windows terminals can't display the degree sign. The data is fine; only the display is wrong.

### 10. Git

- The `.gitignore` at the root of the repo applies to every subfolder, so `Day-02/Practice/.venv/` and `__pycache__/` were left out without another `.gitignore`.
- `git status` before committing shows what will go in. I committed only the Day 2 files and left an unrelated change for a separate commit.
- To take a `Co-Authored-By:` line out of a commit that's already pushed: `git commit --amend` to change the message, then `git push --force-with-lease`.

## Other practice files

### [learning.py](learning.py): Python basics

| Topic | What I practised |
|---|---|
| Strings | f-strings, `.lower()`, `len()`, indexing like `phrase[0]` |
| Input | `input()` always returns text, so `int(...)` is needed for numbers |
| Lists | `append`, `remove`, `insert`, `sort`, `reverse`, `extend`, slicing `[1:3]` |
| Tuples | Like lists, but can't be changed after they're made |
| Functions | `def`, parameters, `return` |
| Conditions | `if` / `elif` / `else`, `and` |
| Dictionaries | Look up a value by its key |
| Loops | `while`, `for`, `range()`, nested loops over a 2D list |
| Errors | `try` / `except`, catching specific errors like `ZeroDivisionError` and `ValueError` |
| Files | `open(...)`, `.readlines()`, `.close()` |

### [pydantic_example.py](pydantic_example.py): a first Pydantic model

A `Patient` model with more field types than `Forecast`:

- `Field(gt=0, lt=120)` adds a rule: age must be between 1 and 119.
- `Optional[bool] = None` makes a field optional.
- `List[str]` and `Dict[str, str]` check what's inside lists and dictionaries too.

## Proof: terminal output

All output below is from real runs on 9 December 2026.

### 1. First geocoding search: status 200, but no results

```json
{
  "generationtime_ms": 0.09453297
}
```

### 2. Geocoding search for Delhi

```text
200
{'results': [{'id': 1273294, 'name': 'Delhi', 'latitude': 28.65195, 'longitude': 77.23149, 'elevation': 227.0, 'feature_code': 'PPLA', 'country_code': 'IN', 'admin1_id': 1273293, 'timezone': 'Asia/Kolkata', 'population': 11034555, 'country_id': 1269750, 'country': 'India', 'admin1': 'National Capital Territory of Delhi'}], 'generationtime_ms': 0.1077652}
```

### 3. Forecast API: the raw JSON

```text
200
{"latitude":28.646748,"longitude":77.2748,"generationtime_ms":0.049233436584472656,"utc_offset_seconds":19800,"timezone":"Asia/Kolkata","timezone_abbreviation":"GMT+5:30","elevation":231.0,"current_units":{"time":"iso8601","interval":"seconds","temperature_2m":"°C","wind_speed_10m":"km/h"},"current":{"time":"2026-12-09T18:45","interval":900,"temperature_2m":19.3,"wind_speed_10m":4.9}}
```

### 4. First Pydantic attempt: wrong key name

```text
Traceback (most recent call last):
  File "E:\Practical AI\Day-02\Practice\weather.py", line 20, in <module>
    forecast = Forecast(**data["current_weather"])
                          ~~~~^^^^^^^^^^^^^^^^^^^
KeyError: 'current_weather'
```

### 5. Final version: validate, save, read back

```text
Time: 2026-12-09 19:00:00
Temperature: 19.1°C
Wind Speed: 4.8 km/h
Saved to forecast.json
Loaded back: time=datetime.datetime(2026, 12, 9, 19, 0) temperature_2m=19.1 wind_speed_10m=4.8
Same as original? True
```
