import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const DEFAULT_API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const SESSION_KEY = "approval_workflow_session";
const CONFIG_KEY = "approval_workflow_config";

const statusLabels = {
  PENDING_LOWER: "Pending Lower Approval",
  PENDING_MIDDLE: "Pending Middle Approval",
  PENDING_HIGHER: "Pending Higher Approval",
  APPROVED: "Approved",
  REJECTED: "Rejected",
};

const roleLabels = {
  USER: "User",
  LOWER: "Lower Approver",
  MIDDLE: "Middle Approver",
  HIGHER: "Higher Approver",
};

function documentUrl(path) {
  if (!path) return "";
  const cleanPath = path.replace(/\\/g, "/").replace(/^backend\//, "");
  return `${API_BASE}/${cleanPath.replace(/^\/+/, "")}`;
}

function isPdf(path) {
  return path?.toLowerCase().endsWith(".pdf");
}

function getStoredSession() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY));
  } catch {
    return null;
  }
}

function getConfig() {
  try {
    return JSON.parse(localStorage.getItem(CONFIG_KEY)) || {};
  } catch {
    return {};
  }
}

function saveConfig(cfg) {
  localStorage.setItem(CONFIG_KEY, JSON.stringify(cfg));
}

function getApiBase() {
  const cfg = getConfig();
  return cfg.api_base || DEFAULT_API_BASE;
}

function getOrgSlug() {
  const cfg = getConfig();
  return cfg.org_slug || null;
}

async function apiRequest(path, options = {}, token) {
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const orgSlug = getOrgSlug();
  if (orgSlug) headers.set("X-Org-Slug", orgSlug);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${getApiBase()}${path}`, { ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message = typeof payload === "object" ? payload.detail : payload;
    throw new Error(message || "Request failed");
  }
  return payload;
}

function App() {
  const [session, setSession] = useState(getStoredSession);

  function saveSession(nextSession) {
    setSession(nextSession);
    localStorage.setItem(SESSION_KEY, JSON.stringify(nextSession));
  }

  function logout() {
    localStorage.removeItem(SESSION_KEY);
    setSession(null);
  }

  if (!session) {
    return <LoginScreen onLogin={saveSession} />;
  }

  return <Workspace session={session} onLogout={logout} />;
}

function LoginScreen({ onLogin }) {
  const cfg = getConfig();
  const [form, setForm] = useState({ user_id: "", password: "" });
  const [bootstrap, setBootstrap] = useState({
    user_id: "",
    password: "",
    full_name: "",
    role: "HIGHER",
  });
  const [server, setServer] = useState(cfg.api_base || DEFAULT_API_BASE);
  const [orgSlug, setOrgSlug] = useState(cfg.org_slug || "");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submitLogin(event) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      // persist server and org settings
      saveConfig({ api_base: server, org_slug: orgSlug });
      const payload = { ...form, org_slug: orgSlug || undefined };
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      onLogin(data);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function submitBootstrap(event) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await apiRequest("/api/users/bootstrap", {
        method: "POST",
        body: JSON.stringify(bootstrap),
      });
      setMessage("First higher approver created. Sign in with that account.");
      setForm({ user_id: bootstrap.user_id, password: "" });
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-panel">
        <div className="brand-block">
          <p className="eyebrow">Document Governance</p>
          <h1>Approval Workflow</h1>
          <p>
            Controlled request submission, staged authorization, and audit-ready
            decision history for internal document approvals.
          </p>
        </div>

        <form className="form-card" onSubmit={submitLogin}>
          <div>
            <h2>Sign in</h2>
            <p>Use your assigned workflow account.</p>
          </div>
          <label>
            Server URL
            <input value={server} onChange={(e) => setServer(e.target.value)} />
          </label>
          <label>
            Organization slug (optional)
            <input value={orgSlug} onChange={(e) => setOrgSlug(e.target.value)} />
          </label>
          <label>
            User ID
            <input
              value={form.user_id}
              onChange={(event) =>
                setForm({ ...form, user_id: event.target.value })
              }
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={form.password}
              onChange={(event) =>
                setForm({ ...form, password: event.target.value })
              }
              autoComplete="current-password"
              required
            />
          </label>
          <button type="submit" className="primary-button" disabled={busy}>
            {busy ? "Working..." : "Sign in"}
          </button>
          {message && <div className="notice">{message}</div>}
        </form>
      </section>

      <section className="bootstrap-panel">
        <form onSubmit={submitBootstrap}>
          <h2>First-time setup</h2>
          <p>Create the first higher approver if the users table is empty.</p>
          <div className="form-grid">
            <label>
              Full name
              <input
                value={bootstrap.full_name}
                onChange={(event) =>
                  setBootstrap({ ...bootstrap, full_name: event.target.value })
                }
                required
              />
            </label>
            <label>
              User ID
              <input
                value={bootstrap.user_id}
                onChange={(event) =>
                  setBootstrap({ ...bootstrap, user_id: event.target.value })
                }
                required
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={bootstrap.password}
                onChange={(event) =>
                  setBootstrap({ ...bootstrap, password: event.target.value })
                }
                required
                minLength={8}
              />
            </label>
          </div>
          <button type="submit" className="secondary-button" disabled={busy}>
            Create higher approver
          </button>
        </form>
        <hr />
        <CreateOrgPanel server={server} orgSlug={orgSlug} setServer={setServer} setOrgSlug={setOrgSlug} onLogin={onLogin} />
      </section>
    </main>
  );
}

function CreateOrgPanel({ server, orgSlug, setServer, setOrgSlug, onLogin }) {
  const [form, setForm] = useState({ name: "", slug: orgSlug || "" });
  const [admin, setAdmin] = useState({ user_id: "", password: "", full_name: "" });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function createOrg(e) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      // persist server/org
      saveConfig({ api_base: server, org_slug: form.slug });
      await apiRequest("/api/orgs", {
        method: "POST",
        body: JSON.stringify({
          name: form.name,
          slug: form.slug,
          admin_user_id: admin.user_id,
          admin_password: admin.password,
          admin_full_name: admin.full_name,
        }),
      });
      // auto-login admin
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ user_id: admin.user_id, password: admin.password, org_slug: form.slug }),
      });
      onLogin(data);
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={createOrg}>
      <h3>Create organization</h3>
      <label>
        Organization name
        <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
      </label>
      <label>
        Organization slug
        <input value={form.slug} onChange={(e) => { setForm({ ...form, slug: e.target.value }); setOrgSlug(e.target.value); }} required />
      </label>
      <h4>Admin account</h4>
      <label>
        Admin user ID
        <input value={admin.user_id} onChange={(e) => setAdmin({ ...admin, user_id: e.target.value })} required />
      </label>
      <label>
        Admin full name
        <input value={admin.full_name} onChange={(e) => setAdmin({ ...admin, full_name: e.target.value })} required />
      </label>
      <label>
        Admin password
        <input type="password" value={admin.password} onChange={(e) => setAdmin({ ...admin, password: e.target.value })} required minLength={8} />
      </label>
      <button className="secondary-button" type="submit" disabled={busy}>{busy ? 'Creating...' : 'Create organization and admin'}</button>
      {message && <div className="notice">{message}</div>}
    </form>
  );
}

function Workspace({ session, onLogout }) {
  const [activeView, setActiveView] = useState(
    session.role === "USER" ? "my" : "pending",
  );

  const views = useMemo(() => {
    const base =
      session.role === "USER"
        ? [
            ["my", "My Requests"],
            ["new", "New Request"],
          ]
        : [["pending", "Approval Queue"]];
    if (session.role === "HIGHER") {
      base.push(["requests", "All Requests"]);
      base.push(["users", "Users"]);
    }
    return base;
  }, [session.role]);

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="product-mark">
          <span>AW</span>
          <div>
            <strong>Approval Workflow</strong>
            <small>Corporate Control Desk</small>
          </div>
        </div>
        <nav>
          {views.map(([key, label]) => (
            <button
              key={key}
              className={activeView === key ? "nav-active" : ""}
              onClick={() => setActiveView(key)}
            >
              {label}
            </button>
          ))}
        </nav>
      </aside>

      <section className="content-shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">{roleLabels[session.role]}</p>
            <h1>{session.full_name}</h1>
          </div>
          <button className="secondary-button compact" onClick={onLogout}>
            Sign out
          </button>
        </header>

        {activeView === "my" && <MyRequests session={session} />}
        {activeView === "new" && <NewRequest session={session} />}
        {activeView === "pending" && <ApprovalQueue session={session} />}
        {activeView === "requests" && <RequestArchive session={session} />}
        {activeView === "users" && <UserAdmin session={session} />}
      </section>
    </main>
  );
}

function MyRequests({ session }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/api/requests/my", {}, session.access_token)
      .then(setItems)
      .catch((error) => setError(error.message));
  }, [session.access_token]);

  return (
    <Panel title="My Requests" subtitle="Status and approval history.">
      {error && <div className="notice error">{error}</div>}
      <RequestTable items={items} emptyText="No requests submitted yet." />
    </Panel>
  );
}

function NewRequest({ session }) {
  const [form, setForm] = useState({
    document_name: "",
    document_description: "",
    request_message: "",
    document: null,
  });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const payload = new FormData();
    payload.append("document_name", form.document_name);
    payload.append("document_description", form.document_description);
    payload.append("request_message", form.request_message);
    payload.append("document", form.document);

    try {
      const created = await apiRequest(
        "/api/requests",
        { method: "POST", body: payload },
        session.access_token,
      );
      setMessage(`Created ${created.request_id}`);
      setForm({
        document_name: "",
        document_description: "",
        request_message: "",
        document: null,
      });
      event.target.reset();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Panel title="New Request" subtitle="Submit a document for staged approval.">
      <form className="business-form" onSubmit={submit}>
        <label>
          Document name
          <input
            value={form.document_name}
            onChange={(event) =>
              setForm({ ...form, document_name: event.target.value })
            }
            required
          />
        </label>
        <label>
          Description
          <textarea
            value={form.document_description}
            onChange={(event) =>
              setForm({ ...form, document_description: event.target.value })
            }
            rows="4"
          />
        </label>
        <label>
          Request message
          <textarea
            value={form.request_message}
            onChange={(event) =>
              setForm({ ...form, request_message: event.target.value })
            }
            rows="4"
          />
        </label>
        <label>
          Document
          <input
            type="file"
            accept=".pdf,.doc,.docx"
            onChange={(event) =>
              setForm({ ...form, document: event.target.files[0] })
            }
            required
          />
        </label>
        <button type="submit" className="primary-button" disabled={busy}>
          {busy ? "Submitting..." : "Submit request"}
        </button>
        {message && <div className="notice">{message}</div>}
      </form>
    </Panel>
  );
}

function ApprovalQueue({ session }) {
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);
  const [comments, setComments] = useState("");
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState("");

  async function load() {
    try {
      setItems(await apiRequest("/api/requests/pending", {}, session.access_token));
    } catch (error) {
      setMessage(error.message);
    }
  }

  useEffect(() => {
    load();
  }, [session.access_token]);

  async function decide(action) {
    if (!selected) return;
    const path = `/api/requests/${selected.request_id}/${action}`;
    const body =
      action === "reject"
        ? { reason, comments }
        : { comments };

    try {
      await apiRequest(
        path,
        { method: "POST", body: JSON.stringify(body) },
        session.access_token,
      );
      setMessage(`${selected.request_id} updated.`);
      setSelected(null);
      setComments("");
      setReason("");
      await load();
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <Panel title="Approval Queue" subtitle="Requests waiting at your level.">
      {message && <div className="notice">{message}</div>}
      <div className="split-layout">
        <RequestTable items={items} onSelect={setSelected} selected={selected} />
        <section className="decision-panel">
          <h3>Decision</h3>
          {selected ? (
            <>
              <p className="selected-id">{selected.request_id}</p>
              <p>{selected.document_name}</p>
              <DocumentPreview request={selected} />
              <label>
                Comments
                <textarea
                  value={comments}
                  onChange={(event) => setComments(event.target.value)}
                  rows="4"
                />
              </label>
              <label>
                Rejection reason
                <textarea
                  value={reason}
                  onChange={(event) => setReason(event.target.value)}
                  rows="3"
                />
              </label>
              <div className="action-row">
                <button className="primary-button" onClick={() => decide("approve")}>
                  Approve
                </button>
                <button
                  className="danger-button"
                  onClick={() => decide("reject")}
                  disabled={!reason.trim()}
                >
                  Reject
                </button>
              </div>
            </>
          ) : (
            <p className="muted">Select a request to record a decision.</p>
          )}
        </section>
      </div>
    </Panel>
  );
}

function RequestArchive({ session }) {
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    apiRequest("/api/requests", {}, session.access_token)
      .then((data) => {
        setItems(data);
        setSelected(data[0] || null);
      })
      .catch((error) => setMessage(error.message));
  }, [session.access_token]);

  return (
    <Panel title="All Requests" subtitle="Stored request records and document history.">
      {message && <div className="notice">{message}</div>}
      <div className="split-layout">
        <RequestTable items={items} onSelect={setSelected} selected={selected} />
        <section className="decision-panel">
          <h3>Request Data</h3>
          {selected ? (
            <>
              <p className="selected-id">{selected.request_id}</p>
              <p>{selected.document_name}</p>
              <p className="muted">{selected.document_description || "No description."}</p>
              <p>{selected.request_message || "No request message."}</p>
              <StatusBadge status={selected.status} />
              <DocumentPreview request={selected} />
            </>
          ) : (
            <p className="muted">Select a request to view stored details.</p>
          )}
        </section>
      </div>
    </Panel>
  );
}

function DocumentPreview({ request }) {
  if (!request?.document_path) {
    return <div className="empty-state compact-empty">No document uploaded.</div>;
  }

  const url = documentUrl(request.document_path);
  return (
    <div className="document-preview">
      <div className="document-preview-heading">
        <strong>Document Preview</strong>
        <a href={url} target="_blank" rel="noreferrer">
          Open
        </a>
      </div>
      {isPdf(request.document_path) ? (
        <iframe title={`Preview ${request.request_id}`} src={url} />
      ) : (
        <div className="empty-state compact-empty">
          Preview is available for PDFs. Open this document in a new tab.
        </div>
      )}
    </div>
  );
}

function UserAdmin({ session }) {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState({
    user_id: "",
    password: "",
    full_name: "",
    role: "USER",
  });
  const [editingId, setEditingId] = useState(null);
  const [message, setMessage] = useState("");

  async function load() {
    setUsers(await apiRequest("/api/users", {}, session.access_token));
  }

  useEffect(() => {
    load().catch((error) => setMessage(error.message));
  }, [session.access_token]);

  async function submit(event) {
    event.preventDefault();
    try {
      const payload = { ...form };
      if (editingId && !payload.password) {
        delete payload.password;
      }
      await apiRequest(
        editingId ? `/api/users/${editingId}` : "/api/users",
        {
          method: editingId ? "PATCH" : "POST",
          body: JSON.stringify(payload),
        },
        session.access_token,
      );
      setMessage(editingId ? "User updated." : "User created.");
      resetForm();
      await load();
    } catch (error) {
      setMessage(error.message);
    }
  }

  function editUser(user) {
    setEditingId(user.id);
    setForm({
      user_id: user.user_id,
      password: "",
      full_name: user.full_name,
      role: user.role,
    });
    setMessage("");
  }

  function resetForm() {
    setEditingId(null);
    setForm({ user_id: "", password: "", full_name: "", role: "USER" });
  }

  async function deleteUser(user) {
    if (!window.confirm(`Delete ${user.full_name}?`)) return;
    try {
      await apiRequest(
        `/api/users/${user.id}`,
        { method: "DELETE" },
        session.access_token,
      );
      setMessage("User deleted.");
      if (editingId === user.id) resetForm();
      await load();
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <Panel title="Users" subtitle="Create, edit, and delete workflow accounts.">
      <form className="inline-form" onSubmit={submit}>
        <input
          placeholder="Full name"
          value={form.full_name}
          onChange={(event) => setForm({ ...form, full_name: event.target.value })}
          required
        />
        <input
          placeholder="User ID"
          value={form.user_id}
          onChange={(event) => setForm({ ...form, user_id: event.target.value })}
          required
        />
        <input
          type="password"
          placeholder={editingId ? "New password (optional)" : "Password"}
          value={form.password}
          onChange={(event) => setForm({ ...form, password: event.target.value })}
          minLength={8}
          required={!editingId}
        />
        <select
          value={form.role}
          onChange={(event) => setForm({ ...form, role: event.target.value })}
        >
          <option value="USER">User</option>
          <option value="LOWER">Lower Approver</option>
          <option value="MIDDLE">Middle Approver</option>
          <option value="HIGHER">Higher Approver</option>
        </select>
        <button className="primary-button">{editingId ? "Update" : "Create"}</button>
        {editingId && (
          <button type="button" className="secondary-button" onClick={resetForm}>
            Cancel
          </button>
        )}
      </form>
      {message && <div className="notice">{message}</div>}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>User ID</th>
              <th>Role</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id}>
                <td>{user.full_name}</td>
                <td>{user.user_id}</td>
                <td>{roleLabels[user.role]}</td>
                <td>{new Date(user.created_at).toLocaleString()}</td>
                <td>
                  <div className="table-actions">
                    <button className="secondary-button compact" onClick={() => editUser(user)}>
                      Edit
                    </button>
                    <button className="danger-button compact" onClick={() => deleteUser(user)}>
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function RequestTable({ items, emptyText, onSelect, selected }) {
  if (!items.length) {
    return <div className="empty-state">{emptyText || "No pending requests."}</div>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Request ID</th>
            <th>Document</th>
            <th>Submitted By</th>
            <th>Status</th>
            <th>Submitted</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item.id}
              className={
                selected?.id === item.id || item.status === "REJECTED"
                  ? "row-emphasis"
                  : ""
              }
              onClick={() => onSelect?.(item)}
            >
              <td>{item.request_id}</td>
              <td>{item.document_name}</td>
              <td>{item.submitter?.full_name || "-"}</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td>{new Date(item.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StatusBadge({ status }) {
  return <span className={`status status-${status}`}>{statusLabels[status]}</span>;
}

function Panel({ title, subtitle, children }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
      </div>
      {children}
    </section>
  );
}

createRoot(document.getElementById("root")).render(<App />);
