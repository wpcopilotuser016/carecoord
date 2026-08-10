import { api } from '../api.js';
import { toast, badge, pretty } from '../utils.js';

export async function render(path) {
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const patientFilter = params.get('patient_id') || '';
  const url = patientFilter ? `/referrals?patient_id=${patientFilter}` : '/referrals';
  const referrals = await api.get(url).catch(() => []);

  const rows = referrals.map(r => `
    <tr>
      <td><code style="font-size:.82rem">${r.id}</code></td>
      <td>${badge(r.status)}</td>
      <td>${r.specialty}</td>
      <td>${(r.diagnosis_codes || []).join(', ') || '-'}</td>
      <td>${r.urgency}</td>
      <td>
        <button class="btn-secondary btn-sm" onclick='viewReferral(${JSON.stringify(r)})'>View</button>
        ${r.status === 'DRAFT' ? `<button class="btn-primary btn-sm" style="margin-left:.3rem" onclick="submitReferral('${r.id}')">Submit</button>` : ''}
      </td>
    </tr>`).join('');

  return `
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem">
      <div><h2 style="font-size:1.2rem;margin-bottom:.2rem">Referrals${patientFilter ? ' — filtered' : ''}</h2><p style="color:var(--muted);font-size:.85rem">${referrals.length} referrals</p></div>
      <button class="btn-primary" onclick="showCreateReferral()">+ New referral</button>
    </div>

    <div id="create-ref-form" class="card hidden" style="margin-bottom:1rem">
      <div class="card-header"><span class="card-title">Create referral</span><button class="btn-secondary btn-sm" onclick="hideCreateReferral()">✕</button></div>
      <div class="grid-2">
        <label>Patient ID<input id="rp" placeholder="PAT-..." /></label>
        <label>Specialty<input id="rs" value="Cardiology" /></label>
        <label>Diagnosis codes (comma separated)<input id="rd" value="I20.9" /></label>
        <label>Urgency
          <select id="ru"><option>ROUTINE</option><option>URGENT</option><option>EMERGENT</option></select>
        </label>
        <label class="span-2">Symptoms<textarea id="rsym" rows="2">Persistent chest discomfort and fatigue</textarea></label>
        <label class="span-2">Clinical summary<textarea id="rcs" rows="2">Patient needs specialist evaluation for cardiac symptoms.</textarea></label>
      </div>
      <div class="actions-row">
        <button class="btn-primary" onclick="createReferral()">Create</button>
        <div id="ref-msg" style="align-self:center;font-size:.84rem;color:var(--muted)"></div>
      </div>
    </div>

    <div class="table-wrap" style="margin-bottom:1rem">
      <table>
        <thead><tr><th>ID</th><th>Status</th><th>Specialty</th><th>Codes</th><th>Urgency</th><th>Actions</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="6" style="color:var(--muted);text-align:center;padding:2rem">No referrals yet</td></tr>'}</tbody>
      </table>
    </div>

    <div id="ref-detail" class="card hidden">
      <div class="card-header"><span class="card-title">Referral detail</span><button class="btn-secondary btn-sm" onclick="document.getElementById('ref-detail').classList.add('hidden')">✕</button></div>
      <pre id="ref-detail-content" class="output-box"></pre>
    </div>`;
}

window.showCreateReferral = () => document.getElementById('create-ref-form').classList.remove('hidden');
window.hideCreateReferral = () => document.getElementById('create-ref-form').classList.add('hidden');

window.createReferral = async () => {
  try {
    const codes = document.getElementById('rd').value.split(',').map(s => s.trim()).filter(Boolean);
    const r = await api.post('/referrals', {
      patient_id: document.getElementById('rp').value,
      specialty:  document.getElementById('rs').value,
      diagnosis_codes: codes,
      urgency:    document.getElementById('ru').value,
      symptoms:   document.getElementById('rsym').value,
      clinical_summary: document.getElementById('rcs').value,
    });
    toast(`Referral created: ${r.id}`, 'ok');
    document.getElementById('ref-msg').textContent = `✓ ${r.id}`;
  } catch(e) { toast(e.message, 'err'); }
};

window.submitReferral = async (id) => {
  try {
    const r = await api.post(`/referrals/${id}/submit`);
    toast(`${id} submitted — AI workflow started`, 'ok');
  } catch(e) { toast(e.message, 'err'); }
};

window.viewReferral = (r) => {
  const box = document.getElementById('ref-detail');
  box.classList.remove('hidden');
  document.getElementById('ref-detail-content').textContent = JSON.stringify(r, null, 2);
  box.scrollIntoView({ behavior: 'smooth' });
};
