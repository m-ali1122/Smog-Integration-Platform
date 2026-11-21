import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4384928029","10.1038/s43247-023-00932-0")
TJ=("Tianjin","CHN",38.98,117.32)
o=P.ds("Nankai University Tianjin online observations (VOCs, NOx, O3, PM2.5, meteorology)","field_campaign","other","Hourly concentrations of VOCs, NOx, O3, and PM2.5 were measured at 5 m above ground level by multiple instruments.",provider="Nankai University",variables=["VOCs","NOx","O3","PM2.5","T","RH","WS","WD","SR"],spatial="Nankai University campus, Jinnan district, Tianjin",temporal={"from":"2017-10","to":"2020-07","resolution":"hourly"})
D=dict(region=TJ,design="statistical_model",ds=[o],period=("2017-10","2020-07"))
P.c("isoprene","pollutant","ozone","pollutant","increases","Isoprene, as the dominant species of biogenic volatile organic compounds (BVOCs), has the highest impact (21.09%), likely due to its high kinetic reactivity among alkene species.",et="ozone",mag=(21.09,"% variable importance","other"),cond="random forest importance, daytime",**D)
P.c("air temperature","met_variable","ozone","pollutant","increases","As for meteorological factors, the most important driver was T (20.42%).",ct="air temperature",et="ozone",mag=(20.42,"% variable importance","other"),**D)
P.c("nitrogen oxides","pollutant","ozone","pollutant","decreases","Interestingly, as the concentrations of NOx increased, O3 decreased, indicating a N effect of NOx.",ct="nitrogen dioxide",et="ozone",cond="VOC-limited regime",**D)
P.c("relative humidity","met_variable","ozone","pollutant","decreases","In addition to precursors, among significant meteorological conditions, T shows obvious P effect, while RH posed a N effect.",ct="relative humidity",et="ozone",**D)
P.c("isoprene","pollutant","ozone","pollutant","increases","We more clearly detect that reducing isoprene is more effective for local O3 reduction than reducing NOx (Fig. 6c);".replace("We more","We can more") if False else "We can more clearly detect that reducing isoprene is more effective for local O3 reduction than reducing NOx (Fig. 6c);",ct=None,et="ozone",**D) if False else None
P.save()
