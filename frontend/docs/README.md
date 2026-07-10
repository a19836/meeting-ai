# Meeting AI Frontend — Detailed Documentation

React + TypeScript single-page application that provides a browser-based control panel for the Meeting AI backend API.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Tech Stack](#2-tech-stack)
3. [Application Shell & Routing](#3-application-shell--routing)
4. [Pages & Features](#4-pages--features)
5. [Architecture](#5-architecture)
6. [Controllers (Hooks)](#6-controllers-hooks)
7. [Models (API Layer)](#7-models-api-layer)
8. [Views (Components)](#8-views-components)
9. [Utilities](#9-utilities)
10. [HTTP Transport](#10-http-transport)
11. [Polling & Auto-Refresh Strategy](#11-polling--auto-refresh-strategy)
12. [SSE Live Event Stream](#12-sse-live-event-stream)
13. [Backend API Endpoints Used](#13-backend-api-endpoints-used)
14. [Configuration & Environment](#14-configuration--environment)
15. [Build & Deployment](#15-build--deployment)
16. [Docker Setup](#16-docker-setup)
17. [File Index](#17-file-index)
18. [Testing](#18-testing)

---

## 1. Overview

The frontend is a lightweight React SPA served by either the Vite dev server (local development) or nginx (Docker / production). It has no backend of its own — all data comes from the Meeting AI FastAPI backend via HTTP fetch calls and a Server-Sent Events (SSE) stream.

Key design goals:
- **Zero framework router** — hash-based routing via `window.location.hash`
- **No global state library** — all state lives in hooks and is lifted into `App.tsx`
- **Configurable backend URL** — user can change the API base URL at runtime in the UI
- **Resilient polling** — background timers keep the UI up-to-date even if a single fetch fails
- **SSE with auto-reconnect** — exponential backoff reconnection for the live event stream

---

## 2. Tech Stack

| Technology | Version | Role |
|---|---|---|
| React | 18.3 | UI rendering |
| TypeScript | 5.6 | Type safety |
| Vite | 5.4 | Dev server + bundler |
| nginx | 1.27 (Docker) | Production static file server + API proxy |
| Node.js | 20 LTS | Build environment |
| Vitest | 2.x | Unit + component test runner |
| React Testing Library | 16.x | Component rendering + interaction helpers |
| Playwright | 1.46+ | End-to-end browser tests |

No CSS framework, no component library, no state management library (Redux/Zustand/etc.), no client-side router package.

---

## 3. Application Shell & Routing

**Entry point:** `src/main.tsx` — mounts `<App />` inside React `StrictMode`.

**Root component:** `src/App.tsx` — owns all application state and orchestrates every hook and view.

### Hash-based routing

Pages are driven by `window.location.hash`:

| Hash | Page rendered |
|---|---|
| `#/dashboard` (default) | Dashboard + Audio Devices + Sessions |
| `#/recording` | Recording Controls |
| `#/audio` | Audio Devices |
| `#/language` | Language Selection |
| `#/scripts` | Run Scripts |
| `#/tests` | Run Tests |
| `#/events` | Live SSE Events |

`parseHashRoute()` strips `#/`, validates against `VALID_PAGES`, and defaults to `dashboard`.
Navigation is handled by `handleNavigate(pageId)` which sets `window.location.hash`.
A `hashchange` event listener keeps `activePage` in sync with browser back/forward.

### Layout

```
┌──────────────────────────────────────────────────────────┐
│  Sidebar (navigation)  │  app-main                       │
│  - Dashboard           │  TopBar (header + API URL input) │
│  - 1) Recording        │  BackendBanner (connection state)│
│  - 2) Audio Devices    │                                  │
│  - 3) Language         │  <active page content>           │
│  - 4) Run Scripts      │                                  │
│  - 5) Run Tests        │                                  │
│  - Events (Live SSE)   │                                  │
└──────────────────────────────────────────────────────────┘
```

The sidebar can be hidden/shown via a toggle button. The shell applies `app-shell--sidebar-hidden` class when the sidebar is hidden.

---

## 4. Pages & Features

### Dashboard (`#/dashboard`)

Shows a summary tile grid rendered by `DashboardSection`, followed by `AudioDevicesSection` and `SessionsSection`.

Tiles displayed:
- **Recorder** — `Running` or `Idle`
- **Current Session** — session name or ID
- **Transcriber File Queue** — `pending / processing / failed` counts
- **Saved Recording Sessions** — count from session registry
- **Transcript Folders** — count from transcript directory
- **Language Mode** — current transcription language

Auto-refreshes status every **5 seconds** while on this page.

---

### 1) Recording (`#/recording`)

`RecordingSection` provides two side-by-side forms:

**Start Recording form fields:**
| Field | Type | Default | Notes |
|---|---|---|---|
| Session Name | text input | empty (auto-generated) | Optional |
| Model | select | `base.en` | tiny, base.en, base, small, medium, large |
| Language | datalist input | `auto` | auto, en, es, fr, de, it, pt, ja, zh — or any ISO code |
| Include system audio | checkbox | checked | Toggles loopback/monitor source capture |

**Stop Recording form fields:**
| Field | Type | Default | Notes |
|---|---|---|---|
| Wait for transcription queue | checkbox | checked | Drains pending audio chunks before exit |
| Join timeout (seconds) | number input | empty (no timeout) | Optional maximum drain wait time |

Both forms POST to the backend and immediately call `refreshAll()` to update UI state.
The Start button is disabled while recording is running; the Stop button is disabled while idle.

Current backend status is rendered as formatted JSON below the forms.

---

### 2) Audio Devices (`#/audio`)

`AudioDevicesSection` lists all audio devices and PulseAudio sources returned by the backend.

Auto-refreshes every **5 seconds** while on this page or the dashboard page.

---

### 3) Language Selection (`#/language`)

`LanguageSection` provides a standalone language mode update form (same language input as in the Recording page — both inputs are kept in sync via `useEffect` in `useRecording`).

Accepts `auto` (detect from first spoken chunk) or any ISO 639-1 code (e.g. `en`, `pt`, `fr`).

---

### 4) Run Scripts (`#/scripts`)

`MaintenanceSection` (with `showScripts=true`, `showTests=false`) shows:

- **Per-script cards** — each card shows the script name, its detected `input_mode`, and a **Run** button.
  - If `input_mode` is `session_dir_flag` or `session_dir_positional`, an input field for the session directory path is shown.
  - If `input_mode` is `audio_input_flag`, an input field for the audio file path is shown.
  - Result (exit code, stdout, stderr) is shown in a collapsible `<details>` block rendered by `ScriptResultViewer`.

- **Run All Scripts form** — optional session directory and input file, plus a "skip missing inputs" checkbox. Runs all backend scripts in sequence.

Scripts list is loaded from `GET /api/v1/scripts` when navigating to this page.

---

### 5) Run Tests (`#/tests`)

`MaintenanceSection` (with `showScripts=false`, `showTests=true`) shows a **Run Backend Tests** button.

Triggers `POST /api/v1/tests/run`, which runs the backend `pytest` suite.
Result (exit code, stdout, stderr, runner name) is rendered by `ScriptResultViewer`.

---

### Events — Live SSE (`#/events`)

`LiveEventsSection` connects to the backend SSE event stream for the currently running session.

Events are displayed in reverse-chronological order (newest first), capped at **120 events** in memory.

Named SSE events listened for:
- `session.started`
- `session.stopped`
- `session.failed`
- `transcript.segment`
- unnamed `message` events

Connection status displayed: `idle` → `connecting` → `open` / `reconnecting`.
Auto-reconnect with **exponential backoff** (base 1s, max 10s, capped at 4 doublings).

The SSE connection is only active while on the Events page (`enabled` prop driven by `activePage === 'events'`).

---

### Persistent chrome

**TopBar** — always visible. Contains:
- App title and tagline
- **Recording** / **Idle** status pill
- **Backend API URL** text input — user can change the URL at runtime without a page reload; all subsequent fetches use the new URL
- **Refresh** button — triggers a full `refreshAll()` call
- Inline `Health:` status label

**BackendBanner** — always visible below TopBar. Shows:
- Backend reachability label (`healthy` / `reachable (status endpoint)` / `unreachable`)
- Last check timestamp
- SSE connection status (only meaningful on the Events page; shows `off-page` elsewhere)
- Inline error messages for health, status, and SSE failures

---

## 5. Architecture

```
src/
├── main.tsx              ← React entry, mounts App in StrictMode
├── App.tsx               ← Root: state, routing, hook wiring, page rendering
├── styles.css            ← Global CSS (card, grid, sidebar, tiles, modal, events)
│
├── controllers/          ← Custom hooks — data fetching + side effects
│   ├── useRecording.ts   ← Status polling, start/stop/language actions, sessions, audio devices
│   ├── useMaintenance.ts ← Scripts, run-all, backend test runner
│   └── useLiveEvents.ts  ← SSE subscription, reconnect logic
│
├── models/               ← API functions + TypeScript types
│   ├── http.ts           ← Base URL constant, fetch wrapper, error normalisation
│   ├── recording.ts      ← Health, status, start, stop, language, sessions, SSE URL builder
│   ├── maintenance.ts    ← Scripts, run-all, tests, transcript session listing + file browsing
│   └── audio.ts          ← Audio device listing
│
├── views/                ← React components (one per feature area / page section)
│   ├── TopBar.tsx
│   ├── Sidebar.tsx
│   ├── BackendBanner.tsx
│   ├── DashboardSection.tsx
│   ├── RecordingSection.tsx
│   ├── AudioDevicesSection.tsx
│   ├── LanguageSection.tsx
│   ├── MaintenanceSection.tsx
│   ├── ScriptResultViewer.tsx
│   ├── SessionsSection.tsx
│   └── LiveEventsSection.tsx
│
└── utils/
    └── format.ts         ← prettyJson, escapeHtml, formatPreText, formatPreResult
```

Data flows **downward** through props only — no context, no global store:

```
App.tsx
  ├── useRecording()  →  recording.* props  →  RecordingSection, DashboardSection, ...
  ├── useMaintenance() → maintenance.* props → MaintenanceSection
  └── useLiveEvents()  → liveEvents.* props → LiveEventsSection
```

---

## 6. Controllers (Hooks)

### `useRecording(baseUrl, setBusy, setError, setMessage)`

Owns all recording-related state and API interaction.

**State managed:**
- `health`, `healthError`, `healthCheckedAt`
- `status`, `statusError`, `statusCheckedAt`
- `sessions`, `sessionsError`
- `currentSession`
- `audioDevices`, `audioDevicesError`
- `transcriptSessions`, `transcriptSessionsError`
- `startForm` / `stopForm` / `languageInput` (form state)
- `runningSessionId` — derived via `useMemo` from `status.session_id || currentSession.session_id`

**Actions exposed:**
- `refreshAll(options?)` — fetches all 6 endpoints in parallel via `Promise.allSettled`, handles partial failures gracefully
- `refreshAudioDevices(options?)` — fetches only audio devices
- `refreshSessionData(options?)` — fetches sessions, current session, transcript sessions in parallel
- `handleStartRecording(e)` — POSTs start payload, calls `refreshAll()`
- `handleStopRecording(e)` — POSTs stop payload, calls `refreshAll()`
- `handleLanguageUpdate(e)` — POSTs language update

**Background timers (started on mount, restarted when `baseUrl` changes):**
| Timer | Interval | What it fetches |
|---|---|---|
| `statusTimer` | 2s | `/api/v1/recording/status` only |
| `healthTimer` | 10s | `/health` only |
| `sessionTimer` | 7s | sessions + current session + transcript sessions (silent) |
| `fullRefreshTimer` | 30s | full `refreshAll()` (silent) |

**Language sync:** two `useEffect`s keep `startForm.language` and `languageInput` in sync so the Recording page and Language page always show the same value.

---

### `useMaintenance(baseUrl, setBusy, setError, setMessage)`

**State managed:**
- `scripts` — list of `{ name, input_mode }` descriptors
- `scriptInputs` — per-script form state keyed by script name
- `scriptResults` — per-script execution result keyed by script name
- `runAllInput` / `runAllResult`
- `testResult`

**Actions exposed:**
- `refreshScripts()` — `GET /api/v1/scripts`
- `handleRunScript(scriptName, inputMode)` — `POST /api/v1/scripts/{name}/run`
- `handleRunAll(e)` — `POST /api/v1/scripts/run-all`
- `handleRunTests()` — `POST /api/v1/tests/run`

---

### `useLiveEvents(baseUrl, sessionId, enabled)`

Manages the SSE `EventSource` connection lifecycle.

- Creates a new connection whenever `baseUrl`, `sessionId`, or `enabled` changes
- Properly closes the previous connection before opening a new one
- Cleans up on component unmount via `isMountedRef`
- Stores up to **120 events** (`[parsed, ...prev].slice(0, 120)`)
- Reconnect backoff: `min(10000, 1000 × 2^min(attempt, 4))` ms

**State exposed:** `events`, `connectionStatus`, `reconnectAttempt`, `lastError`

---

## 7. Models (API Layer)

Each model file groups functions for one domain. All functions accept `baseUrl` as their last argument and delegate to the `request()` helper.

### `models/recording.ts`

| Function | Method | Endpoint |
|---|---|---|
| `health(baseUrl)` | GET | `/health` |
| `getStatus(baseUrl)` | GET | `/api/v1/recording/status` |
| `startRecording(payload, baseUrl)` | POST | `/api/v1/recording/start` |
| `stopRecording(payload, baseUrl)` | POST | `/api/v1/recording/stop` |
| `updateLanguage(language, baseUrl)` | POST | `/api/v1/recording/language` |
| `getSessions(baseUrl)` | GET | `/api/v1/recording/sessions` |
| `getCurrentSession(baseUrl)` | GET | `/api/v1/recording/sessions/current` |
| `makeEventStreamUrl(baseUrl, sessionId?)` | — | `/api/v1/recording/events?session_id=…` |

### `models/maintenance.ts`

| Function | Method | Endpoint |
|---|---|---|
| `getScripts(baseUrl)` | GET | `/api/v1/scripts` |
| `runScript(name, payload, baseUrl)` | POST | `/api/v1/scripts/{name}/run` |
| `runAllScripts(payload, baseUrl)` | POST | `/api/v1/scripts/run-all` |
| `runTests(baseUrl)` | POST | `/api/v1/tests/run` |
| `getTranscriptSessions(baseUrl)` | GET | `/api/v1/transcripts/sessions` |
| `getTranscriptSessionFiles(name, baseUrl, prefix?)` | GET | `/api/v1/transcripts/sessions/{name}/files` |
| `buildTranscriptSessionFileUrl(name, path, baseUrl, download?)` | — | `/api/v1/transcripts/sessions/{name}/file?path=…` |

### `models/audio.ts`

| Function | Method | Endpoint |
|---|---|---|
| `getAudioDevices(baseUrl)` | GET | `/api/v1/system/audio-devices` |

---

## 8. Views (Components)

| Component | Page(s) | Key responsibility |
|---|---|---|
| `Sidebar` | all | Hash navigation, hide/show toggle |
| `TopBar` | all | Title, recording pill, API URL input, Refresh button, health label |
| `BackendBanner` | all | Backend reachability + SSE status strip |
| `DashboardSection` | dashboard | Six status tiles from backend status response |
| `AudioDevicesSection` | dashboard, audio | Device list + PulseAudio source list |
| `SessionsSection` | dashboard | Recording sessions table + transcript session browser (modal) |
| `RecordingSection` | recording | Start/Stop forms + status JSON dump |
| `LanguageSection` | language | Language mode update form |
| `MaintenanceSection` | scripts, tests | Script cards + run-all form + test runner |
| `ScriptResultViewer` | scripts, tests | Formatted stdout/stderr/exit code display |
| `LiveEventsSection` | events | SSE event list with connection status |

### `SessionsSection` transcript browser

Clicking **Open files** on a transcript session opens a modal overlay.  
The modal displays a file tree with folder navigation:
- **Up one level** button uses `getParentPrefix()` to strip the last path segment
- Files show Name / Type / Size / Modified / Actions
- File actions: **Open** (opens in new tab) and **Download** (triggers browser download via `download=true` query param)
- Folders show an **Open folder** button that navigates into the subfolder

---

## 9. Utilities

### `utils/format.ts`

| Function | Purpose |
|---|---|
| `prettyJson(data)` | `JSON.stringify` with 2-space indent, falls back to `String(data)` |
| `escapeHtml(value)` | Escapes `& < > " '` for safe HTML injection |
| `formatPreText(text)` | Escapes HTML + replaces newlines with `<br />` |
| `formatPreResult(data)` | `prettyJson` → expand `\n`/`\r`/`\t` literal sequences → `formatPreText` |

`formatPreResult` is used with `dangerouslySetInnerHTML` to render backend JSON responses (status, script results) inside `<pre>` blocks with proper line breaks.

---

## 10. HTTP Transport

### `models/http.ts`

**`DEFAULT_BASE_URL`**

```typescript
export const DEFAULT_BASE_URL: string = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
```

Resolved at build time from `VITE_API_BASE_URL` env var (baked into the JS bundle by Vite). Falls back to `http://127.0.0.1:8000` for local development.

**`normalizeBaseUrl(baseUrl)`**

Strips a trailing slash and strips a trailing `/api/v1` suffix if present.
This lets the user paste either `http://host:8000` or `http://host:8000/api/v1` into the URL input box — both work.

**`safeJoin(baseUrl, path)`**

Concatenates the normalised base URL with the path (which always starts with `/`).

**`request(path, options, baseUrl)`**

Thin wrapper around `fetch()`:
- Sets `Content-Type: application/json` unless already present
- Reads response as text, parses JSON only if body is non-empty
- On non-ok responses throws an `Error` with `"${status} ${detail}"` format

---

## 11. Polling & Auto-Refresh Strategy

The app never blocks the UI with a loading spinner on background refreshes (`silent: true` option). All timers are started once on mount in `useRecording` and reset whenever `baseUrl` changes.

| Scenario | What triggers a refresh |
|---|---|
| App load | `refreshAll()` once on mount |
| Navigating to dashboard or audio | `refreshAll()`, `refreshAudioDevices()`, `refreshSessionData()` (page-level `useEffect`) |
| Navigating to scripts | `refreshScripts()` |
| User clicks Refresh | `refreshAll()` (with busy indicator) |
| Start / Stop recording | `refreshAll()` after API response |
| Background (always active) | status: 2s, health: 10s, sessions: 7s, full: 30s |

`Promise.allSettled` is used throughout so a single failing endpoint does not abort the others.

---

## 12. SSE Live Event Stream

The backend exposes `GET /api/v1/recording/events?session_id=<id>` as a Server-Sent Events stream.

The frontend subscribes only when on the Events page (`enabled = activePage === 'events'`).

**Named events handled:**
- `session.started` — fired when a new recording session begins
- `session.stopped` — fired on clean shutdown
- `session.failed` — fired on error shutdown
- `transcript.segment` — fired for each newly transcribed chunk segment
- (default `message` events as a fallback)

**Reconnect behaviour:**

```
attempt 0 → delay 1s
attempt 1 → delay 2s
attempt 2 → delay 4s
attempt 3 → delay 8s
attempt 4+ → delay 10s (capped)
```

The `isMountedRef` guard prevents state updates after the component unmounts.

---

## 13. Backend API Endpoints Used

| Endpoint | Method | Used by |
|---|---|---|
| `/health` | GET | TopBar health label, BackendBanner |
| `/api/v1/recording/status` | GET | Dashboard, Recording, status polling |
| `/api/v1/recording/start` | POST | RecordingSection |
| `/api/v1/recording/stop` | POST | RecordingSection |
| `/api/v1/recording/language` | POST | LanguageSection, RecordingSection |
| `/api/v1/recording/sessions` | GET | SessionsSection |
| `/api/v1/recording/sessions/current` | GET | Session tracking |
| `/api/v1/recording/events` | GET (SSE) | LiveEventsSection |
| `/api/v1/system/audio-devices` | GET | AudioDevicesSection |
| `/api/v1/scripts` | GET | MaintenanceSection |
| `/api/v1/scripts/{name}/run` | POST | MaintenanceSection |
| `/api/v1/scripts/run-all` | POST | MaintenanceSection |
| `/api/v1/tests/run` | POST | MaintenanceSection |
| `/api/v1/transcripts/sessions` | GET | SessionsSection |
| `/api/v1/transcripts/sessions/{name}/files` | GET | SessionsSection transcript browser |
| `/api/v1/transcripts/sessions/{name}/file` | GET | SessionsSection file open/download |

---

## 14. Configuration & Environment

### `.env` / `.env.example`

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

`VITE_` prefix is required by Vite to expose the variable to client-side code via `import.meta.env`.

This value is **baked into the compiled JS bundle at build time**. Changing `.env` after building requires a rebuild.

At runtime, the user can override the API URL directly in the **Backend API URL** input in the top bar — no rebuild needed.

### `vite.config.ts`

```typescript
export default defineConfig({
  server: {
    host: '0.0.0.0',   // bind all interfaces (required for Docker dev mode)
    port: 5173,
  },
});
```

---

## 15. Build & Deployment

### Development

```bash
cd /var/www/html/github/meeting_ai/frontend
npm install
npm run dev        # → http://127.0.0.1:5173 with HMR
```

### Production build

```bash
npm run build      # → dist/  (static HTML + JS + CSS)
npm run preview    # → http://localhost:4173 (serves dist/ locally)
```

### TypeScript check (no emit)

```bash
npm run typecheck
```

### Run tests

```bash
# Unit + component tests (Vitest — no browser needed)
npm test

# Unit tests with coverage report
npm run test:coverage

# E2E tests (Playwright — starts Vite dev server automatically)
npx playwright install chromium   # first time only
npm run test:e2e

# E2E on Chromium only
npm run test:e2e -- --project=chromium

# Interactive Playwright UI
npm run test:e2e:ui
```

---

## 16. Docker Setup

The Docker image uses a **two-stage build**:

**Stage 1 — Builder (`node:20-alpine`)**

```dockerfile
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm ci && npm run build
```

**Stage 2 — Serve (`nginx:1.27-alpine`)**

```dockerfile
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

### `nginx.conf` routing

```
/api/*   → proxy_pass http://backend:8000
/health  → proxy_pass http://backend:8000
/        → try_files (SPA fallback to index.html)
```

nginx listens on port **80** inside the container, mapped to host port **5173**.

### Start both services

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build
docker compose up -d
```

Open `http://localhost:5173`.

> See `docs/DOCKER_LINUX.md` for the full container setup guide.

---

## 17. File Index

```text
frontend/
├── src/
│   ├── main.tsx                      React entry point
│   ├── App.tsx                       Root component — shell, routing, hook wiring
│   ├── styles.css                    Global CSS
│   ├── controllers/
│   │   ├── useLiveEvents.ts          SSE subscription + reconnect logic
│   │   ├── useMaintenance.ts         Scripts, run-all, test runner
│   │   └── useRecording.ts           Status polling, start/stop/language, sessions
│   ├── models/
│   │   ├── audio.ts                  GET /api/v1/system/audio-devices
│   │   ├── http.ts                   Base URL, fetch wrapper, error normalisation
│   │   ├── maintenance.ts            Scripts, tests, transcript sessions API
│   │   └── recording.ts             Health, status, start/stop, sessions, SSE URL
│   ├── utils/
│   │   └── format.ts                 prettyJson, escapeHtml, formatPreResult
│   └── views/
│       ├── AudioDevicesSection.tsx   Audio device + PulseAudio source list
│       ├── BackendBanner.tsx         Backend health + SSE connection status strip
│       ├── DashboardSection.tsx      Status tile grid
│       ├── LanguageSection.tsx       Language mode update form
│       ├── LiveEventsSection.tsx     SSE event list
│       ├── MaintenanceSection.tsx    Script cards + run-all + test runner
│       ├── RecordingSection.tsx      Start / Stop recording forms
│       ├── ScriptResultViewer.tsx    stdout / stderr / exit code display
│       ├── SessionsSection.tsx       Sessions table + transcript file browser
│       ├── Sidebar.tsx               Navigation sidebar
│       └── TopBar.tsx                Header + API URL input + health label
├── tests/
│   ├── setup.ts                      Vitest global setup (imports jest-dom matchers)
│   ├── unit/
│   │   ├── format.test.ts            Unit tests for utils/format.ts (21 tests)
│   │   ├── http.test.ts              Unit tests for models/http.ts (13 tests)
│   │   ├── AudioDevicesSection.test.tsx  Component tests (9 tests)
│   │   ├── BackendBanner.test.tsx        Component tests (12 tests)
│   │   ├── DashboardSection.test.tsx     Component tests (12 tests)
│   │   ├── LanguageSection.test.tsx      Component tests (8 tests)
│   │   ├── ScriptResultViewer.test.tsx   Component tests (13 tests)
│   │   └── Sidebar.test.tsx              Component tests (6 tests)
│   └── e2e/
│       ├── navigation.spec.ts        Sidebar hash routing + hide/show (10 tests)
│       ├── dashboard.spec.ts         Dashboard page structure (13 tests)
│       └── backend_url.spec.ts       TopBar URL input + Refresh (8 tests)
├── docs/
│   ├── README.md                     This file — detailed frontend documentation
│   ├── LINUX_SETUP.md                Ubuntu install guide
│   ├── DOCKER_LINUX.md               Docker build + run guide
│   └── CONTRIBUTING.md              Contribution guide
├── public/                           Static assets (favicon, etc.)
├── index.html                        HTML entry point
├── vite.config.ts                    Vite dev server + build + Vitest config
├── playwright.config.ts              Playwright E2E config
├── tsconfig.json                     TypeScript compiler config
├── nginx.conf                        nginx config for Docker image
├── Dockerfile                        Multi-stage Docker build
├── package.json                      Dependencies + scripts
├── .env                              Local environment (git-ignored)
└── .env.example                      Example environment variables
```

---

## 18. Testing

The project uses two test layers:

| Layer | Tool | Scope | Location |
|---|---|---|---|
| Unit + component | Vitest + React Testing Library | Pure functions, hooks, component rendering | `tests/unit/` |
| End-to-end | Playwright | Full browser interaction, hash routing, UI state | `tests/e2e/` |

### Test infrastructure

**`vite.config.ts`** — the `test` block configures Vitest:

```typescript
test: {
  environment: 'jsdom',      // simulated DOM for React components
  globals: true,             // expect, describe, it available without import
  setupFiles: ['./tests/setup.ts'],
  include: ['tests/unit/**/*.{test,spec}.{ts,tsx}'],
}
```

**`tests/setup.ts`** — imports `@testing-library/jest-dom` to extend Vitest's `expect` with DOM matchers (`toBeInTheDocument`, `toHaveClass`, `toBeDisabled`, etc.).

**`playwright.config.ts`** — configures Playwright with:
- `testDir: './tests/e2e'`
- `webServer` block that auto-starts `npm run dev` before tests
- Chromium and Firefox projects
- `retries: 1` and trace/screenshot on failure

---

### Unit tests (`tests/unit/`)

Each file maps to one module or component.

| Test file | Subject | Tests | Key assertions |
|---|---|---|---|
| `format.test.ts` | `utils/format.ts` | 21 | `prettyJson`, `escapeHtml`, `formatPreText`, `formatPreResult` edge cases |
| `http.test.ts` | `models/http.ts` | 13 | `safeJoin` URL construction, `request()` with mocked `fetch` — success, 404, 500, 204 empty body |
| `DashboardSection.test.tsx` | `views/DashboardSection` | 12 | Tile labels, Running/Idle state, session name fallback, language mode |
| `Sidebar.test.tsx` | `views/Sidebar` | 6 | All nav items rendered, active class, `onNavigate` called with correct id, hide toggle |
| `AudioDevicesSection.test.tsx` | `views/AudioDevicesSection` | 9 | Device table, PulseAudio source table, monitor flag, counts summary, error message |
| `LanguageSection.test.tsx` | `views/LanguageSection` | 8 | Input value, current mode label, change handler, submit callback, busy disabled state |
| `BackendBanner.test.tsx` | `views/BackendBanner` | 12 | Unreachable/healthy/reachable states, SSE status, retry count, error messages, timestamp |
| `ScriptResultViewer.test.tsx` | `views/ScriptResultViewer` | 13 | Tab visibility, tab switching, active tab class, summary content, Copy button + feedback |

**Run unit tests:**

```bash
# Run once
npm test

# Watch mode
npm run test:watch

# With HTML + text coverage report (output in coverage/)
npm run test:coverage
```

**Mocking `fetch` in unit tests:**

```typescript
import { vi, beforeEach, afterEach } from 'vitest';

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn());
});

afterEach(() => {
  vi.unstubAllGlobals();
});

(globalThis.fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
  ok: true,
  status: 200,
  text: () => Promise.resolve(JSON.stringify({ status: 'ok' })),
});
```

---

### E2E tests (`tests/e2e/`)

Playwright tests run against the real compiled React app in a headless browser. The backend is **not** running — tests cover UI structure and interaction only.

| Test file | Scope | Tests | What it covers |
|---|---|---|---|
| `navigation.spec.ts` | Sidebar routing | 10 | All 7 nav items present, each click sets the correct `#/` hash, hide/show sidebar |
| `dashboard.spec.ts` | Dashboard page | 13 | All 6 status tiles, BackendBanner present, "unreachable" state, section headings |
| `backend_url.spec.ts` | TopBar URL input | 8 | Input visible with default, user can type a new URL, Refresh works, network requests target the new URL |

**Run E2E tests:**

```bash
# Install Playwright browsers (first time only)
npx playwright install chromium

# Run all tests (Chromium + Firefox)
npm run test:e2e

# Chromium only (faster)
npm run test:e2e -- --project=chromium

# Interactive Playwright UI (great for debugging)
npm run test:e2e:ui

# Show last HTML report
npm run test:e2e:report
```

**Locator guidelines** (learned from test fixes):

- Use `getByRole('heading', { name: /.../ })` to target section headings — avoids matching sidebar nav buttons with the same text.
- Use `locator('.status-tile').filter({ hasText: 'Label' })` for dashboard tiles that share text with section headings.
- Use `getByLabel(...)` for labelled form inputs.
- Use `not.toBeVisible()` on the `<h2>Navigation</h2>` heading (not the "Show navigation" button text) to assert the sidebar is hidden.

---

### Adding new tests

**New unit test for a utility function:**

```typescript
// tests/unit/myUtils.test.ts
import { describe, it, expect } from 'vitest';
import { myFunction } from '../../src/utils/myUtils';

describe('myFunction', () => {
  it('does the expected thing', () => {
    expect(myFunction('input')).toBe('expected output');
  });
});
```

**New component test:**

```typescript
// tests/unit/MyComponent.test.tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import MyComponent from '../../src/views/MyComponent';

it('renders the title', () => {
  render(<MyComponent title="Hello" />);
  expect(screen.getByText('Hello')).toBeInTheDocument();
});

it('calls onChange when the input changes', async () => {
  const user = userEvent.setup();
  const onChange = vi.fn();
  render(<MyComponent onChange={onChange} />);
  await user.type(screen.getByRole('textbox'), 'abc');
  expect(onChange).toHaveBeenCalled();
});
```

**New E2E test:**

```typescript
// tests/e2e/my_feature.spec.ts
import { test, expect } from '@playwright/test';

test('my feature works', async ({ page }) => {
  await page.goto('/#/my-page');
  await expect(page.getByRole('heading', { name: 'My Page' })).toBeVisible();
  await page.getByRole('button', { name: 'Do Something' }).click();
  await expect(page.getByText('Done')).toBeVisible();
});
```


