# Approval Workflow App — Desktop + Central Server Guide

This document explains how to convert the current repo into a desktop application that connects to a shared central server, and how to add a multi-organization feature so each installation can onboard an organization admin and keep data isolated per organization.

**Overview**
- Purpose: let teams run a desktop client (Electron/Tauri) that talks to a central server hosting shared data and multiple tenant organizations.
- Key goals:
  - Desktop client UI and offline/online behavior
  - Central server with multi-organization tenancy
  - Organization onboarding with an admin user
  - Strong tenant isolation so organizations can't see each other's data

**Architecture (High Level)**
- Central server: the existing `backend/` becomes the single server endpoint (REST + optional WebSocket).
- Desktop client: wrap the `frontend/` as a packaged desktop app (Electron or Tauri recommended).
- Database: single DB instance with an `organizations` table and tenant FK columns on data tables.

**Database changes (suggested)**
Add an `organizations` table and a nullable `organization_id` FK on user-owned tables (`user`, `request`, `approval_log`, etc.). Example SQL:

```sql
-- organizations
CREATE TABLE organizations (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  created_at TIMESTAMP DEFAULT now()
);

-- add organization_id to existing tables
ALTER TABLE "user" ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE request ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE approval_log ADD COLUMN organization_id INTEGER REFERENCES organizations(id);
```

Notes:
- Ensure all queries include `WHERE organization_id = :org_id` (or use middleware) to enforce tenant isolation.
- For existing data, add a migration to associate existing rows to a default organization if appropriate.

**Data model & roles**
- Organization model: name, slug, metadata.
- Roles scoped per-organization: `admin`, `approver`, `requester`, etc.
- A user may belong to multiple organizations (optional): create a join table `organization_members(user_id, organization_id, role)` if multi-org users are required.

**Backend implementation notes**
- Authentication: JWT or session tokens should carry `organization_id` (or the token should be scoped to an organization). Do not trust client-provided org IDs; server must validate.
- Authorization: add a middleware dependency (e.g., in [backend/app/api/dependencies.py](backend/app/api/dependencies.py)) to extract org context from the authenticated token or request headers.
- Enforce at DB layer: either include `organization_id` in WHERE clauses or use row-level security (Postgres RLS) per organization.
- Suggested backend endpoints:
  - `POST /orgs` — create organization (initial admin user created or invited)
  - `POST /orgs/{org_id}/invite` — invite user to org
  - `POST /auth/login?org=slug` — login scoped to an org

Files to update (examples):
- [backend/app/api/auth.py](backend/app/api/auth.py) — include org-scoped auth flows.
- [backend/app/api/dependencies.py](backend/app/api/dependencies.py) — add middleware to load `current_org`.
- [backend/app/models/user.py](backend/app/models/user.py) — add `organization_id` or `organization_members` table.
- [backend/app/models/request.py](backend/app/models/request.py) and [backend/app/models/approval_log.py](backend/app/models/approval_log.py) — add `organization_id`.

**Organization onboarding flow**
1. Installer opens desktop client; user selects "Connect to central server" and provides base URL.
2. If the organization is new, user chooses "Create Organization" and provides org name + admin details.
3. The client calls `POST /orgs` to create the organization and the first admin user; server returns org slug and admin token.
4. Admin configures organization settings and invites team members.

Security and isolation recommendations:
- Validate every request on server side for `organization_id` membership.
- Use per-organization rate limits and logging.
- Consider separate database schemas for extremely high isolation (advanced), or PostgreSQL RLS for strong guarantees.

**Frontend / Desktop client**
- Options:
  - Electron: mature, supports full NodeJS ecosystem, easy to package the existing React app. Use `electron-builder` or `electron-forge`.
  - Tauri: smaller binary size, Rust-based core, uses the same web frontend.

Packaging steps (Electron example):
1. Add `electron` and a main process that loads `frontend/index.html` or the dev server during development.
2. Expose secure APIs from the renderer via a controlled IPC layer (do not allow arbitrary native calls).
3. Configure app settings to store the central server URL and local cache.
4. Build and sign installers for Windows/macOS/Linux using `electron-builder`.

Offline/Sync behavior:
- Option A (thin client): always online; desktop is only a native wrapper for the web UI.
- Option B (offline-capable): store writes locally, then sync with central server; implement conflict resolution and queued operations.

**Example environment variables for central server**
- `DATABASE_URL` — database connection
- `SECRET_KEY` — JWT signing secret
- `ALLOWED_HOSTS` / CORS origins — include desktop origins or set to allow CLI clients

**Deployment & scaling**
- The central server can be a single instance behind a load balancer; use a managed Postgres for the DB.
- For many organizations consider sharding or multi-tenant DB strategies.

**Migration checklist for this repo**
- [ ] Add `organizations` table and run migration.
- [ ] Add `organization_id` FK to `user`, `request`, and `approval_log`.
- [ ] Update all DB queries in `backend/app/services/requests.py` and similar to filter by `organization_id`.
- [ ] Add middleware in `backend/app/api/dependencies.py` to resolve `current_org` from token/header.
- [ ] Add API endpoints for org creation and invitations in `backend/app/api/users.py` or `auth.py`.
- [ ] Update `frontend/` to show org selection and onboarding flow.
- [ ] Add tests covering tenant isolation (attempt to read other org's data should be forbidden).

**Next steps I can take for you**
- Implement the DB migration and update the `user`, `request`, and `approval_log` models.
- Add middleware and example endpoints for org creation and admin onboarding.
- Scaffold the Electron/Tauri desktop wrapper and example packaging config.

If you want me to implement any of the above, tell me which item to start with and I will update the code and migrations.

---

Updated to add multi-organization and desktop packaging guidance.
