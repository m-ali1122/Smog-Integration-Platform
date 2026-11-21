import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W7125281908","10.1007/s11869-026-01885-x")
T={"from":"2020","to":"2024","resolution":None}
a=P.ds("MODIS Terra-Aqua AOD 550 nm (10 km)","satellite","satellite","Columnar aerosol optical depth (AOD) at 550 nm was extracted from MODIS Terra–Aqua (10 km);",provider="NASA MODIS",variables=["aerosol optical depth"],spatial="Delhi, Punjab, Haryana",temporal=T,page=1)
v=P.ds("VIIRS S-NPP active fires (375 m)","satellite","satellite","active-fire detections were taken from VIIRS S-NPP (375 m);",provider="NASA VIIRS",variables=["active fire detections"],spatial="Punjab, Haryana",temporal=T,page=1)
n=P.ds("MODIS NDVI (250 m)","satellite","satellite","harvest dynamics were approximated from MODIS NDVI (250 m);",provider="NASA MODIS",variables=["NDVI"],spatial="Punjab, Haryana",temporal=T,page=1)
h=P.ds("NOAA HYSPLIT trajectories driven by GDAS 1 deg","model_output","transport","and 120 h forward air-mass trajectories at 500–1000 m a.g.l. were generated with NOAA-HYSPLIT driven by GDAS 1° fields.",provider="NOAA ARL",variables=["air-mass trajectories"],spatial="Delhi",temporal=T,page=1)
D=dict(design="satellite",eco="stat",region=("Delhi","IND",28.6,77.2),period=("2020","2024"),cond="October-November",page=1)
P.c("daily fire counts within Punjab-Haryana","emission_source","Delhi AOD","pollutant","associated","Daily fire counts within Punjab–Haryana explained 78% of Delhi AOD variance during October–November (r = 0.78, p ≪ 0.01).",ct="crop residue burning",et="aerosol optical depth",mag=(0.78,"r","r"),ds=[a,v],**D)
P.c("air-mass trajectories originating over active-burn zones","circulation","probability of AOD > 1.2 in Delhi","pollutant","increases","Cluster analysis indicated that 60% of trajectories originating overactive-burn zones intersected Delhi within 36 h, increasing the probability of AOD > 1.2 by a factor of five.",et="aerosol optical depth",ds=[a,v,h],**D)
P.c("stubble combustion","emission_source","Delhi's recurring autumn haze","event","increases","These convergent lines of evidence identify stubble combustion as the primary driver of Delhi’s recurring autumn haze.",ct="crop residue burning",et="haze",ds=[a,v,n,h],**D)
P.save()
