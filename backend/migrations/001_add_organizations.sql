-- Migration: add organizations table and organization_id FK to user, requests, approval_logs
CREATE TABLE IF NOT EXISTS organizations (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Note: table names in this project are users, requests, approval_logs
ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE IF EXISTS requests ADD COLUMN IF NOT EXISTS organization_id INTEGER REFERENCES organizations(id);
ALTER TABLE IF EXISTS approval_logs ADD COLUMN IF NOT EXISTS organization_id INTEGER REFERENCES organizations(id);

-- Optional: create index for faster tenant lookups
CREATE INDEX IF NOT EXISTS idx_users_org ON users (organization_id);
CREATE INDEX IF NOT EXISTS idx_requests_org ON requests (organization_id);
CREATE INDEX IF NOT EXISTS idx_approval_logs_org ON approval_logs (organization_id);
