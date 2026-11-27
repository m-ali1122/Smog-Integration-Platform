import { useEffect, useState } from 'react'
import { Search, X } from 'lucide-react'
import { useFacets } from '@/api/client'
import type { FacetItem } from '@/api/types'
import { useFilters } from '@/lib/filters'
import { catLabel, countryLabel, dirLabel, sgLabel, title } from '@/lib/format'
import { Section } from './ui'

function Checks({ k, items, label }: { k: string; items?: FacetItem[]; label: (i: FacetItem) => string }) {
  const f = useFilters(); const sel = f.multi(k)
  const list = (items || []).filter((i) => i.count > 0 || sel.includes(i.value))
  if (!list.length) return <div className="text-xs text-ink-faint">No values with data</div>
  return (
    <div className="max-h-52 space-y-0.5 overflow-auto pr-1">
      {list.map((i) => (
        <label key={i.value} className="flex cursor-pointer items-center gap-2 rounded px-1 py-1 text-sm hover:bg-surface-alt">
          <input type="checkbox" className="accent-[#b4531f]" checked={sel.includes(i.value)} onChange={() => f.toggle(k, i.value)} />
          <span className="min-w-0 grow truncate">{label(i)}</span>
          <span className="text-xs tabular-nums text-ink-faint">{i.count}</span>
        </label>
      ))}
    </div>
  )
}

export default function FilterSidebar({ showTier = true }: { showTier?: boolean }) {
  const f = useFilters()
  const { data } = useFacets(f.api())
  const yMin = data?.year.min ?? 1990, yMax = data?.year.max ?? 2025
  const [yf, setYf] = useState(Number(f.get('year_from')) || yMin)
  const [yt, setYt] = useState(Number(f.get('year_to')) || yMax)
  const [mp, setMp] = useState(Number(f.get('min_papers')) || 0)
  const [q, setQ] = useState(f.get('q'))
  useEffect(() => { setYf(Number(f.get('year_from')) || yMin); setYt(Number(f.get('year_to')) || yMax) }, [f.get('year_from'), f.get('year_to'), yMin, yMax]) // eslint-disable-line
  useEffect(() => setMp(Number(f.get('min_papers')) || 0), [f.get('min_papers')]) // eslint-disable-line
  useEffect(() => setQ(f.get('q')), [f.get('q')]) // eslint-disable-line
  useEffect(() => { const t = setTimeout(() => { if (q !== f.get('q')) f.set({ q: q || null }) }, 350); return () => clearTimeout(t) }, [q]) // eslint-disable-line
  const commitYears = (a: number, b: number) => f.set({ year_from: a > yMin ? String(a) : null, year_to: b < yMax ? String(b) : null })

  return (
    <div className="px-4 pb-6">
      <div className="flex items-center justify-between py-3">
        <span className="text-sm font-semibold">Filters</span>
        {f.active > 0 && <button className="flex items-center gap-1 text-xs text-accent hover:underline" onClick={f.clear}><X size={12} />Clear {f.active}</button>}
      </div>
      <div className="relative">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint" />
        <input className="input !pl-8" placeholder="Search concepts or quotes" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <label className="mt-3 flex cursor-pointer items-center gap-2 text-sm">
        <input type="checkbox" className="accent-[#b4531f]" checked={f.get('own_only') === 'true'} onChange={(e) => f.set({ own_only: e.target.checked ? 'true' : null })} />
        Only the paper&apos;s own findings
      </label>
      <Section title="Direction"><Checks k="direction" items={data?.direction} label={(i) => dirLabel(i.value)} /></Section>
      <Section title="Category"><Checks k="category" items={data?.category} label={(i) => catLabel(i.value)} /></Section>
      <Section title="Data source group" defaultOpen={false}><Checks k="source_group" items={data?.source_group} label={(i) => sgLabel(i.value, i.label)} /></Section>
      <Section title="Study design" defaultOpen={false}><Checks k="study_design" items={data?.study_design} label={(i) => title(i.label || i.value)} /></Section>
      <Section title="Country" defaultOpen={false}><Checks k="country" items={data?.country} label={(i) => countryLabel(i.value) || i.label} /></Section>
      {showTier && <Section title="Evidence tier" defaultOpen={false}><Checks k="tier" items={data?.tier} label={(i) => (i.value === 'rule' ? 'Rule (2+ independent papers)' : i.value === 'candidate' ? 'Candidate (single source)' : title(i.value))} /></Section>}
      <Section title="Publication year" right={<span className="text-xs normal-case tracking-normal text-ink-muted">{yf} - {yt}</span>}>
        <div className="space-y-1">
          <input type="range" className="w-full accent-[#b4531f]" min={yMin} max={yMax} value={yf} aria-label="From year" onChange={(e) => setYf(Math.min(+e.target.value, yt))} onPointerUp={() => commitYears(yf, yt)} onKeyUp={() => commitYears(yf, yt)} />
          <input type="range" className="w-full accent-[#b4531f]" min={yMin} max={yMax} value={yt} aria-label="To year" onChange={(e) => setYt(Math.max(+e.target.value, yf))} onPointerUp={() => commitYears(yf, yt)} onKeyUp={() => commitYears(yf, yt)} />
        </div>
      </Section>
      <Section title="Minimum independent papers" right={<span className="text-xs normal-case tracking-normal text-ink-muted">{mp || 'any'}</span>}>
        <input type="range" className="w-full accent-[#b4531f]" min={0} max={8} value={mp} aria-label="Minimum papers" onChange={(e) => setMp(+e.target.value)} onPointerUp={() => f.set({ min_papers: mp ? String(mp) : null })} onKeyUp={() => f.set({ min_papers: mp ? String(mp) : null })} />
      </Section>
    </div>
  )
}
