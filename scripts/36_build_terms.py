"""Add the gap-closing rows to ontology/term_map.csv and write ontology/smog_local.ttl.
IRIs are never typed: OLS IRIs are read from ontology/cache/ols_*.json (live OLS4 responses), CF names are checked
against the cached CF v95 table, SWEET IRIs against the cached SWEET sources. Idempotent."""
import csv, glob, json, re, sys, collections
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]; ONT = ROOT / "ontology"; CACHE = ONT / "cache"
TODAY = "2026-11-05"
OLS = {}
for f in glob.glob(str(CACHE / "ols_*_*.json")):
    if "/ols_ont_" in f: continue
    for d in json.load(open(f))["response"]["docs"]:
        OLS[d.get("short_form") or d["iri"].rsplit("/", 1)[-1]] = (d["iri"], d.get("label"))
CF = {e.get("id") for e in ET.parse(CACHE / "cf-standard-name-table.xml").getroot().findall("entry")}
SWEET = "".join(open(f).read() for f in glob.glob(str(CACHE / "sweet_src" / "*.ttl")))
CFURL = "https://cfconventions.org/Data/cf-standard-names/current/src/cf-standard-name-table.xml"
def olsq(q, o): return f"OLS4 https://www.ebi.ac.uk/ols4/api/search?q={q.replace(' ', '%20')}&ontology={o}"
rows = []   # (local_label, prefix, iri, ext_label, match, source, note)
def ols(label, pre, sf, match, q, note=""):
    iri, lab = OLS[sf]; rows.append((label, pre, iri, lab, match, olsq(q, pre), note))
def cf(label, name, match, note=""):
    assert name in CF, name
    rows.append((label, "cf", f"https://vocab.nerc.ac.uk/standard_name/{name}/", name, match, "CF Standard Name Table v95 " + CFURL, note))
def sweet(label, iri, elabel, match, file, note=""):
    assert iri in SWEET, iri
    rows.append((label, "sweet", iri, elabel, match, f"SWEET v3.6.0 https://github.com/ESIPFed/sweet/blob/master/src/{file}", note))
# ---- ChEBI
for lab, sf, q, m, n in [("ammonia","CHEBI_16134","ammonia","exact",""),("ammonium nitrate","CHEBI_63038","ammonium nitrate","exact",""),
    ("ammonium chloride","CHEBI_31206","ammonium chloride","exact",""),("nitrate","CHEBI_17632","nitrate","exact","ion; for the measured aerosol variable use 'nitrate aerosol mass concentration'"),
    ("sulfate","CHEBI_16189","sulfate","exact","ion; for the measured aerosol variable use 'sulfate aerosol mass concentration'"),
    ("ammonium","CHEBI_28938","ammonium","exact",""),("chloride","CHEBI_17996","chloride","exact","chloride anion, as measured in PM"),
    ("levoglucosan","CHEBI_30997","levoglucosan","exact","biomass-burning tracer"),
    ("volatile organic compound","CHEBI_134179","volatile organic compound","exact",""),
    ("polycyclic aromatic hydrocarbon","CHEBI_33848","polycyclic aromatic hydrocarbon","close","ChEBI label is 'polycyclic arene', defined as a polycyclic aromatic hydrocarbon"),
    ("nitrogen oxides","CHEBI_35196","nitrogen oxide","close","ChEBI class 'nitrogen oxide' covers NO, NO2 and others; NOx = NO + NO2"),
    ("phenols","CHEBI_33853","phenols","exact","")]:
    ols(lab, "chebi", sf, m, q, n)
# ---- CF
cf("NH3 emission","tendency_of_atmosphere_mass_content_of_ammonia_due_to_emission","exact","emission rate of ammonia")
cf("NOx emission","tendency_of_atmosphere_mass_content_of_nox_expressed_as_nitrogen_due_to_emission","exact")
cf("SO2 emission","tendency_of_atmosphere_mass_content_of_sulfur_dioxide_due_to_emission","exact")
cf("black carbon emission","tendency_of_atmosphere_mass_content_of_elemental_carbon_dry_aerosol_particles_due_to_emission","close","CF uses elemental carbon")
cf("VOC emission","tendency_of_atmosphere_mass_content_of_nmvoc_due_to_emission","close","CF covers non-methane VOC")
cf("ammonia mass concentration","mass_concentration_of_ammonia_in_air","exact")
cf("nitrate aerosol mass concentration","mass_concentration_of_nitrate_dry_aerosol_particles_in_air","close","CF name is for dry particles")
cf("sulfate aerosol mass concentration","mass_concentration_of_sulfate_ambient_aerosol_particles_in_air","exact")
cf("ammonium aerosol mass concentration","mass_concentration_of_ammonium_dry_aerosol_particles_in_air","close","CF name is for dry particles")
cf("organic carbon aerosol mass concentration","mass_concentration_of_organic_carbon_in_dry_aerosol_particles_in_air","close","organic carbon vs organic aerosol (OA) differ by the OM/OC factor")
cf("secondary organic aerosol mass concentration","mass_concentration_of_secondary_particulate_organic_matter_dry_aerosol_particles_in_air","close")
cf("PM1 mass concentration","mass_concentration_of_pm1_ambient_aerosol_particles_in_air","exact")
cf("aerosol liquid water content","mass_concentration_of_water_in_ambient_aerosol_particles_in_air","exact","ALWC")
cf("land surface temperature","surface_temperature","close","CF surface_temperature is the skin temperature; includes sea/ice surfaces")
cf("surface solar radiation","surface_downwelling_shortwave_flux_in_air","close")
cf("cloud cover","cloud_area_fraction","exact")
cf("precipitable water","atmosphere_mass_content_of_water_vapor","exact","total column water vapour")
cf("single scattering albedo","single_scattering_albedo_in_air_due_to_ambient_aerosol_particles","exact")
cf("angstrom exponent","angstrom_exponent_of_ambient_aerosol_in_air","exact")
cf("aerosol scattering coefficient","volume_scattering_coefficient_of_radiative_flux_in_air_due_to_ambient_aerosol_particles","exact")
cf("aerosol absorption coefficient","volume_absorption_coefficient_of_radiative_flux_in_air_due_to_ambient_aerosol_particles","exact")
cf("geopotential height","geopotential_height","exact")
cf("fire radiative power","fire_radiative_power","exact","not yet used by a claim label; the FIRMS/VIIRS variable (data/VARIABLES.md)")
cf("air temperature lapse rate","air_temperature_lapse_rate","exact","inversion strength proxy; not yet used by a claim label")
cf("atmosphere boundary layer thickness","atmosphere_boundary_layer_thickness","exact","same CF name as 'planetary boundary layer height'; kept as the generic alias")
# ---- ENVO
ols("combustion process","envo","ENVO_01000839","exact","combustion","process; parent of the local emission-sector classes")
ols("gas emission process","envo","ENVO_03000092","exact","emission","parent of the local chlorine/agricultural emission classes")
ols("secondary aerosol formation","envo","ENVO_01001373","close","aerosol particle","ENVO: secondary atmospheric aerosol formation event")
ols("climate change","envo","ENVO_01000629","close","climate change","ENVO definition is verbatim GEMET and flagged for refinement")
ols("monsoon season","envo","ENVO_03000129","close","monsoon","")
ols("atmospheric weather","envo","ENVO_01001079","exact","weather","parent of the local stagnation class")
ols("aerosol accumulation of matter","envo","ENVO_01001394","exact","aerosol particle","parent of the local hygroscopic-growth class")
# ---- SWEET (reference rows; the local classes below cite them via skos:closeMatch)
SW = "http://sweetontology.net/"
sweet("long range transport", SW+"phenFluidTransport/LongRangeTransport","long range transport","close","phenFluidTransport.ttl","fallback; transport of air pollutants")
sweet("wet deposition (SWEET)", SW+"phenAtmoTransport/WetDeposition","wet deposition","exact","phenAtmoTransport.ttl","fallback; ENVO has no wet-deposition class")
sweet("El Nino Southern Oscillation (SWEET)", SW+"phenCycle/ElNinoSouthernOscillation","El Nino Southern Oscillation","exact","phenCycle.ttl","fallback")
sweet("industrial emission", SW+"phenReaction/IndustrialEmission","industrial emission","exact","phenReaction.ttl","fallback")
sweet("emission", SW+"phenReaction/Emission","emission","broad","phenReaction.ttl","fallback; generic")
sweet("radiative forcing", SW+"propEnergyFlux/RadiativeForcing","radiative forcing","broad","propEnergyFlux.ttl","fallback; aerosol-radiation feedback is narrower")
# ---- other authorities (OLS4 lookups cached)
def other(label, pre, sf, match, q, note):
    iri, lab = OLS[sf]; rows.append((label, pre, iri, lab, match, olsq(q, pre), note))
other("lockdown control measure","apollo_sv","APOLLO_SV_00000621","close","lockdown","Apollo-SV (OBO Foundry): 'a place closure control strategy...'")
other("EPA Air Quality Index","ncit","NCIT_C171587","close","EPA Air Quality Index","NCI Thesaurus (OBO Foundry listing): the EPA AQI")
other("El Nino-Southern Oscillation (MeSH)","mesh","mesh_D059000","exact","El Nino-Southern Oscillation","NLM MeSH descriptor D059000")
other("Vehicle Emissions (MeSH)","mesh","mesh_D001335","close","Vehicle Emissions","NLM MeSH descriptor D001335")
# ---- local classes: (label, name, comment, [(rel, label-of-term_map-row)], gap note)
OP = "http://www.w3.org/ns/sosa/ObservableProperty"
LOCAL = [
 ("COVID-19 lockdown","COVID19Lockdown","Government-imposed COVID-19 movement and activity restrictions (2020-21), used in the literature as a natural experiment for emission cuts.",[("closeMatch","lockdown control measure")],"no OBO term for the pollution-relevant event; Apollo-SV covers the control measure only"),
 ("mobility restriction","MobilityRestriction","Restriction of travel or vehicle movement (public-transport limits, holidays, bans) that lowers traffic emissions, not necessarily because of COVID-19.",[("closeMatch","lockdown control measure")],"Apollo-SV lockdown is the nearest; no ontology covers mobility restrictions"),
 ("festival fireworks","FestivalFireworks","Burning of fireworks, firecrackers and festival bonfires (Diwali, Lohri) as an emission episode.",[("subClassOf","combustion process")],"no ontology has fireworks (OLS4 search over all ontologies: only SNOMED anatomical-injury terms)"),
 ("active fire count","ActiveFireCount","Number of satellite-detected active fires in a region and period (MODIS/VIIRS), used as a burning proxy.",[("subClassOf","observable property")],"CF has fire_area and fire_radiative_power but no count"),
 ("hydrochloric acid emission","ChlorineEmission","Emission of HCl or chlorine-containing species that form particulate chloride.",[("subClassOf","gas emission process")],"CF has no HCl emission name; ENVO has no chlorine emission"),
 ("aerosol hygroscopic growth","AerosolHygroscopicGrowth","Growth of aerosol particles by water uptake as relative humidity rises (hygroscopicity, kappa).",[("subClassOf","aerosol accumulation of matter")],"no term for hygroscopic growth"),
 ("aerosol-radiation feedback","AerosolRadiationFeedback","Aerosol shortwave dimming that lowers surface heating and boundary-layer height, raising surface PM (positive feedback).",[("closeMatch","radiative forcing")],"SWEET RadiativeForcing is broader; the feedback loop has no class"),
 ("long-range pollutant transport","LongRangePollutantTransport","Regional, transboundary or long-range transport of air pollutants into a place.",[("closeMatch","long range transport")],"SWEET is the only source; ADR 0004 forbids SWEET as the primary class"),
 ("ventilation coefficient","VentilationCoefficient","Product of boundary-layer height and mean boundary-layer wind speed (m2 s-1), an index of the atmosphere's capacity to disperse pollutants.",[("subClassOf","observable property")],"CF has the two factors (atmosphere_boundary_layer_thickness, wind_speed) but no product"),
 ("atmospheric stagnation","AtmosphericStagnation","Weak winds, weak vertical mixing and little ventilation persisting for days (stagnation index/episodes).",[("subClassOf","atmospheric weather")],"no stagnation class in ENVO, SWEET or CF"),
 ("atmospheric river","AtmosphericRiver","Narrow corridor of strong water-vapour transport (western disturbance moisture surges).",[("subClassOf","atmospheric weather")],"ENVO and SWEET have no atmospheric river"),
 ("wet deposition","WetDeposition","Removal of gases and particles by precipitation (washout, rainout, below-cloud scavenging).",[("closeMatch","wet deposition (SWEET)")],"SWEET only; ENVO lacks it"),
 ("El Nino Southern Oscillation","ElNinoSouthernOscillation","ENSO phase (El Nino/La Nina) and the related Indian Ocean Dipole as climate drivers.",[("closeMatch","El Nino Southern Oscillation (SWEET)"),("closeMatch","El Nino-Southern Oscillation (MeSH)")],"SWEET and MeSH only; ENVO lacks it"),
 ("residential combustion emissions","ResidentialCombustionEmissions","Emissions from household cooking, heating and biofuel combustion.",[("subClassOf","combustion process")],"ENVO has no residential-sector emission class"),
 ("vehicular emissions","VehicularEmissions","Road-transport exhaust and traffic-related emissions.",[("subClassOf","combustion process"),("closeMatch","Vehicle Emissions (MeSH)")],"ENVO has no road-traffic exhaust class (only emissions from petroleum combustion)"),
 ("fossil fuel combustion emissions","FossilFuelCombustionEmissions","Emissions from coal, oil and gas combustion, including the power sector.",[("subClassOf","combustion process")],"ENVO has fuels but no fossil-fuel-combustion emission class"),
 ("industrial emissions","IndustrialEmissions","Emissions from industrial plants and processes.",[("closeMatch","industrial emission")],"SWEET only"),
 ("anthropogenic emissions","AnthropogenicEmissions","Emissions caused by human activity, as a generic driver or scenario (reductions, increases).",[("closeMatch","emission")],"generic; SWEET Emission is broader and not anthropogenic-specific"),
 ("agricultural emissions","AgriculturalEmissions","Emissions from farming (fertiliser NH3, residue handling).",[("subClassOf","gas emission process")],"no agricultural-emission class"),
 ("air quality index","AirQualityIndex","Reported air quality index value (AQI/PSI) as a composite outcome.",[("closeMatch","EPA Air Quality Index"),("subClassOf","observable property")],"NCIt covers the EPA AQI only; Indian CPCB AQI and Singapore PSI are other scales"),
]
def main():
    tm = ONT / "term_map.csv"
    existing = list(csv.DictReader(open(tm))); fields = list(existing[0])
    seen = {(r["local_label"], r["external_prefix"]) for r in existing}
    new = 0
    with open(tm, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        for l, p, i, el, m, s, n in rows:
            if (l, p) in seen: continue
            w.writerow(dict(local_label=l, external_prefix=p, external_iri=i, external_label=el, match=m, checked_at=TODAY, source=s, note=n)); seen.add((l, p)); new += 1
    ext = {r["local_label"]: r for r in list(csv.DictReader(open(tm)))}
    ext["observable property"] = dict(external_iri=OP)
    # DOIs per local class from claims that the rules map to it
    sys.path.insert(0, str(ROOT / "scripts"))
    import importlib; norm = importlib.import_module("33_normalise_labels")
    docs = norm.doi_by_term()
    ttl = ['@prefix smog: <https://smog-kg.local/ns/> .', '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .', '@prefix owl: <http://www.w3.org/2002/07/owl#> .',
           '@prefix skos: <http://www.w3.org/2004/02/skos/core#> .', '@prefix dcterms: <http://purl.org/dc/terms/> .', '',
           '<https://smog-kg.local/ns/> a owl:Ontology ; rdfs:label "Smog-KG local extension" ;',
           '    rdfs:comment "Thin extension (ontology/CONTRACT.md): only terms that no credible ontology has. Each class names its closest external term and cites a paper. Generated by scripts/36_build_terms.py; gaps logged in docs/decisions/0004-ontology-stack.md." .', '']
    tmrows = []
    for lab, name, com, rel, gap in LOCAL:
        dois = docs.get(lab, [])
        assert dois, f"no paper DOI for local class {lab}"
        lines = [f"smog:{name} a owl:Class ;", f'    rdfs:label "{lab}"@en ;', f'    rdfs:comment "{com}"@en ;']
        parent = None
        for r, tl in rel:
            iri = ext[tl]["external_iri"]
            if r == "subClassOf": lines.append(f"    rdfs:subClassOf <{iri}> ;"); parent = parent or (tl, "narrow")
            else: lines.append(f"    skos:closeMatch <{iri}> ;"); parent = parent or (tl, "close")
        for d in dois[:3]: lines.append(f"    dcterms:source <https://doi.org/{d}> ;")
        lines.append(f'    skos:note "{gap}" .'); ttl += lines + [""]
        tmrows.append((lab, parent, name, gap))
    (ONT / "smog_local.ttl").write_text("\n".join(ttl))
    with open(tm, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        for lab, (ptl, m), name, gap in tmrows:
            if (lab, "smog") in seen: continue
            w.writerow(dict(local_label=lab, external_prefix="smog", external_iri="https://smog-kg.local/ns/" + name, external_label=lab, match=m, checked_at=TODAY,
                            source="ontology/smog_local.ttl", note=f"LOCAL class; closest external: {ptl} <{ext[ptl]['external_iri']}>. Gap: {gap}")); seen.add((lab, "smog")); new += 1
    print("term_map rows added:", new, "| local classes:", len(LOCAL))
if __name__ == "__main__": main()
