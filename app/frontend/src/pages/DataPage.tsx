import { useMemo } from 'react'
import { usePlaces, useSeries, useStandards, useNews } from '@/api/client'
import { Chart } from '@/lib/echarts'
import { stdInfo } from '@/lib/standards'
import { Spinner, Section } from '@/components/ui'
import type { SeriesRow } from '@/api/types'
import { countryLabel } from '@/lib/format'
import { useSearchParams } from 'react-router-dom'

/** Latest Oct 1 to Jan 31 window that is completely covered by the data. */
export function defaultSeason(rows: SeriesRow[]): [string, string] {
  const dates = rows.filter((r) => r.pm25_ground != null).map((r) => r.date).sort()
  if (!dates.length) return ['2024-10-01', '2025-01-31']
  const last = dates[dates.length - 1]
  const Y = +last.slice(0, 4)
  const y = last >= `${Y}-01-31` ? Y - 1 : Y - 2
  return [`${y}-10-01`, `${y + 1}-01-31`]
}

export function pm25Chart(rows: SeriesRow[], std: ReturnType<typeof stdInfo>, opts: { compact?: boolean; dark?: boolean } = {}) {
  const ground = rows.map((r) => [r.date, r.pm25_ground ?? null])
  const cams = rows.map((r) => [r.date, r.pm25_cams ?? null])
  const max = Math.max(60, ...rows.map((r) => Math.max(r.pm25_ground ?? 0, r.pm25_cams ?? 0)))
  const lines: any[] = []
  if (std.who != null) lines.push({ yAxis: std.who, name: 'WHO 24-hour guideline', lineStyle: { color: '#0f766e', type: 'dashed' }, label: { formatter: `WHO guideline ${std.who}`, position: 'insideEndTop', color: '#0f766e' } })
  if (std.neqs != null) lines.push({ yAxis: std.neqs, name: 'Pakistan NEQS', lineStyle: { color: '#64748b', type: 'dashed' }, label: { formatter: `Pakistan limit (NEQS) ${std.neqs}`, position: 'insideStartTop', color: '#64748b' } })
  const areas = opts.compact ? [] : std.bands.filter((b) => b.from < max).map((b) => [{ yAxis: b.from, name: b.name, itemStyle: { color: b.color + '1f' }, label: { show: (Math.min(b.to ?? max * 1.2, max * 1.2) - b.from) >= 60, position: 'insideRight', formatter: b.name, color: '#66727f', fontSize: 10 } }, { yAxis: Math.min(b.to ?? max * 1.2, max * 1.2) }])
  return {
    grid: { left: 52, right: 16, top: 40, bottom: 36 },
    tooltip: { trigger: 'axis', valueFormatter: (v: number) => (v == null ? '-' : `${Math.round(v)} µg/m³`) },
    legend: { top: 0, right: 0, textStyle: { color: opts.dark ? '#cbd5e1' : '#3d4a5e' } },
    xAxis: { type: 'time', axisLabel: { color: '#66727f' } },
    yAxis: { type: 'value', name: 'PM2.5 (µg/m³)', nameTextStyle: { color: '#66727f', align: 'left' }, max: Math.ceil(max * 1.1 / 50) * 50, splitLine: { lineStyle: { color: '#e5e9ef' } }, axisLabel: { color: '#66727f' } },
    series: [
      { name: 'Ground monitor', type: 'line', data: ground, showSymbol: false, connectNulls: false, lineStyle: { width: 2, color: '#b4531f' }, itemStyle: { color: '#b4531f' }, markLine: { symbol: 'none', silent: true, data: lines }, markArea: { silent: true, data: areas } },
      ...(rows.some((r) => r.pm25_cams != null) ? [{ name: 'CAMS model', type: 'line', data: cams, showSymbol: false, lineStyle: { width: 1.5, color: '#4f8fd6' }, itemStyle: { color: '#4f8fd6' } }] : []),
    ],
  }
}

export default function DataPage() {
  const { data: places } = usePlaces()
  const { data: std } = useStandards()
  const [sp, setSp] = useSearchParams()
  const withData = useMemo(() => (places || []).filter((p) => p.has_ground_truth || p.has_cams || p.has_weather || p.has_fire), [places])
  const placeId = sp.get('place') || withData.find((p) => p.name === 'Lahore')?.place_id || withData[0]?.place_id || ''
  const place = withData.find((p) => p.place_id === placeId)
  const { data: full, isLoading } = useSeries(`?place_id=${encodeURIComponent(placeId)}`, !!placeId)
  const { data: news } = useNews('')
  const rows = full?.rows || []
  const dflt = useMemo(() => defaultSeason(rows), [rows])
  const from = sp.get('from') || dflt[0], to = sp.get('to') || dflt[1]
  const setP = (o: Record<string, string | null>) => setSp((p) => { const n = new URLSearchParams(p); Object.entries(o).forEach(([k, v]) => (v ? n.set(k, v) : n.delete(k))); return n }, { replace: true })
  const win = useMemo(() => rows.filter((r) => r.date >= from && r.date <= to), [rows, from, to])
  const nw = useMemo(() => (news?.rows || []).filter((r) => r.date >= from && r.date <= to), [news, from, to])
  const info = stdInfo(std)
  const has = (k: keyof SeriesRow) => win.some((r) => r[k] != null)
  const common = { grid: { left: 52, right: 56, top: 40, bottom: 30 }, tooltip: { trigger: 'axis' }, xAxis: { type: 'time', min: from, max: to, axisLabel: { color: '#66727f' } } }
  const ax = (name: string, extra: any = {}) => ({ type: 'value', name, nameTextStyle: { color: '#66727f', align: 'left' }, splitLine: { lineStyle: { color: '#e5e9ef' } }, axisLabel: { color: '#66727f' }, ...extra })

  const pm = { ...pm25Chart(win, info), xAxis: { ...pm25Chart(win, info).xAxis, min: from, max: to } }
  const met = {
    ...common, legend: { top: 0, right: 0 },
    yAxis: [ax('Boundary layer height, BLH (m)'), ax('Wind (m/s)', { splitLine: { show: false } })],
    series: [
      { name: 'Boundary layer height (BLH)', type: 'line', showSymbol: false, data: win.map((r) => [r.date, r.blh_mean_m ?? null]), lineStyle: { width: 2, color: '#4f8fd6' }, itemStyle: { color: '#4f8fd6' } },
      { name: 'Wind at 10 m', type: 'line', yAxisIndex: 1, showSymbol: false, data: win.map((r) => [r.date, r.wind10m_mean_ms ?? null]), lineStyle: { width: 1.5, color: '#2fa39a' }, itemStyle: { color: '#2fa39a' } },
    ],
  }
  const fire = {
    ...common, legend: { top: 0, right: 0 },
    yAxis: [ax('Fires within 100 km (count)'), ax('News articles mentioning smog', { splitLine: { show: false } })],
    series: [
      { name: 'Fires within 100 km (NASA FIRMS)', type: 'bar', data: win.map((r) => [r.date, r.fire_count_100km ?? null]), itemStyle: { color: '#d9782d' }, barMaxWidth: 6 },
      { name: 'Raw news mentions of smog', type: 'bar', yAxisIndex: 1, data: nw.map((r) => [r.date, r.n_smog]), itemStyle: { color: '#8693a3' }, barMaxWidth: 6 },
    ],
  }
  const mkSrc = full?.sources || {}
  return (
    <div className="h-full overflow-auto p-3 sm:p-5">
      <div className="mx-auto max-w-6xl">
        <h1 className="text-lg font-semibold">Data</h1>
        <p className="mb-4 text-sm text-ink-muted">Real measurements and reanalysis, side by side, for the places where we have data.</p>
        <div className="card mb-4 flex flex-wrap items-end gap-3 p-3">
          <label className="block"><span className="label">Place</span>
            <select className="input mt-1 min-w-[12rem]" value={placeId} onChange={(e) => setP({ place: e.target.value, from: null, to: null })}>
              {withData.map((p) => <option key={p.place_id} value={p.place_id}>{p.name}{p.country_iso3 ? ` (${countryLabel(p.country_iso3)})` : ''}</option>)}
            </select></label>
          <label className="block"><span className="label">From</span><input type="date" className="input mt-1" value={from} onChange={(e) => setP({ from: e.target.value })} /></label>
          <label className="block"><span className="label">To</span><input type="date" className="input mt-1" value={to} onChange={(e) => setP({ to: e.target.value })} /></label>
          <button className="btn-ghost" onClick={() => setP({ from: null, to: null })}>Latest full winter</button>
          {place && <span className="ml-auto text-xs text-ink-muted">{[place.has_ground_truth && 'ground monitor', place.has_cams && 'CAMS', place.has_weather && 'ERA5 weather', place.has_fire && 'NASA FIRMS fires'].filter(Boolean).join(' · ')}</span>}
        </div>
        {isLoading && <Spinner />}
        {win.length === 0 && !isLoading && <div className="card p-8 text-center text-sm text-ink-muted">No data in this date range.</div>}
        {win.length > 0 && (
          <div className="space-y-4">
            <div className="card p-4">
              <h2 className="text-sm font-semibold">PM2.5, fine particles</h2>
              <p className="mb-2 text-xs text-ink-muted">Ground monitor (US embassy, AirNow) against the CAMS model. Shaded bands are US EPA air quality classes; dashed lines are the WHO guideline and the Pakistan limit.</p>
              <Chart option={pm} style={{ height: 340 }} />
            </div>
            {(has('blh_mean_m') || has('wind10m_mean_ms')) && (
              <div className="card p-4"><h2 className="text-sm font-semibold">Weather that traps or clears smog</h2>
                <p className="mb-2 text-xs text-ink-muted">A low boundary layer height (BLH) and weak wind keep pollution near the ground. Source: ERA5.</p>
                <Chart option={met} style={{ height: 260 }} /></div>
            )}
            {(has('fire_count_100km') || nw.length > 0) && (
              <div className="card p-4"><h2 className="text-sm font-semibold">Fires nearby and news attention</h2>
                <p className="mb-2 text-xs text-ink-muted">Satellite fire detections within 100 km (NASA FIRMS). Grey bars are raw news mentions of smog{news?.note ? `: ${news.note}` : ''}; they are a weak signal, not an event count.</p>
                <Chart option={fire} style={{ height: 240 }} /></div>
            )}
            <Section title="Data sources" defaultOpen={false}>
              <ul className="space-y-1 text-xs text-ink-muted">{Object.entries(mkSrc).map(([k, v]) => <li key={k}><span className="font-medium text-ink-soft">{k}</span>: {v}</li>)}{!Object.keys(mkSrc).length && <li>Source identifiers are listed in the data folder contract.</li>}</ul>
            </Section>
          </div>
        )}
      </div>
    </div>
  )
}
