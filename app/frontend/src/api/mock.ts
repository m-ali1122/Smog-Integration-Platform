// Development mock layer. Follows app/CONTRACT.md shapes. Used only while /api/health does not answer.
import raw from './mockData.json'
import type { Claim, EdgeRow, GraphData, Place, SeriesRow } from './types'

interface RC { claim_id: string; paper_id: string; cause: string; effect: string; direction: string; page: number; quote: string; is_own_finding: boolean; study_design: string; country_iso3: string | null; region_label: string | null; source_groups: string[]; year: number }
const concepts = raw.concepts as { id: string; label: string; category: string; n_claims: number }[]
const rclaims = raw.claims as RC[]
const papers = new Map((raw.papers as any[]).map((p) => [p.paper_id, p]))
const cById = new Map(concepts.map((c) => [c.id, c]))

const edgeMap = new Map<string, EdgeRow>()
for (const c of rclaims) {
  const id = `${c.cause}__${c.effect}`
  let e = edgeMap.get(id)
  if (!e) {
    e = { edge_id: id, cause_concept_id: c.cause, effect_concept_id: c.effect, direction: c.direction, n_claims: 0, n_support: 0, n_contra: 0, n_papers: 0, weight: 0, tier: 'candidate', design_mix: {}, countries: [], source_groups: [], year_min: c.year, year_max: c.year, consistency: 1, region_match: 0.5, mean_venue: 0.5, mean_impact: 0.4 }
    edgeMap.set(id, e)
  }
  e.n_claims++
  e.year_min = Math.min(e.year_min!, c.year); e.year_max = Math.max(e.year_max!, c.year)
  e.design_mix![c.study_design] = (e.design_mix![c.study_design] || 0) + 1
}
for (const e of edgeMap.values()) {
  const ps = new Set(rclaims.filter((c) => `${c.cause}__${c.effect}` === e.edge_id).map((c) => c.paper_id))
  e.n_papers = ps.size; e.n_support = ps.size
  e.weight = Math.min(0.95, 0.15 + 0.12 * ps.size + 0.03 * e.n_claims)
  e.tier = ps.size >= 2 ? 'rule' : 'candidate'
}
const edges = [...edgeMap.values()]

function toClaim(c: RC): Claim {
  const p = papers.get(c.paper_id)
  return { claim_id: c.claim_id, paper_id: c.paper_id, cause_label: cById.get(c.cause)!.label, effect_label: cById.get(c.effect)!.label, cause_concept_id: c.cause, effect_concept_id: c.effect, edge_id: `${c.cause}__${c.effect}`, direction: c.direction, page: c.page, quote: c.quote, is_own_finding: c.is_own_finding, study_design: c.study_design, country_iso3: c.country_iso3, region_label: c.region_label, year: c.year, source_groups: c.source_groups, paper_title: p?.title, venue_name: p?.venue_name, doi: p?.doi, pdf_url: `/api/pdf/${c.paper_id}` }
}
const csv = (v: string | null | undefined) => (v ? v.split(',').filter(Boolean) : [])
function filterClaims(q: URLSearchParams): RC[] {
  const sg = csv(q.get('source_group')), sd = csv(q.get('study_design')), dr = csv(q.get('direction')), co = csv(q.get('country')), ca = csv(q.get('category')), ti = csv(q.get('tier'))
  const yf = q.get('year_from'), yt = q.get('year_to'), mp = Number(q.get('min_papers') || 0), s = (q.get('q') || '').toLowerCase(), own = q.get('own_only') === 'true'
  return rclaims.filter((c) => {
    const e = edgeMap.get(`${c.cause}__${c.effect}`)!
    if (sg.length && !c.source_groups.some((x) => sg.includes(x))) return false
    if (sd.length && !sd.includes(c.study_design)) return false
    if (dr.length && !dr.includes(c.direction)) return false
    if (co.length && !(c.country_iso3 && co.includes(c.country_iso3))) return false
    if (ca.length && !(ca.includes(cById.get(c.cause)!.category) || ca.includes(cById.get(c.effect)!.category))) return false
    if (ti.length && !ti.includes(e.tier)) return false
    if (yf && c.year < +yf) return false
    if (yt && c.year > +yt) return false
    if (mp && e.n_support < mp) return false
    if (own && !c.is_own_finding) return false
    if (s && !(cById.get(c.cause)!.label + ' ' + cById.get(c.effect)!.label + ' ' + c.quote).toLowerCase().includes(s)) return false
    return true
  })
}
const facet = (vals: (string | null | undefined)[]) => {
  const m = new Map<string, number>(); vals.forEach((v) => v && m.set(v, (m.get(v) || 0) + 1))
  return [...m].sort((a, b) => b[1] - a[1]).map(([value, count]) => ({ value, label: value.replace(/_/g, ' '), count }))
}

const places: Place[] = [
  { place_id: 'lahore', name: 'Lahore', country_iso3: 'PAK', lat: 31.55, lon: 74.34, role: 'focus', has_ground_truth: true, has_cams: true, has_weather: true, has_fire: true },
  { place_id: 'delhi', name: 'Delhi', country_iso3: 'IND', lat: 28.61, lon: 77.2, has_ground_truth: true, has_cams: true, has_weather: true, has_fire: true },
  { place_id: 'islamabad', name: 'Islamabad', country_iso3: 'PAK', lat: 33.68, lon: 73.04, has_ground_truth: true, has_cams: true, has_weather: true, has_fire: true },
]
function series(from: string, to: string): SeriesRow[] {
  const rows: SeriesRow[] = []
  for (let t = Date.parse(from); t <= Date.parse(to); t += 864e5) {
    const d = new Date(t), doy = (d.getUTCMonth() * 30 + d.getUTCDate()), w = Math.cos(((doy - 330) / 365) * 2 * Math.PI)
    const noise = Math.sin(t / 864e5 * 1.7) * 0.5 + Math.sin(t / 864e5 * 0.37) * 0.5
    const pm = Math.max(12, 110 + 120 * w + 70 * noise)
    rows.push({ date: d.toISOString().slice(0, 10), pm25_ground: Math.round(pm), pm25_cams: Math.round(pm * 0.8), blh_mean_m: Math.round(900 - 400 * w - 150 * noise), wind10m_mean_ms: +(2.2 - 0.8 * w - 0.5 * noise).toFixed(2), fire_count_100km: Math.max(0, Math.round(40 * Math.max(0, Math.sin((doy - 290) / 40)) * (1 + noise))), t2m_mean_c: 20 - 10 * w, rh2m_mean_pct: 60 + 15 * w })
  }
  return rows
}
const std = [
  ['WHO_AQG_2021', '24-hour (99th percentile)', 'Meets AQG (<=15)', 0, 15], ['WHO_AQG_2021', '24-hour (99th percentile)', 'Above interim target 1 (>75)', 75, null],
  ['Pakistan_NEQS_2013', '24-hour', 'NEQS limit', 0, 35],
  ['US_EPA_AQI_2024', '24-hour', 'Good', 0, 9], ['US_EPA_AQI_2024', '24-hour', 'Moderate', 9.1, 35.4], ['US_EPA_AQI_2024', '24-hour', 'Unhealthy for Sensitive Groups', 35.5, 55.4],
  ['US_EPA_AQI_2024', '24-hour', 'Unhealthy', 55.5, 125.4], ['US_EPA_AQI_2024', '24-hour', 'Very Unhealthy', 125.5, 225.4], ['US_EPA_AQI_2024', '24-hour', 'Hazardous', 225.5, null],
].map(([scheme, averaging, class_name, lower_ugm3, upper_ugm3]) => ({ scheme, pollutant: 'PM2.5', averaging, class_name, lower_ugm3, upper_ugm3 }))

export function mockGet(path: string): any {
  const u = new URL(path, 'http://x'); const q = u.searchParams; const p = u.pathname
  if (p === '/api/health') return { ok: true, schema_version: 'mock' }
  const fc = filterClaims(q)
  if (p === '/api/stats') return { papers: papers.size, claims: rclaims.length, concepts: concepts.length, edges: edges.length, rule_edges: edges.filter((e) => e.tier === 'rule').length, datasets: 0, places: places.length, news_articles: 0, pdf_pages_cited: new Set(rclaims.map((c) => c.paper_id + c.page)).size, countries: new Set(rclaims.map((c) => c.country_iso3).filter(Boolean)).size, year_min: 1995, year_max: 2025 }
  if (p === '/api/facets') {
    const ys = rclaims.map((c) => c.year)
    return { source_group: facet(fc.flatMap((c) => c.source_groups)), study_design: facet(fc.map((c) => c.study_design)), direction: facet(fc.map((c) => c.direction)), country: facet(fc.map((c) => c.country_iso3)), category: facet(fc.flatMap((c) => [cById.get(c.cause)!.category, cById.get(c.effect)!.category])), tier: facet(fc.map((c) => edgeMap.get(`${c.cause}__${c.effect}`)!.tier)), year: { min: Math.min(...ys), max: Math.max(...ys) } }
  }
  if (p === '/api/graph') {
    const per = new Map<string, number>(); fc.forEach((c) => per.set(`${c.cause}__${c.effect}`, (per.get(`${c.cause}__${c.effect}`) || 0) + 1))
    let es = [...per].map(([id, n]) => ({ e: edgeMap.get(id)!, n }))
    const focus = q.get('focus')
    if (focus) {
      const depth = Number(q.get('depth') || 1); let set = new Set([focus])
      for (let i = 0; i < depth; i++) { const nx = new Set(set); es.forEach(({ e }) => { if (set.has(e.cause_concept_id) || set.has(e.effect_concept_id)) { nx.add(e.cause_concept_id); nx.add(e.effect_concept_id) } }); set = nx }
      es = es.filter(({ e }) => set.has(e.cause_concept_id) && set.has(e.effect_concept_id))
    }
    es.sort((a, b) => b.e.weight - a.e.weight); es = es.slice(0, Number(q.get('limit') || 300))
    const ids = new Set(es.flatMap(({ e }) => [e.cause_concept_id, e.effect_concept_id]))
    const g: GraphData = { nodes: concepts.filter((c) => ids.has(c.id)).map((c) => ({ id: c.id, label: c.label, category: c.category, n_claims: c.n_claims, n_papers: new Set(rclaims.filter((x) => x.cause === c.id || x.effect === c.id).map((x) => x.paper_id)).size })), edges: es.map(({ e, n }) => ({ id: e.edge_id, source: e.cause_concept_id, target: e.effect_concept_id, direction: e.direction, weight: e.weight, tier: e.tier, n_support: e.n_support, n_claims_filtered: n })) }
    return g
  }
  let m = p.match(/^\/api\/edge\/(.+)$/)
  if (m) { const id = decodeURIComponent(m[1]); const e = edgeMap.get(id)!; const c = (id2: string) => { const x = cById.get(id2)!; return { concept_id: x.id, label: x.label, category: x.category, n_claims: x.n_claims, n_papers: 1 } }; return { edge: e, cause: c(e.cause_concept_id), effect: c(e.effect_concept_id), claims: rclaims.filter((x) => `${x.cause}__${x.effect}` === id).map(toClaim) } }
  if (p === '/api/claims') { const lim = Number(q.get('limit') || 50), off = Number(q.get('offset') || 0); return { total: fc.length, items: fc.slice(off, off + lim).map(toClaim) } }
  if (p === '/api/papers') { const s = (q.get('q') || '').toLowerCase(); const lim = Number(q.get('limit') || 50), off = Number(q.get('offset') || 0); const all = [...papers.values()].filter((x) => !s || x.title.toLowerCase().includes(s)).map((x) => ({ ...x, n_claims: rclaims.filter((c) => c.paper_id === x.paper_id).length, n_datasets: 0 })); return { total: all.length, items: all.slice(off, off + lim) } }
  m = p.match(/^\/api\/paper\/(.+)$/)
  if (m) { const x = papers.get(m[1]); return { paper: { ...x, n_claims: 0, n_datasets: 0 }, claims: rclaims.filter((c) => c.paper_id === m![1]).map(toClaim), datasets: [], pdf_url: `/api/pdf/${m[1]}` } }
  if (p === '/api/places') return places
  if (p === '/api/series') { const pl = places.find((x) => x.place_id === q.get('place_id')) || places[0]; return { place: pl, rows: series(q.get('from') || '2024-10-01', q.get('to') || '2025-01-31'), sources: {} } }
  if (p === '/api/standards') return std
  if (p === '/api/news/smog-mentions') return { rows: series(q.get('from') || '2024-10-01', q.get('to') || '2025-01-31').filter((_, i) => i % 3 === 0).map((r) => ({ date: r.date, n_articles: 20, n_smog: Math.round((r.pm25_ground || 0) / 40) })), note: 'Raw count of articles mentioning smog' }
  if (p === '/api/sample-chain') {
    const best = [...edges].sort((a, b) => b.weight - a.weight).slice(0, 3)
    return { paths: best.map((e) => ({ score: e.weight, nodes: [cById.get(e.cause_concept_id)!, cById.get(e.effect_concept_id)!].map((c) => ({ id: c.id, label: c.label })), edges: [{ id: e.edge_id, source: e.cause_concept_id, target: e.effect_concept_id, direction: e.direction, weight: e.weight, tier: 'rule', n_support: e.n_support }] })) }
  }
  throw new Error('mock: no route ' + p)
}
export function mockSparql(): any { return { vars: ['s'], rows: [{ s: 'mock result' }] } }
