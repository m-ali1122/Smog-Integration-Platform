import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4412100716","10.5194/acp-25-6903-2025")
a=P.ds("PTR-MS VOC/OVOC measurements at Maido Observatory","field_campaign","other","The WRF-Chem model is evaluated against several observa- tional datasets, including proton transfer reaction mass spectrometry (PTR-MS) measurements of VOCs and oxygenated VOCs (OVOCs) at the Maïdo Observatory, Réunion Island (2160 m above sea level), in January and July 2019, representing austral summer and winter, respectively, and capturing the seasonal extremes for the region.".replace("observa- tional","observational"),variables=["VOCs","OVOCs"],spatial="Maido Observatory, Reunion Island",temporal={"from":"2019-01","to":"2019-07","resolution":None})
t=P.ds("TROPOMI NO2 retrievals","satellite","satellite","These refinements are supported by comparisons with PTR-MS data as well as with meteorological measurements at Maïdo; in situ NOx and O3 measurements from the air quality Atmo-Réunion network; Fourier transform infrared spectroscopy (FTIR) measurements of O3, CO, ethane, and several OVOCs, also at Maïdo; and satellite retrievals from the TROPOspheric Monitoring Instrument (TROPOMI).".replace("refinements","reﬁnements"),variables=["NO2","NOx","O3","CO","OVOCs"],spatial="Reunion Island")
D=dict(design="ctm_model",eco="model",region=("Reunion Island","FRA",-21.1,55.5),ds=[a,t])
P.c("anthropogenic emissions, particularly power plants near Le Port","emission_source","NOx levels over Reunion Island","pollutant","increases","TROPOMI NO2 data suggest that anthropogenic emissions, particularly from power plants near Le Port, dominate NOx levels over the island.",ct="NO2 mass concentration" if False else None,**D)
P.save()
import json
p=pathlib.Path(P.save.__globals__['ROOT'])/"extraction"/"papers"/"W4412100716.json"
d=json.loads(p.read_text()); d["note"]="marginal: remote tropical island VOC/NOx budget (Reunion), not a smog-driver study for South Asia; one source-attribution claim kept"; p.write_text(json.dumps(d,indent=1,ensure_ascii=False))
