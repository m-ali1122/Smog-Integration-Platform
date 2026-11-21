import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W3094541916","10.1007/s00477-020-01905-x")
g=P.ds("CPCB online portal PM2.5 data","station","ground_truth","The daily hourly air quality data were extracted from Central Pollution Control Board (CPCB) online portal",provider="CPCB",variables=["PM2.5"],spatial="12 IGP cities",temporal={"from":"2020-01-01","to":"2020-05-17","resolution":"hourly"},url="https://app.cpcbccr.com/AQI_India/")
D=dict(region=("Indo-Gangetic Plain (12 cities)","IND",None,None),period=("2020-01","2020-05"),design="observational_timeseries",eco="obs",ds=[g],cond="COVID-19 lockdown from 25 March 2020 vs 30 days before")
P.c("COVID-19 lockdown","event","average PM2.5 across IGP cities","pollutant","decreases","Before 30 days of lockdown, average PM2.5 across cities was 65.77 lg/m3 that reached to 42.72 lg/m3 during lockdown periods (decreased by 35%).",et="PM2.5",mag=(35,"%","percent"),**D)
P.c("COVID-19 lockdown","event","PM2.5 in Kolkata","pollutant","decreases","Among all the cities of IGP, maximum decrease of PM2.5 concentrations was recorded in Kolkata (64%) (LGP) followed by Muzaffarpur (53%) (MGP), Asansol (51%) (LGP), Patna (43%) (MGP) and Varanasi (33%) (MGP).",et="PM2.5",mag=(64,"%","percent"),**{**D,"region":("Kolkata","IND",22.57,88.36)})
P.c("COVID-19 lockdown","event","PM2.5 in Lower Gangetic Plain cities","pollutant","decreases","Maximum decrease of PM2.5 concentrations has been documented in Lower Gangetic Plain (LGP) cities (57%) followed by Middle Gangetic Plain (MGP) cities (34%) and Upper Gangetic Plain (UGP) cities (27%) respectively.",et="PM2.5",mag=(57,"%","percent"),**{**D,"region":("Lower Gangetic Plain","IND",None,None)})
P.save()
