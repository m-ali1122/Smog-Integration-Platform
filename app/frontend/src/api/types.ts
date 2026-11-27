export type Direction = 'increases' | 'decreases' | 'associated' | string
export interface Stats {
  papers: number; claims: number; concepts: number; edges: number; rule_edges: number; datasets: number
  places: number; news_articles: number; pdf_pages_cited: number; countries: number; year_min: number; year_max: number
}
export interface FacetItem { value: string; label: string; count: number }
export interface Facets {
  source_group: FacetItem[]; study_design: FacetItem[]; direction: FacetItem[]; country: FacetItem[]
  category: FacetItem[]; tier: FacetItem[]; year: { min: number; max: number }
}
export interface GNode { id: string; label: string; category: string; iri?: string; n_claims: number; n_papers: number }
export interface GEdge { id: string; source: string; target: string; direction: Direction; weight: number; tier: string; n_support: number; n_claims_filtered: number }
export interface GraphData { nodes: GNode[]; edges: GEdge[] }
export interface Claim {
  claim_id: string; paper_id: string; cause_label: string; effect_label: string; cause_concept_id?: string; effect_concept_id?: string
  edge_id?: string; direction: Direction; page: number | null; quote: string; is_own_finding: boolean; study_design?: string
  country_iso3?: string | null; region_label?: string | null; year?: number; condition?: string | null
  magnitude_value?: number | null; magnitude_unit?: string | null; dataset_names?: string[]; source_groups?: string[]
  paper_title?: string; venue_name?: string; doi?: string | null; pdf_url?: string | null
}
export interface Concept { concept_id: string; label: string; category: string; external_iri?: string | null; external_label?: string | null; ontology_prefix?: string | null; n_claims: number; n_papers: number }
export interface EdgeRow {
  edge_id: string; cause_concept_id: string; effect_concept_id: string; direction: Direction; ro_predicate?: string
  n_claims: number; n_support: number; n_contra: number; n_papers: number; mean_venue?: number; mean_impact?: number
  design_mix?: Record<string, number>; region_match?: number; consistency?: number; weight: number; tier: string
  countries?: string[]; source_groups?: string[]; year_min?: number; year_max?: number
}
export interface EdgeDetail { edge: EdgeRow; cause: Concept; effect: Concept; claims: Claim[] }
export interface ClaimsPage { total: number; items: Claim[] }
export interface Paper {
  paper_id: string; doi?: string | null; title: string; year: number; venue_name?: string; publisher?: string
  cited_by_count?: number; sjr_best_quartile?: string | null; is_review?: boolean; region_tags?: string[]
  n_pages?: number; n_claims: number; n_datasets: number; pdf_relpath?: string | null
}
export interface DatasetRow { dataset_id: string; name: string; provider?: string | null; kind?: string; source_group?: string; spatial?: string | null; t_from?: string | null; t_to?: string | null; resolution?: string | null; page?: number | null; quote?: string | null }
export interface PaperDetail { paper: Paper; claims: Claim[]; datasets: DatasetRow[]; pdf_url?: string | null }
export interface Place { place_id: string; name: string; country_iso3: string; lat: number; lon: number; role?: string; has_ground_truth: boolean; has_cams: boolean; has_weather: boolean; has_fire: boolean }
export interface SeriesRow {
  date: string; pm25_ground?: number | null; pm25_cams?: number | null; pm10_cams?: number | null; no2_cams?: number | null; aod550?: number | null
  blh_mean_m?: number | null; wind10m_mean_ms?: number | null; t2m_mean_c?: number | null; rh2m_mean_pct?: number | null
  precip_sum_mm?: number | null; fire_count_100km?: number | null; frp_sum_mw_100km?: number | null
}
export interface Series { place: Place; rows: SeriesRow[]; sources: Record<string, string> }
export interface StandardRow { scheme: string; version?: string; pollutant: string; averaging: string; class_name: string; lower_ugm3: number | null; upper_ugm3: number | null; aqi_lo?: number | null; aqi_hi?: number | null; citation_url?: string; note?: string }
export interface NewsMentions { rows: { date: string; n_articles: number; n_smog: number }[]; note?: string }
export interface Chain { nodes: { id: string; label: string }[]; edges: { edge_id: string; cause: string; effect: string; direction: Direction; weight: number; quote?: string; paper_title?: string; paper_id?: string; page?: number; year?: number; venue_name?: string }[]; score?: number }
export interface SparqlResult { head?: { vars: string[] }; vars?: string[]; rows?: Record<string, string>[]; results?: { bindings: Record<string, { value: string }>[] }; boolean?: boolean; error?: string }
