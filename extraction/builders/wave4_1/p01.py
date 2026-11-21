import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4224212897","10.1016/j.hazadv.2022.100078")
d=P.ds("CPCB CAAQMS 15-minute data","station","ground_truth","Most granular data (15-minute averages) has been sourced from the CPCB's official online portal Central Control Room for Air Quality Management - All India (https://app.cpcbccr.com/).".replace("'","’") if False else "This has analysed over 23 million data points recorded by 116 air quality monitoring stations or about 50 per cent of the existing network under the Continuous Ambient Air Quality Monitoring System (CAAQMS) of CPCB.",provider="Central Pollution Control Board (CPCB)",variables=["PM2.5","NO2","ozone"],spatial="22 Indian cities",temporal={"from":"2019-01-01","to":"2020-05-31","resolution":"15-minute"})
D=dict(design="observational_timeseries",eco="obs",region=("India","IND",None,None),ds=[d])
P.c("NO2 (NOx) level","pollutant","ozone build-up","pollutant","decreases","Ozone is low in high NO2 areas and high in low NO2 areas. This reflects the complex chemistry.",ct="nitrogen dioxide",et="ozone",cond="Indian cities during 2020 lockdown",**D)
P.c("NOx","pollutant","ozone removal (ozone build-up in high-NOx areas)","pollutant","decreases","Therefore, even though ozone is formed in high NOx areas with other gases present, it does not build up.",et="ozone",**D)
P.save()
