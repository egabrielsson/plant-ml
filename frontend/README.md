# Frontend Rules & Workflow

This project uses React 19, Vite, TypeScript, and TanStack tooling. To keep the codebase consistent, follow these rules:

1. **API layer**

   - Place every raw HTTP request inside `src/api/`.
   - Each file should export typed functions that describe request/response shapes.

2. **Hooks layer**

   - For every API function, create a TanStack Query/Mutation hook wrapper inside `src/hooks/`.
   - Keep the hook-specific types (input/output) colocated in the same file.

3. **Forms & validation**

   - Use Zod schemas for input validation together with TanStack Form controllers.
   - Define the schema near the form component or in a shared validation module if reused.

4. **Routing**

   - All routing is managed with TanStack Router.
   - Define routes and loaders in `src/screens/` (or the route-specific folder) and keep navigation centralized.

5. **Components/screens**

   - UI-only components live in `src/components/`.
   - Page-level views live in `src/screens/`

Adhering to these boundaries keeps the architecture predictable and makes testing easier.

## Scripts

| Command       | Description                          |
| ------------- | ------------------------------------ |
| `npm install` | Install dependencies                 |
| `npm run dev` | Start Vite dev server with HMR       |
| `npm lint`    | Run ESLint                           |
| `npm build`   | Type-check (tsc -b) and build assets |
| `npm preview` | Preview the production build         |

## Running the Project

1. Ensure Node.js 20+ and npm are installed.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm dev
   ```
4. Open the printed localhost URL (default `http://localhost:5173`).
5. For production testing, build and preview:
   ```bash
   npm build
   npm preview
   ```
