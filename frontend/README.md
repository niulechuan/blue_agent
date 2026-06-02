# BlueAgent Frontend

Vue 3 + Vite frontend for BlueAgent.

## Local Development

```bash
npm install
npm run dev -- --host 0.0.0.0
```

By default the app calls:

```text
http://localhost:8000/api
```

Override it with `VITE_API_BASE`:

```bash
VITE_API_BASE=/api npm run build
```

## Docker

Build the frontend image from the repository root:

```bash
make build-frontend
```

When started through `docker-compose.yml`, nginx serves the built assets and proxies `/api` to the backend service.
