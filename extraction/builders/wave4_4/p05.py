import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4292283822","10.1007/s00477-022-02291-2")
a=P.ds("DPCC R K Puram air quality monitoring","station","ground_truth","In this study, the daily averaged data of eleven pollutants (CO, Ozone, PM10, PM2.5, NO, NO2, NOx, NH3, SO2, Benzene, and Toluene) was collected from the DPCC monitoring station at R K Puram.",provider="Delhi Pollution Control Committee",variables=["CO","ozone","PM10","PM2.5","NO","NO2","NOx","NH3","SO2","benzene","toluene"],spatial="R K Puram, Delhi",temporal={"from":"2015","to":"2016","resolution":"daily"})
D=dict(design="statistical_model",eco="stat",region=("Delhi","IND",28.61,77.21),period=("2015","2016"),ds=[a])
P.c("PM10, wind speed, AQI and aerodynamic roughness coefficient (Z0)","other","PM2.5 forecast by MLFFNN","pollutant","associated","Finally, the findings of the sensitivity analysis concluded that PM10, WS, AQI and Z0 were the most influential variables affecting the PM2.5 forecasting using MLFFNN based approach.",et="PM2.5",**D)
P.c("wind speed","met_variable","PM2.5 forecast by MLFFNN","pollutant","associated","Moreover, sensitivity analysis performed to understand the importance of different input variables reported that PM10, wind speed, AQI and Z0 are the most critical parameters influencing MLFFNN model forecasts.",ct="wind speed",et="PM2.5",**D)
P.save()
