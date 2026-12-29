# RigCraft frontend

Vite, React, TypeScript and Tailwind. It talks to the FastAPI backend in `../backend`.

## Run it locally

1. Start the backend (from `backend/`, with its virtualenv):
   `alembic upgrade head`, `python -m app.seed`, then `uvicorn app.main:app --port 8000`
2. In `frontend/`: `npm install` once, then `npm run dev`
3. Open http://localhost:5173 (the port the backend's CORS setting allows)

The API address defaults to http://localhost:8000; to change it, copy `.env.example`
to `.env.local` and edit `VITE_API_URL`.

## Checks

- `npm run lint`: ESLint
- `npm test`: Vitest
- `npm run build`: type-check, then production build into `dist/`

## Layout

- `src/api`: typed API client (`client.ts`), types mirroring the backend schemas
  (`types.ts`) and the `useApi` loading hook
- `src/features/builder`: part pickers, radiator choice, share links, starter builds
- `src/features/diagnostics`: the compatibility report
- `src/features/setup`: PSU and UPS sizing, airflow checklist, workload guide
