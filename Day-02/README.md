# Day 2: Weather data with `requests` and Pydantic

**Date:** 9 December 2026

**Goal:** Call a free weather API for my city, check the reply against a Pydantic model, save it to a JSON file and read it back.

**Result:** [Practice/weather.py](Practice/weather.py) fetches the current weather for Meerut from [Open-Meteo](https://open-meteo.com), prints the raw reply, validates the `current` block into a `Forecast` model (temperature, wind speed, time), saves it to [Practice/forecast.json](Practice/forecast.json) and reads the file back into the same model.

## Day 2 in short

- Open-Meteo is free and needs no API key, but it wants **coordinates**, not a city name. A second API, the geocoding API, turns a name into coordinates.
- A `200 OK` doesn't mean the search found anything. An empty geocoding result is still a 200.
- `requests` makes HTTP calls much shorter than Day 1's `urllib`: a `params` dictionary builds the URL, and `.json()` parses the reply.
- Look at the real JSON before writing code that reads it. I guessed a key name (`current_weather`) and a unit (`m/s`), and both were wrong.
- A Pydantic model describes what the data should look like. Bad data fails right away with a clear `ValidationError` instead of causing a confusing bug later.
- `model_dump_json()` and `model_validate_json()` save a model to a JSON file and load it back, `datetime` included.
- `validation_alias` lets a field read the API's name (`temperature_2m`) under a shorter Python name (`temperature`). The saved file uses the short name, so the model needs `validate_by_name=True` to load it back.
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

    model_config = ConfigDict(validate_by_name=True)

    temperature: float = Field(
        validation_alias="temperature_2m"
    )

    wind_speed: float = Field(
        validation_alias="wind_speed_10m",
        ge=0
    )

    time: str
```

- Each field is a name plus the type it must have.
- `validation_alias="temperature_2m"` reads the value from the API's key `temperature_2m` and stores it as `forecast.temperature`. Without an alias, the field name would have to match the JSON key **exactly**.
- `ge=0` ("greater than or equal to 0") rejects a negative wind speed.
- `time` is a plain `str`, so it stays as the text `"2026-12-16T14:30"`. With the type `datetime`, Pydantic would turn it into a real date and time.
- `model_config = ConfigDict(validate_by_name=True)` lets the model also accept the field names `temperature` and `wind_speed`. Step 4 needs this: see [Field aliases: the saved file must load back](#9-field-aliases-the-saved-file-must-load-back).

### 2. Ask Open-Meteo for the current weather

```python
url = "https://api.open-meteo.com/v1/forecast"

params = {
    "latitude": 28.9845,
    "longitude": 77.7064,
    "current": "temperature_2m,wind_speed_10m"
}

response = requests.get(
    url,
    params=params,
    timeout=15
)

response.raise_for_status()
```

| Parameter | Meaning |
|---|---|
| `latitude`, `longitude` | Where. These are Meerut's coordinates |
| `current` | Which current values I want, separated by commas |

- `requests` turns the `params` dictionary into `?latitude=28.9845&longitude=...` for me.
- `timeout=15` is a setting for `requests.get()` itself, not part of the URL. It stops the script from waiting more than 15 seconds.
- `raise_for_status()` raises an `HTTPError` if the status is an error (4xx or 5xx), so the script stops before it reads a bad reply.
- There's no `timezone` parameter, so `time` is in GMT: `14:30` GMT is `20:00` in India.

### 3. Validate the `current` block

```python
data = response.json()

print(json.dumps(data, indent=4))

current_weather = data["current"]

forecast = Forecast.model_validate(current_weather)
```

- `response.json()` turns the raw JSON text into a Python dictionary.
- `json.dumps(data, indent=4)` prints the whole reply as indented JSON, so I can see the real keys before relying on them.
- The values I want are inside the `"current"` part of the reply.
- `Forecast.model_validate(...)` checks the dictionary and builds a `Forecast`. It reads `temperature_2m` and `wind_speed_10m` through the aliases and ignores `interval`, which the model doesn't list.

### 4. Save to a file and read it back

```python
json_data = forecast.model_dump_json(indent=4)

with open("forecast.json", "w", encoding="utf-8") as file:
    file.write(json_data)

with open("forecast.json", "r", encoding="utf-8") as file:
    saved_data = file.read()

saved_forecast = Forecast.model_validate_json(saved_data)
```

- `model_dump_json(indent=4)` turns the model into indented JSON text. It writes the **field names** (`temperature`, `wind_speed`), not the API's names.
- `model_validate_json(...)` does the reverse: it checks the text and builds a `Forecast` again. This works only because of `validate_by_name=True`. Without it, the model looks only for `temperature_2m` and `wind_speed_10m`, and those keys aren't in the file.
- `with open(...)` closes the file by itself, even if something goes wrong. In [learning.py](learning.py) I still called `.close()` by hand.
- `"w"` creates the file, or **overwrites** it if it already exists.

The saved file:

```json
{
    "temperature": 12.6,
    "wind_speed": 9.0,
    "time": "2026-12-16T14:30"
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
| Correct data | Builds the object; I use `forecast.temperature` instead of `data["current"]["temperature_2m"]` |
| Text that looks like a number (`"19.1"`) | Converted to the float `19.1` |
| ISO date text (`"2026-12-09T19:00"`) in a `datetime` field | Converted to a `datetime` |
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

### 9. Field aliases: the saved file must load back

I renamed the fields to `temperature` and `wind_speed` and used `validation_alias` to point them at the API's `temperature_2m` and `wind_speed_10m`. Reading from the API worked, but reading my own saved file back failed with `Field required` for `temperature_2m` and `wind_speed_10m` (full output in [Proof 6](#6-field-aliases-without-validate_by_name-reading-the-file-back-fails)).

| Step | Keys in the data | Result |
|---|---|---|
| API → `model_validate` | `temperature_2m`, `wind_speed_10m` | Works: they match the aliases |
| `model_dump_json` → file | `temperature`, `wind_speed` | Saved under the field names |
| File → `model_validate_json` | `temperature`, `wind_speed` | Fails: only the aliases are accepted |

- `validation_alias` only changes how data is **read**. By default, a field with an alias accepts only the alias, not its own name.
- `model_dump_json()` **writes** the field names, so the file didn't use the names the model reads.
- The fix is one line in the model: `model_config = ConfigDict(validate_by_name=True)`. Now the model accepts either name.
- Older tutorials use `populate_by_name=True`. It does the same job, but since Pydantic 2.11 `validate_by_name` is the recommended name.

### 10. Editor and Windows gotchas

- **Save before running.** I edited `weather.py`, ran it, and got the old error twice, because the changes weren't saved. VS Code shows a **●** on the tab of an unsaved file. *File → Auto Save* prevents this.
- **Don't name a script after a library.** A file called `requests.py` or `json.py` would be imported instead of the real library.
- **`°C` may show as `�C`.** Some Windows terminals can't display the degree sign. The data is fine; only the display is wrong.

### 11. Git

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

Outputs 1 to 5 are from real runs on 9 December 2026. Outputs 6 and 7 are from real runs of the version with field aliases, before and after the fix.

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

### 5. First version: validate, save, read back

```text
Time: 2026-12-09 19:00:00
Temperature: 19.1°C
Wind Speed: 4.8 km/h
Saved to forecast.json
Loaded back: time=datetime.datetime(2026, 12, 9, 19, 0) temperature_2m=19.1 wind_speed_10m=4.8
Same as original? True
```

### 6. Field aliases without `validate_by_name`: reading the file back fails

The end of the output. Fetching, validating and saving worked; loading the saved file did not:

```text
Forecast successfully saved to forecast.json!
Traceback (most recent call last):
  ...
    saved_forecast = Forecast.model_validate_json(saved_data)
  ...
pydantic_core._pydantic_core.ValidationError: 2 validation errors for Forecast
temperature_2m
  Field required [type=missing, input_value={'temperature': 12.6, 'wi...me': '2026-12-16T14:30'}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.14/v/missing
wind_speed_10m
  Field required [type=missing, input_value={'temperature': 12.6, 'wi...me': '2026-12-16T14:30'}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.14/v/missing
```

### 7. Final version with `validate_by_name=True`

```text
========== RAW API RESPONSE ==========
{
    "latitude": 28.998241,
    "longitude": 77.71789,
    "generationtime_ms": 0.04565715789794922,
    "utc_offset_seconds": 0,
    "timezone": "GMT",
    "timezone_abbreviation": "GMT",
    "elevation": 227.0,
    "current_units": {
        "time": "iso8601",
        "interval": "seconds",
        "temperature_2m": "°C",
        "wind_speed_10m": "km/h"
    },
    "current": {
        "time": "2026-12-16T14:30",
        "interval": 900,
        "temperature_2m": 12.6,
        "wind_speed_10m": 9.0
    }
}

========== VALIDATED FORECAST ==========
temperature=12.6 wind_speed=9.0 time='2026-12-16T14:30'

========== WEATHER DETAILS ==========
Temperature: 12.6 °C
Wind Speed: 9.0 km/h
Time: 2026-12-16T14:30

Forecast successfully saved to forecast.json!

========== DATA READ FROM JSON FILE ==========
temperature=12.6 wind_speed=9.0 time='2026-12-16T14:30'

Temperature: 12.6 °C
Wind Speed: 9.0 km/h
Time: 2026-12-16T14:30

========== PROGRAM COMPLETED SUCCESSFULLY ==========
```

`json.dumps` writes the degree sign as `°`, because it escapes non-ASCII characters by default. `json.dumps(data, indent=4, ensure_ascii=False)` would print `°C`.
