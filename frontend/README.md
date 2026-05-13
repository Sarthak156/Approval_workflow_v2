# Approval Workflow Frontend

React frontend for the document approval workflow.

## Setup

```powershell
cd D:\Projects\approval_workflow\frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

The frontend expects the FastAPI backend at:

```text
http://127.0.0.1:8001
```

To change it, create `.env` from `.env.example` and update:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```

## Screens

- Login
- First higher approver bootstrap
- User request submission
- User request tracking
- Approver pending queue
- Approve and reject decisions
- Higher approver user management
