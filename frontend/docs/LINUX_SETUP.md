# Linux Setup (Ubuntu) — Frontend

This guide installs everything needed to run the Meeting AI frontend locally on Ubuntu.
The frontend is a React + TypeScript app built with Vite and served via a dev server
(or nginx in Docker).

---

## 1) Update apt

```bash
sudo apt-get update && sudo apt-get upgrade -y
```

---

## 2) Install Node.js (v20 LTS recommended)

Ubuntu's default `nodejs` package is often outdated. Use the NodeSource repository:

```bash
# Install curl and ca-certificates if not present
sudo apt-get install -y curl ca-certificates

# Add NodeSource repository for Node.js 20 LTS
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -

# Install Node.js (includes npm)
sudo apt-get install -y nodejs
```

Verify:

```bash
node --version   # should be v20.x.x
npm --version    # should be 10.x.x or higher
```

---

## 3) (Optional) Install a faster package manager

`npm` works fine. If you prefer `pnpm` for faster installs:

```bash
npm install -g pnpm
pnpm --version
```

---

## 4) Install git

```bash
sudo apt-get install -y git
```

---

## 5) Clone the repository (if not already done)

```bash
git clone <repo-url> /var/www/html/github/meeting_ai
cd /var/www/html/github/meeting_ai
```

---

## 6) Configure the environment

```bash
cd /var/www/html/github/meeting_ai/frontend
cp .env.example .env
```

Edit `.env` if your backend runs on a different host or port:

```bash
nano .env
```

Default content:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

---

## 7) Install frontend dependencies

```bash
cd /var/www/html/github/meeting_ai/frontend
npm install
```

---

## 8) Quick verification

```bash
# Check TypeScript compiles without errors
npm run typecheck

# Confirm Vite config loads
node -e "import('./vite.config.ts').then(() => console.log('vite_config_ok')).catch(console.error)" 2>/dev/null \
  || npx vite --version
```

---

## 9) Start the development server

```bash
cd /var/www/html/github/meeting_ai/frontend
npm run dev
```

Open the UI at `http://127.0.0.1:5173`.

The backend must be running at the URL configured in `.env` (`VITE_API_BASE_URL`).
See `backend/docs/LINUX_SETUP.md` for backend setup.

---

## 10) Production build (optional)

```bash
cd /var/www/html/github/meeting_ai/frontend
npm run build      # outputs to dist/
npm run preview    # serve the built dist/ locally for testing
```

Preview runs at `http://127.0.0.1:4173` by default.

---

## 11) (Optional) Install Docker for the containerised setup

If you want to run the frontend via Docker + nginx instead of the dev server:

```bash
# Install Docker
sudo apt-get install -y docker.io docker-compose-plugin

# Add your user to the docker group (re-login required after this)
sudo usermod -aG docker "$USER"
newgrp docker

# Verify
docker --version
docker compose version
```

Then see `docs/DOCKER_LINUX.md` for the container build and run commands.

---

## Troubleshooting

### `node: command not found` after install

```bash
# Reload shell environment
source ~/.bashrc
node --version
```

### `npm install` fails with permission errors

Never run `npm install` with `sudo`. If you see permission errors on global packages:

```bash
mkdir -p ~/.npm-global
npm config set prefix '~/.npm-global'
echo 'export PATH="$HOME/.npm-global/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### Port 5173 already in use

```bash
# Find and kill the process using port 5173
sudo lsof -i :5173
sudo kill -9 <PID>
```

Or start the dev server on a different port:

```bash
npm run dev -- --port 5174
```

### Backend not reachable (`health: not loaded` in UI)

```bash
# Verify the backend is running
curl http://127.0.0.1:8000/health

# Check VITE_API_BASE_URL in .env matches the backend address
cat /var/www/html/github/meeting_ai/frontend/.env
```

### TypeScript errors on `npm run typecheck`

```bash
# Ensure all dependencies are installed
npm install

# Clear Vite cache and retry
npx vite --clearScreen false 2>&1 | head -20
```

