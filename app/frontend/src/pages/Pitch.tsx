import { useEffect, useMemo, useRef, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, FileText, Quote, Scale, Clock3 } from 'lucide-react'
import { pickPaths, useEdge, useChain, useGraph, usePlaces, useSeries, useStandards, useStats } from '@/api/client'
import HeroGraph from '@/components/HeroGraph'
import { Logo } from '@/components/Shell'
import { Chart } from '@/lib/echarts'
import { stdInfo } from '@/lib/standards'
import { defaultSeason, pm25Chart } from '@/pages/DataPage'
import { dirColor, DIR, n0, n2 } from '@/lib/format'

function Reveal({ children, className = '' }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current!
    if (typeof IntersectionObserver === 'undefined') { el.classList.add('in'); return }
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { el.classList.add('in'); io.disconnect() } }), { threshold: 0.12 })
    io.observe(el); return () => io.disconnect()
  }, [])
  return <div ref={ref} className={`reveal ${className}`}>{children}</div>
}
const Wrap = ({ children, className = '' }: { children: ReactNode; className?: string }) => <div className={`mx-auto w-full max-w-5xl px-5 sm:px-8 ${className}`}>{children}</div>
const Kicker = ({ children }: { children: ReactNode }) => <div className="mb-3 text-xs font-semibold uppercase tracking-[0.18em] text-accent">{children}</div>

export default function Pitch() {
  const nav = useNavigate()
  const { data: stats } = useStats()
  const { data: rule } = useGraph('?tier=rule&limit=220')
  const { data: all } = useGraph('?limit=200')
  const hero = rule && rule.edges.length >= 12 ? rule : all
  const { data: places } = usePlaces()
  const { data: std } = useStandards()
  const lahore = places?.find((p) => p.name === 'Lahore')
  const { data: series } = useSeries(`?place_id=${encodeURIComponent(lahore?.place_id || '')}`, !!lahore)
  const { data: chainRaw } = useChain()
  const paths = useMemo(() => pickPaths(chainRaw), [chainRaw])
  const info = stdInfo(std)

  const win = useMemo(() => {
    const rows = series?.rows || []
    const [a, b] = defaultSeason(rows)
    return rows.filter((r) => r.date >= a && r.date <= b)
  }, [series])
  const peak = useMemo(() => win.reduce((m, r) => Math.max(m, r.pm25_ground ?? 0), 0), [win])
  const opt = useMemo(() => ({ ...pm25Chart(win, info, { compact: true }), xAxis: { type: 'time', axisLabel: { color: '#66727f' } } }), [win, info])
  const season = win.length ? `${win[0].date.slice(0, 4)}-${win[win.length - 1].date.slice(2, 4)}` : ''

  const tiles: [string, number | undefined, string][] = [
    ['Peer-reviewed papers', stats?.papers, 'read and cited page by page'],
    ['Verbatim claims', stats?.claims, 'each with a quote and a page'],
    ['Weighted causal links', stats?.edges, `${n0(stats?.rule_edges)} backed by 2+ independent papers`],
    ['Concepts', stats?.concepts, 'mapped to open ontologies'],
    ['Places with real data', stats?.places, 'PM2.5, weather, CAMS and fires'],
    ['PDF pages cited', stats?.pdf_pages_cited, 'every one can be opened'],
  ]

  return (
    <div className="bg-white text-ink">
      {/* HERO */}
      <section className="dark-hero relative flex min-h-[100svh] flex-col overflow-hidden text-white">
        <div className="pointer-events-none absolute inset-y-0 right-0 left-0 opacity-90 lg:left-[32%]">{hero && <HeroGraph data={hero} />}</div>
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-haze/60 via-haze/10 to-haze/90" />
        <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
          <Logo dark />
          <Link to="/app/graph" className="text-sm text-white/80 hover:text-white">Enter the platform</Link>
        </header>
        <div className="relative z-10 mx-auto flex w-full max-w-6xl grow flex-col justify-center px-5 pb-24 sm:px-8">
          <div className="max-w-2xl">
            <div className="mb-4 text-xs font-semibold uppercase tracking-[0.2em] text-[#e8b494]">Smog-KG</div>
            <h1 className="text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl">What drives smog,<br />with a receipt for every link.</h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-white/75 sm:text-lg">
              A causal, weighted knowledge graph built from {stats ? n0(stats.papers) : 'hundreds of'} peer-reviewed papers. Every link carries the exact quote and PDF page it came from, and is checked against real air-quality data.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button onClick={() => nav('/app/graph')} className="btn-primary !px-6 !py-3 !text-base">Enter the platform<ArrowRight size={18} /></button>
              <a href="#problem" className="px-3 py-3 text-sm text-white/70 hover:text-white">See why it matters</a>
            </div>
          </div>
        </div>
        <div className="pointer-events-none absolute inset-x-0 bottom-5 z-10 text-center text-xs tracking-widest text-white/40">SCROLL</div>
      </section>

      {/* PROBLEM */}
      <section id="problem" className="py-24 sm:py-32">
        <Wrap>
          <Reveal>
            <Kicker>The problem</Kicker>
            <h2 className="max-w-2xl text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
              {peak ? <>Every winter, Lahore&apos;s air reaches {Math.round(peak)} µg/m³.</> : <>Every winter, Lahore disappears into smog.</>}
            </h2>
            <p className="mt-4 max-w-2xl text-lg leading-relaxed text-ink-soft">
              {peak && info.who ? <>That is about {Math.round(peak / info.who)} times the WHO 24-hour guideline of {info.who} µg/m³ (ground monitor at the US consulate, {season}). </> : null}
              Crop burning, a collapsing boundary layer, still air and traffic stack up, and nobody can say which will matter next week.
            </p>
          </Reveal>
          <Reveal className="mt-10"><div className="rounded-2xl border border-line bg-white p-3 shadow-card sm:p-5">
            {win.length ? <Chart option={opt} style={{ height: 340 }} /> : <div className="flex h-[340px] items-center justify-center text-sm text-ink-muted">Loading Lahore data…</div>}
            <p className="px-2 pb-1 text-xs text-ink-muted">Daily PM2.5 in Lahore, October to January. Dashed lines: WHO 24-hour guideline and the Pakistan national limit (NEQS).</p>
          </div></Reveal>
        </Wrap>
      </section>

      {/* HOW IT WORKS */}
      <section className="bg-surface-alt py-24 sm:py-32">
        <Wrap>
          <Reveal><Kicker>How it works</Kicker><h2 className="max-w-2xl text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">From papers to a graph you can audit.</h2></Reveal>
          <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { i: FileText, t: 'Papers', d: 'Open-access, peer-reviewed research on what drives smog, from many countries.' },
              { i: Quote, t: 'Verbatim claims', d: 'Each finding is stored with its exact sentence and PDF page. Nothing paraphrased.' },
              { i: Scale, t: 'Weighted causal links', d: 'Links are weighted by how many independent papers agree, their venue, design and region.' },
              { i: Clock3, t: 'Forecasts', d: 'Smog chance and intensity at 3-5, 7-10 and 10-15 days ahead.', next: true },
            ].map((s, i) => (
              <Reveal key={s.t}><div className={`h-full rounded-2xl border p-5 ${s.next ? 'border-dashed border-line-strong bg-transparent' : 'border-line bg-white shadow-card'}`}>
                <div className="mb-4 flex items-center justify-between"><span className="flex h-9 w-9 items-center justify-center rounded-full bg-accent-soft text-accent"><s.i size={18} /></span><span className="text-xs text-ink-faint">0{i + 1}</span></div>
                <h3 className="font-semibold">{s.t}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">{s.d}</p>
                {s.next && <div className="mt-3 flex flex-wrap items-center gap-1.5"><span className="rounded-full bg-ink px-2 py-0.5 text-xs text-white">Next phase</span>{['3-5 days', '7-10 days', '10-15 days'].map((h) => <span key={h} className="chip">{h}</span>)}</div>}
              </div></Reveal>
            ))}
          </div>
        </Wrap>
      </section>

      {/* STATS */}
      <section className="py-24 sm:py-32">
        <Wrap>
          <Reveal><Kicker>The evidence base</Kicker><h2 className="max-w-2xl text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">Counted, not claimed.</h2></Reveal>
          <div className="mt-12 grid grid-cols-2 gap-4 lg:grid-cols-3">
            {tiles.map(([l, v, s]) => (
              <Reveal key={l}><div className="h-full rounded-2xl border border-line bg-white p-5 shadow-card">
                <div className="text-3xl font-semibold tabular-nums tracking-tight sm:text-4xl">{v == null ? <span className="text-ink-faint">...</span> : n0(v)}</div>
                <div className="mt-1 text-sm font-medium">{l}</div><div className="mt-0.5 text-xs text-ink-muted">{s}</div>
              </div></Reveal>
            ))}
          </div>
          {stats && <Reveal><p className="mt-6 text-sm text-ink-muted">Covering {n0(stats.countries)} countries, publications from {stats.year_min} to {stats.year_max}.</p></Reveal>}
        </Wrap>
      </section>

      {/* RECEIPT */}
      <section className="bg-surface-alt py-24 sm:py-32">
        <Wrap>
          <Reveal><Kicker>Every link has a receipt</Kicker><h2 className="max-w-2xl text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">One of the strongest chains in the graph.</h2>
            <p className="mt-3 max-w-2xl text-ink-soft">Click any step to open it in the explorer, with all its supporting papers.</p></Reveal>
          <div className="mt-10 space-y-8">
            {paths.length === 0 && <div className="rounded-2xl border border-line bg-white p-6 text-sm text-ink-muted">Loading chains…</div>}
            {paths.map((p, pi) => (
              <Reveal key={pi}>
                <div className="mb-2 text-xs text-ink-muted">{p.nodes.map((n) => n.label).join(' → ')}</div>
                <div className="space-y-3">{p.edges.map((e) => <Hop key={e.id} e={e} labels={new Map(p.nodes.map((n) => [n.id, n.label]))} onOpen={() => nav(`/app/graph?edge=${encodeURIComponent(e.id)}`)} />)}</div>
              </Reveal>
            ))}
          </div>
        </Wrap>
      </section>

      {/* SOURCES */}
      <section className="py-24 sm:py-32">
        <Wrap>
          <Reveal><Kicker>Sources and credits</Kicker><h2 className="max-w-2xl text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">Built on open standards and real data.</h2></Reveal>
          <div className="mt-10 grid gap-6 sm:grid-cols-2">
            <Reveal><div><h3 className="label mb-3">Ontologies</h3><div className="flex flex-wrap gap-2">
              {['ENVO environment', 'ChEBI chemicals', 'CF standard names', 'RO relations', 'ECO evidence', 'SOSA/SSN observations', 'PROV provenance'].map((s) => <span key={s} className="chip !px-3 !py-1 !text-sm">{s}</span>)}</div></div></Reveal>
            <Reveal><div><h3 className="label mb-3">Data</h3><div className="flex flex-wrap gap-2">
              {['OpenAlex papers', 'Open-Meteo / ERA5 weather', 'CAMS air-quality model', 'US State Dept AirNow', 'NASA FIRMS fires'].map((s) => <span key={s} className="chip !px-3 !py-1 !text-sm">{s}</span>)}</div></div></Reveal>
          </div>
          <Reveal><p className="mt-8 max-w-2xl text-sm leading-relaxed text-ink-muted">Literature links are evidence-weighted, not proven causal. Papers are open-access copies only; many Pakistan papers sit behind paywalls and are not yet included.</p></Reveal>
        </Wrap>
      </section>

      {/* CTA */}
      <section className="dark-hero py-24 text-center text-white">
        <Wrap><Reveal>
          <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">See the evidence for yourself.</h2>
          <p className="mx-auto mt-3 max-w-md text-white/70">Filter the graph, open the quote, read the page.</p>
          <button onClick={() => nav('/app/graph')} className="btn-primary mt-8 !px-6 !py-3 !text-base">Enter the platform<ArrowRight size={18} /></button>
        </Reveal></Wrap>
      </section>
    </div>
  )
}

function Hop({ e, labels, onOpen }: { e: { id: string; source: string; target: string; direction: string; weight: number; n_support: number }; labels: Map<string, string>; onOpen: () => void }) {
  const { data } = useEdge(e.id)
  const claim = data?.claims.find((c) => c.is_own_finding && c.quote && c.paper_title) || data?.claims.find((c) => c.quote)
  return (
    <button onClick={onOpen} className="block w-full rounded-2xl border border-line bg-white p-5 text-left shadow-card transition-shadow hover:shadow-pop">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-lg font-semibold">
        <span>{labels.get(e.source) || e.source}</span>
        <span className="rounded-full px-2.5 py-0.5 text-xs font-medium" style={{ background: dirColor(e.direction) + '18', color: dirColor(e.direction) }}>{DIR[e.direction]?.verb || 'is linked to'}</span>
        <span>{labels.get(e.target) || e.target}</span>
        <span className="ml-auto text-xs font-normal text-ink-muted">weight {n2(e.weight)} · {e.n_support} independent papers</span>
      </div>
      {claim && <blockquote className="mt-3 border-l-2 border-accent-ring pl-4 text-[15px] italic leading-relaxed text-ink-soft">“{claim.quote}”</blockquote>}
      <div className="mt-3 flex items-center justify-between gap-3 text-xs text-ink-muted"><span>{claim ? [claim.paper_title, claim.venue_name, claim.year].filter(Boolean).join(' · ') + (claim.page ? ` · page ${claim.page}` : '') : 'Loading the supporting quote…'}</span><span className="flex shrink-0 items-center gap-1 font-medium text-accent">Open in explorer<ArrowRight size={12} /></span></div>
    </button>
  )
}
