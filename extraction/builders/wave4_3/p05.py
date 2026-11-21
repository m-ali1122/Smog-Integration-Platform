import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W2179300979","10.5194/acp-16-6641-2016")
P.note="off_topic: upper troposphere / lower stratosphere nitrate aerosol over the Tibetan Plateau (GEOS-Chem), not a driver of surface smog"
P.ds("GEOS-Chem (version 9-01-03)","model_output","aq_model","We use the global three-dimensional Goddard Earth Observing System chemical transport model (GEOS-Chem) to examine the contribution of nitrate aerosol to aerosol concentrations in the upper troposphere and lower stratosphere (UTLS) over the Tibetan Plateau and the South Asian summer monsoon (TP/SASM) region during summertime of year 2005.",variables=["sulfate","nitrate","ammonium","BC","OC","PM2.5"],spatial="Tibetan Plateau / South Asian summer monsoon region",temporal={"from":"2005-06","to":"2005-08","resolution":None})
P.save()
