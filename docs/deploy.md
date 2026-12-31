# Deploying RigCraft

RigCraft runs on three free plans:

| Piece | Host | Notes |
| --- | --- | --- |
| Database | Supabase (free) | Postgres, 500 MB. Paused after a week with little activity; the keep-alive workflow prevents that. |
| API | Render (free web service) | Sleeps after 15 idle minutes and takes about a minute to wake. Configured by `render.yaml`. |
| Frontend | Cloudflare Pages (free) | Static build of `frontend/`. Serves `index.html` for every route, so links like `/b/abc123` work. |

Put the database and API in the same region (Singapore), so each query doesn't cross a sea.
Check each host's free plan before you start; free tiers change. These were checked on 2026-12-31.

## 1. Database: Supabase

1. Create a project at supabase.com. Region: **Southeast Asia (Singapore)**. Save the database password somewhere safe; the dashboard won't show it again.
2. Open the project, click **Connect**, and choose **Session pooler**. Render can only reach Supabase over IPv4, and the session pooler is the IPv4 route on the free plan. Don't use the direct connection (IPv6) or the transaction pooler (port 6543).
3. Copy the string. It looks like `postgresql://postgres.<ref>:[YOUR-DATABASE-PASSWORD]@<pooler-host>:5432/postgres`. Put your password in, percent-encoding any `&`, `#`, `?`, `@`, `/` or space in it. This is your `DATABASE_URL`. Treat it as a secret: never commit it.

You don't need to create any tables. The API runs the migrations and loads the catalog each time it starts.

## 2. API: Render

1. Sign in to render.com with GitHub and give it access to the RigCraft repo.
2. **New > Blueprint**, pick the repo. Render reads `render.yaml` and proposes the `rigcraft-api` service on the free plan.
3. Fill in the two values it asks for:
   - `DATABASE_URL`: the Supabase string from step 1.
   - `CORS_ORIGINS`: `["http://localhost:5173"]` for now. You'll add the frontend's address in step 4.
4. Deploy. The log should show the migrations, then `Seeded 102 parts`, then Uvicorn starting.
5. Check it: `https://<your-service>.onrender.com/health` should say `{"status":"ok",...}`, and `/parts` should list the catalog.

Render deploys `main` only after CI passes on it (`autoDeployTrigger: checksPass`), and only when something under `backend/` changed.

## 3. Frontend: Cloudflare Pages

1. In the Cloudflare dashboard: **Workers & Pages > Create > Pages > Connect to Git**, and pick the repo.
2. Build settings:
   - Production branch: `main`
   - Root directory: `frontend`
   - Build command: `npm run build`
   - Build output directory: `dist`
3. Environment variables (Production):
   - `VITE_API_URL`: `https://<your-service>.onrender.com` (no trailing slash)
   - `NODE_VERSION`: `24`, the version CI uses
4. Deploy, and note the address, such as `https://rigcraft.pages.dev`.

`VITE_API_URL` is built into the page, so changing it needs a new deploy (Deployments > Retry deployment).

## 4. Connect them

1. On Render, set `CORS_ORIGINS` to `["https://rigcraft.pages.dev"]` (your address). The API restarts.
2. In GitHub: **Settings > Secrets and variables > Actions > Variables**, add `RIGCRAFT_API_URL` = `https://<your-service>.onrender.com`. Then run **Keep the database awake** once from the Actions tab to check it.
3. Open the Pages address on your phone, build something, save it, and open the share link. That's the plan's "done" test for `feature/deploy`.

## When something's wrong

- **The first request is slow.** The API was asleep; it takes about a minute to wake on the free plan.
- **The page says it can't reach the backend.** Check `VITE_API_URL` on Pages (then redeploy) and `CORS_ORIGINS` on Render. Both must match exactly, including `https://` and no trailing slash.
- **Render log: `password authentication failed`.** The password in `DATABASE_URL` is wrong or not percent-encoded.
- **Render log: `Network is unreachable` or a timeout to `db.<ref>.supabase.co`.** That's the IPv6 direct string; use the session pooler string.
- **Supabase emailed that the project will pause.** Check the keep-alive workflow is running, or open the project in the dashboard.
