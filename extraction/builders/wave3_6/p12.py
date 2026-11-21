import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W3087123108","10.1007/s10668-020-00985-7")
c=P.ds("CPCB/WBPCB continuous ambient air quality monitoring (ten stations, Kolkata and Howrah)","station","ground_truth","The daily concentration of seven pollutants including particulate matter (PM2.5 and PM10), nitrogen dioxides (NO2), sulphur dioxide (SO2), ammonia (NH3) on 24 h interval on the other hand ozone (O3), and carbon monoxide (CO) have been taken into consideration on an 8-h interval for air quality assessment from the Central Pollution Control Board online portal for air quality data dissemination",provider="CPCB / WBPCB",variables=["PM2.5","PM10","NO2","SO2","NH3","O3","CO"],spatial="Kolkata and Howrah, ten monitoring stations",temporal={"from":"2020-03","to":"2020-05-03","resolution":"daily"})
D=dict(design="observational_timeseries",eco="obs",region=("Kolkata and Howrah, West Bengal","IND",22.57,88.36),period=("2020-03-24","2020-05-03"),ds=[c])
Q="The reduction amount of mean concentration from the pre-lockdown phase to during lockdown of the main pollutants like PM2.5, PM10 and NO2 are ~ 58.71%, ~ 57.92% and ~ 55.23%."
P.c("COVID-19 lockdown","event","PM2.5 mean concentration","pollutant","decreases",Q,et="PM2.5",mag=(58.71,"%","percent"),cond="during lockdown vs pre-lockdown",**D)
P.c("COVID-19 lockdown","event","PM10 mean concentration","pollutant","decreases",Q,et="PM10",mag=(57.92,"%","percent"),cond="during lockdown vs pre-lockdown",**D)
P.c("COVID-19 lockdown","event","NO2 mean concentration","pollutant","decreases",Q,et="nitrogen dioxide",mag=(55.23,"%","percent"),cond="during lockdown vs pre-lockdown",**D)
P.c("PM2.5 concentration","pollutant","PM10 concentration","pollutant","increases","Significant positive correlation has been found between PM2.5, PM10 (0.99*); PM2.5, NO2 (0.81*); PM10, NO2 (0.81*); CO, NO2 (0.77*) and some negative correlations have also been found between O3, NO (− 0.15); O3 and NH3 (− 0.36) in the pre-lockdown phase.",ct="PM2.5",et="PM10",mag=(0.99,"r","r"),cond="pre-lockdown phase",**D)
P.save()
