# Approval Workflow Backend

Python FastAPI backend for the multi-level document approval workflow.

## Stack

- FastAPI
- SQLAlchemy
- MySQL via PyMySQL
- JWT authentication
- bcrypt password hashing

## Setup

1. Create and activate a virtual environment.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Create `.env` from `.env.example` and update your MySQL password.

```powershell
Copy-Item .env.example .env
```

The default database URL expects your existing database:

```text
mysql+pymysql://root:password@localhost:3306/Approval_workflow
```

3. Start the API.

```powershell
uvicorn app.main:app --reload
```

API docs will be available at:

```text
http://127.0.0.1:8000/docs
```

## First User

Because the current schema has no `ADMIN` role, the bootstrap endpoint creates the first `HIGHER` approver account. After that, only `HIGHER` users can create and list users.

```http
POST /api/users/bootstrap
```

Example body:

```json
{
  "user_id": "higher.manager",
  "password": "StrongPass123",
  "full_name": "Higher Manager",
  "role": "HIGHER"
}
```

## Workflow

- Users submit requests with documents.
- Lower approvers act on `PENDING_LOWER`.
- Middle approvers act on `PENDING_MIDDLE`.
- Higher approvers act on `PENDING_HIGHER`.
- Rejection at any level sets the workflow to `REJECTED`.
- Higher approval sets the workflow to `APPROVED`.

## Main Endpoints

- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/users/me`
- `POST /api/users`
- `GET /api/users`
- `POST /api/requests`
- `GET /api/requests/my`
- `GET /api/requests/pending`
- `GET /api/requests/{request_id}`
- `POST /api/requests/{request_id}/approve`
- `POST /api/requests/{request_id}/reject`
- `POST /api/requests/{request_id}/forward`
