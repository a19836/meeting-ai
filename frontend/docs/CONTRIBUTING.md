# Contributing to Meeting AI — Frontend

Thank you for your interest in contributing to the Meeting AI frontend! We welcome contributions from the community.

## Getting Started

1. **Fork the repository** on GitHub

2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/a19836/meeting-ai.git
   cd meeting-ai/frontend
   ```

3. **Install Node.js 20 LTS** (see `docs/LINUX_SETUP.md` for full Ubuntu setup):
   ```bash
   node --version   # should be v20.x.x
   npm --version
   ```

4. **Install dependencies**:
   ```bash
   npm install
   ```

5. **Configure the environment**:
   ```bash
   cp .env.example .env
   # Edit VITE_API_BASE_URL if your backend runs on a different host/port
   ```

6. **Start the development server**:
   ```bash
   npm run dev
   ```
   Open `http://127.0.0.1:5173`. You need the backend running — see `backend/docs/LINUX_SETUP.md`.

---

## Project Structure

```text
frontend/
├── src/
│   ├── main.tsx               # React entry point
│   ├── App.tsx                # Root component — state, routing, API wiring
│   ├── styles.css             # Global styles
│   ├── controllers/           # React hooks (data fetching + side effects)
│   │   ├── useLiveEvents.ts   # SSE live event stream hook
│   │   ├── useMaintenance.ts  # Maintenance actions hook (scripts, tests, sessions)
│   │   └── useRecording.ts    # Recording start/stop/status hook
│   ├── models/                # Shared types and HTTP transport
│   │   ├── audio.ts           # Audio device types
│   │   ├── http.ts            # Base URL, fetch wrapper, error normalisation
│   │   ├── maintenance.ts     # Maintenance API types
│   │   └── recording.ts       # Recording session types
│   └── views/                 # React UI components (one per feature area)
│       ├── TopBar.tsx         # Header, backend URL input, health status
│       ├── Sidebar.tsx        # Navigation sidebar
│       ├── DashboardSection.tsx
│       ├── RecordingSection.tsx
│       ├── LanguageSection.tsx
│       ├── LiveEventsSection.tsx
│       ├── AudioDevicesSection.tsx
│       ├── MaintenanceSection.tsx
│       ├── SessionsSection.tsx
│       ├── ScriptResultViewer.tsx
│       └── BackendBanner.tsx
├── tests/
│   ├── setup.ts               # Vitest global setup (jest-dom matchers)
│   ├── unit/                  # Vitest unit + component tests
│   │   ├── format.test.ts
│   │   ├── http.test.ts
│   │   ├── AudioDevicesSection.test.tsx
│   │   ├── BackendBanner.test.tsx
│   │   ├── DashboardSection.test.tsx
│   │   ├── LanguageSection.test.tsx
│   │   ├── ScriptResultViewer.test.tsx
│   │   └── Sidebar.test.tsx
│   └── e2e/                   # Playwright end-to-end tests
│       ├── navigation.spec.ts
│       ├── dashboard.spec.ts
│       └── backend_url.spec.ts
├── docs/                      # Frontend documentation
├── public/                    # Static assets
├── index.html                 # HTML entry point
├── vite.config.ts             # Vite + Vitest configuration
├── playwright.config.ts       # Playwright E2E configuration
├── tsconfig.json              # TypeScript configuration
├── nginx.conf                 # nginx config used in Docker
├── Dockerfile                 # Multi-stage Docker build
├── package.json
└── .env.example
```

---

## Development Workflow

### Code Style

We use TypeScript strict mode. Keep code consistent with the existing patterns:

- **Components**: functional components with typed props interfaces
- **Hooks**: one hook per feature area in `controllers/`, returning plain objects
- **Models**: shared types and API transport in `models/`
- **Imports**: no barrel files — import directly from the source file

Recommended VS Code extensions: **ESLint**, **Prettier**, **TypeScript Hero**.

Check for TypeScript errors before committing:

```bash
npm run typecheck
```

### Running the dev server

```bash
npm run dev
# Hot-module reloading is enabled — changes appear instantly in the browser
```

### Building for production

```bash
npm run build       # outputs to dist/
npm run preview     # serve dist/ locally to test the production build
```

### Running the tests

#### Unit & component tests (Vitest)

Tests live in `tests/unit/`. They run in a jsdom environment — no browser required.

```bash
# Run all unit tests once
npm test

# Watch mode — re-runs on every file save
npm run test:watch

# With HTML + text coverage report (output in coverage/)
npm run test:coverage
```

Each test file maps to one source module or component:

| File | What it tests |
|---|---|
| `unit/format.test.ts` | `utils/format.ts` — `prettyJson`, `escapeHtml`, `formatPreText`, `formatPreResult` |
| `unit/http.test.ts` | `models/http.ts` — `safeJoin`, `request()` with mocked fetch |
| `unit/DashboardSection.test.tsx` | Status tiles, Running/Idle state, session name |
| `unit/Sidebar.test.tsx` | Nav items, active class, `onNavigate` callback, hide toggle |
| `unit/AudioDevicesSection.test.tsx` | Device table, PulseAudio sources, error message |
| `unit/LanguageSection.test.tsx` | Form input, submit handler, busy disabled state |
| `unit/BackendBanner.test.tsx` | Health/SSE states, error messages, retry count |
| `unit/ScriptResultViewer.test.tsx` | Tabs, active tab, Copy button and feedback |

#### End-to-end tests (Playwright)

Tests live in `tests/e2e/`. Playwright auto-starts the Vite dev server before running.

```bash
# Install Playwright browsers (first time only)
npx playwright install chromium

# Run all E2E tests (Chromium + Firefox)
npm run test:e2e

# Chromium only (faster during development)
npm run test:e2e -- --project=chromium

# Interactive Playwright UI (great for debugging)
npm run test:e2e:ui

# Show the last HTML report
npm run test:e2e:report
```

#### Before submitting a PR — full check

```bash
npm run typecheck
npm test
npm run test:e2e -- --project=chromium
```

### Linting (optional — add ESLint if not yet configured)

```bash
npx eslint src/ --ext .ts,.tsx
```

---

## Adding a new feature

### New view/section

1. Create `src/views/MyFeatureSection.tsx`
2. Add the required props interface at the top of the file
3. Wire state and API calls through a new or existing hook in `src/controllers/`
4. Import and render the component in `src/App.tsx`

### New API endpoint call

1. Add the type definitions in the relevant `src/models/*.ts` file
2. Add the fetch call in the relevant `src/controllers/use*.ts` hook using the `request()` helper from `src/models/http.ts`:
   ```typescript
   import { request } from '../models/http';

   const data = await request('/api/v1/my-endpoint', { method: 'POST', body: JSON.stringify(payload) }, baseUrl);
   ```
3. Surface the returned state to the component via the hook's return value

### New model / type

Add to the appropriate file in `src/models/` or create a new one if the domain is distinct.

---

## Commit Guidelines

- Use clear, descriptive commit messages
- Reference issue numbers when relevant (e.g., `Fixes #123`)
- Keep commits focused on a single logical change
- Use conventional commit format:

  ```
  type(scope): description

  [optional body]
  ```

  Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`

  Examples:
  ```
  feat(recording): add session name input to recording section
  fix(http): handle empty response body on 204 No Content
  docs(CONTRIBUTING): add frontend project structure section
  style(TopBar): align URL input with design system grid
  ```

---

## Pull Request Process

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/my-feature
   ```

2. **Make your changes** and verify locally:
   ```bash
   npm run typecheck
   npm test
   npm run test:e2e -- --project=chromium
   npm run build
   ```

3. **Push to your fork**:
   ```bash
   git push origin feature/my-feature
   ```

4. **Open a Pull Request** with:
   - Clear description of what changed and why
   - Reference to related issues
   - Screenshots or screen recordings for UI changes
   - Confirmation that `npm run typecheck`, `npm test`, `npm run test:e2e -- --project=chromium`, and `npm run build` all pass

5. **Respond to review feedback** gracefully and promptly

---

## Areas for Contribution

We welcome contributions in these areas:

- **Bug Fixes**: Report and fix UI issues or broken API interactions
- **Features**: New views, controls, or UX improvements
- **Documentation**: Improve guides and inline code comments
- **Accessibility**: ARIA labels, keyboard navigation, colour contrast
- **Styling**: Consistent design tokens and responsive layout
- **Performance**: Reduce re-renders, lazy-load heavy sections
- **Testing**: Add unit tests in `tests/unit/` (Vitest + React Testing Library) or E2E tests in `tests/e2e/` (Playwright). See `docs/README.md` section 18 for patterns and examples.
- **Docker**: Improvements to the nginx config or multi-stage Dockerfile

---

## Reporting Issues

When reporting bugs:

1. **Check existing issues** to avoid duplicates
2. **Provide details**:
   - OS, browser name and version
   - Node.js version (`node --version`)
   - Steps to reproduce
   - Expected vs actual behaviour
   - Console errors (open browser DevTools → Console tab)
   - Network request failures (DevTools → Network tab)
3. **Use the bug report template** if available

---

## Code of Conduct

Please be respectful and professional in all interactions. We are building a welcoming community for all contributors.

---

## Questions?

- Check the [`docs/`](.) folder first
- Open a [GitHub Discussion](https://github.com/a19836/meeting-ai/discussions)
- Create an [issue](https://github.com/a19836/meeting-ai/issues) if unsure

Thank you for making Meeting AI better! 🙏

