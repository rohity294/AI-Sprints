import { useEffect, useState } from 'react';

const CATEGORIES = [
  'ATM_ISSUE', 'CARD_ISSUE', 'CREDIT_CARD', 'DEBIT_CARD', 'FRAUD',
  'LOAN', 'MORTGAGE', 'ONLINE_BANKING', 'SERVICE', 'PRODUCT', 'BILLING', 'OTHER',
];

async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : 'Request failed';
    throw new Error(detail + ' (' + res.status + ')');
  }
  return data;
}

function asList(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.complaints)) return data.complaints;
  if (Array.isArray(data?.customers)) return data.customers;
  if (Array.isArray(data?.items)) return data.items;
  return [];
}

function Field({ label, value }) {
  if (value === null || value === undefined || value === '') return null;
  return (
    <div className="field">
      <span>{label}</span>
      <strong>{typeof value === 'object' ? JSON.stringify(value) : String(value)}</strong>
    </div>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(null);
  const [passcode, setPasscode] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState('dashboard');
  const [complaints, setComplaints] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [selected, setSelected] = useState(null);
  const [review, setReview] = useState(null);
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState({ customer_id: '', category: 'OTHER', subject: '', complaint_text: '' });
  const [prompt, setPrompt] = useState('');
  const [answer, setAnswer] = useState(null);

  useEffect(() => {
    api('/auth/me').then((d) => setAuthed(Boolean(d.authenticated))).catch(() => setAuthed(false));
  }, []);

  async function loadData() {
    const [c, u] = await Promise.all([api('/complaint/all'), api('/customer/all')]);
    setComplaints(asList(c));
    setCustomers(asList(u));
  }

  useEffect(() => {
    if (authed) loadData().catch((e) => setError(e.message));
  }, [authed]);

  async function login(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      await api('/auth/login', { method: 'POST', body: JSON.stringify({ passcode }) });
      setPasscode(''); setAuthed(true);
    } catch {
      setError('Incorrect passcode. Please try again.');
    } finally { setBusy(false); }
  }

  async function logout() {
    await api('/auth/logout', { method: 'POST' }).catch(() => {});
    setAuthed(false); setComplaints([]); setCustomers([]); setSelected(null);
  }

  async function openComplaint(id) {
    setError(''); setReview(null);
    try {
      const detail = await api('/complaint/' + id);
      setSelected(detail.complaint || detail);
      setTab('detail');
    } catch (e) { setError(e.message); }
  }

  async function createWithAgent(e) {
    e.preventDefault();
    setBusy(true); setError(''); setNotice('');
    try {
      const composedMessage = form.subject.trim()
        ? `${form.subject.trim()}\n\n${form.complaint_text.trim()}`
        : form.complaint_text.trim();
      const payload = {
        customer_id: form.customer_id,
        category: form.category,
        customer_message: composedMessage,
      };
      const result = await api('/complaint/create/agent', { method: 'POST', body: JSON.stringify(payload) });
      setNotice('Investigation started. Result: ' + JSON.stringify(result));
      await loadData();
      setTab('dashboard');
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }

  async function loadReview() {
    if (!selected) return;
    setBusy(true); setError('');
    try {
      const id = selected.complaint_id || selected.id;
      setReview(await api('/review/' + id));
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function decide(approved) {
    if (!selected) return;
    setBusy(true); setError('');
    try {
      const id = selected.complaint_id || selected.id;
      const reviewerId = selected.assigned_to || 'EMP-REVIEWER';
      const result = await api('/review/' + id + '/approval', {
        method: 'POST',
        body: JSON.stringify({
          employee_id: reviewerId,
          status: approved ? 'UNDER_REVIEW' : 'ESCALATED',
          final_outcome: approved ? 'UPHOLD' : 'DECLINE',
          comments: approved ? 'Approved in demo UI' : 'Rejected in demo UI',
        }),
      });
      setNotice('Review decision saved: ' + JSON.stringify(result));
      await loadData();
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function askPolicy(e) {
    e.preventDefault();
    setBusy(true); setError(''); setAnswer(null);
    try {
      const userId = selected?.customer_id || form.customer_id || 'demo-user';
      setAnswer(await api('/complaints/prompt', {
        method: 'POST',
        body: JSON.stringify({ user_id: userId, question: prompt }),
      }));
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }

  if (authed === null) return <main className="center"><p>Loading BankCRS…</p></main>;

  if (!authed) {
    return (
      <main className="loginWrap">
        <section className="loginCard">
          <div className="brand">🏦 BankCRS</div>
          <h1>Complaint Resolution Demo</h1>
          <p>Enter the demo passcode to access the complaint investigation workspace.</p>
          <form onSubmit={login}>
            <label>Passcode
              <input type="password" autoComplete="current-password" value={passcode}
                onChange={(e) => setPasscode(e.target.value)} required />
            </label>
            {error && <p className="error">{error}</p>}
            <button disabled={busy}>{busy ? 'Checking…' : 'Sign in'}</button>
          </form>
          <small>Demo data only. Sessions expire after 8 hours.</small>
        </section>
      </main>
    );
  }

  const open = complaints.filter((c) => !['RESOLVED', 'CLOSED'].includes(String(c.status || '').toUpperCase())).length;

  return (
    <div className="shell">
      <header>
        <div className="brand">🏦 BankCRS</div>
        <nav>
          {['dashboard', 'new', 'policy', 'customers'].map((t) => (
            <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>
              {t === 'new' ? 'New investigation' : t === 'policy' ? 'Policy search' : t[0].toUpperCase() + t.slice(1)}
            </button>
          ))}
        </nav>
        <button onClick={logout}>Sign out</button>
      </header>

      {error && <p className="banner error">{error}</p>}
      {notice && <p className="banner ok">{notice}</p>}

      {tab === 'dashboard' && (
        <main>
          <h1>Complaint dashboard</h1>
          <section className="stats">
            <article><span>Total complaints</span><strong>{complaints.length}</strong></article>
            <article><span>Open</span><strong>{open}</strong></article>
            <article><span>Customers</span><strong>{customers.length}</strong></article>
          </section>
          <section className="card">
            <div className="rowBetween"><h2>Complaints</h2><button onClick={() => loadData()}>Refresh</button></div>
            <table>
              <thead><tr><th>ID</th><th>Customer</th><th>Category</th><th>Message</th><th>Status</th><th>Priority</th></tr></thead>
              <tbody>
                {complaints.map((c) => {
                  const id = c.complaint_id || c.id;
                  return (
                    <tr key={id} onClick={() => openComplaint(id)}>
                      <td>{id}</td><td>{c.customer_id}</td><td>{c.category}</td>
                      <td>{c.customer_message || c.subject || c.title || '—'}</td><td>{c.status || '—'}</td><td>{c.priority || c.severity || '—'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {complaints.length === 0 && <p>No complaints returned by the API yet.</p>}
          </section>
        </main>
      )}

      {tab === 'detail' && selected && (
        <main>
          <button onClick={() => setTab('dashboard')}>← Back to dashboard</button>
          <h1>Complaint #{selected.complaint_id || selected.id}</h1>
          <section className="card grid">
            {Object.entries(selected).map(([k, v]) => <Field key={k} label={k} value={v} />)}
          </section>
          <section className="card">
            <h2>Reviewer decision</h2>
            <p>Load the agent review, then approve or reject the proposed resolution.</p>
            <div className="actions">
              <button onClick={loadReview} disabled={busy}>Load review</button>
              <button className="primary" onClick={() => decide(true)} disabled={busy}>Approve</button>
              <button className="danger" onClick={() => decide(false)} disabled={busy}>Reject</button>
            </div>
            {review && <pre>{JSON.stringify(review, null, 2)}</pre>}
          </section>
        </main>
      )}

      {tab === 'new' && (
        <main>
          <h1>New complaint investigation</h1>
          <form className="card form" onSubmit={createWithAgent}>
            <label>Customer
              <select required value={form.customer_id} onChange={(e) => setForm({ ...form, customer_id: e.target.value })}>
                <option value="">Select a customer…</option>
                {customers.map((u) => {
                  const id = u.customer_id || u.id;
                  const name = u.full_name || u.name || u.email || ('Customer ' + id);
                  return <option key={id} value={id}>{id} — {name}</option>;
                })}
              </select>
            </label>
            <label>Category
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </label>
            <label>Subject
              <input required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
            </label>
            <label>Complaint details
              <textarea required rows="6" value={form.complaint_text}
                onChange={(e) => setForm({ ...form, complaint_text: e.target.value })} />
            </label>
            <button className="primary" disabled={busy}>{busy ? 'Investigating…' : 'Create and run agent investigation'}</button>
          </form>
        </main>
      )}

      {tab === 'policy' && (
        <main>
          <h1>Policy search (RAG)</h1>
          <form className="card form" onSubmit={askPolicy}>
            <label>Ask about banking policy
              <textarea required rows="4" value={prompt} onChange={(e) => setPrompt(e.target.value)}
                placeholder="What is the policy for unauthorized debit card transactions?" />
            </label>
            <button className="primary" disabled={busy}>{busy ? 'Searching…' : 'Search policy documents'}</button>
          </form>
          {answer && <section className="card"><h2>Answer</h2><pre>{JSON.stringify(answer, null, 2)}</pre></section>}
        </main>
      )}

      {tab === 'customers' && (
        <main>
          <h1>Customers</h1>
          <section className="card">
            <table>
              <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Details</th></tr></thead>
              <tbody>
                {customers.map((u) => {
                  const id = u.customer_id || u.id;
                  return <tr key={id}><td>{id}</td><td>{u.full_name || u.name || '—'}</td><td>{u.email || '—'}</td><td>{JSON.stringify(u)}</td></tr>;
                })}
              </tbody>
            </table>
          </section>
        </main>
      )}
    </div>
  );
}
