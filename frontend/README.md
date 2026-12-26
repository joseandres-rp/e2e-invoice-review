# Invoice Review frontend

A React app that uploads one document to the API and shows a short summary of the result.

```bash
pnpm install --frozen-lockfile
cp .env.example .env
pnpm run dev
```

The backend must be running at the address in `VITE_API_BASE_URL`. Open `http://localhost:5173`; the API accepts requests from that address only.

Add a shadcn/ui component with `pnpm dlx shadcn@latest add <name>`. Check which packages it adds first.
