import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'

export const MULTI = ['source_group', 'study_design', 'direction', 'country', 'category', 'tier'] as const
export const SINGLE = ['year_from', 'year_to', 'min_papers', 'q', 'own_only'] as const
export const FILTER_KEYS = [...MULTI, ...SINGLE] as string[]

/** Filters live in the URL so every view is shareable. */
export function useFilters() {
  const [sp, setSp] = useSearchParams()
  const get = useCallback((k: string) => sp.get(k) || '', [sp])
  const multi = useCallback((k: string) => (sp.get(k) ? sp.get(k)!.split(',') : []), [sp])
  const set = useCallback((o: Record<string, string | null>) => {
    setSp((prev) => {
      const n = new URLSearchParams(prev)
      Object.entries(o).forEach(([k, v]) => (v === null || v === '' ? n.delete(k) : n.set(k, v)))
      if (!('offset' in o)) n.delete('offset')
      return n
    }, { replace: true })
  }, [setSp])
  const toggle = useCallback((k: string, v: string) => {
    const cur = multi(k); set({ [k]: (cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]).join(',') })
  }, [multi, set])
  const clear = useCallback(() => set(Object.fromEntries(FILTER_KEYS.map((k) => [k, null]))), [set])
  /** query string with just the shared claim filters, plus extras */
  const api = useCallback((extra: Record<string, string | number | undefined> = {}) => {
    const p = new URLSearchParams()
    FILTER_KEYS.forEach((k) => { const v = sp.get(k); if (v) p.set(k, v) })
    Object.entries(extra).forEach(([k, v]) => { if (v !== undefined && v !== '') p.set(k, String(v)) })
    const s = p.toString(); return s ? '?' + s : ''
  }, [sp])
  const active = useMemo(() => FILTER_KEYS.filter((k) => sp.get(k)).length, [sp])
  return { sp, get, multi, set, toggle, clear, api, active }
}
