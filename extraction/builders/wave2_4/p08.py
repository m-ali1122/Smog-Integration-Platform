import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W4415905219","10.5194/egusphere-2025-1841")
l=P.ds("ESA-LIVAS dust climate data record (CALIOP-based)","satellite","satellite","The study is based on the well-established European Space Agency (ESA) “LIdar climatology of Vertical Aerosol Structure” (LIVAS) climate data record (Amiridis et al., 2015), and more specifically on the Earth Observation (EO) -based products of",variables=["fine-mode and coarse-mode dust mass concentration"],spatial="global megacities")
D=dict(design="review",eco="auth",own=False)
P.c("reduction in strong wind days","met_variable","dust emissions over East Asia","pollutant","decreases","The observed decline in natural dust activity over East Asia in recent years (Proestakis et al., 2018; Yu et al., 2020) is primarily attributed to a reduction in strong wind days (Wu et al., 2022; Zhou et al., 2024), which has been identified as the dominant factor contributing to lower dust emissions.",ct="wind speed",et="dust",region=("East Asia",None,None,None),**D)
P.c("increased precipitation, soil moisture and vegetation cover","met_variable","dust emissions over arid and semiarid regions","pollutant","decreases","In addition, increased precipitation and soil moisture, along with rising vegetation coverage and leaf area index, have also played a significant role in suppressing dust emissions over arid and semiarid regions by stabilizing surface soils (Shi et al., 2007;",ct="precipitation amount",et="dust",**D)
P.save()
