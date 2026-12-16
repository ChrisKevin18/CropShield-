from datetime import datetime,timezone
import pytest
from src.api.weather import advisory

def test_drift_and_rain():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    units={"wind_speed_10m":"km/h","precipitation":"mm","temperature_2m":"°C","precipitation_probability":"%"}
    h={"time":[int(now.timestamp())+3600*i for i in range(24)],"wind_speed_10m":[15]*24,
       "temperature_2m":[25]*24,"precipitation":[0]*24,"precipitation_probability":[5]*24}
    forecast={"hourly":h,"hourly_units":units}
    assert not advisory(forecast,now)["drift"]
    h["wind_speed_10m"][0]=15.1
    h["precipitation"][6]=1
    result=advisory(forecast,now)
    assert result["drift"] and result["status"]=="avoid"
    assert result["rain_at"]==h["time"][6] and result["window"][0]==h["time"][7]
    h["precipitation"][0]=1
    h["wind_speed_10m"][0]=8
    assert advisory(forecast,now)["status"]=="avoid"
    h["wind_speed_10m"][2]=None
    with pytest.raises((TypeError,ValueError)):
        advisory(forecast,now)
