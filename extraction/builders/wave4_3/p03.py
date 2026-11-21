import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4409189730","10.1007/s43621-025-01082-3")
c=P.ds("CPCB PM2.5 monitoring stations","station","ground_truth","The daily average concentrations of PM2.5 were obtained from the portal of the Central Pollution Control Board (CPCB) (https://cpcb.nic.in).",provider="Central Pollution Control Board",variables=["PM2.5"],spatial="Maharashtra, 90 stations",temporal={"from":"2023-01-01","to":"2023-12-31","resolution":"daily"},url="https://cpcb.nic.in")
mo=P.ds("MODIS MCD19A2 FAOD","satellite","satellite","The FAOD values used in this study were extracted from the MODIS MCD19A2 dataset, which provides both AOD and Fine Mode Fraction at a global scale.",provider="NASA MODIS",variables=["AOD","fine mode fraction"],spatial="1 km",temporal={"from":"2023-01-01","to":"2023-12-31","resolution":"daily"})
e=P.ds("ERA5-Land hourly (ECMWF)","reanalysis","weather","To calculate relative humidity (RH), we used air temperature (T) and dewpoint temperature (Td) data from the ERA5-Land Hourly dataset provided by the European Centre for Medium-Range Weather Forecasts (ECMWF).",provider="ECMWF",variables=["air temperature","dewpoint","10 m u/v wind","relative humidity"],spatial="about 11 km",temporal={"from":"2023-01-01","to":"2023-12-31","resolution":"daily means of hourly"})
D=dict(design="statistical_model",eco="stat",region=("Maharashtra","IND",19.75,75.7),period=("2023","2023"),ds=[c,mo,e])
q="There is a significant negative correlation between PM2.5 levels and Relative Humidity(RH) (r = − 0.55, p < 0.005), Rainfall(RF)(r = − 0.31, p < 0.005), and Wind Speed(WS) (r = − 0.23, p < 0.005) ([38]) based on meteorological parameters in Maharashtra (Fig. 3)."
P.c("relative humidity","met_variable","PM2.5","pollutant","decreases",q,own=False,ct="relative humidity",et="PM2.5",mag=(-0.55,"r","r"),**D)
P.c("rainfall","met_variable","PM2.5","pollutant","decreases",q,own=False,ct="precipitation amount",et="PM2.5",mag=(-0.31,"r","r"),**D)
P.c("wind speed","met_variable","PM2.5","pollutant","decreases",q,own=False,ct="wind speed",et="PM2.5",mag=(-0.23,"r","r"),**D)
q2="Moreover, it has a substantial positive correlation with Wind Direction (WD) (r = 0.42, p < 0.001), as well as temperature (r = 0.19, p < 0.005)."
P.c("temperature","met_variable","PM2.5","pollutant","increases",q2,ct="air temperature",et="PM2.5",mag=(0.19,"r","r"),**D)
P.c("wind direction","met_variable","PM2.5","pollutant","associated",q2,ct="wind direction",et="PM2.5",mag=(0.42,"r","r"),**D)
P.c("rainfall","met_variable","PM2.5","pollutant","decreases","During the monsoon season, PM2.5 concentrations are generally lower due to frequent and intense rainfall, which effectively removes pollutants from the atmosphere.",ct="precipitation amount",et="PM2.5",cond="monsoon",**D)
P.c("weaker winds and reduced precipitation (atmospheric stagnation)","met_variable","PM2.5","pollutant","increases","Additionally, weaker winds and reduced precipitation during this period lead to atmospheric stagnation, trapping pollutants near the surface and exacerbating air quality issues.",et="PM2.5",cond="post-monsoon",**D)
P.c("Diwali firecracker emissions and vehicular traffic","event","PM2.5","pollutant","increases","Festive activities, particularly Diwali, contribute to increased pollution from firecracker emissions and heightened vehicular traffic.",et="PM2.5",cond="post-monsoon",**D)
P.save()
