export const CAT: Record<string, { label: string; color: string }> = {
  meteorology: { label: 'Weather', color: '#4f8fd6' },
  emission_source: { label: 'Emission source', color: '#d9782d' },
  pollutant: { label: 'Pollutant', color: '#7c5cc4' },
  chemistry: { label: 'Chemistry', color: '#2fa39a' },
  transport: { label: 'Transport', color: '#c9a227' },
  policy_event: { label: 'Policy or event', color: '#b0486b' },
  health_outcome: { label: 'Health outcome', color: '#c0392b' },
  other: { label: 'Other', color: '#8693a3' },
}
export const catColor = (c?: string) => (CAT[c || 'other'] || CAT.other).color
export const catLabel = (c?: string) => (CAT[c || ''] || { label: (c || 'other').replace(/_/g, ' ') }).label

export const DIR: Record<string, { label: string; color: string; verb: string }> = {
  increases: { label: 'Increases', color: '#c2410c', verb: 'raises' },
  decreases: { label: 'Decreases', color: '#0f766e', verb: 'lowers' },
  associated: { label: 'Associated', color: '#64748b', verb: 'is linked to' },
}
export const dirColor = (d?: string) => (DIR[d || ''] || DIR.associated).color
const DIRX: Record<string, string> = { no_effect: 'No effect', mixed: 'Mixed', nonlinear: 'Non-linear' }
export const dirLabel = (d?: string) => (DIR[d || ''] || { label: DIRX[d || ''] || title(d || '') }).label

const SG: Record<string, string> = {
  ground_truth: 'Ground monitors', satellite: 'Satellite', reanalysis: 'Reanalysis (ERA5, CAMS)', transport: 'Transport models',
  emission_inventory: 'Emission inventories', news: 'News', model_output: 'Model output', meteorology: 'Weather stations',
}
export const sgLabel = (v: string, l?: string) => SG[v] || l || title(v)
export const title = (s: string) => { const t = s.replace(/_/g, ' '); return t.charAt(0).toUpperCase() + t.slice(1) }
export const n0 = (n?: number | null) => (n == null ? '-' : n.toLocaleString('en-US'))
export const n2 = (n?: number | null) => (n == null ? '-' : n.toFixed(2))

export const COUNTRY: Record<string, string> = {
  PAK: 'Pakistan', IND: 'India', CHN: 'China', NPL: 'Nepal', BGD: 'Bangladesh', USA: 'United States', IRN: 'Iran', THA: 'Thailand', KOR: 'South Korea', JPN: 'Japan',
  GBR: 'United Kingdom', DEU: 'Germany', ITA: 'Italy', FRA: 'France', ESP: 'Spain', CAN: 'Canada', AUS: 'Australia', BRA: 'Brazil', MEX: 'Mexico', IDN: 'Indonesia',
  VNM: 'Vietnam', MYS: 'Malaysia', SGP: 'Singapore', TWN: 'Taiwan', HKG: 'Hong Kong', SAU: 'Saudi Arabia', ARE: 'United Arab Emirates', TUR: 'Turkey', EGY: 'Egypt', ZAF: 'South Africa',
}
export const countryLabel = (c?: string | null) => (c ? COUNTRY[c] || c : '')
export const pdfLink = (id: string, page?: number | null) => `/api/pdf/${encodeURIComponent(id)}${page ? `#page=${page}` : ''}`
