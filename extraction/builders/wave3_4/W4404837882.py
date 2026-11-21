import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4404837882","10.1016/s0140-6736(24)02251-7")
P.ds("Global daily landscape-fire-sourced PM2.5 and O3 estimates (ML + CTM)","model_output","aq_model","We estimated LFS daily average PM2.5 and daily maximum 8-hour average surface O3 (daily LFS PM2.5 and daily LFS O3, respectively hereafter) at a 0.25° × 0.25° (about 28km×28km at the equator) spatial resolution from 1/1/2000 to 31/12/2019 across the globe using machine learning and chemical transport models.",variables=["landscape-fire PM2.5","landscape-fire O3"],spatial="global 0.25 deg",temporal={"from":"2000","to":"2019","resolution":"daily"})
P.save()
import json,pathlib
p=pathlib.Path(__file__).resolve().parents[2]/"papers"/"W4404837882.json"
d=json.loads(p.read_text()); d["note"]="no usable causal claims: health-impact (mortality burden) assessment; PM-to-disease claims skipped per brief"; p.write_text(json.dumps(d,indent=1,ensure_ascii=False))
