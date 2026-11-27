import { useQuery } from '@tanstack/react-query'
import { mockGet, mockSparql } from './mock'
import type * as T from './types'

// Mock layer is switched on only while /api/health does not answer; it switches off automatically.
let useMock = true
let probed: Promise<void> | null = null
const listeners = new Set<() => void>()
async function probe() {
  try {
    const r = await fetch('/api/health', { signal: AbortSignal.timeout(2500) })
    const ct = r.headers.get('content-type') || ''
    const ok = r.ok && ct.includes('json') && (await r.json()).ok
    if (ok && useMock) { useMock = false; listeners.forEach((f) => f()) }
    if (!ok) useMock = true
  } catch { useMock = true }
}
export function ensureProbed() {
  if (!probed) {
    probed = probe()
    setInterval(() => { if (useMock) probe() }, 8000)
  }
  return probed
}
export function onBackendUp(f: () => void) { listeners.add(f); return () => { listeners.delete(f) } }

export async function apiGet<R = any>(path: string): Promise<R> {
  await ensureProbed()
  if (useMock) return mockGet(path)
  const r = await fetch(path)
  if (!r.ok) throw new Error(`${r.status} ${path}`)
  return r.json()
}
export async function sparql(query: string): Promise<T.SparqlResult> {
  await ensureProbed()
  if (useMock) return mockSparql()
  const r = await fetch('/api/sparql', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query }) })
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(j.detail || j.error || `${r.status}`)
  return j
}

export function qs(o: Record<string, string | number | boolean | undefined | null>) {
  const p = new URLSearchParams()
  Object.entries(o).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '' && v !== false) p.set(k, String(v)) })
  const s = p.toString(); return s ? '?' + s : ''
}

const q = <R,>(key: unknown[], path: string, enabled = true) => useQuery<R>({ queryKey: [...key, path], queryFn: () => apiGet<R>(path), enabled })
export const useStats = () => q<T.Stats>(['stats'], '/api/stats')
export const useFacets = (f: string) => q<T.Facets>(['facets'], '/api/facets' + f)
export const useGraph = (s: string) => q<T.GraphData>(['graph'], '/api/graph' + s)
export const useEdge = (id: string | null) => q<T.EdgeDetail>(['edge'], '/api/edge/' + encodeURIComponent(id || ''), !!id)
export const useClaims = (s: string) => q<T.ClaimsPage>(['claims'], '/api/claims' + s)
export const usePapers = (s: string) => q<{ total: number; items: T.Paper[] }>(['papers'], '/api/papers' + s)
export const usePaper = (id: string | null) => q<T.PaperDetail>(['paper'], '/api/paper/' + encodeURIComponent(id || ''), !!id)
export const usePlaces = () => q<T.Place[]>(['places'], '/api/places')
export const useSeries = (s: string, on = true) => q<T.Series>(['series'], '/api/series' + s, on)
export const useStandards = () => q<T.StandardRow[]>(['standards'], '/api/standards')
export const useNews = (s: string) => q<T.NewsMentions>(['news'], '/api/news/smog-mentions' + s)
export const useChain = () => q<any>(['chain'], '/api/sample-chain')

export interface ChainPath { score: number; nodes: { id: string; label: string }[]; edges: { id: string; source: string; target: string; direction: string; weight: number; tier: string; n_support: number }[] }
/** Strongest rule-tier paths first (score = product of weights as returned by the API). */
export function pickPaths(raw: any, max = 3): ChainPath[] {
  const paths: ChainPath[] = Array.isArray(raw) ? raw : raw?.paths || []
  return paths.filter((p) => p.edges?.length && p.edges.every((e) => e.tier === 'rule')).sort((a, b) => b.score - a.score).slice(0, max)
}
