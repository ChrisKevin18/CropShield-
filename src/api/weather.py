import json
import math
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

from fastapi import HTTPException
from pydantic import BaseModel, Field


def advisory(data, now):
    """Screen forecast hours. The product label determines actual application limits."""
    h = data["hourly"]
    units = data["hourly_units"]
    if any(units.get(k) != unit for k,unit in
           (("wind_speed_10m","km/h"),("precipitation","mm"),("precipitation_probability","%"),
            ("temperature_2m","°C"))):
        raise ValueError("Missing weather units")
    start = int(now.timestamp()) // 3600 * 3600
    index = h["time"].index(start)
    hours = []
    for i in range(index,index+24):
        stamp = h["time"][i]
        wind,rain,chance,temp = (h[k][i] for k in ("wind_speed_10m","precipitation","precipitation_probability","temperature_2m"))
        if (stamp != start+len(hours)*3600 or not all(math.isfinite(v) for v in (wind,rain,chance,temp))
                or wind<0 or rain<0 or not 0<=chance<=100):
            raise ValueError("Invalid hourly forecast")
        hours.append(dict(time=stamp,wind=wind,temperature=temp,probability=chance,rain_mm=rain,
                          humidity=(h.get("relative_humidity_2m") or [None]*len(h["time"]))[i],
                          drift=wind>15,rain=rain>0 or chance>=50,
                          review=wind<5 or chance>=20))
    # Compare continuous lower-risk periods, ignoring the already started hour.
    best = run = []
    for hour in hours[1:]:
        run = [] if hour["drift"] or hour["rain"] or hour["review"] else run+[hour]
        if len(run)>len(best):
            best=run
    return dict(status="avoid" if hours[0]["drift"] or hours[0]["rain"] else "caution",
                window=[best[0]["time"],best[-1]["time"]+3600] if best else None,
                drift=any(h["drift"] for h in hours),peak_wind=max(h["wind"] for h in hours),
                rain_at=next((h["time"] for h in hours if h["rain"]),None),
                rain_chance=max(h["probability"] for h in hours),hours=hours)


class Place(BaseModel):
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    city: str | None = Field(None, max_length=100)
    language: str = Field("en", pattern="^(en|hi|kn|te|ml|ta)$")


def fetch(url, **params):
    with urlopen(url+"?"+urlencode(params),timeout=7) as response:
        return json.loads(response.read(200000))


def current_weather(place):
    lat, lon = place.latitude, place.longitude
    try:
        if place.city and place.city.strip():
            results = fetch("https://geocoding-api.open-meteo.com/v1/search",name=place.city.strip(),
                            language=place.language,count=1).get("results")
            if not results:
                raise HTTPException(404,"place_unknown")
            item = results[0]
            lat, lon = item["latitude"], item["longitude"]
            name = ", ".join(filter(None,[item["name"],item.get("admin1"),item.get("country")]))
        elif lat is not None and lon is not None:
            name = f"{lat:.2f}°, {lon:.2f}°"
        else:
            raise HTTPException(422,"place_required")
        data = fetch("https://api.open-meteo.com/v1/forecast",latitude=round(lat,2),longitude=round(lon,2),
                     current="temperature_2m,weather_code",temperature_unit="celsius",timeformat="unixtime",
                     hourly="precipitation,precipitation_probability,wind_speed_10m,temperature_2m,relative_humidity_2m",
                     wind_speed_unit="kmh",forecast_days=2)
        current = data["current"]
        temp = current["temperature_2m"]
        stamp = datetime.fromtimestamp(current["time"],timezone.utc)
        if (type(temp) not in (float,int) or not math.isfinite(temp)
                or data["current_units"]["temperature_2m"] != "°C"
                or abs((datetime.now(timezone.utc)-stamp).total_seconds())>7200):
            raise ValueError()
        now = datetime.now(timezone.utc)
        try:
            forecast = advisory(data,now)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            forecast = None
        return dict(location=name,celsius=temp,time=stamp.isoformat(),source="Open-Meteo",
                    code=current.get("weather_code"),forecast=forecast,retrieved=now.isoformat())
    except (ValueError,KeyError,OSError,TypeError,OverflowError,IndexError,AttributeError) as exc:
        raise HTTPException(503,"weather_unavailable") from exc
