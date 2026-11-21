import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4309647904","10.1038/s41598-022-20885-2")
c=P.ds("CPCB monitoring station data (Haryana)","station","ground_truth","The monitoring station data used in this study were obtained from site CPCB (Central Pollution Control Board) and included six air, pollutants, namely, coarse particulate matter (PM10), fine particulate matter (PM2.5), ozone (O3), nitrous oxide (NOX), sulfur dioxide (SO2) and carbon monoxide (CO)20.",provider="Central Pollution Control Board, India",variables=["PM10","PM2.5","O3","NOx","SO2","CO","AQI"],spatial="Haryana districts",temporal={"from":"2019-03","to":"2020-05","resolution":"hourly, averaged to daily/monthly"})
D=dict(region=("Haryana","IND",None,None),design="observational_timeseries",ds=[c])
P.c("COVID-19 lockdown","event","air quality index","other","decreases","The result was showed that the air quality was very poor to satisfactory in 2019 and an improvement was observed from satisfactory to good in 2020 due to COVID-19 lockdown.",period=("2020-03","2020-05"),cond="lockdown 2020 vs same months 2019",**D)
P.c("automobile and industry emissions","emission_source","pollutant concentration","pollutant","increases","On the basis of result, it will be concluded that automobile and industry are the major contributor in increase the pollutant concentration.",period=("2020-03","2020-05"),**D)
P.save()
