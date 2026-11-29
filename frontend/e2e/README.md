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
