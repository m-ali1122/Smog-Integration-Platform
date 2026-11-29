# app-frontend progress
- [x] Vite5/React18/TS/Tailwind3 scaffold in app/frontend; mock layer (src/api/mock.ts + mockData.json from gen-mock.py), auto-off when /api/health answers
- [x] Pages: / pitch (3D hero), /app/graph (2D/3D, filters in URL, inspector), evidence, papers, data, query, about
- [x] npm run build passes (tsc clean)
- [x] Screenshots (real backend on 8810) in app/frontend/screenshots (1440 and 390, shoot.mjs)
- Gaps: JS bundle is ~2.7 MB (single chunk); query page not exercised against real /api/sparql; 3D graph labels are hover-only; r3f/drei not used (3d-force-graph + three 0.187 instead).
