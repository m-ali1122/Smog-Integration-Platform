import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W2888275174","10.5194/acp-18-12223-2018")
m=P.ds("HTAP II multi-model ensemble (11 global models)","model_output","aq_model","This study uses the ensemble of 11 global models from HTAP II",provider="TF HTAP II",variables=["S deposition","N deposition"],spatial="global",temporal={"from":"2010","to":"2010","resolution":"monthly"})
D=dict(design="ctm_model",eco="model",ds=[m],period=("2010","2010"))
P.c("East Asian S and N emissions (20% reduction)","emission_source","deposition in western North America","other","increases","The most signiﬁcant impacts are from NA to the North Atlantic Ocean (2 %–14 %), and from EA to the North Paciﬁc Ocean (2 %–12 %) and to western NA (4 %–6 %).".replace("ﬁ","fi"),mag=(4,"% of deposition","percent",4,6),region=("western North America",None,None,None),cond="20% emission reduction",**D)
P.c("chemistry, precipitation amount and frequency, atmospheric mixing, and transport patterns","other","seasonal export of emissions from source regions (more in winter)","other","associated","Most regions export 5 %–10 % more emissions in winter than summer, which is highly inﬂuenced by chemistry, precipitation amount and frequency, atmospheric mixing, and transport patterns.".replace("ﬁ","fi"),region=("Global",None,None,None),cond="winter vs summer",**D)
P.save()
