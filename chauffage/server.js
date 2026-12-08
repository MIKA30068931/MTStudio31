// Serveur de pilotage du chauffage — aucune dépendance (Node 18+).
// Secrets uniquement via variables d'environnement (voir README.md).
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = __dirname;
const CONFIG_FILE = process.env.CONFIG_FILE || path.join(ROOT, 'config.json');
const STATE_FILE = process.env.STATE_FILE || path.join(ROOT, 'data', 'state.json');
const config = JSON.parse(fs.readFileSync(
  fs.existsSync(CONFIG_FILE) ? CONFIG_FILE : path.join(ROOT, 'config.example.json'), 'utf8'));
const FORCE_DEMO = (process.env.DRIVER || config.driver) === "demo";
const PASSWORD = process.env.APP_PASSWORD || '';
const PORT = Number(process.env.PORT || config.port || 8080);

if (!PASSWORD) { console.error('APP_PASSWORD manquant : définissez un mot de passe (variable d\'environnement).'); process.exit(1); }

// ---------- état persistant (consignes radiateurs, programmation) ----------
let state = { radiators: {}, schedules: [], lastMode: {}, usage: {}, energy: {}, temps: config.radiatorTemps || { comfort: 20, eco: 17, frost: 7 } };
try { state = { ...state, ...JSON.parse(fs.readFileSync(STATE_FILE, 'utf8')) }; } catch {}
const DEFAULT_ENERGY = { radiatorWatts: 1500, hvacWatts: 700, duty: { comfort: 0.5, eco: 0.25, frost: 0.05, off: 0 }, price: 0.25, monthlyBudgetKwh: null, surface: null };
state.energy = { ...DEFAULT_ENERGY, ...state.energy, duty: { ...DEFAULT_ENERGY.duty, ...(state.energy || {}).duty } };
function saveState() {
  fs.mkdirSync(path.dirname(STATE_FILE), { recursive: true });
  fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2));
}

// ---------- pilotes ----------
const PRESETS = ['comfort', 'eco', 'frost', 'off'];
const demoHvac = { power: true, mode: 'heat', target: 21, fan: 0, room: 19.5 };

const melcloud = {
  base: 'https://app.melcloud.com/Mitsubishi.EN',
  key: null, cache: null,
  async login() {
    const r = await fetch(this.base + '/Login/ClientLogin', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ Email: process.env.MELCLOUD_EMAIL, Password: process.env.MELCLOUD_PASSWORD,
        Language: 0, AppVersion: '1.34.12.0', Persist: true, CaptchaResponse: null })
    });
    const j = await r.json();
    if (!j.LoginData || !j.LoginData.ContextKey) throw new Error('Connexion MELCloud refusée');
    this.key = j.LoginData.ContextKey;
  },
  async call(p, opts = {}, retry = true) {
    if (!this.key) await this.login();
    const r = await fetch(this.base + p, { ...opts, headers: { 'Content-Type': 'application/json', 'X-MitsContextKey': this.key, ...(opts.headers || {}) } });
    if (r.status === 401 && retry) { this.key = null; return this.call(p, opts, false); }
    if (!r.ok) throw new Error('MELCloud HTTP ' + r.status);
    return r.json();
  },
  async devices() {
    const list = await this.call('/User/ListDevices');
    const out = [];
    for (const b of list) {
      const s = b.Structure || {};
      const all = [...(s.Devices || []), ...(s.Areas || []).flatMap(a => a.Devices || []),
        ...(s.Floors || []).flatMap(f => [...(f.Devices || []), ...(f.Areas || []).flatMap(a => a.Devices || [])])];
      for (const d of all) out.push({ id: d.DeviceID, building: d.BuildingID, name: d.DeviceName, d: d.Device });
    }
    return out;
  },
  async pick(dev) {
    const all = await this.devices();
    const d = dev.melcloudDeviceId ? all.find(x => x.id === dev.melcloudDeviceId) : all[0];
    if (!d) throw new Error('Aucun appareil MELCloud trouvé');
    return d;
  },
  async get(dev) {
    const d = await this.pick(dev);
    return { power: d.d.Power, mode: ({ 1: 'heat', 2: 'dry', 3: 'cool', 7: 'fan', 8: 'auto' })[d.d.OperationMode] || 'auto',
      target: d.d.SetTemperature, fan: d.d.SetFanSpeed, room: d.d.RoomTemperature };
  },
  async set(dev, c) {
    const d = await this.pick(dev);
    const modes = { heat: 1, dry: 2, cool: 3, fan: 7, auto: 8 };
    let flags = 0; const body = { DeviceID: d.id, HasPendingCommand: true };
    if (c.power !== undefined) { body.Power = !!c.power; flags |= 0x01; }
    if (c.mode !== undefined && modes[c.mode]) { body.OperationMode = modes[c.mode]; flags |= 0x02; }
    if (c.target !== undefined) { body.SetTemperature = clamp(Math.round(c.target * 2) / 2, 10, 31); flags |= 0x04; }
    if (c.fan !== undefined) { body.SetFanSpeed = clamp(Math.round(c.fan), 0, 5); flags |= 0x08; }
    body.EffectiveFlags = flags;
    await this.call('/Device/SetAta', { method: 'POST', body: JSON.stringify(body) });
  }
};


// Module ESP32 + ESPHome branché sur le CN105 (API REST du web_server ESPHome, réseau local).
const esphome = {
  fans: ['auto', 'quiet', 'low', 'medium', 'high', 'high'],
  modes: { heat: 'heat', cool: 'cool', dry: 'dry', fan: 'fan_only', auto: 'heat_cool' },
  url(dev, p) { return `${dev.esphome.url.replace(/\/$/, '')}/climate/${encodeURIComponent(dev.esphome.entity)}${p}`; },
  headers() {
    const u = process.env.ESPHOME_USER;
    return u ? { Authorization: 'Basic ' + Buffer.from(u + ':' + (process.env.ESPHOME_PASSWORD || '')).toString('base64') } : {};
  },
  async get(dev) {
    const r = await fetch(this.url(dev, ''), { headers: this.headers(), signal: AbortSignal.timeout(5000) });
    if (!r.ok) throw new Error('ESPHome HTTP ' + r.status);
    const j = await r.json();
    const m = String(j.mode || j.state || 'off').toLowerCase();
    const back = Object.fromEntries(Object.entries(this.modes).map(([k, v]) => [v, k]));
    if (m !== 'off') state.lastMode[dev.id] = back[m] || 'heat';
    return { power: m !== 'off', mode: back[m] || state.lastMode[dev.id] || 'heat',
      target: j.target_temperature, room: j.current_temperature,
      fan: Math.max(0, this.fans.indexOf(String(j.fan_mode || 'auto').toLowerCase())) };
  },
  async set(dev, c) {
    const q = new URLSearchParams();
    if (c.power === false) q.set('mode', 'off');
    else {
      const mode = c.mode || (c.power ? state.lastMode[dev.id] || 'heat' : undefined);
      if (mode && this.modes[mode]) { q.set('mode', this.modes[mode]); state.lastMode[dev.id] = mode; saveState(); }
    }
    if (c.target !== undefined) q.set('target_temperature', String(clamp(Math.round(c.target * 2) / 2, 16, 31)));
    if (c.fan !== undefined) q.set('fan_mode', this.fans[clamp(Math.round(c.fan), 0, 5)]);
    if (![...q.keys()].length) return;
    const r = await fetch(this.url(dev, '/set?' + q), { method: 'POST', headers: this.headers(), signal: AbortSignal.timeout(5000) });
    if (!r.ok) throw new Error('ESPHome HTTP ' + r.status);
  }
};

const homeassistant = {
  async setPreset(dev, preset) {
    const spec = (dev.ha || {})[preset];
    if (!spec) throw new Error(`Preset « ${preset} » non configuré pour ${dev.name}`);
    const [domain, service] = spec.service.split('/');
    const r = await fetch(`${process.env.HA_URL.replace(/\/$/, '')}/api/services/${domain}/${service}`, {
      method: 'POST', headers: { Authorization: 'Bearer ' + process.env.HA_TOKEN, 'Content-Type': 'application/json' },
      body: JSON.stringify(spec.data || {})
    });
    if (!r.ok) throw new Error('Home Assistant HTTP ' + r.status);
  }
};

const clamp = (v, a, b) => Math.min(b, Math.max(a, Number(v)));

const hvacDriver = dev => FORCE_DEMO || dev.driver === 'demo' ? {} : dev.driver === 'esphome' ? esphome : melcloud;

async function readDevice(dev) {
  if (dev.type === 'hvac') {
    const live = hvacDriver(dev).get ? await hvacDriver(dev).get(dev) : { ...demoHvac };
    return { id: dev.id, name: dev.name, type: 'hvac', ...live };
  }
  const preset = state.radiators[dev.id] || 'eco';
  return { id: dev.id, name: dev.name, type: 'radiator', preset, temp: state.temps[preset] ?? null };
}

async function writeDevice(dev, c) {
  if (dev.type === 'hvac') {
    const drv = hvacDriver(dev);
    if (!drv.set) { Object.assign(demoHvac, pick(c, ['power', 'mode', 'target', 'fan'])); return; }
    return drv.set(dev, c);
  }
  if (!PRESETS.includes(c.preset)) throw new Error('Preset invalide');
  if (!FORCE_DEMO && dev.driver === 'homeassistant') await homeassistant.setPreset(dev, c.preset);
  state.radiators[dev.id] = c.preset; saveState();
}
const pick = (o, keys) => Object.fromEntries(keys.filter(k => o[k] !== undefined).map(k => [k, o[k]]));

// ---------- programmation (vérifiée chaque minute) ----------
let lastMinute = '';
setInterval(async () => {
  const now = new Date(); const hhmm = now.toTimeString().slice(0, 5);
  const stamp = now.toDateString() + hhmm; if (stamp === lastMinute) return; lastMinute = stamp;
  for (const s of state.schedules) {
    if (s.enabled === false || s.time !== hhmm || !s.days.includes(now.getDay())) continue;
    const dev = config.devices.find(d => d.id === s.device); if (!dev) continue;
    try { await writeDevice(dev, s.command); } catch (e) { console.error('Programmation :', e.message); }
  }
}, 15000);

// ---------- HTTP ----------

// ---------- suivi de consommation (ESTIMATION : temps passé par mode × puissance supposée) ----------
const dayKey = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
setInterval(async () => {
  const day = (state.usage[dayKey(new Date())] ||= {});
  for (const dev of config.devices) {
    let mode;
    try {
      if (dev.type === 'radiator') mode = state.radiators[dev.id] || 'eco';
      else mode = (await readDevice(dev)).power ? 'on' : 'off';
    } catch { continue; }
    const rec = (day[dev.id] ||= {}); rec[mode] = (rec[mode] || 0) + 1;
  }
  const cutoff = dayKey(new Date(Date.now() - 400 * 864e5));
  for (const k of Object.keys(state.usage)) if (k < cutoff) delete state.usage[k];
  saveState();
}, 60000);

const watts = (dev, mode) => dev.type === 'radiator'
  ? (dev.watts ?? state.energy.radiatorWatts) * (state.energy.duty[mode] ?? 0)
  : (mode === 'on' ? (dev.watts ?? state.energy.hvacWatts) : 0);

function usageReport(nbDays) {
  const days = [];
  for (let i = nbDays - 1; i >= 0; i--) {
    const d = new Date(); d.setDate(d.getDate() - i);
    const rec = state.usage[dayKey(d)] || {};
    const devices = {}; let total = 0, minutes = 0;
    for (const dev of config.devices) {
      const r = rec[dev.id] || {};
      const kwh = Object.entries(r).reduce((a, [mode, min]) => a + min * watts(dev, mode) / 60000, 0);
      devices[dev.id] = Math.round(kwh * 1000) / 1000; total += kwh;
      minutes = Math.max(minutes, Object.values(r).reduce((a, b) => a + b, 0));
    }
    days.push({ date: dayKey(d), devices, total: Math.round(total * 1000) / 1000, coverage: Math.min(1, minutes / 1440) });
  }
  return { estimated: true, settings: state.energy, names: Object.fromEntries(config.devices.map(d => [d.id, d.name])), days };
}

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const send = (res, code, obj) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(obj)); };
const body = req => new Promise((ok, ko) => { let b = ''; req.on('data', c => { b += c; if (b.length > 1e5) req.destroy(); }); req.on('end', () => { try { ok(b ? JSON.parse(b) : {}); } catch (e) { ko(e); } }); });
const authed = req => {
  const t = (req.headers.authorization || '').replace(/^Bearer /, '');
  const a = crypto.createHash('sha256').update(t).digest(), b = crypto.createHash('sha256').update(PASSWORD).digest();
  return crypto.timingSafeEqual(a, b);
};

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  try {
    if (url.pathname.startsWith('/api/')) {
      if (!authed(req)) return send(res, 401, { error: 'Non autorisé' });
      if (req.method === 'GET' && url.pathname === '/api/devices') {
        const devices = await Promise.all(config.devices.map(d => readDevice(d).catch(e => ({ id: d.id, name: d.name, type: d.type, error: e.message }))));
        return send(res, 200, { devices, temps: state.temps, demo: FORCE_DEMO });
      }
      let m = url.pathname.match(/^\/api\/devices\/([\w-]+)$/);
      if (m && req.method === 'POST') {
        const dev = config.devices.find(d => d.id === m[1]); if (!dev) return send(res, 404, { error: 'Appareil inconnu' });
        await writeDevice(dev, await body(req)); return send(res, 200, await readDevice(dev));
      }
      if (url.pathname === '/api/temps' && req.method === 'POST') {
        const t = await body(req);
        for (const k of ['comfort', 'eco', 'frost']) if (t[k] !== undefined) state.temps[k] = clamp(t[k], 5, 30);
        saveState(); return send(res, 200, state.temps);
      }
      if (url.pathname === '/api/usage' && req.method === 'GET')
        return send(res, 200, usageReport(Math.min(366, Math.max(1, Number(url.searchParams.get('days')) || 30))));
      if (url.pathname === '/api/usage/settings' && req.method === 'POST') {
        const p = await body(req), e = state.energy;
        const num = (v, a, b) => (Number.isFinite(Number(v)) && v !== null && v !== '' ? clamp(v, a, b) : undefined);
        for (const [k, a, b] of [['radiatorWatts', 100, 5000], ['hvacWatts', 50, 5000], ['price', 0.01, 2]]) { const v = num(p[k], a, b); if (v !== undefined) e[k] = v; }
        for (const [k, a, b] of [['monthlyBudgetKwh', 1, 20000], ['surface', 5, 1000]]) { if (p[k] === null) e[k] = null; else { const v = num(p[k], a, b); if (v !== undefined) e[k] = v; } }
        for (const m of ['comfort', 'eco', 'frost']) { const v = num((p.duty || {})[m], 0, 1); if (v !== undefined) e.duty[m] = v; }
        saveState(); return send(res, 200, e);
      }
      if (url.pathname === '/api/schedules') {
        if (req.method === 'GET') return send(res, 200, state.schedules);
        if (req.method === 'POST') {
          const s = await body(req);
          if (!config.devices.some(d => d.id === s.device) || !/^\d\d:\d\d$/.test(s.time) || !Array.isArray(s.days) || !s.command) return send(res, 400, { error: 'Programmation invalide' });
          state.schedules.push({ id: crypto.randomUUID(), device: s.device, time: s.time, days: s.days.map(Number).filter(d => d >= 0 && d <= 6), command: s.command, enabled: true });
          saveState(); return send(res, 200, state.schedules);
        }
      }
      m = url.pathname.match(/^\/api\/schedules\/([\w-]+)$/);
      if (m && req.method === 'PATCH') {
        const s = state.schedules.find(x => x.id === m[1]); if (!s) return send(res, 404, { error: 'Programmation inconnue' });
        const p = await body(req);
        if (p.enabled !== undefined) s.enabled = !!p.enabled;
        if (p.time !== undefined) { if (!/^\d\d:\d\d$/.test(p.time)) return send(res, 400, { error: 'Heure invalide' }); s.time = p.time; }
        if (Array.isArray(p.days)) s.days = p.days.map(Number).filter(d => d >= 0 && d <= 6);
        if (p.command && typeof p.command === 'object') s.command = p.command;
        saveState(); return send(res, 200, state.schedules);
      }
      if (m && req.method === 'DELETE') { state.schedules = state.schedules.filter(s => s.id !== m[1]); saveState(); return send(res, 200, state.schedules); }
      return send(res, 404, { error: 'Introuvable' });
    }
    // fichiers statiques
    const rel = url.pathname === '/' ? 'index.html' : url.pathname.slice(1);
    const file = path.join(ROOT, 'public', path.normalize(rel).replace(/^(\.\.[\/\\])+/, ''));
    if (!file.startsWith(path.join(ROOT, 'public')) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end('404'); }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' });
    fs.createReadStream(file).pipe(res);
  } catch (e) { console.error(e); send(res, 500, { error: e.message }); }
}).listen(PORT, () => console.log(`Chauffage : http://localhost:${PORT} (${FORCE_DEMO ? 'mode démo' : 'mode réel'})`));
