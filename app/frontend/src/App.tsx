import { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { ensureProbed, onBackendUp } from '@/api/client'
import Shell from '@/components/Shell'
import Pitch from '@/pages/Pitch'
import GraphPage from '@/pages/GraphPage'
import EvidencePage from '@/pages/EvidencePage'
import PapersPage from '@/pages/PapersPage'
import DataPage from '@/pages/DataPage'
import QueryPage from '@/pages/QueryPage'
import AboutPage from '@/pages/AboutPage'

export default function App() {
  const qc = useQueryClient()
  useEffect(() => { ensureProbed(); return onBackendUp(() => qc.invalidateQueries()) }, [qc])
  return (
    <Routes>
      <Route path="/" element={<Pitch />} />
      <Route path="/app" element={<Shell />}>
        <Route index element={<Navigate to="graph" replace />} />
        <Route path="graph" element={<GraphPage />} />
        <Route path="evidence" element={<EvidencePage />} />
        <Route path="papers" element={<PapersPage />} />
        <Route path="data" element={<DataPage />} />
        <Route path="query" element={<QueryPage />} />
        <Route path="about" element={<AboutPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
