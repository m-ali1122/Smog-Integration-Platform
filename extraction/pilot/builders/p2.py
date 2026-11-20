import requests
H={"User-Agent":"smog-kg-research/0.1"}
for v in ["boundary_layer_height","visibility","temperature_850hPa","temperature_925hPa","cape","wind_speed_10m","dew_point_2m","shortwave_radiation","total_column_integrated_water_vapour","sunshine_duration","vapour_pressure_deficit","cloud_cover","soil_moisture_0_to_7cm"]:
    for m in ["era5","era5_land"]:
        r=requests.get("https://archive-api.open-meteo.com/v1/archive",params=dict(latitude=31.558,longitude=74.35,start_date="2015-01-01",end_date="2015-01-03",hourly=v,models=m,timezone="Asia/Karachi"),headers=H)
        j=r.json()
        print(v,m,r.status_code, ("n_nonnull=%d"%sum(x is not None for x in j["hourly"][v])) if "hourly" in j else j.get("reason"))
