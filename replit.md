# Workspace

## Overview

pnpm workspace monorepo using TypeScript. Each package manages its own dependencies.

## Stack

- **Monorepo tool**: pnpm workspaces
- **Node.js version**: 24
- **Package manager**: pnpm
- **TypeScript version**: 5.9
- **API framework**: Express 5
- **Database**: PostgreSQL + Drizzle ORM
- **Validation**: Zod (`zod/v4`), `drizzle-zod`
- **API codegen**: Orval (from OpenAPI spec)
- **Build**: esbuild (CJS bundle)
- **Auth**: JWT (jsonwebtoken + bcryptjs)

## Artifacts

### `artifacts/edu-analytics` — Educational Analytics System
React + Vite frontend for an educational analytics platform with:
- Login and Signup pages (email/password/role)
- JWT-based authentication stored in localStorage
- Student, Lecturer, and Admin dashboards
- CSV data upload → risk prediction via API
- Demo mode with synthetic data (no API required)
- Charts powered by Recharts

### `artifacts/api-server` — Express API Server
Backend API with:
- `POST /api/auth/register` — create a new user (email, password, role)
- `POST /api/auth/login` — returns JWT token + role + email
- `GET /api/auth/me` — get current user info (requires Bearer token)
- `POST /api/analytics/predict` — predict student risk levels from grades + attendance
- `POST /api/analytics/recommend` — get recommendations for students by risk level

## Structure

```text
artifacts-monorepo/
├── artifacts/
│   ├── edu-analytics/      # React + Vite frontend
│   └── api-server/         # Express API server
├── lib/
│   ├── api-spec/           # OpenAPI spec + Orval codegen config
│   ├── api-client-react/   # Generated React Query hooks
│   ├── api-zod/            # Generated Zod schemas from OpenAPI
│   └── db/                 # Drizzle ORM schema + DB connection
├── scripts/
├── pnpm-workspace.yaml
├── tsconfig.base.json
├── tsconfig.json
└── package.json
```

## Database Schema

- `users` table: `id`, `email`, `password_hash`, `role` (student/lecturer/admin)

## TypeScript & Composite Projects

Every package extends `tsconfig.base.json` which sets `composite: true`. The root `tsconfig.json` lists all packages as project references.

- **Always typecheck from the root** — run `pnpm run typecheck`
- **`emitDeclarationOnly`** — only `.d.ts` files during typecheck

## Root Scripts

- `pnpm run build` — runs `typecheck` first, then recursively runs `build`
- `pnpm run typecheck` — runs `tsc --build --emitDeclarationOnly`

## Auth Flow

JWT tokens are issued on login and must be sent as `Authorization: Bearer <token>` on protected routes. The secret key defaults to `your-jwt-secret-change-in-production` — set `JWT_SECRET` env var in production.

## Codegen

Run: `pnpm --filter @workspace/api-spec run codegen`

Outputs to:
1. `lib/api-client-react/src/generated/` — React Query hooks
2. `lib/api-zod/src/generated/` — Zod schemas
