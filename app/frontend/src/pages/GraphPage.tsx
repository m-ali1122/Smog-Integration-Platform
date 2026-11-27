import { useMemo, useState } from 'react'
import { PanelLeft, PanelRight, Box, Square, X, Crosshair } from 'lucide-react'
import clsx from 'clsx'
import { useGraph } from '@/api/client'
import FilterSidebar from '@/components/FilterSidebar'
import GraphCanvas from '@/components/GraphCanvas'
import Inspector from '@/components/Inspector'
import PaperDrawer from '@/components/PaperDrawer'
import { Spinner } from '@/components/ui'
import { useFilters } from '@/lib/filters'
import { CAT, DIR } from '@/lib/format'

export default function GraphPage() {
  const f = useFilters()
  const mode = (f.get('view') === '3d' ? '3d' : '2d') as '2d' | '3d'
  const focus = f.get('focus'), depth = f.get('depth') === '2' ? 2 : 1, edge = f.get('edge')
  const [paper, setPaper] = useState<string | null>(null)
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [filtersCollapsed, setFiltersCollapsed] = useState(false)
  const gq = f.api({ focus: focus || undefined, depth: focus ? depth : undefined, limit: focus ? 300 : 260 })
  const { data, isLoading } = useGraph(gq)
  const labelOf = useMemo(() => new Map((data?.nodes || []).map((n) => [n.id, n.label])), [data])
  const empty = data && data.edges.length === 0

  return (
    <div className="relative flex h-full min-h-0">
      {/* filter sidebar */}
      <aside className={clsx('z-20 shrink-0 overflow-auto border-r border-line bg-white', 'absolute inset-y-0 left-0 w-[85%] max-w-xs shadow-pop lg:static lg:w-72 lg:shadow-none', filtersOpen ? 'block' : 'hidden', filtersCollapsed ? 'lg:hidden' : 'lg:block')}>
        <FilterSidebar />
      </aside>
      {/* canvas */}
      <section className="relative min-w-0 grow bg-[#fbfcfd]">
        <div className="absolute inset-0"><GraphCanvas data={data || { nodes: [], edges: [] }} mode={mode} selectedEdge={edge} focusNode={focus} onNode={(id) => f.set({ focus: id, edge: null })} onEdge={(id) => f.set({ edge: id })} /></div>
        <div className="pointer-events-none absolute left-3 right-3 top-3 flex flex-wrap items-center gap-2">
          <button className="btn-ghost pointer-events-auto !py-1.5 lg:!hidden" onClick={() => setFiltersOpen(!filtersOpen)}><PanelLeft size={15} />Filters{f.active ? ` (${f.active})` : ''}</button>
          <button className="btn-ghost pointer-events-auto !py-1.5 max-lg:!hidden" onClick={() => setFiltersCollapsed(!filtersCollapsed)} aria-label="Toggle filters"><PanelLeft size={15} />{filtersCollapsed ? 'Show filters' : 'Hide filters'}</button>
          <div className="pointer-events-auto inline-flex overflow-hidden rounded-lg border border-line-strong bg-white text-sm" role="group" aria-label="View mode">
            <button className={clsx('flex items-center gap-1.5 px-3 py-1.5', mode === '2d' ? 'bg-accent-soft text-accent' : 'text-ink-soft')} onClick={() => f.set({ view: null })}><Square size={14} />2D</button>
            <button className={clsx('flex items-center gap-1.5 px-3 py-1.5', mode === '3d' ? 'bg-accent-soft text-accent' : 'text-ink-soft')} onClick={() => f.set({ view: '3d' })}><Box size={14} />3D</button>
          </div>
          {focus && (
            <div className="pointer-events-auto flex items-center gap-1.5 rounded-lg border border-line-strong bg-white py-1 pl-2.5 pr-1 text-sm">
              <Crosshair size={14} className="text-accent" />
              <span className="max-w-[10rem] truncate">{labelOf.get(focus) || focus}</span>
              <span className="mx-1 inline-flex overflow-hidden rounded border border-line text-xs">
                {[1, 2].map((d) => <button key={d} className={clsx('px-2 py-0.5', depth === d ? 'bg-accent-soft text-accent' : 'text-ink-muted')} onClick={() => f.set({ depth: d === 1 ? null : '2' })}>{d} hop{d > 1 ? 's' : ''}</button>)}
              </span>
              <button aria-label="Clear focus" className="rounded p-1 hover:bg-surface-alt" onClick={() => f.set({ focus: null, depth: null })}><X size={14} /></button>
            </div>
          )}
          <span className="grow" />
          {edge && <button className="btn-ghost pointer-events-auto !py-1.5 lg:!hidden" onClick={() => f.set({ edge: null })}><PanelRight size={15} />Close link</button>}
        </div>
        {isLoading && <div className="absolute inset-0 flex items-center justify-center"><Spinner label="Loading graph" /></div>}
        {empty && <div className="absolute inset-0 flex items-center justify-center p-8 text-center text-sm text-ink-muted">No causal links match these filters. Try clearing one.</div>}
        {/* legend */}
        <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap items-end gap-2 text-xs">
          <div className="pointer-events-auto rounded-xl border border-line bg-white/95 p-2.5 shadow-card">
            <div className="flex flex-wrap gap-x-3 gap-y-1">{Object.entries(DIR).map(([k, v]) => <span key={k} className="flex items-center gap-1"><span className="h-0.5 w-4 rounded" style={{ background: v.color }} />{v.label}</span>)}<span className="flex items-center gap-1 text-ink-muted"><span className="w-4 border-t-2 border-dashed border-ink-faint" />Candidate</span></div>
            <div className="mt-1.5 hidden flex-wrap gap-x-3 gap-y-1 sm:flex">{Object.entries(CAT).filter(([k]) => k !== 'chemistry' && k !== 'health_outcome').map(([k, v]) => <span key={k} className="flex items-center gap-1"><span className="h-2 w-2 rounded-full" style={{ background: v.color }} />{v.label}</span>)}</div>
            <div className="mt-1 text-ink-muted">Line thickness = evidence weight. {data ? `${data.nodes.length} concepts, ${data.edges.length} links shown.` : ''}</div>
          </div>
        </div>
      </section>
      {/* inspector */}
      {edge && (
        <aside className="absolute inset-x-0 bottom-0 top-14 z-30 border-l border-line shadow-pop lg:static lg:inset-auto lg:z-auto lg:w-[26rem] lg:shrink-0 lg:shadow-none">
          <Inspector edgeId={edge} onClose={() => f.set({ edge: null })} onPaper={setPaper} onFocus={(id) => f.set({ focus: id, edge: null })} />
        </aside>
      )}
      {paper && <PaperDrawer id={paper} onClose={() => setPaper(null)} />}
    </div>
  )
}
