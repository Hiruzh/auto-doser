# Auto Doser frontend

Responsive local-device control interface built with React, TypeScript, and Vite.

## Development

Run the FastAPI backend on port 8000, then start Vite:

```sh
npm install
npm run dev
```

The development server proxies `/api` to `http://127.0.0.1:8000`. To use a
different API origin, set `VITE_API_BASE_URL` when starting or building the
frontend. Do not include a trailing slash.

## Verification

```sh
npm run lint
npm run typecheck
npm run test
npm run build
```

The production build is written to `frontend/dist`. When that directory exists,
FastAPI serves the interface and API from the same origin. The repository deploy
script builds the frontend before syncing the application to the device.

Schedule times are currently displayed as UTC because the backend does not yet
expose the configured device timezone.
