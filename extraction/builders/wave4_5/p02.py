import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4416070340","10.1186/s12889-025-25182-x")
s=P.ds("AirGradient low-cost indoor sensors","station","ground_truth","The sensors deployed in this study were commercial Air Gradient sensor platforms (https://www.airgradient.com/) integrating multiple low-cost sensors (see Supplemental Materials for further information).",provider="AirGradient",variables=["PM1","PM2.5","PM10","temperature","relative humidity","CO2","TVOC"],spatial="321 homes, Bradford UK",url="https://www.airgradient.com/")
D=dict(design="observational_timeseries",region=("Bradford","GBR",None,None),ds=[s],cond="indoor, homes")
P.c("household smoking","emission_source","indoor PM2.5","pollutant","increases","Homes with smokers had higher daily average indoor PM2.5 concentration than non-smokers (M indoor PM2.5 = 27.0 µg/m3 versus M indoor PM2.5 = 16.0 µg/m3, respectively).",et="PM2.5",levels=(16.0,27.0,"ug/m3"),**D)
P.c("gas cooking appliances","emission_source","indoor PM2.5","pollutant","increases","Descriptive analyses of PM2.5 by home and building characteristics indicated houses constructed between 1965 and 1990, those with gas cooking appliances, and those with smokers had higher PM2.5 than other categories.",et="PM2.5",**D)
P.c("outdoor PM2.5 and occupant activities","emission_source","indoor PM2.5","pollutant","associated","Although indoor PM2.5 also includes particles derived from outdoors, our data combined with broader results from the INGENIOUS study [34] suggested occupant activities dominated indoor PM2.5, which requires further investigation.",et="PM2.5",own=False,**D)
P.save()
