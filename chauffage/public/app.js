'use strict';
const $ = s => document.querySelector(s);
const PRESET = { comfort: ['☀️', 'Confort'], eco: ['🌙', 'Éco'], frost: ['❄️', 'Hors-gel'], off: ['⏻', 'Arrêt'] };
const MODES = { heat: 'Chaud', cool: 'Froid', auto: 'Auto', dry: 'Sec', fan: 'Ventil.' };
const DAYS = ['Dim', 'Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam'];
let token = localStorage.getItem('token') || '', data = null, schedules = [], timers = {};

async function api(path, method = 'GET', body) {
  const r = await fetch('/api' + path, { method, headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) });
  if (r.status === 401) { $('#login').style.display = 'grid'; throw new Error('Non autorisé'); }
  const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Erreur'); return j;
}
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

$('#lf').onsubmit = async e => {
  e.preventDefault(); token = $('#pw').value;
  try { await api('/devices'); localStorage.setItem('token', token); $('#login').style.display = 'none'; load(); }
  catch { $('#lerr').textContent = 'Mot de passe incorrect'; }
};

async function load() {
  try { data = await api('/devices'); schedules = await api('/schedules'); render(); } catch (e) { console.error(e); }
}

function hvacCard(d) {
  if (d.error) return `<div class="card"><div class="name">${esc(d.name)}</div><div class="err">${esc(d.error)}</div></div>`;
  const cls = d.mode === 'cool' ? 'cool' : 'hot';
  return `<div class="card" data-id="${d.id}">
    <div class="row"><div><div class="name">${esc(d.name)}</div><div class="sub">Pièce : ${d.room ?? '–'} °C</div></div>
      <button data-act="power" class="${d.power ? 'on' : ''}">${d.power ? 'Allumée' : 'Éteinte'}</button></div>
    <div class="temp ${d.power ? cls : ''}">${d.target} °C</div>
    <div class="stepper"><button class="round" data-act="dec">−</button><button class="round" data-act="inc">+</button></div>
    <div class="chips">${Object.entries(MODES).map(([k, v]) => `<button data-act="mode" data-v="${k}" class="${d.mode === k ? 'sel' : ''}">${v}</button>`).join('')}</div>
  </div>`;
}
function radCard(d) {
  return `<div class="card" data-id="${d.id}">
    <div class="row"><div class="name">${esc(d.name)}</div><div class="sub">${d.temp != null && d.preset !== 'off' ? d.temp + ' °C' : ''}</div></div>
    <div class="chips">${Object.entries(PRESET).map(([k, [i, l]]) => `<button data-act="preset" data-v="${k}" class="${d.preset === k ? 'sel' : ''}">${i}<br>${l}</button>`).join('')}</div>
    ${d.error ? `<div class="err">${esc(d.error)}</div>` : ''}
  </div>`;
}
function settingsCard() {
  const t = data.temps;
  return `<div class="card"><div class="name">Températures des modes radiateurs</div>
    <div class="sub">Doivent correspondre aux réglages faits sur chaque radiateur (affichage seulement).</div>
    <div class="chips">${['comfort', 'eco', 'frost'].map(k => `<label class="sub">${PRESET[k][1]}<br><input type="number" step="0.5" min="5" max="30" value="${t[k]}" data-temp="${k}" style="width:80px"></label>`).join('')}</div></div>`;
}
function schedCard() {
  const opts = data.devices.map(d => `<option value="${d.id}">${esc(d.name)}</option>`).join('');
  return `<div class="card"><div class="name">Programmation</div>
    ${schedules.map(s => { const d = data.devices.find(x => x.id === s.device); return `<div class="sched"><span>${s.time} · ${s.days.map(x => DAYS[x]).join(' ')}<br><span class="sub">${esc(d ? d.name : s.device)} → ${esc(describe(s.command))}</span></span><button data-del="${s.id}">✕</button></div>`; }).join('') || '<div class="sub">Aucune programmation.</div>'}
    <form id="sf" style="display:grid;gap:8px;margin-top:12px">
      <div class="row"><select id="sd">${opts}</select><input type="time" id="st" value="07:00" required></div>
      <select id="sc"></select>
      <div class="days">${DAYS.map((n, i) => `<label><input type="checkbox" value="${i}" ${i >= 1 && i <= 5 ? 'checked' : ''}><span>${n}</span></label>`).join('')}</div>
      <button>Ajouter</button></form></div>`;
}
function describe(c) {
  if (c.preset) return PRESET[c.preset][1];
  if (c.power === false) return 'Arrêt';
  return [c.power ? 'Marche' : '', c.target ? c.target + ' °C' : '', c.mode ? MODES[c.mode] : ''].filter(Boolean).join(' · ');
}
function fillCommands() {
  const dev = data.devices.find(d => d.id === $('#sd').value); if (!dev) return;
  $('#sc').innerHTML = dev.type === 'radiator'
    ? Object.entries(PRESET).map(([k, [i, l]]) => `<option value='${JSON.stringify({ preset: k })}'>${i} ${l}</option>`).join('')
    : [16, 18, 19, 20, 21, 22, 23].map(t => `<option value='${JSON.stringify({ power: true, target: t })}'>Marche à ${t} °C</option>`).join('') + `<option value='${JSON.stringify({ power: false })}'>Arrêt</option>`;
}

function render() {
  $('#demo').hidden = !data.demo;
  $('#app').innerHTML = '<h2>Appareils</h2>' + data.devices.map(d => d.type === 'hvac' ? hvacCard(d) : radCard(d)).join('') + '<h2>Réglages</h2>' + settingsCard() + schedCard();
  fillCommands();
  $('#sd').onchange = fillCommands;
  $('#sf').onsubmit = async e => {
    e.preventDefault();
    const days = [...document.querySelectorAll('.days input:checked')].map(i => Number(i.value));
    if (!days.length) return;
    schedules = await api('/schedules', 'POST', { device: $('#sd').value, time: $('#st').value, days, command: JSON.parse($('#sc').value) });
    render();
  };
}

function patch(id, c) { // mise à jour optimiste puis envoi (anti-rebond)
  const d = data.devices.find(x => x.id === id); Object.assign(d, c); render();
  clearTimeout(timers[id]);
  timers[id] = setTimeout(async () => {
    try { Object.assign(d, await api('/devices/' + id, 'POST', c), { error: undefined }); }
    catch (e) { d.error = e.message; } render();
  }, 400);
}
const pending = {};
document.addEventListener('click', async e => {
  const del = e.target.closest('[data-del]'); if (del) { schedules = await api('/schedules/' + del.dataset.del, 'DELETE'); return render(); }
  const b = e.target.closest('[data-act]'); if (!b) return;
  const id = b.closest('.card').dataset.id, d = data.devices.find(x => x.id === id), v = b.dataset.v;
  pending[id] = pending[id] || {};
  switch (b.dataset.act) {
    case 'power': Object.assign(pending[id], { power: !d.power }); break;
    case 'inc': Object.assign(pending[id], { target: Math.min(31, d.target + 0.5) }); break;
    case 'dec': Object.assign(pending[id], { target: Math.max(10, d.target - 0.5) }); break;
    case 'mode': Object.assign(pending[id], { mode: v }); break;
    case 'preset': Object.assign(pending[id], { preset: v }); break;
  }
  const c = pending[id]; delete pending[id]; patch(id, c);
});
document.addEventListener('change', async e => {
  const k = e.target.dataset.temp; if (!k) return;
  data.temps = await api('/temps', 'POST', { [k]: Number(e.target.value) }); await load();
});

if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js');
if (token) load(); else $('#login').style.display = 'grid';
setInterval(() => { if (token && !document.hidden) load(); }, 30000);
