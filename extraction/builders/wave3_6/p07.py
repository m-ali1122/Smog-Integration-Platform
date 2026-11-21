import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W2171894589","10.5194/acp-11-7253-2011")
m=P.ds("MOZART-4 global chemical transport model with NCEP/NCAR reanalysis meteorology","model_output","aq_model","We use a global chemical transport model, MOZART-4, to simulate PM2.5 concentrations and a health impact function to calculate premature cardiopulmonary and lung cancer deaths.",provider="NCAR",variables=["PM2.5","BC","SO4","NO3","SOA"],spatial="global")
D=dict(design="ctm_model",eco="model",ds=[m])
P.c("halving global anthropogenic BC emissions","emission_source","outdoor population-weighted average PM2.5","pollutant","decreases","We estimate that halving global anthropogenic BC emissions reduces outdoor population-weighted average PM2.5 by 542 ng m−3 (1.8 %) and avoids 157 000 (95 % confidence interval, 120 000–194 000) annual premature deaths globally, with the vast majority occurring within the source region.",ct="black carbon",et="PM2.5",mag=(542,"ng m-3","other"),region=("Global",None,None,None),**D)
P.c("reducing BC emissions","emission_source","regional SO4 concentration","pollutant","increases","We find that reducing BC emissions increases regional SO4 concentrations by up to 28 % of the magnitude of the regional BC concentration reductions, due to reduced absorption of radiation that drives photochemistry.",ct="black carbon",mag=(28,"% of BC reduction","percent"),**D)
P.save()
