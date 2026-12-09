from datetime import datetime

import requests
from pydantic import BaseModel

class Forecast(BaseModel):
    time: datetime
    temperature_2m: float
    wind_speed_10m: float

url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 28.65195,
    "longitude": 77.23149,
    "current": "temperature_2m,wind_speed_10m",
    "timezone": "Asia/Kolkata",
}

response = requests.get(url, params=params, timeout=10)

if response.status_code == 200:
    data = response.json()
    forecast = Forecast(**data["current"])
    print(f"Time: {forecast.time}")
    print(f"Temperature: {forecast.temperature_2m}°C")
    print(f"Wind Speed: {forecast.wind_speed_10m} km/h")

   
    with open("forecast.json", "w", encoding="utf-8") as f:
        f.write(forecast.model_dump_json(indent=2))
    print("Saved to forecast.json")
    
    with open("forecast.json", "r", encoding="utf-8") as f:
        loaded_forecast = Forecast.model_validate_json(f.read())
    print(f"Loaded back: {loaded_forecast}")
    print(f"Same as original? {forecast == loaded_forecast}")
else:
    print(f"Error: {response.status_code} - {response.text}")