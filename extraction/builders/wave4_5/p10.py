import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mk import *
P=Paper("W3041148490","10.1007/s11869-020-00879-7")
c=P.ds("CPCB continuous ambient air quality data","station","ground_truth","The continuous ambient quality data for the selected cities have been acquired through the Central Pollution Control Board, New Delhi (CPCB).",provider="Central Pollution Control Board, India",variables=["PM2.5","PM10","SO2","NO2","O3"],spatial="Ajmer, Alwar, Bhiwadi, Jaipur, Jodhpur, Kota, Udaipur (Rajasthan)",temporal={"from":"2020-03-10","to":"2020-05-17","resolution":"24 h average"})
D=dict(region=("Rajasthan","IND",None,None),period=("2020-03-10","2020-05-17"),design="observational_timeseries",ds=[c],cond="lockdown vs before lockdown")
L="COVID-19 lockdown"
P.c(L,"event","NO2 concentration","pollutant","decreases","The result of the analysis showed that the most significant dip was observed in the NO2 concentration, in all the seven cities of the Rajasthan with maximum decline of ~ 64% being observed in Bhiwadi city of Rajasthan, before and during lockdown duration in 2020.",et="nitrogen dioxide",mag=(64,"% (max, Bhiwadi)","percent"),**D)
P.c(L,"event","SO2 concentration in Bhiwadi","pollutant","decreases","In Bhiwadi, maximum decline in concentrations of PM10, PM2.5, and SO2 was observed, ~ 58.2% (178.54 to 98.74 μg m−3), ~ 44.69% (95.98 to 40.09 μg m−3), and ~ 69.90% (41.01 to 12.34 mg m−3) respectively, during lockdown phase in comparison with that before the lockdown period.",et="sulfur dioxide",mag=(69.90,"%","percent"),**D)
P.c(L,"event","ozone concentration","pollutant","increases","In the current study, the maximum percentage of increase (45%) in O3 was witnessed in Kota.",et="ozone",mag=(45,"% (max)","percent"),**D)
P.c("decrease in NO2 (NOx emissions) with increased solar radiation","pollutant","ozone concentration (VOC-limited urban regime)","pollutant","decreases","Thus, the increase in concentration of ozone during lockdown period could be correlated to increased solar radiation and decrease NO2 owing to favorability of the photochemical reaction (Fig. 4).",ct="nitrogen dioxide",et="ozone",**D)
Q="High temperature and high wind speed accelerate the dispersion of air pollutants in environment as compared with low temperature and calm wind speeds."
P.c("wind speed","met_variable","air pollutant concentrations","pollutant","decreases",Q,ct="wind speed",own=False,design="review",eco="auth")
P.c("air temperature","met_variable","air pollutant concentrations","pollutant","decreases",Q,ct="air temperature",own=False,design="review",eco="auth")
P.save()
