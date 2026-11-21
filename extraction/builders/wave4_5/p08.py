import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W2113088305","10.1029/2011jd017134")
m=P.ds("TF HTAP source-receptor multi-CTM simulations (11 CTMs)","model_output","aq_model","using the Task Force on Hemispheric Transport of Air Pollution Source-Receptor global chemical transport model (CTM) simulations",provider="TF HTAP",variables=["O3","CH4","SO4"],spatial="global; four source regions",temporal=None)
D=dict(design="ctm_model",eco="model",ds=[m],region=("Global",None,None,None),cond="20% regional emission reduction scenario")
Q="NOx reductions from all four regions increase global CH4 abundance via decreases in OH, while NMVOC and CO reductions from all four regions decrease global CH4 (Figure 4)."
P.c("anthropogenic NOx emissions","emission_source","global tropospheric methane (via OH)","other","decreases",Q,**D)
P.c("anthropogenic CO emissions","emission_source","global tropospheric methane","other","increases",Q,**D)
Q2="For NMVOC and CO reductions from the four regions, we find decreases in total column O3 in both the SH and NH, as sustained decreases in these precursors cause both short- and long-term global O3 decreases."
P.c("anthropogenic NMVOC emissions","emission_source","tropospheric total column O3","pollutant","increases",Q2,et="ozone",**D)
P.c("anthropogenic CO emissions","emission_source","tropospheric total column O3","pollutant","increases",Q2,et="ozone",**D)
P.c("anthropogenic NOx emissions","emission_source","tropospheric O3 burden","pollutant","mixed","For NOx reductions from each region, slight increases in O3 burden occur in the SH, in contrast to overall decreases in the northern hemisphere (NH), due to long-term O3 increases via CH4 that are globally distributed (according to the pattern of O3 response to CH4) [West et al., 2007, 2009b] (see section 3.2).",et="ozone",own=False,**D)
P.save()
