import { api } from '../api.js';
import { toast } from '../utils.js';

const history = [];

export function render() {
  return `
    <h2 style="font-size:1.2rem;margin-bottom:1rem">AI Chat Assistant <span class="badge badge-info">LangGraph + FastApiMCP</span></h2>
    <div class="page-grid">
      <div class="card" style="display:flex;flex-direction:column;gap:1rem">
        <div class="card-header" style="margin-bottom:0"><span class="card-title">Conversation</span></div>
        <div id="chat-history" class="chat-history" style="min-height:200px"></div>
        <div>
          <label>Referral ID (optional)<input id="chat-rid" placeholder="REF-..." style="margin-bottom:.6rem"/></label>
          <label>Message<textarea id="chat-msg" rows="3" placeholder="e.g. What should I do next for this referral?">What should I do next for this referral?</textarea></label>
          <div class="actions-row"><button class="btn-primary" onclick="sendChat()">Send message</button></div>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:1rem">
        <div class="card">
          <div class="card-header"><span class="card-title">AI Tools</span></div>

          <div style="border:1px solid var(--border);border-radius:12px;padding:.9rem;margin-bottom:.8rem">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:.6rem">
              <b style="font-size:.9rem">Specialist Recommend</b>
              <span class="badge badge-info">Agent</span>
            </div>
            <label>Diagnosis codes<input id="rec-codes" value="I20.9, E11.9" style="margin-bottom:.5rem"/></label>
            <label>Location<input id="rec-loc" value="New York" /></label>
            <div class="actions-row"><button class="btn-primary" onclick="doRecommend()">Recommend</button></div>
          </div>

          <div style="border:1px solid var(--border);border-radius:12px;padding:.9rem;margin-bottom:.8rem">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:.6rem">
              <b style="font-size:.9rem">Summarize Referral</b>
              <span class="badge badge-info">Agent</span>
            </div>
            <label>Referral ID<input id="sum-rid" placeholder="REF-..." /></label>
            <div class="actions-row"><button class="btn-primary" onclick="doSummarize()">Summarize</button></div>
          </div>

          <div style="border:1px solid var(--border);border-radius:12px;padding:.9rem;margin-bottom:.8rem">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:.6rem">
              <b style="font-size:.9rem">Clinical Guidelines</b>
              <span class="badge badge-info">FastApiMCP</span>
            </div>
            <label>Query<input id="guide-q" value="cardiology referral requirements" /></label>
            <div class="actions-row"><button class="btn-primary" onclick="doGuidelines()">Retrieve</button></div>
          </div>

          <div style="border:1px solid var(--border);border-radius:12px;padding:.9rem">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:.6rem">
              <b style="font-size:.9rem">LLM Gateway Health</b>
              <button class="btn-secondary btn-sm" onclick="doAiHealth()">Check</button>
            </div>
            <div id="ai-health-out" style="font-size:.82rem;color:var(--muted)">Not checked yet</div>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><span class="card-title">Last response</span></div>
          <pre id="ai-output" class="output-box">No response yet</pre>
        </div>
      </div>
    </div>`;
}

function addBubble(text, role) {
  history.push({ text, role });
  const container = document.getElementById('chat-history');
  if (!container) return;
  container.innerHTML = history.map(m => `
    <div class="chat-bubble ${m.role}">${m.text}</div>
  `).join('');
  container.scrollTop = container.scrollHeight;
}

window.sendChat = async () => {
  const msg = document.getElementById('chat-msg').value;
  const rid = document.getElementById('chat-rid').value;
  if (!msg.trim()) return;
  addBubble(msg, 'user');
  document.getElementById('chat-msg').value = '';
  try {
    const d = await api.post('/ai/chat', { message: msg, referral_id: rid || undefined });
    addBubble(d.response, 'assistant');
    document.getElementById('ai-output').textContent = JSON.stringify(d, null, 2);
    if (d.suggested_actions?.length) {
      const container = document.getElementById('chat-history');
      const pills = document.createElement('div');
      pills.className = 'chat-actions';
      d.suggested_actions.forEach(a => {
        const p = document.createElement('span');
        p.className = 'chat-action-pill';
        p.textContent = a;
        p.onclick = () => { document.getElementById('chat-msg').value = a; };
        pills.appendChild(p);
      });
      container.appendChild(pills);
    }
  } catch(e) { toast(e.message, 'err'); addBubble('Error: ' + e.message, 'assistant'); }
};

window.doRecommend = async () => {
  const codes = document.getElementById('rec-codes').value.split(',').map(s => s.trim()).filter(Boolean);
  const loc = document.getElementById('rec-loc').value;
  try {
    const d = await api.post('/ai/recommend', { diagnosis_codes: codes, patient_location: loc });
    document.getElementById('ai-output').textContent = JSON.stringify(d, null, 2);
    toast(`${d.providers?.length || 0} specialists found`, 'ok');
  } catch(e) { toast(e.message, 'err'); }
};

window.doSummarize = async () => {
  const rid = document.getElementById('sum-rid').value;
  if (!rid) { toast('Enter a referral ID', 'err'); return; }
  try {
    const d = await api.post('/ai/summarize', { referral_id: rid });
    document.getElementById('ai-output').textContent = JSON.stringify(d, null, 2);
    toast('Summary generated', 'ok');
  } catch(e) { toast(e.message, 'err'); }
};

window.doGuidelines = async () => {
  const q = document.getElementById('guide-q').value;
  try {
    const d = await api.post('/ai/guidelines', { query: q });
    document.getElementById('ai-output').textContent = JSON.stringify(d, null, 2);
    toast('Guidelines retrieved', 'ok');
  } catch(e) { toast(e.message, 'err'); }
};

window.doAiHealth = async () => {
  try {
    const d = await api.get('/ai/health');
    const cls = d.status === 'ok' ? 'badge-ok' : d.status === 'degraded' ? 'badge-warn' : 'badge-muted';
    document.getElementById('ai-health-out').innerHTML = `<span class="badge ${cls}">${d.status}</span> ${d.note}`;
    document.getElementById('ai-output').textContent = JSON.stringify(d, null, 2);
  } catch(e) { toast(e.message, 'err'); }
};
