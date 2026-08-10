import { api } from '../api.js';
import { toast, badge } from '../utils.js';

export async function render() {
  const [summary, refs] = await Promise.all([
    api.get('/analytics/summary').catch(() => ({})),
    api.get('/referrals').catch(() => []),
  ]);

  const recent = refs.slice(0, 8).map(r => `
    <tr>
      <td><code style="font-size:.8rem">${r.id}</code></td>
      <td>${badge(r.status)}</td>
      <td>${r.specialty}</td>
      <td>${r.urgency}</td>
    </tr>`).join('');

  const notifications = await api.get('/notifications').catch(() => []);
  const notifRows = notifications.slice(0, 6).map(n => `
    <tr>
      <td>${n.recipient}</td>
      <td><span class="badge badge-ok">${n.channel}</span></td>
      <td style="max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${n.message}</td>
    </tr>`).join('');

  return `
    <h2 style="font-size:1.2rem;margin-bottom:1rem">Analytics & Insights</h2>

    <div class="grid-4" style="margin-bottom:1.2rem">
      <div class="stat-card"><div class="stat-value">${summary.total_referrals ?? 0}</div><div class="stat-label">Total Referrals</div></div>
      <div class="stat-card"><div class="stat-value" style="color:var(--accent)">${summary.submitted ?? 0}</div><div class="stat-label">Submitted</div></div>
      <div class="stat-card"><div class="stat-value" style="color:var(--success)">${summary.completed ?? 0}</div><div class="stat-label">Completed</div></div>
      <div class="stat-card"><div class="stat-value">${summary.total_patients ?? 0}</div><div class="stat-label">Patients</div></div>
    </div>

    <div class="page-grid">
      <div class="card">
        <div class="card-header"><span class="card-title">Recent Referrals</span></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Status</th><th>Specialty</th><th>Urgency</th></tr></thead>
            <tbody>${recent || '<tr><td colspan="4" style="color:var(--muted);text-align:center;padding:1.5rem">No referrals</td></tr>'}</tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <span class="card-title">Notifications Sent</span>
          <span class="badge badge-ok">${summary.notifications_sent ?? 0} total</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Recipient</th><th>Channel</th><th>Message</th></tr></thead>
            <tbody>${notifRows || '<tr><td colspan="3" style="color:var(--muted);text-align:center;padding:1.5rem">No notifications</td></tr>'}</tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top:1rem">
      <div class="card-header">
        <span class="card-title">Mock System Status</span>
        <button class="btn-secondary btn-sm" onclick="checkMocks()">Refresh</button>
      </div>
      <div id="mock-status" class="grid-4" style="margin-top:.5rem">
        <div class="stat-card" style="font-size:.82rem;color:var(--muted)">Checking…</div>
      </div>
    </div>`;
}

window.checkMocks = async () => {
  const systems = [
    { name: 'EHR', url: '/mock/ehr/health' },
    { name: 'Payer', url: '/mock/payer/health' },
    { name: 'Provider Dir', url: '/mock/directory/health' },
    { name: 'Scheduling', url: '/mock/scheduling/health' },
    { name: 'Notification', url: '/mock/notification/health' },
  ];
  const results = await Promise.all(systems.map(s =>
    api.get(s.url).then(d => ({ name: s.name, ok: true })).catch(() => ({ name: s.name, ok: false }))
  ));
  const box = document.getElementById('mock-status');
  if (!box) return;
  box.innerHTML = results.map(r => `
    <div class="stat-card">
      <div style="font-size:.9rem;font-weight:600">${r.name}</div>
      <div style="margin-top:.3rem"><span class="badge ${r.ok ? 'badge-ok' : 'badge-danger'}">${r.ok ? 'Online' : 'Offline'}</span></div>
    </div>`).join('');
};

// Auto-check mocks on load
setTimeout(() => { if (document.getElementById('mock-status')) window.checkMocks(); }, 300);
