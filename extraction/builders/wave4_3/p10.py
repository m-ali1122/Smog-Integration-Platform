import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4389135534","10.1038/s41598-023-47492-z")
P.note="no usable causal claims: ML forecasting paper (ELM-SO vs SVR/RF/GBR/XGBoost/LSTM); only model performance is reported"
P.ds("RK Puram air quality station and Safdarjung airport meteorological station","station","ground_truth","A total of 731 observations of daily averaged air quality and meteorological data from 2015 to 2018 (covering a 4-year period) were obtained from the RK Puram (air quality monitoring station) and Safdarjung airport (meteorological station) (Fig. 1).",variables=["PM2.5","PM10","NO","NO2","NH3","benzene","toluene","meteorology"],spatial="Delhi",temporal={"from":"2015","to":"2018","resolution":"daily"})
P.ds("NASA POWER Data Access Viewer","reanalysis","weather","Also, the meteorological parameters, such as wind speed, evaporation, air temperature, and rainfall, for the studied location are obtained from NASA's open-source Data Access Viewer (DAV) available at https://power.larc.nasa.gov/data-access-viewer/.".replace("NASA's","NASA’s"),provider="NASA",variables=["wind speed","evaporation","air temperature","rainfall"],spatial="Delhi",url="https://power.larc.nasa.gov/data-access-viewer/")
P.save()
