import { api } from '../api.js';
import { toast, badge, pretty } from '../utils.js';

export async function render() {
  const patients = await api.get('/patients').catch(() => []);
  const rows = patients.map(p => `
    <tr>
      <td><strong>${p.first_name} ${p.last_name}</strong></td>
      <td>${p.email}</td>
      <td>${p.mrn || '-'}</td>
      <td>${p.phone || '-'}</td>
      <td><a href="#/referrals?patient_id=${p.id}" class="btn-secondary btn-sm" style="border-radius:8px;padding:.25rem .6rem;font-size:.78rem">View referrals</a></td>
    </tr>`).join('');

  return `
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem">
      <div><h2 style="font-size:1.2rem;margin-bottom:.2rem">Patients</h2><p style="color:var(--muted);font-size:.85rem">${patients.length} registered</p></div>
      <button class="btn-primary" onclick="showCreatePatient()">+ New patient</button>
    </div>

    <div id="create-patient-form" class="card hidden" style="margin-bottom:1rem">
      <div class="card-header"><span class="card-title">Register patient</span><button class="btn-secondary btn-sm" onclick="hideCreatePatient()">✕</button></div>
      <div class="grid-2">
        <label>First name<input id="pf" value="Ayesha" /></label>
        <label>Last name<input id="pl" value="Khan" /></label>
        <label>Email<input id="pe" value="ayesha.khan@example.com" /></label>
        <label>Phone<input id="pp" value="+1-555-0101" /></label>
        <label>Date of birth<input id="pd" type="date" value="1988-04-12" /></label>
        <label>MRN<input id="pm" value="MRN20260810" /></label>
      </div>
      <div class="actions-row">
        <button class="btn-primary" onclick="createPatient()">Create patient</button>
        <div id="patient-msg" style="align-self:center;font-size:.84rem;color:var(--muted)"></div>
      </div>
    </div>

    <div class="table-wrap">
      <table>
        <thead><tr><th>Name</th><th>Email</th><th>MRN</th><th>Phone</th><th>Actions</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="5" style="color:var(--muted);text-align:center;padding:2rem">No patients yet</td></tr>'}</tbody>
      </table>
    </div>`;
}

window.showCreatePatient = () => document.getElementById('create-patient-form').classList.remove('hidden');
window.hideCreatePatient = () => document.getElementById('create-patient-form').classList.add('hidden');
window.createPatient = async () => {
  try {
    const p = await api.post('/patients', {
      first_name: document.getElementById('pf').value,
      last_name:  document.getElementById('pl').value,
      email:      document.getElementById('pe').value,
      phone:      document.getElementById('pp').value,
      dob:        document.getElementById('pd').value,
      mrn:        document.getElementById('pm').value,
    });
    toast(`Patient created: ${p.id}`, 'ok');
    document.getElementById('patient-msg').textContent = `✓ Created: ${p.id}`;
  } catch(e) { toast(e.message, 'err'); }
};
