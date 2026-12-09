import requests

import json

from pydantic import BaseModel, ConfigDict, Field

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


data = response.json()


print("\n========== RAW API RESPONSE ==========")

print(json.dumps(data, indent=4))

current_weather = data["current"]


forecast = Forecast.model_validate(current_weather)

print("\n========== VALIDATED FORECAST ==========")


print(forecast)


print("\n========== WEATHER DETAILS ==========")

print("Temperature:", forecast.temperature, "°C")

print("Wind Speed:", forecast.wind_speed, "km/h")

print("Time:", forecast.time)


json_data = forecast.model_dump_json(indent=4)


with open("forecast.json", "w", encoding="utf-8") as file:


    file.write(json_data)


print("\nForecast successfully saved to forecast.json!")


with open("forecast.json", "r", encoding="utf-8") as file:


    saved_data = file.read()


saved_forecast = Forecast.model_validate_json(saved_data)


print("\n========== DATA READ FROM JSON FILE ==========")

print(saved_forecast)

print("\nTemperature:", saved_forecast.temperature, "°C")

print("Wind Speed:", saved_forecast.wind_speed, "km/h")

print("Time:", saved_forecast.time)


print("\n========== PROGRAM COMPLETED SUCCESSFULLY ==========")
