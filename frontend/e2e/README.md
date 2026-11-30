# Browser check

`preview.spec.ts` is skipped by default so CI does not need Playwright browsers.

```bash
cd frontend
pnpm add -D @playwright/test
pnpm exec playwright install chromium
# API: DEV_PREVIEW=true, APP_ENV=development, no SUPABASE_URL
# App: VITE_DEV_PREVIEW=true pnpm dev
pnpm exec playwright test --grep signup
```

Remove `test.skip(true, ...)` in `preview.spec.ts` before that run.

## Guest preview (`guest.spec.ts`)

Plays the no-sign-up flow against a real local stack: landing, Try it free,
one full preview lesson, the locked-lesson sign-up modal, then sign-in as a
throwaway confirmed user (created and deleted through the Supabase admin API)
and checks the guest progress moved onto the account.

```bash
# backend (another shell): SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... CORS_ORIGINS=http://localhost:5173 uvicorn app.main:app --port 8000
# frontend (another shell): VITE_SUPABASE_URL=... VITE_SUPABASE_ANON_KEY=... VITE_API_BASE_URL=http://localhost:8000 pnpm dev
pnpm add -D @playwright/test && pnpm exec playwright install chromium
E2E_SUPABASE_URL=... E2E_SERVICE_ROLE_KEY=... E2E_API_URL=http://localhost:8000 pnpm exec playwright test e2e/guest.spec.ts
```

The service-role key is only used by the test runner on your machine; it never goes into the frontend build.
