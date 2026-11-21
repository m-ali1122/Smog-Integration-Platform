import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W3089773938","10.1016/j.apr.2020.09.019")
s=P.ds("High-volume PM2.5 filter samples, five IGP sites","station","ground_truth","High volume samplers (1.13 m3/min) were installed to collect PM2.5 filter samples at all five sites.",variables=["OC","EC","WSOC","K+","ions"],spatial="Hisar, Delhi (IITD, IITMD, MRIIRS), Kanpur (IITK)",temporal=None)
D=dict(region=("Indo-Gangetic Plain","IND",None,None),ds=[s],design="observational_timeseries")
P.c("biomass burning (wood fuel, agricultural waste)","emission_source","organic carbon in PM2.5","pollutant","increases","During winter and post-monsoon, OC was 4–5 times higher than summer and monsoon due to the shallow boundary layer and dominance of biomass burning (wood as fuel, agricultural waste), whereas the change in EC was not statistically significant (p > 0.05).",ct="biomass burning",cond="winter and post-monsoon",**D)
P.c("lower planetary boundary layer height","met_variable","OC and EC mass concentration","pollutant","decreases","The main factors causing a high mass concentration of OC and EC were lower planetary boundary layer height along with increase in the source strength during post-monsoon and winter.",ct="planetary boundary layer height",cond="post-monsoon and winter",**D)
P.save()
