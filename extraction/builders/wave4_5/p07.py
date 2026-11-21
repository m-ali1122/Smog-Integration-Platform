import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W3127364011","10.1007/s42398-020-00154-6")
Q="The datasets for components of air, i.e., gases (NO2, SO2, CO, and O3) and particulate content (PM10 and PM2.5) were collected from the World Air Quality Index, WHO, Aura-OMI and various pollution control boards."
w=P.ds("World Air Quality Index (aqicn)","station","ground_truth",Q,provider="World Air Quality Index Project",variables=["PM2.5","PM10","NO2","SO2","CO","O3","temperature","humidity"],spatial="South Asian countries",temporal={"from":"2019-01","to":"2020-06-08","resolution":None})
o=P.ds("Aura-OMI satellite trace gas data","satellite","satellite",Q,provider="NASA",variables=["NO2","SO2"],spatial="South Asia",temporal={"from":"2019","to":"2020","resolution":None})
D=dict(region=("South Asia",None,None,None),period=("2020-03","2020-06"),design="observational_timeseries",ds=[w,o],cond="COVID-19 lockdown vs 2019")
L="COVID-19 lockdown"
P.c(L,"event","NO2 concentration","pollutant","decreases","From Fig. 3, it is clear that the concentration of NO2 considerably decreased (~ 30–60%) over the maximum region of South Asia.",et="nitrogen dioxide",mag=(30,"%","percent",30,60),**D)
P.c(L,"event","SO2 concentration in Delhi","pollutant","decreases","A similar kind of trend was observed in Delhi, India where the value of SO2 was found 6.0 µg/m3 in COVID-19 lockdown as compared to 9.90 µg/m3 before lockdown.",et="sulfur dioxide",levels=(9.90,6.0,"ug/m3"),**D)
P.c(L,"event","ozone concentration in Delhi","pollutant","increases","From Fig. 5, it can be observed that before the lockdown and after the lockdown levels of Ozone in Delhi, there is a sharp increment in the concentration of ozone during COVID 19 lockdown (~ 17%) (NASA 2020), the daytime average was in the range of 15–40 μg/m3.",et="ozone",mag=(17,"%","percent"),own=False,**D)
P.c(L,"event","PM2.5 in Delhi","pollutant","decreases","According to a study comparing to the last year, Delhi observed a nearly 40% reduction in PM2.5 during the lockdown (Singh et al. 2020; Mahato et al. 2020).",et="PM2.5",mag=(40,"%","percent"),own=False,**D)
P.c(L,"event","PM2.5 in Colombo, Sri Lanka","pollutant","decreases","The National Building Research Organization (NBRO), Colombo recorded about 75% drop in PM2.5, and a 65% drop in PM10 levels were recorded in Sri Lanka compared to the air quality of the past 20 years during COVID-19 lockdown.",et="PM2.5",mag=(75,"%","percent"),own=False,**D)
P.save()
