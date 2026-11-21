import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4379647819","10.5194/acp-23-6197-2023")
w=P.ds("WRF-Chem v4.2.1 simulations with ERA5 boundary conditions and CAMS emissions","model_output","aq_model","The study used the WRF-Chem v4.2.1 model (Grell et al., 2005).",variables=["PM10","BC","rainfall","radiative forcing"],spatial="north-east India",temporal=None)
D=dict(design="ctm_model",eco="model",region=("north-east India","IND",None,None),ds=[w])
P.c("aerosols transported from the Indo-Gangetic Plain","emission_source","PM10 mass over NE India atmosphere","pollutant","increases","Results show that aerosols transported primarily from the Indo-Gangetic Plain (IGP) were responsible for 93.98 % of the PM10 mass over NE India’s atmosphere and 64.18 % of near-surface PM10 concentration.",et="particulate matter",mag=(93.98,"% of PM10 mass","percent"),**D)
P.c("aerosol indirect effect","other","rainfall over NE India","other","decreases","The role of the direct + semi-direct effect was observed to be minimal with a total regional suppression of −17.04 mm, while the indirect effect (−258.09 mm) was responsible for almost the whole of the suppression of −275.13 mm.",mag=(-258.09,"mm","other"),cond="pre-monsoon, baseline scenario NOR-I",**D)
P.c("transported black carbon","emission_source","atmospheric heating rate over NE India","other","increases","Only_NE_BC had a regional net average HR of 0.123 K d−1 compared to 0.460 K d−1 of No_NE_BC. This indicated a 3.73 times higher atmospheric heating rate by transported BC.",ct="black carbon",mag=(3.73,"times","other"),levels=(0.123,0.46,"K d-1"),**D)
P.save()
