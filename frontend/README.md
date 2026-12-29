# Invoice Review frontend

A React app where a finance administrator uploads an invoice or receipt, follows its processing live, corrects the values, and approves or rejects it. It also shows the history and drafts a correction email for the supplier.

```bash
pnpm install --frozen-lockfile
cp .env.example .env
pnpm run dev
```

The backend must be running at the address in `VITE_API_BASE_URL`. Open `http://localhost:5173`; the API accepts requests from that address only.

The public welcome page is at `http://localhost:5173/welcome.html`. It explains the app and links to the sign-in, and doesn't need the backend. `pnpm run build:welcome` builds it on its own, into `dist-welcome/`; the normal build leaves it out.

| Where | What |
| --- | --- |
| `src/App.tsx` | The workflow: upload, process, review, and history |
| `src/components/WelcomePage.tsx` | The public welcome page |
| `src/components/` | One file per part of the screen |
| `src/components/ui/` | shadcn/ui building blocks |
| `src/lib/samples.ts` | The three samples on the upload screen |
| `src/lib/api.ts` | Every call to the backend |
| `src/lib/types.ts` | The data the backend returns |

Add a shadcn/ui component with `pnpm dlx shadcn@latest add <name>`. Check which packages it adds first.
