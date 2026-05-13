Electron Desktop wrapper

This directory contains a minimal Electron wrapper that loads the frontend build and provides an installable desktop application.

How it connects to the backend

- The EXE does not talk to the Python file directly.
- The Electron app loads the React frontend.
- The frontend makes HTTP requests to the FastAPI backend using the API base URL.
- In development the frontend usually calls `http://127.0.0.1:8000`.
- In production you should point it to your central server, for example `https://api.yourcompany.com` or `http://localhost:8000` if the backend is running locally.
- If you want one EXE to start everything, you need to package the backend as a separate service or Python executable and launch it from Electron.

Quick dev steps

1. In one terminal start the frontend dev server (from `frontend/`):

```bash
cd frontend
npm install
npm run dev
```

2. In another terminal start Electron pointing at the dev server:

```bash
cd desktop
npm install
ELECTRON_START_URL=http://127.0.0.1:5173 npm start
```

3. Start the backend API separately:

```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Build distributable (production)

npm run build
```

2. Package the desktop app:
1. Build the frontend:

```bash
cd frontend

```bash
cd desktop
npm install --production
npm run build
```

3. Run the backend API on the same machine or a shared server, and set the frontend API base URL to that server.

Notes
- The wrapper expects the production frontend files at `../frontend/dist`.
- For smaller binaries consider using Tauri (Rust) instead of Electron.
- The backend remains a separate FastAPI process unless you explicitly bundle it.
