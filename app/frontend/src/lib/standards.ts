import type { StandardRow } from '@/api/types'

const BAND_COLORS: Record<string, string> = {
  Good: '#4caf6a', Moderate: '#e3c33a', 'Unhealthy for Sensitive Groups': '#ee9a3a', Unhealthy: '#dc5a4a', 'Very Unhealthy': '#9a5aa8', Hazardous: '#7a2e45',
}
export function stdInfo(rows?: StandardRow[]) {
  const r = rows || []
  const who = r.find((x) => x.scheme.startsWith('WHO') && x.pollutant === 'PM2.5' && x.averaging.startsWith('24-hour') && x.upper_ugm3 === 15)
  const neqs = r.find((x) => x.scheme.startsWith('Pakistan_NEQS') && x.pollutant === 'PM2.5' && x.averaging === '24-hour' && x.upper_ugm3 != null)
  const bands = r.filter((x) => x.scheme === 'US_EPA_AQI_2024' && x.pollutant === 'PM2.5' && x.averaging === '24-hour')
    .map((x) => ({ name: x.class_name, from: x.lower_ugm3 ?? 0, to: x.upper_ugm3, color: BAND_COLORS[x.class_name] || '#999' }))
  return { who: who?.upper_ugm3 ?? null, neqs: neqs?.upper_ugm3 ?? null, bands }
}
