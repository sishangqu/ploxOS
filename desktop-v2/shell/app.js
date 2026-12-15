/* ploxOS v2 shell — behavior */

const ICONS = {
  wifi: '<path d="M2.5 8.6a14.5 14.5 0 0 1 19 0"/><path d="M5.4 12a10.4 10.4 0 0 1 13.2 0"/><path d="M8.4 15.3a6.2 6.2 0 0 1 7.2 0"/><circle cx="12" cy="18.4" r="1.1" fill="currentColor" stroke="none"/>',
  battery: '<rect x="2" y="8" width="15.5" height="8.4" rx="2.4"/><path d="M19.6 11v2.4"/><path d="M4.6 10.4h7.2v3.6H4.6z" fill="currentColor" stroke="none" opacity=".55"/>',
  tune: '<path d="M4 7h10"/><path d="M18 7h2"/><circle cx="16" cy="7" r="1.9"/><path d="M4 12.4h3"/><path d="M11 12.4h9"/><circle cx="9" cy="12.4" r="1.9"/><path d="M4 17.8h9"/><path d="M17 17.8h3"/><circle cx="15" cy="17.8" r="1.9"/>',
  cpu: '<rect x="7" y="7" width="10" height="10" rx="2.2"/><path d="M10 3.4v2.4M14 3.4v2.4M10 18.2v2.4M14 18.2v2.4M3.4 10h2.4M3.4 14h2.4M18.2 10h2.4M18.2 14h2.4"/>',
  disk: '<rect x="3" y="5" width="18" height="9" rx="3"/><path d="M3 11h18"/><circle cx="16.6" cy="8" r=".9" fill="currentColor" stroke="none"/><path d="M6 18.6h12"/>',
  bolt: '<path d="M13.4 2.5 5.5 13.4h5.2l-.9 8.1 8.1-11h-5.3z"/>',
  folder: '<path d="M3.2 7.4a2.2 2.2 0 0 1 2.2-2.2h3.4l2 2.4h6.8a2.2 2.2 0 0 1 2.2 2.2v7.4a2.2 2.2 0 0 1-2.2 2.2H5.4a2.2 2.2 0 0 1-2.2-2.2z"/>',
  terminal: '<rect x="2.8" y="4.4" width="18.4" height="15.2" rx="3"/><path d="M6.8 9.6 9.6 12l-2.8 2.4"/><path d="M12 15h4.4"/>',
  globe: '<circle cx="12" cy="12" r="8.6"/><path d="M3.4 12h17.2"/><path d="M12 3.4c2.4 2.4 3.6 5.4 3.6 8.6S14.4 18.2 12 20.6c-2.4-2.4-3.6-5.4-3.6-8.6S9.6 5.8 12 3.4z"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2.6v2.6M12 18.8v2.6M4.3 4.3l1.9 1.9M17.8 17.8l1.9 1.9M2.6 12h2.6M18.8 12h2.6M4.3 19.7l1.9-1.9M17.8 6.2l1.9-1.9"/>',
  chevron: '<path d="M9.5 5.5 16 12l-6.5 6.5"/>',
  back: '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  trash: '<path d="M4.4 7h15.2"/><path d="M9.4 7V4.6h5.2V7"/><path d="M6.8 7l.9 12.8h8.6l.9-12.8"/><path d="M10.4 10.4v6M13.6 10.4v6"/>',
  moon: '<path d="M20.4 14.3A8.6 8.6 0 0 1 9.7 3.6 8.7 8.7 0 1 0 20.4 14.3z"/>',
  restart: '<path d="M20 12a8 8 0 1 1-2.6-5.9"/><path d="M20 4v5h-5"/>',
  power: '<path d="M12 3.6v8"/><path d="M6.6 6.9a8.2 8.2 0 1 0 10.8 0"/>',
  search: '<circle cx="11" cy="11" r="6.4"/><path d="M16 16l4 4"/>',
  file: '<path d="M6.4 3.2h7l4.6 4.6v13H6.4z"/><path d="M13.2 3.4v4.6h4.6"/>',
  image: '<rect x="3.4" y="5" width="17.2" height="14" rx="3"/><circle cx="8.6" cy="10" r="1.5"/><path d="M4.4 16.6 9.6 12l3.4 3 2.6-2.2 4 4"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  home: '<path d="M4 10.6 12 4l8 6.6V20a.9.9 0 0 1-.9.9h-4.4v-6h-5.4v6H4.9A.9.9 0 0 1 4 20z"/>',
  apps: '<rect x="4" y="4" width="6.4" height="6.4" rx="1.8"/><rect x="13.6" y="4" width="6.4" height="6.4" rx="1.8"/><rect x="4" y="13.6" width="6.4" height="6.4" rx="1.8"/><rect x="13.6" y="13.6" width="6.4" height="6.4" rx="1.8"/>',
  calc: '<rect x="5" y="3" width="14" height="18" rx="3"/><path d="M8 7.2h8"/><path d="M8.4 11.6h.1M12 11.6h.1M15.6 11.6h.1M8.4 15.2h.1M12 15.2h.1M15.6 15.2h.1M8.4 18.4h.1M12 18.4h.1M15.6 18.4h.1"/>',
  edit: '<path d="M4 20h4.2L20 8.2a2.2 2.2 0 0 0-3.1-3.1L5 16.9z"/>',
  info: '<circle cx="12" cy="12" r="8.8"/><path d="M12 10.6v6"/><circle cx="12" cy="7.8" r="1" fill="currentColor" stroke="none"/>',
  doc: '<path d="M6.4 3.2h7l4.6 4.6v13H6.4z"/><path d="M13.2 3.4v4.6h4.6"/><path d="M9 12h6M9 15.4h6M9 8.8h3"/>',
  sheet: '<rect x="3.6" y="4.6" width="16.8" height="14.8" rx="2.6"/><path d="M3.6 9.4h16.8M3.6 14.2h16.8M9.4 9.4v10M15 9.4v10"/>',
  pdf: '<path d="M6.4 3.2h7l4.6 4.6v13H6.4z"/><path d="M13.2 3.4v4.6h4.6"/><path d="M8.8 17.8v-5.4h2a1.5 1.5 0 0 1 0 3h-2"/>',
  up: '<path d="M12 19V6"/><path d="M6 11l6-5 6 5"/>',
  grid: '<rect x="3.6" y="3.6" width="7.4" height="7.4" rx="1.8"/><rect x="13" y="3.6" width="7.4" height="7.4" rx="1.8"/><rect x="3.6" y="13" width="7.4" height="7.4" rx="1.8"/><rect x="13" y="13" width="7.4" height="7.4" rx="1.8"/>',
  cloud: '<path d="M7.4 18.2h9.2a3.8 3.8 0 0 0 .3-7.6 5.6 5.6 0 0 0-10.8 1.2 3.3 3.3 0 0 0 1.3 6.4z"/>',
  calendar: '<rect x="3.6" y="5.4" width="16.8" height="14.6" rx="3"/><path d="M3.6 10h16.8"/><path d="M8.4 3.4v3.4M15.6 3.4v3.4"/>',
  note: '<path d="M5.4 4.4h13.2v15.2H5.4z"/><path d="M8.6 9h6.8M8.6 12.6h6.8M8.6 16.2h4"/>',
  music: '<path d="M9 18V5.6l9-1.8v12.4"/><circle cx="6.6" cy="18" r="2.6"/><circle cx="15.6" cy="16.2" r="2.6"/>',
  video: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9.2l5.4 2.8L10 14.8z" fill="currentColor" stroke="none"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2.8"/><path d="M3.8 6.6 12 13l8.2-6.4"/>',
  spark: '<path d="M12 2.4l2 6.1 6.1 2-6.1 2-2 6.1-2-6.1-6.1-2 6.1-2z"/><path d="M19 15.2l.8 2.4 2.4.8-2.4.8-.8 2.4-.8-2.4-2.4-.8 2.4-.8z"/>',
  shield: '<path d="M12 3.2 20 6v6.2c0 4.2-3.2 7.1-8 8.6-4.8-1.5-8-4.4-8-8.6V6z"/><path d="m9 12 2 2 4-4"/>',
  store: '<path d="M4.4 9.6 5.9 4.4h12.2l1.5 5.2"/><path d="M4.4 9.6a2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0"/><path d="M5.6 12v6.2a1.4 1.4 0 0 0 1.4 1.4h10a1.4 1.4 0 0 0 1.4-1.4V12"/><path d="M10 19.6v-4.4h4v4.4"/>',
  down: '<path d="M12 4v10.5"/><path d="M7.4 10.4 12 15l4.6-4.6"/><path d="M5 19.2h14"/>',
  up2: '<path d="M12 19V8.5"/><path d="M7.4 12.6 12 8l4.6 4.6"/><path d="M5 4.8h14"/>',
};

const APPS = [
  { id:'assistant',name:'AI 助手', icon:'spark',   cls:'g-ai',       desc:'本地 Qwen 0.5B' },
  { id:'files',    name:'文件',    icon:'folder',   cls:'g-files',    desc:'浏览本地文件' },
  { id:'apps',     name:'应用中心', icon:'apps',    cls:'g-apps',     desc:'全部应用' },
  { id:'market',   name:'应用市场', icon:'store',   cls:'g-market',   desc:'浏览、安装与卸载软件' },
  { id:'terminal', name:'终端',    icon:'terminal', cls:'g-term',     desc:'真实 Bash 会话' },
  { id:'browser',  name:'浏览器',  icon:'globe',    cls:'g-browser',  desc:'Firefox' },
  { id:'settings', name:'设置',    icon:'gear',     cls:'g-settings', desc:'外观与电源' },
  { id:'calc',     name:'计算器',  icon:'calc',     cls:'g-calc',     desc:'表达式求值' },
  { id:'editor',   name:'文本编辑', icon:'edit',    cls:'g-editor',   desc:'新建与保存文本' },
  { id:'image',    name:'图片',    icon:'image',   cls:'g-image',    desc:'查看本地图片' },
  { id:'writer',   name:'文档',    icon:'doc',     cls:'g-doc',      desc:'AbiWord 文字处理', exec:'abiword' },
  { id:'sheetapp', name:'表格',    icon:'sheet',   cls:'g-sheet',    desc:'Gnumeric 电子表格', exec:'gnumeric' },
  { id:'pdf',      name:'PDF',     icon:'pdf',     cls:'g-pdf',      desc:'Evince 阅读器', exec:'evince' },
  { id:'mailapp',  name:'邮件',    icon:'mail',    cls:'g-mail',     desc:'Claws Mail（轻量客户端）', exec:'claws-mail' },
  { id:'devices',   name:'磁盘管理', icon:'disk',    cls:'g-install',  desc:'分区表、格式化、挂载、检查与 SMART' },
  { id:'music',    name:'音乐',    icon:'music',   cls:'g-music',    desc:'本地音乐播放器' },
  { id:'video',    name:'视频',    icon:'video',   cls:'g-video',    desc:'本地视频播放器' },
  { id:'install',  name:'安装',    icon:'disk',    cls:'g-install',  desc:'安装到磁盘' },
  { id:'about',    name:'关于',    icon:'info',     cls:'g-about',    desc:'版本与硬件信息' },
];

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

function icon(name, cls = '') {
  const body = ICONS[name] || ICONS.apps;
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
    stroke-linecap="round" stroke-linejoin="round" class="${cls}">${body}</svg>`;
}

function hydrate(root = document) {
  $$('i[data-icon]', root).forEach(el => {
    el.innerHTML = icon(el.dataset.icon);
  });
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json();
}

/* ---------------- state ---------------- */
let EXTERNAL = [];

const state = {
  screen: 'home',
  cwd: '/home/nova',
  termCwd: '/home/nova',
  theme: 'light',
  motion: 'lite',          // full | lite | off
};

/* 动效等级：lite 是默认值，只做 transform/opacity 微动效 */
const MOTION_KEY = 'nova.motion';
try {
  const m = localStorage.getItem(MOTION_KEY);
  if (m === 'full' || m === 'lite' || m === 'off') state.motion = m;
} catch (e) {}
document.documentElement.dataset.motion = state.motion;

function setMotion(level) {
  if (!['full', 'lite', 'off'].includes(level)) return;
  state.motion = level;
  document.documentElement.dataset.motion = level;
  try { localStorage.setItem(MOTION_KEY, level); } catch (e) {}
  $$('[data-motion-set]').forEach(b => b.classList.toggle('on', b.dataset.motionSet === level));
}

/* 帧率探针：设置页打开时用 rAF 实测当前界面帧率，作为性能改进的可验证指标 */
function measureFps(ms = 1000) {
  return new Promise(resolve => {
    let frames = 0;
    const t0 = performance.now();
    function step(t) {
      frames++;
      if (t - t0 < ms) requestAnimationFrame(step);
      else resolve(Math.round(frames * 1000 / (t - t0)));
    }
    requestAnimationFrame(step);
  });
}

/* ---------------- clock & stats ---------------- */
function pad(n) { return String(n).padStart(2, '0'); }

function tickClock() {
  const d = new Date();
  const hh = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  $('#tbClock').textContent = hh;
  $('#bigClock').textContent = hh;
  const wd = ['星期日','星期一','星期二','星期三','星期四','星期五','星期六'][d.getDay()];
  $('#bigDate').textContent = `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 ${wd}`;
  const h = d.getHours();
  const g = h < 6 ? '夜深了' : h < 11 ? '早上好' : h < 14 ? '中午好' : h < 18 ? '下午好' : '晚上好';
  $('#greetText').textContent = `${g}，Nova`;
}

function human(bytes) {
  const u = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0; let v = bytes;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(v >= 100 || i === 0 ? 0 : 1)} ${u[i]}`;
}

function setText(el, val) {
  if (el && el.textContent !== val) el.textContent = val;
}

async function refreshStats() {
  if (document.hidden) return;
  try {
    const s = await api('/api/stats');
    setText($('#cpuVal'), `${s.cpu}%`);
    $('#cpuBar').style.width = `${Math.min(100, s.cpu)}%`;
    setText($('#memVal'), `${s.mem.pct}%`);
    setText($('#memTxt'), `${human(s.mem.used)} / ${human(s.mem.total)}`);
    $('#memBar').style.width = `${Math.min(100, s.mem.pct)}%`;
    setText($('#diskPct'), `${s.disk.pct}%`);
    $('#diskRing').style.setProperty('--p', s.disk.pct);
    setText($('#diskTxt'), `${human(s.disk.used)} / ${human(s.disk.total)}`);
    setText($('#pillUptime'), `已运行 ${s.uptime}`);
    setText($('#pillKernel'), `kernel ${s.kernel}`);
    let _net = (s.net || '').replace(/有線|Wired(\s+connection)?\s*\d*/i, '有线网络').replace(/無線|Wi-?Fi/i, '无线网络');
    setText($('#tbNet em'), _net || '未连接');
    setText($('#tbBatt'), '100%');
    setText($('#netHost'), (s.host || '').length > 18 ? s.host.slice(0, 17) + '…' : (s.host || '—'));
    if ($('#netHost').title !== (s.host || '')) $('#netHost').title = s.host || '';
    setText($('#netIp'), s.ip || '—');
    setText($('#wifiState'), s.net ? '已连接' : '未连接');
  } catch (e) { /* server momentarily unavailable */ }
}

/* ---------------- home render ---------------- */
const RECENT_KEY = 'nova.recent.apps';
const HOME_SLOTS = 4;
const HOME_FALLBACK = ['files', 'terminal', 'assistant', 'settings'];
let RECENT = [];
try {
  const r = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]');
  if (Array.isArray(r)) RECENT = r.filter(x => typeof x === 'string').slice(0, HOME_SLOTS);
} catch (e) { RECENT = []; }

function rememberApp(id) {
  if (!id) return;
  RECENT = [id, ...RECENT.filter(x => x !== id)].slice(0, HOME_SLOTS);
  try { localStorage.setItem(RECENT_KEY, JSON.stringify(RECENT)); } catch (e) {}
  renderHome();
}

function homeApps() {
  const all = APPS.concat(EXTERNAL);
  const picked = [];
  for (const id of RECENT) {
    const a = all.find(x => x.id === id);
    if (a && !picked.includes(a)) picked.push(a);
  }
  for (const id of HOME_FALLBACK) {
    if (picked.length >= HOME_SLOTS) break;
    const a = all.find(x => x.id === id);
    if (a && !picked.includes(a)) picked.push(a);
  }
  for (const a of all) {
    if (picked.length >= HOME_SLOTS) break;
    if (!picked.includes(a)) picked.push(a);
  }
  return picked.slice(0, HOME_SLOTS);
}

function appButton(app, small) {
  return `<button class="app" data-open="${app.id}" data-exec="${encodeURIComponent(app.exec || '')}" data-name="${app.name}">
    <div class="app-ico ${app.cls}">${icon(app.icon)}</div>
    <span>${app.name}</span></button>`;
}

function renderHome() {
  const grid = $('#homeApps');
  if (!grid) return;
  grid.innerHTML = homeApps().map(a => appButton(a)).join('');
  hydrate();
}


/* ---------------- external apps ---------------- */
async function loadExternal() {
  try {
    const d = await api('/api/apps');
    EXTERNAL = (d.custom || []).map((a, i) => ({
      id: 'ext-' + i, name: a.name, icon: 'file', cls: 'g-editor',
      desc: a.desc || '已安装应用', exec: a.exec
    }));
  } catch (e) { EXTERNAL = []; }
}

function extButton(app) {
  return `<button class="app" data-exec="${encodeURIComponent(app.exec || '')}" data-open="${app.id}">
    <div class="app-ico ${app.cls}">${icon(app.icon)}</div><span>${app.name}</span></button>`;
}

async function launchExternal(exec, appId) {
  if (!exec) return;
  if (appId) rememberApp(appId);
  const r = await api('/api/app', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ exec }) }).catch(() => ({ ok: false }));
  toast(r.ok ? '正在启动应用…' : '启动失败');
}

/* ---------------- software store ---------------- */
function openStore() {
  openPanel('添加应用', `<button class="pbtn" id="btnStoreRefresh" title="刷新">${icon('restart')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="search">${icon('search')}<input id="pkgIn" placeholder="搜索 Debian 软件包，例如 gimp、vlc、htop"></div>
    <div class="store-note" id="storeNote">输入关键词后回车，从 Debian 12 源检索；安装的应用会保存到数据盘。</div>
    <div class="pkglist" id="pkgList"></div>
    <pre class="store-log" id="storeLog" hidden></pre>`;
  hydrate($('#panelBody'));
  const inp = $('#pkgIn');
  inp.addEventListener('keydown', async e => {
    if (e.key !== 'Enter') return;
    const q = inp.value.trim();
    if (!q) return;
    $('#pkgList').innerHTML = '<div class="pkgmsg">搜索中…</div>';
    const d = await api('/api/pkg/search?q=' + encodeURIComponent(q)).catch(() => null);
    if (!d || !d.items.length) {
      $('#pkgList').innerHTML = `<div class="pkgmsg">没有结果。若系统尚未更新索引，可点右上角刷新按钮，或到终端执行 sudo apt update。</div>`;
      return;
    }
    $('#pkgList').innerHTML = d.items.map(it => `
      <div class="pkgrow"><div><b>${it.name}</b><p>${it.desc}</p></div>
        <button class="pkgbtn" data-pkg="${it.name}">安装</button></div>`).join('');
    hydrate($('#pkgList'));
  });
  $('#btnStoreRefresh').addEventListener('click', async () => {
    $('#storeNote').textContent = '正在更新软件索引，可能需要一两分钟…';
    const d = await api('/api/pkg/update', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    $('#storeNote').textContent = d && d.ok ? '索引已更新，可以搜索了' : '索引更新失败，请检查网络';
  });
  $('#pkgList').addEventListener('click', async e => {
    const b = e.target.closest('.pkgbtn');
    if (!b) return;
    const name = b.dataset.pkg;
    b.disabled = true; b.textContent = '安装中…';
    const log = $('#storeLog'); log.hidden = false; log.textContent = '正在下载 ' + name + ' …';
    const d = await api('/api/pkg/install', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name }) }).catch(() => null);
    if (d && d.ok) {
      log.textContent = d.log + (d.apps && d.apps.length ? '\n找到应用：' + d.apps.join('、') : '\n未找到图形界面入口，可通过终端运行。');
      b.textContent = '已安装';
      await loadExternal(); renderHome(); hydrate();
      toast(name + ' 已安装');
    } else {
      log.textContent = (d && (d.error || d.log)) || '安装失败';
      b.disabled = false; b.textContent = '重试';
    }
  });
}

/* ---------------- app market ---------------- */
let MKT = { cat: '全部', q: '', poll: null, installing: '' };

function marketCard(it) {
  const btn = it.installed
    ? `<button class="mbtn installed" data-mrm="${it.pkg}" title="卸载 ${it.name}">${icon('up2')}已安装</button>`
    : `<button class="mbtn" data-minst="${it.pkg}">${icon('down')}安装</button>`;
  return `<div class="market-card">
    <div class="m-ico ${it.cls}">${icon(it.icon)}</div>
    <div class="m-main">
      <b>${escapeHtml(it.name)}</b>
      <p>${escapeHtml(it.desc)}</p>
      <div class="m-meta">${escapeHtml(it.cat)} · ${escapeHtml(it.size)}${it.installed && it.version ? ' · 已装 ' + escapeHtml(it.version) : ''}</div>
    </div>
    <div class="m-act">${btn}</div>
  </div>`;
}

function mktRenderJob(j) {
  const box = $('#mktJob');
  if (!box || !j) return;
  if (!j.running && !j.log) { box.hidden = true; return; }
  box.hidden = false;
  const name = j.action === 'remove' ? `卸载 ${j.pkg}` : j.action === 'index' ? '更新软件索引' : `安装 ${j.pkg}`;
  $('#mktJobName').textContent = `${name} · ${j.stage || '准备中'}`;
  $('#mktJobPct').textContent = (j.pct || 0) + '%';
  $('#mktJobBar').style.width = Math.max(2, j.pct || 0) + '%';
  const log = $('#mktLog');
  const text = (j.log || '').trim();
  log.textContent = text.length > 6000 ? text.slice(-6000) : text;
  log.scrollTop = log.scrollHeight;
}

async function mktPollJob(after) {
  const j = await api('/api/market/job').catch(() => null);
  if (!j || !j.job) return;
  mktRenderJob(j.job);
  if (j.job.running) {
    MKT.poll = setTimeout(() => mktPollJob(after), 900);
    return;
  }
  MKT.poll = null;
  if (j.job.ok !== null) {
    toast(j.job.ok ? (j.job.action === 'remove' ? '已卸载' : '操作完成') : '操作失败，详见日志');
    if (j.job.ok) { await loadExternal(); renderHome(); }
    if (after) after();
  }
}

async function openMarket(cat, q) {
  MKT.cat = cat || MKT.cat || '全部';
  MKT.q = q === undefined ? (MKT.q || '') : q;
  openPanel('应用市场', `<button class="pbtn" id="mktIndex" title="更新软件索引">${icon('restart')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="store-note" id="mktNote">应用来自 Debian 12 官方源，安装会解析依赖并写入系统。需要联网。</div>
    <div class="search">${icon('search')}<input id="mktSearch" placeholder="搜索应用，例如 GIMP、VLC、htop" value="${escapeHtml(MKT.q)}"></div>
    <div class="market-cats" id="mktCats"></div>
    <div class="market-sum" id="mktSum">正在读取软件目录…</div>
    <div class="market-job" id="mktJob" hidden>
      <div class="mjob-top"><b id="mktJobName">准备中</b><span id="mktJobPct">0%</span></div>
      <div class="mjob-bar"><i id="mktJobBar"></i></div>
      <div class="market-log" id="mktLog"></div>
    </div>
    <div class="market-grid" id="mktGrid"></div>`;
  hydrate($('#panelBody'));

  async function load() {
    const grid = $('#mktGrid');
    if (!grid) return;
    const d = await api(`/api/market/list?cat=${encodeURIComponent(MKT.cat)}&q=${encodeURIComponent(MKT.q)}`).catch(() => null);
    if (!d || !d.ok) {
      $('#mktSum').textContent = '软件目录读取失败，请稍后重试';
      grid.innerHTML = '<div class="pkgmsg">无法连接后端服务。</div>';
      return;
    }
    const cats = $('#mktCats');
    cats.innerHTML = d.cats.map(c => `<button class="mcat ${c === MKT.cat ? 'on' : ''}" data-mcat="${c}">${c}</button>`).join('');
    $('#mktSum').textContent = `${d.items.length} 个应用 · 已安装 ${d.installed}/${d.total} · 可用空间 ${human(d.free)}`;
    grid.innerHTML = d.items.length ? d.items.map(marketCard).join('')
      : '<div class="pkgmsg">没有匹配的应用，换个关键词试试。</div>';
    hydrate(grid);
    if (d.job) mktRenderJob(d.job);
    if (d.job && d.job.running && !MKT.poll) mktPollJob(load);
  }

  $('#mktSearch').addEventListener('keydown', e => {
    if (e.key !== 'Enter') return;
    MKT.q = e.target.value.trim();
    load();
  });
  $('#mktCats').addEventListener('click', e => {
    const b = e.target.closest('[data-mcat]');
    if (!b) return;
    MKT.cat = b.dataset.mcat;
    load();
  });
  $('#mktGrid').addEventListener('click', async e => {
    const ins = e.target.closest('[data-minst]');
    const rem = e.target.closest('[data-mrm]');
    if (ins) {
      const pkg = ins.dataset.minst;
      ins.disabled = true;
      const r = await api('/api/market/install', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ pkg }) }).catch(() => null);
      if (!r || !r.ok) { ins.disabled = false; toast((r && r.error) || '无法开始安装'); return; }
      $('#mktJob').hidden = false;
      mktRenderJob({ running: true, ok: null, action: 'install', pkg, stage: '准备', pct: 2, log: '' });
      mktPollJob(load);
    } else if (rem) {
      const pkg = rem.dataset.mrm;
      if (!confirm(`卸载 ${pkg}？系统会保留配置文件。`)) return;
      const r = await api('/api/market/remove', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ pkg }) }).catch(() => null);
      if (!r || !r.ok) { toast((r && r.error) || '无法卸载'); return; }
      $('#mktJob').hidden = false;
      mktPollJob(load);
    }
  });
  $('#mktIndex').addEventListener('click', async () => {
    const r = await api('/api/market/index', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    if (!r || !r.ok) { toast((r && r.error) || '无法更新索引'); return; }
    $('#mktNote').textContent = '正在更新软件索引，完成后即可安装最新软件。';
    $('#mktJob').hidden = false;
    mktPollJob(load);
  });
  await load();
}

/* ---------------- data partition ---------------- */
async function dataStatus() {
  try {
    const d = await api('/api/data');
    return d.mounted ? `数据盘已挂载（${d.device}）· 已装应用 ${d.app_count} 个`
                     : '未检测到数据分区（NOVAOS-DATA），本次改动将在重启后丢失';
  } catch (e) { return '数据盘状态未知'; }
}


/* ---------------- compatibility layer ---------------- */
let compatPoll = null;

async function openCompat() {
  openPanel('兼容层', '');
  const d = await api('/api/compat').catch(() => null);
  if (!d) { $('#panelBody').innerHTML = '<div class="pkgmsg">无法读取兼容层状态</div>'; return; }
  const wine = d.wine_installed
    ? `已安装 · ${d.wine_version || ''}`
    : (d.wine_detail || '未安装');
  const persistNote = d.persist
    ? '已检测到持久化数据盘，Wine 重启后仍在。'
    : '未启用持久化：Wine 装在内存盘，重启会消失。先创建数据盘再安装更划算。';
  $('#panelBody').innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">已解包应用</span><span class="v">${d.app_count} 个</span></div>
      <div class="set-row"><span class="k">应用目录</span><span class="v">${d.apps_root}</span></div>
      <div class="set-row"><span class="k">Windows 兼容层</span><span class="v" id="compatWineState">${wine}</span></div>
      <div class="set-row"><span class="k">Wine 前缀</span><span class="v">${d.prefix_exists ? '已初始化' : '未初始化'}</span></div>
      <div class="set-row"><span class="k">持久化</span><span class="v">${d.persist ? '已启用' : '未启用'}</span></div>
    </div>
    <div class="store-note">兼容层给 /opt/nova-apps 下解包的程序补齐库路径，并支持 AppImage 与 Windows 程序。${persistNote}</div>
    <div class="search" style="margin-top:12px">${icon('folder')}<input id="compatPath" placeholder="文件路径，例如 /home/nova/下载/x.AppImage 或 x.exe 或 .deb"></div>
    <div class="quick-grid" style="grid-template-columns:1fr 1fr;margin-top:12px">
      <button id="btnWine"><i data-icon="bolt"></i><em>${d.wine_installed ? '重新安装 / 修复 Wine' : '安装 Wine（持久）'}</em></button>
      <button id="btnWineCheck"><i data-icon="shield"></i><em>Wine 自检</em></button>
      <button id="btnRunWin"><i data-icon="terminal"></i><em>运行 EXE</em></button>
      <button id="btnRunAppImage"><i data-icon="apps"></i><em>运行 AppImage</em></button>
      <button id="btnRunDeb"><i data-icon="plus"></i><em>安装 deb</em></button>
    </div>
    <pre class="store-log" id="compatLog" hidden></pre>`;
  hydrate($('#panelBody'));
  const log = () => $('#compatLog');
  const note = t => { const l = log(); if (!l) return; l.hidden = false; l.textContent = t; l.scrollTop = l.scrollHeight; };
  const post = (body) => api('/api/compat', { method: 'POST',
    headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }).catch(() => null);
  const p = () => ($('#compatPath').value || '').trim();
  const stopPoll = () => { if (compatPoll) { clearInterval(compatPoll); compatPoll = null; } };

  async function refreshWineState() {
    const s = await api('/api/compat').catch(() => null);
    const el = document.getElementById('compatWineState');
    if (el && s) el.textContent = s.wine_installed ? `已安装 · ${s.wine_version || ''}` : (s.wine_detail || '未安装');
    const btn = document.getElementById('btnWine');
    if (btn && s) {
      btn.disabled = false;
      btn.querySelector('em').textContent = s.wine_installed ? '重新安装 / 修复 Wine' : '安装 Wine（持久）';
    }
  }

  async function wineTick() {
    const prog = await api('/api/compat/wine-progress').catch(() => null);
    if (!prog) return;
    if (prog.log) {
      const lines = prog.log.trim().split('\n');
      note(lines.slice(-7).join('\n'));
    }
    if (!prog.running) {
      stopPoll();
      await refreshWineState();
      const s = await api('/api/compat').catch(() => null);
      if (s && s.wine_installed) {
        toast('Wine 已就绪：' + (s.wine_version || ''));
        note(prog.log ? (prog.log.trim() + '\n\nWine 可用：' + (s.wine_version || '')) : 'Wine 可用');
      } else {
        note(prog.log || '安装未完成，请查看日志');
      }
    }
  }

  $('#btnWine').addEventListener('click', async e => {
    const btn = e.currentTarget;
    btn.disabled = true;
    note('正在下载并解包 Wine（约 100MB，取决于网速）…');
    const r = await post({ action: 'install-wine-persist' });
    if (r && (r.running || r.started)) {
      if (r.message) note(r.message);
      stopPoll();
      compatPoll = setInterval(wineTick, 1200);
      wineTick();
    } else {
      note((r && (r.log || r.error)) || '安装启动失败');
      btn.disabled = false;
    }
  });

  $('#btnWineCheck').addEventListener('click', async () => {
    const r = await post({ action: 'wine-check' });
    note(r && r.log ? r.log : '自检失败');
    refreshWineState();
  });
  $('#btnRunAppImage').addEventListener('click', async () => {
    if (!p()) return note('先填写 AppImage 文件路径');
    const r = await post({ action: 'run-appimage', path: p() });
    note(r && r.ok ? '已启动：' + p() : ('失败：' + ((r && r.error) || '未知错误')));
  });
  $('#btnRunWin').addEventListener('click', async () => {
    if (!p()) return note('先填写 .exe 文件路径');
    const r = await post({ action: 'run-win', path: p() });
    note(r && r.ok ? '已交给 Wine 启动：' + p() : ('失败：' + ((r && r.error) || '未知错误')));
  });
  $('#btnRunDeb').addEventListener('click', async () => {
    if (!p()) return note('先填写 .deb 文件路径');
    note('正在解包安装…');
    const r = await api('/api/pkg/install-deb', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ path: p() }) }).catch(() => null);
    note(r && r.ok ? ('已安装：' + (r.apps || []).join('、') + '（重启后仍在）') : ('失败：' + ((r && r.error) || '未知')));
    if (r && r.ok) toast('安装完成');
  });

  if (d.wine_running) {
    note('Wine 正在后台安装，显示最新进度…');
    compatPoll = setInterval(wineTick, 1200);
    wineTick();
  }
}

/* ---------------- persistence manager ---------------- */
async function openPersist() {
  openPanel('持久化数据盘', '');
  const d = await api('/api/persist').catch(() => null);
  if (!d) { $('#panelBody').innerHTML = '<div class="pkgmsg">无法读取持久化状态</div>'; return; }
  const devs = (d.devices || []).filter(x => x.startsWith('/dev/'));
  $('#panelBody').innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">状态</span><span class="v">${d.enabled ? '已启用' : '未启用'}</span></div>
    </div>
    <div class="store-note">${d.enabled
      ? '数据盘已生效：/home 与 /opt 都写在数据分区，装的应用重启后仍在。'
      : '当前所有改动都在内存盘，关机即失。选一块<b>空闲磁盘</b>创建数据分区即可开启持久化（该盘会被清空）。'}</div>
    <pre class="store-log" id="persistLog" hidden></pre>
    <div class="set-group" id="devList" style="margin-top:14px"></div>`;
  const log = () => $('#persistLog');
  const note = t => { const l = log(); l.hidden = false; l.textContent = t; };
  const box = $('#devList');
  if (d.enabled) {
    box.innerHTML = `<div class="set-row"><span class="k">数据分区详情</span></div>
      <pre class="store-log" style="margin-top:8px">${d.status}</pre>`;
    return;
  }
  if (!devs.length) {
    box.innerHTML = '<div class="set-row"><span class="k">没有可用磁盘</span><span class="v">挂一块空盘再试</span></div>';
    return;
  }
  box.innerHTML = devs.map(x => {
    const name = x.split(/\s+/)[0];
    return `<div class="set-row"><span class="k">${x}</span>
      <button class="pkgbtn" data-dev="${name}">创建数据分区</button></div>`;
  }).join('');
  box.querySelectorAll('button[data-dev]').forEach(btn => {
    btn.addEventListener('click', async () => {
      const dev = btn.dataset.dev;
      if (!confirm(`将在 ${dev} 上创建数据分区，该磁盘数据会被清空。继续？`)) return;
      btn.disabled = true; note(`正在格式化 ${dev}…`);
      const r = await api('/api/persist', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ device: dev }) }).catch(() => null);
      note(r && r.ok ? (r.log || '创建完成，重启后生效') : ('失败：' + ((r && r.error) || (r && r.log) || '未知')));
      if (r && r.ok) toast('数据分区已创建，重启生效');
      else btn.disabled = false;
    });
  });
}

/* ---------------- panel router ---------------- */
function setPage(name) { $('#tbPage').textContent = name; }

function closePanel() {
  setVideoFullscreen(false);
  MUSIC.panelOpen = false;
  try { if (MKT && MKT.poll) { clearTimeout(MKT.poll); MKT.poll = null; } } catch (e) {}
  $('#panel').classList.remove('open');
  $('#panel').setAttribute('aria-hidden', 'true');
  setPage('桌面');
  updateIsland();
}

/* 右上角 ❌ = 真正关闭应用（不是“返回”）：停掉视频、结束该面板的所有占用 */
function closeApp() {
  const v = document.getElementById('mediaEl');
  if (v && !v.paused) { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {} }
  if (window.__panelJobs) window.__panelJobs = null;
  closePanel();
  const body = $('#panelBody');
  if (body) body.innerHTML = '';
  $('#panelTitle').textContent = '桌面';
  $('#panelTools').innerHTML = '';
  hydrate($('#panelTools'));
}

const PANEL_CLOSE_HTML = `<button class="pbtn pclose" id="panelClose" title="关闭应用">${icon('close')}</button>`;

function openPanel(title, tools = '') {
  $('#panelTitle').textContent = title;
  $('#panelTools').innerHTML = tools + PANEL_CLOSE_HTML;
  setVideoFullscreen(false);
  $('#panel').classList.add('open');
  $('#panel').setAttribute('aria-hidden', 'false');
  setPage(title);
  hydrate($('#panelTools'));
  const x = document.getElementById('panelClose');
  if (x) x.addEventListener('click', closeApp);
  updateIsland();
}

function openApp(id) {
  const app = APPS.find(a => a.id === id);
  if (!app) return;
  rememberApp(id);
  if (app.exec) {
    launchExternal(app.exec);
    return;
  }
  $('#panelBody').innerHTML = '';
  if (id === 'apps') return renderAppCenter();
  if (id === 'market') return openMarket();
  if (id === 'assistant') return openAssistant();
  if (id === 'files') return openFiles(state.cwd);
  if (id === 'terminal') return openTerminal();
  if (id === 'settings') return openSettings();
  if (id === 'devices') return openDevices();
  if (id === 'music') return openMediaPlayer('music');
  if (id === 'video') return openMediaPlayer('video');
  if (id === 'install') return openInstall();
  if (id === 'about') return openAbout();
  if (id === 'calc') return openCalc();
  if (id === 'editor') return openEditor();
  if (id === 'image') return openImageViewer();
  if (id === 'browser') {
    openPanel('浏览器', '');
    $('#panelBody').innerHTML = `<div class="set-group"><div class="set-row"><span class="k">Firefox 正在启动…</span></div></div>`;
    api('/api/launch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ app: 'browser' }) });
    toast('已启动 Firefox');
    return;
  }
  openPanel(app.name, '');
}

/* ---------------- 本地 AI 助手 ---------------- */
const AI_KEY = 'nova.ai.history';
let aiHistory = [];
let aiBusy = false;
let aiLoadWatch = null;
const AI_LOAD = { active: false, progress: 0, stage: '' };
try {
  const saved = JSON.parse(localStorage.getItem(AI_KEY) || '[]');
  if (Array.isArray(saved)) aiHistory = saved.filter(m => m && (m.role === 'user' || m.role === 'assistant') && m.content).slice(-20);
} catch (e) { aiHistory = []; }

function aiSave() {
  try { localStorage.setItem(AI_KEY, JSON.stringify(aiHistory.slice(-20))); } catch (e) {}
}

function aiScroll() {
  const box = document.getElementById('aiChat');
  if (box) box.scrollTop = box.scrollHeight;
}

function aiRender() {
  const box = document.getElementById('aiChat');
  if (!box) return;
  if (!aiHistory.length) {
    box.innerHTML = `<div class="ai-empty">
      <div class="ai-empty-orb">${icon('spark')}</div>
      <b>ploxOS 本地助手</b>
      <p>模型就在这台电脑上运行，不需要联网。可以问我系统功能、文件操作或终端命令。</p>
    </div>`;
  } else {
    box.innerHTML = aiHistory.map(m => `
      <div class="ai-msg ${m.role}">
        <div class="ai-who">${m.role === 'user' ? '你' : 'ploxOS'}</div>
        <div class="ai-text">${escapeHtml(m.content)}</div>
      </div>`).join('');
  }
  if (aiBusy) {
    box.insertAdjacentHTML('beforeend',
      `<div class="ai-msg assistant ai-typing" id="aiTyping"><div class="ai-who">ploxOS</div><div class="ai-text"><i></i><i></i><i></i></div></div>`);
  }
  aiScroll();
}

function aiSetState(text, tone) {
  const el = document.getElementById('aiState');
  if (!el) return;
  el.textContent = text;
  el.className = 'ai-badge' + (tone ? ' ' + tone : '');
}

/* AI 加载进度：轮询 /api/ai/status，让顶部灵动岛不再只显示「正在使用」 */
function stopAiLoadWatch() {
  if (aiLoadWatch && aiLoadWatch.timer) clearTimeout(aiLoadWatch.timer);
  aiLoadWatch = null;
  AI_LOAD.active = false;
  updateIsland();
}

function startAiLoadWatch() {
  if (aiLoadWatch) return;
  AI_LOAD.active = true;
  AI_LOAD.progress = Math.max(8, AI_LOAD.progress || 0);
  AI_LOAD.stage = AI_LOAD.stage || '启动本地模型';
  updateIsland();
  const token = { timer: null };
  aiLoadWatch = token;
  const tick = async () => {
    if (aiLoadWatch !== token) return;
    const st = await api('/api/ai/status').catch(() => null);
    if (aiLoadWatch !== token) return;
    if (st && st.loading) {
      AI_LOAD.active = true;
      AI_LOAD.progress = Math.max(AI_LOAD.progress, Number(st.load_progress) || 0);
      AI_LOAD.stage = st.load_stage || '加载模型';
      const badge = document.getElementById('aiState');
      if (badge) { badge.textContent = AI_LOAD.progress + '% · ' + AI_LOAD.stage; badge.className = 'ai-badge busy'; }
      updateIsland();
      token.timer = setTimeout(tick, 650);
    } else if (st && st.ready) {
      AI_LOAD.active = true;
      AI_LOAD.progress = 100;
      AI_LOAD.stage = '本地模型已就绪';
      updateIsland();
      token.timer = setTimeout(() => {
        if (aiLoadWatch === token) stopAiLoadWatch();
      }, 1100);
    } else {
      AI_LOAD.stage = (st && st.error) || '模型未就绪';
      AI_LOAD.progress = 0;
      updateIsland();
      token.timer = setTimeout(() => {
        if (aiLoadWatch === token) stopAiLoadWatch();
      }, 1400);
    }
  };
  tick();
}

async function aiSend(text) {
  const value = String(text || '').trim();
  if (!value || aiBusy) return;
  aiHistory.push({ role: 'user', content: value });
  aiHistory = aiHistory.slice(-20);
  aiSave();
  const input = document.getElementById('aiInput');
  if (input) input.value = '';
  aiBusy = true;
  aiRender();
  startAiLoadWatch();
  const send = document.getElementById('aiSend');
  if (send) send.disabled = true;
  aiSetState('思考中', 'busy');
  try {
    const r = await api('/api/ai/chat', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ messages: aiHistory })
    });
    aiBusy = false;
    if (r && r.ok) {
      aiHistory.push({ role: 'assistant', content: r.reply });
      aiSetState('本地就绪', 'on');
    } else {
      aiHistory.push({ role: 'assistant', content: '⚠️ ' + ((r && r.error) || '本地模型暂时不可用') });
      aiSetState('未就绪', 'off');
    }
  } catch (e) {
    aiBusy = false;
    aiHistory.push({ role: 'assistant', content: '⚠️ 无法连接本地模型服务，请查看 /tmp/ploxos-ai.log' });
    aiSetState('连接失败', 'off');
  }
  aiHistory = aiHistory.slice(-20);
  aiSave();
  aiRender();
  if (send) send.disabled = false;
  if (input) input.focus();
}

async function openAssistant() {
  openPanel('AI 助手', `<button class="pbtn" id="aiClear" title="清空对话（不会关闭应用）">${icon('trash')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="ai-app">
      <div class="ai-head">
        <div class="ai-avatar">${icon('spark')}</div>
        <div class="ai-id"><b>ploxOS 本地助手</b><span id="aiModel">Qwen2.5-0.5B · Q4_0 · 本机推理</span></div>
        <span class="ai-badge" id="aiState">检测中</span>
      </div>
      <div class="ai-chat" id="aiChat"></div>
      <div class="ai-quick" id="aiQuick">
        <button data-ai-prompt="介绍一下 ploxOS 有哪些功能">介绍系统</button>
        <button data-ai-prompt="怎么把 ploxOS 安装到硬盘？">安装到硬盘</button>
        <button data-ai-prompt="帮我写一个查看磁盘占用的终端命令">终端命令</button>
      </div>
      <div class="ai-compose">
        <textarea id="aiInput" rows="2" placeholder="问点什么…（Enter 发送，Shift+Enter 换行）"></textarea>
        <button class="btn primary" id="aiSend">发送</button>
      </div>
      <div class="ai-hint">模型在本机离线运行，首次回答会加载模型，可能需要几十秒。</div>
    </div>`;
  hydrate($('#panelBody'));
  aiRender();
  const input = document.getElementById('aiInput');
  const send = document.getElementById('aiSend');
  const clear = document.getElementById('aiClear');
  if (send) send.addEventListener('click', () => aiSend(input ? input.value : ''));
  if (input) {
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        aiSend(input.value);
      }
    });
    setTimeout(() => input.focus(), 120);
  }
  if (clear) clear.addEventListener('click', () => {
    aiHistory = [];
    aiSave();
    aiRender();
    toast('对话已清空');
  });
  const quick = document.getElementById('aiQuick');
  if (quick) quick.addEventListener('click', e => {
    const b = e.target.closest('[data-ai-prompt]');
    if (b) aiSend(b.dataset.aiPrompt);
  });
  aiSetState('待加载', 'idle');
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 8000);
    const st = await api('/api/ai/status', { signal: ctrl.signal });
    clearTimeout(timer);
    const model = document.getElementById('aiModel');
    if (model && st.model) model.textContent = st.model + (st.runtime ? ' · ' + String(st.runtime).toUpperCase() : '') + ' · 本机推理';
    if (!st.installed) aiSetState('模型未安装', 'off');
    else if (st.ready) aiSetState('本地就绪', 'on');
    else if (st.loading) {
      AI_LOAD.progress = Number(st.load_progress) || 8;
      AI_LOAD.stage = st.load_stage || '加载模型';
      startAiLoadWatch();
      aiSetState(AI_LOAD.progress + '% · ' + AI_LOAD.stage, 'busy');
    }
    else aiSetState('待加载', 'idle');
  } catch (e) {
    aiSetState('状态未知', 'off');
  }
}

/* ---------------- 系统保护 / 卡死恢复 ---------------- */
async function openGuard() {
  openPanel('系统保护', '');
  const g = await api('/api/guard/status').catch(() => ({ available: false }));
  const ok = g.desktop_ok !== false;
  const last = g.last_recovery;
  const lastText = last ? `${last.time} · ${last.reason || ''}` : '没有恢复记录';
  const recCount = (g.recoveries || []).length;
  $('#panelBody').innerHTML = `
    <div class="guard-banner ${ok ? 'ok' : 'warn'}">
      <div class="guard-orb">${icon('shield')}</div>
      <div class="guard-copy"><b>${ok ? '桌面守护正常' : '桌面可能卡住'}</b>
        <p>${g.available ? '守护进程正在后台检查桌面心跳和内存压力。' : '守护进程尚未就绪，请稍后刷新；仍可用下方按钮强制恢复。'}</p></div>
      <span class="ai-badge ${ok ? 'on' : 'off'}">${ok ? '守护中' : '异常'}</span>
    </div>
    <div class="set-group">
      <div class="set-row"><span class="k">桌面心跳</span><span class="v">${g.desktop_ok === null || g.desktop_ok === undefined ? '启动中' : (ok ? '正常' : `连续 ${g.heartbeat_failures || 0} 次失败`)}</span></div>
      <div class="set-row"><span class="k">可用内存</span><span class="v">${g.mem_available_mb || 0} MB / ${g.mem_total_mb || 0} MB</span></div>
      <div class="set-row"><span class="k">本地 AI</span><span class="v">${g.ai_state === 'running' ? `运行中 · ${g.ai_rss_mb || 0} MB` : '未运行'}</span></div>
      <div class="set-row"><span class="k">最近恢复</span><span class="v" style="max-width:58%;text-align:right">${escapeHtml(lastText)}</span></div>
      <div class="set-row"><span class="k">恢复次数</span><span class="v">${recCount}</span></div>
    </div>
    <div class="defaults-note">守护每 2 秒检查一次桌面。连续约 16 秒没有响应会自动重启桌面；可用内存低于安全线时先停止本地 AI，避免整机卡死。恢复记录只保存在本次运行中。</div>
    <div class="btnbar">
      <button class="btn primary" id="guardCheck">${icon('restart')} 立即体检</button>
      <button class="btn" id="guardDesktop">重启桌面</button>
      <button class="btn danger" id="guardFree">停止 AI 并释放内存</button>
    </div>`;
  const run = async (action, note) => {
    const r = await api('/api/guard', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ action }) }).catch(() => ({ ok: false }));
    toast(r.ok ? note : (r.error || '操作失败'));
    setTimeout(() => openGuard().catch(() => {}), 1800);
  };
  $('#guardCheck').addEventListener('click', () => openGuard().catch(() => {}));
  $('#guardDesktop').addEventListener('click', () => run('restart-desktop', '正在重启桌面…'));
  $('#guardFree').addEventListener('click', () => run('free-memory', '正在停止 AI 并释放内存…'));
  hydrate($('#panelBody'));
}

/* ---------------- app center ---------------- */
function renderAppCenter() {
  openPanel('应用中心', `<button class="pbtn" id="btnAddApp" title="添加应用">${icon('plus')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="search">${icon('search')}<input id="appSearch" placeholder="搜索应用"></div>
    <div class="appcards" id="appCards">${APPS.map(a => `
      <div class="appcard" data-open="${a.id}">
        <div class="app-ico ${a.cls}">${icon(a.icon)}</div>
        <div><h4>${a.name}</h4><p>${a.desc}</p></div>
      </div>`).join('')}${EXTERNAL.map(a => `
      <div class="appcard" data-exec="${encodeURIComponent(a.exec || '')}">
        <div class="app-ico ${a.cls}">${icon(a.icon)}</div>
        <div><h4>${a.name}</h4><p>${a.desc}</p></div>
      </div>`).join('')}
      <div class="appcard" id="cardCompat">
        <div class="app-ico g-net">${icon('bolt')}</div>
        <div><h4>兼容层</h4><p>Wine / AppImage / 依赖修复</p></div>
      </div></div>`;
  $('#btnAddApp').addEventListener('click', openStore);
  const _cc = document.getElementById('cardCompat');
  if (_cc) _cc.addEventListener('click', openCompat);
  $('#appSearch').addEventListener('input', e => {
    const q = e.target.value.trim().toLowerCase();
    $$('#appCards .appcard').forEach(card => {
      const a = APPS.find(x => x.id === card.dataset.open);
      card.style.display = (!q || a.name.includes(q) || a.desc.toLowerCase().includes(q)) ? '' : 'none';
    });
  });
}

/* ---------------- 文件类型与默认应用 ---------------- */
const FILE_KINDS = [
  { id:'image',  label:'图片',        exts:['png','jpg','jpeg','webp','gif','bmp','svg','avif'] },
  { id:'video',  label:'视频',        exts:['mp4','webm','mkv','mov','avi','m4v'] },
  { id:'music',  label:'音乐',        exts:['mp3','m4a','aac','ogg','wav','flac'] },
  { id:'text',   label:'文本 / 代码', exts:['txt','md','log','json','js','ts','css','html','py','sh','c','h','cpp','ini','conf','xml','yml','yaml'] },
  { id:'pdf',    label:'PDF',         exts:['pdf'] },
  { id:'doc',    label:'文档',        exts:['odt','doc','docx','rtf','abw'] },
  { id:'sheet',  label:'表格',        exts:['csv','xls','xlsx','gnumeric','ods'] },
  { id:'archive',label:'压缩包',      exts:['zip','tar','gz','xz','7z','rar'] },
];
const DEFAULT_APPS = {
  image:'image', video:'video', music:'music', text:'editor',
  pdf:'pdf', doc:'writer', sheet:'sheetapp', archive:'system'
};
const HANDLER_NAMES = {
  image:'图片查看器', video:'视频播放器', music:'音乐播放器', editor:'文本编辑',
  pdf:'PDF（Evince）', writer:'文档（AbiWord）', sheetapp:'表格（Gnumeric）', system:'系统默认'
};
function loadDefaults() {
  try { return Object.assign({}, DEFAULT_APPS, JSON.parse(localStorage.getItem('nova.defaults') || '{}')); }
  catch (e) { return Object.assign({}, DEFAULT_APPS); }
}
function fileKind(path) {
  const ext = String(path || '').split('.').pop().toLowerCase();
  const hit = FILE_KINDS.find(k => k.exts.includes(ext));
  return hit ? hit.id : 'other';
}
function defaultAppFor(path) {
  return loadDefaults()[fileKind(path)] || 'system';
}
function openDefaultApps() {
  const cur = loadDefaults();
  openPanel('默认应用', '');
  const options = ['image','video','music','editor','pdf','writer','sheetapp','system'];
  $('#panelBody').innerHTML = `
    <div class="defaults-note">双击文件时，按类型选择默认应用。设置会保存在当前用户目录。</div>
    <div class="set-group defaults-list">
      ${FILE_KINDS.map(k => `<div class="set-row"><span class="k">${k.label}</span>
        <select class="default-select" data-kind="${k.id}">
          ${options.map(id => `<option value="${id}" ${cur[k.id] === id ? 'selected' : ''}>${HANDLER_NAMES[id] || id}</option>`).join('')}
        </select></div>`).join('')}
      <div class="set-row"><span class="k">其他文件</span><span class="v">交给系统默认程序</span></div>
    </div>
    <div class="btnbar"><button class="btn primary" id="btnDefaultsSave">保存默认应用</button></div>`;
  $('#btnDefaultsSave').addEventListener('click', () => {
    const next = {};
    $$('.default-select').forEach(el => { next[el.dataset.kind] = el.value; });
    localStorage.setItem('nova.defaults', JSON.stringify(next));
    toast('默认应用已保存');
  });
}

/* ---------------- files ---------------- */
async function openFiles(path) {
  openPanel('文件', `<button class="pbtn" id="btnMkdir" title="新建文件夹">${icon('plus')}</button>
                     <button class="pbtn" id="btnDefaults" title="默认应用">${icon('gear')}</button>
                     <button class="pbtn" id="btnRefresh" title="刷新">${icon('restart')}</button>
                     <button class="pbtn" id="btnDevices" title="磁盘管理">${icon('disk')}</button>`);
  const data = await api(`/api/fs/list?path=${encodeURIComponent(path)}`);
  state.cwd = data.path;
  const crumbs = data.path.split('/').filter(Boolean);
  let acc = '';
  const crumbHtml = ['<span class="crumb" data-path="/">根</span>'].concat(crumbs.map(c => {
    acc += `/${c}`;
    return `<span class="crumb" data-path="${acc}">${c}</span>`;
  })).join('<span style="opacity:.35">/</span>');

  $('#panelBody').innerHTML = `
    <div class="crumbs">${crumbHtml}</div>
    <div class="filelist">${data.entries.map(e => `
      <div class="frow ${e.type}" data-path="${e.path}" data-type="${e.type}">
        ${icon(e.type === 'dir' ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : 'file'))}
        <span class="fname">${e.name}</span>
        <span class="fmeta">${e.type === 'dir' ? '文件夹' : human(e.size)}</span>
      </div>`).join('') || '<div class="frow"><span class="fname" style="opacity:.5">空目录</span></div>'}
    </div>`;

  $$('.crumb').forEach(c => c.addEventListener('click', () => openFiles(c.dataset.path)));
  $$('.frow[data-type="dir"]').forEach(row => row.addEventListener('dblclick', () => openFiles(row.dataset.path)));
  $$('.frow[data-type="file"]').forEach(row => row.addEventListener('dblclick', () => openPath(row.dataset.path).catch(() => toast('打开失败'))));
  $('#btnRefresh').addEventListener('click', () => openFiles(state.cwd));
  $('#btnDevices').addEventListener('click', openDevices);
  $('#btnDefaults').addEventListener('click', openDefaultApps);
  $('#btnMkdir').addEventListener('click', async () => {
    const name = prompt('新建文件夹名称');
    if (!name) return;
    await api('/api/fs/mkdir', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ path: `${state.cwd}/${name}` }) });
    openFiles(state.cwd);
    toast('已创建文件夹');
  });
  hydrate($('#panelTools'));
}

async function openWithSystem(path) {
  const r = await api('/api/fs/open', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ path })
  }).catch(() => ({ ok:false }));
  if (!r.ok) { toast(r.error || '没有可用的默认应用'); return; }
  toast('正在用默认应用打开');
}

async function openPath(path) {
  const kind = fileKind(path);
  const app = defaultAppFor(path) || DEFAULT_APPS[kind] || 'system';
  if (app === 'image') return openImageViewer(path);
  if (app === 'video') return openMediaPlayer('video', path);
  if (app === 'music') return openMediaPlayer('music', path);
  if (app === 'editor') return openFileInEditor(path);
  return openWithSystem(path);
}

function openImageViewer(path = '') {
  openPanel('图片', `<button class="pbtn" id="btnImgSystem" title="用系统应用打开">${icon('file')}</button>`);
  if (!path) {
    $('#panelBody').innerHTML = '<div class="media-empty">在文件管理器里双击图片即可在这里查看。</div>';
  } else {
    $('#panelBody').innerHTML = `<div class="image-viewer"><img id="viewerImg" alt="图片" src="/api/fs/raw?path=${encodeURIComponent(path)}"></div>`;
    const img = $('#viewerImg');
    img.addEventListener('error', () => { img.replaceWith(Object.assign(document.createElement('div'), { className:'media-empty', textContent:'无法读取这张图片' })); });
  }
  $('#btnImgSystem').addEventListener('click', () => openWithSystem(path));
  hydrate($('#panelTools'));
}

async function openFileInEditor(path) {
  const data = await api(`/api/fs/read?path=${encodeURIComponent(path)}`);
  openEditor(path, data.content);
}

/* ---------------- editor ---------------- */
function openEditor(path = '', content = '') {
  openPanel('文本编辑', `<button class="pbtn" id="btnSave" title="保存">${icon('file')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="search">${icon('edit')}<input id="editPath" value="${path}" placeholder="文件路径，例如 /home/nova/note.txt"></div>
    <textarea id="editArea" spellcheck="false" style="width:100%;height:calc(100% - 74px);border-radius:18px;
      border:1px solid var(--stroke);background:var(--card2);color:var(--ink);padding:16px;
      font-family:'DejaVu Sans Mono',monospace;font-size:13px;line-height:1.6;outline:none;resize:none"></textarea>`;
  $('#editArea').value = content;
  hydrate($('#panelTools'));
  $('#btnSave').addEventListener('click', async () => {
    const p = $('#editPath').value.trim();
    if (!p) return toast('请填写路径');
    await api('/api/fs/write', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ path: p, content: $('#editArea').value }) });
    toast('已保存');
  });
}

/* ---------------- terminal ---------------- */
function openTerminal() {
  openPanel('终端', `<button class="pbtn" id="btnClear" title="清屏（不会关闭应用）">${icon('trash')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="term">
      <div class="term-out" id="termOut"><span class="p">ploxOS Terminal</span> · 真实 Bash · 输入 <span class="c">help</span> 查看示例
</div>
      <div class="term-line"><span>nova@novaos:~$</span><input id="termInput" autocomplete="off" spellcheck="false"></div>
    </div>`;
  hydrate($('#panelTools'));
  const input = $('#termInput');
  input.focus();
  const hist = []; let hi = 0;
  input.addEventListener('keydown', async e => {
    if (e.key === 'Enter') {
      const cmd = input.value.trim();
      input.value = '';
      if (!cmd) return;
      hist.push(cmd); hi = hist.length;
      if (cmd === 'clear') { $('#termOut').innerHTML = ''; return; }
      $('#termOut').insertAdjacentHTML('beforeend', `<div><span class="p">nova@novaos:~$</span> ${escapeHtml(cmd)}</div>`);
      const out = await api('/api/term', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cmd, cwd: state.termCwd }) });
      state.termCwd = out.cwd || state.termCwd;
      if (out.output) $('#termOut').insertAdjacentHTML('beforeend', `<div>${escapeHtml(out.output)}</div>`);
      $('#termOut').scrollTop = $('#termOut').scrollHeight;
    } else if (e.key === 'ArrowUp') { hi = Math.max(0, hi - 1); input.value = hist[hi] || ''; e.preventDefault(); }
    else if (e.key === 'ArrowDown') { hi = Math.min(hist.length, hi + 1); input.value = hist[hi] || ''; e.preventDefault(); }
  });
  $('#btnClear').addEventListener('click', () => { $('#termOut').innerHTML = ''; input.focus(); });
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

/* ---------------- settings ---------------- */
async function openSettings() {
  openPanel('设置', '');
  const s = await api('/api/stats');
  $('#panelBody').innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">深色模式</span><button class="switch ${state.theme === 'dark' ? 'on' : ''}" id="swTheme"></button></div>
      <div class="set-row stack"><span class="k">动画效果</span>
        <div class="row-inline motion-row">
          <button class="motion-btn ${state.motion === 'full' ? 'on' : ''}" data-motion-set="full">完整</button>
          <button class="motion-btn ${state.motion === 'lite' ? 'on' : ''}" data-motion-set="lite">精简</button>
          <button class="motion-btn ${state.motion === 'off' ? 'on' : ''}" data-motion-set="off">关闭</button>
        </div></div>
      <div class="set-row"><span class="k">界面帧率（实测）</span><div class="row-inline" style="width:auto"><span class="v" id="fpsVal">点击测量</span><button class="pkgbtn" id="btnFps">测量</button></div></div>
    </div>
    <div class="set-group">
      <div class="set-row stack"><span class="k">数据盘（持久化）</span>
        <div class="row-inline"><span class="v" id="dataState">检测中…</span><button class="pkgbtn" id="btnPersist">管理</button></div></div>
      <div class="set-row"><span class="k">网络连接</span><div class="row-inline" style="width:auto"><span class="v">${s.net ? '已连接' : '未连接'}</span><button class="pkgbtn" id="btnNetSet">打开</button></div></div>
      <div class="set-row"><span class="k">声音</span><div class="row-inline" style="width:auto"><span class="v" id="setVol">检测中…</span><button class="pkgbtn" id="btnSound">调节</button></div></div>
      <div class="set-row"><span class="k">磁盘管理</span><button class="pkgbtn" id="btnDevSet">管理</button></div>
      <div class="set-row"><span class="k">默认应用</span><button class="pkgbtn" id="btnDefaultsSet">管理</button></div>
      <div class="set-row"><span class="k">本地 AI 助手</span><button class="pkgbtn" id="btnAISet">打开</button></div>
      <div class="set-row"><span class="k">系统保护</span><div class="row-inline" style="width:auto"><span class="v" id="guardState">检测中…</span><button class="pkgbtn" id="btnGuard">管理</button></div></div>
      <div class="set-row"><span class="k">兼容层</span><button class="pkgbtn" id="btnCompat">查看</button></div>
      <div class="set-row"><span class="k">主机名</span><span class="v" title="${s.host}">${s.host.length > 26 ? s.host.slice(0, 26) + '…' : s.host}</span></div>
      <div class="set-row"><span class="k">内核</span><span class="v">${s.kernel}</span></div>
      <div class="set-row"><span class="k">内存</span><span class="v">${human(s.mem.used)} / ${human(s.mem.total)}</span></div>
      <div class="set-row"><span class="k">交换空间（zram）</span><span class="v">${s.swap && s.swap.total ? human(s.swap.used) + ' / ' + human(s.swap.total) : '未启用'}</span></div>
      <div class="set-row"><span class="k">系统压力测试</span><div class="row-inline" style="width:auto"><span class="v" id="stressState">空闲</span><button class="pkgbtn" id="btnStress">运行 12 秒</button></div></div>
      <div class="set-row"><span class="k">安装到磁盘</span><div class="row-inline" style="width:auto"><span class="v">${s.live ? 'Live 介质' : '已安装'}</span><button class="pkgbtn" id="btnInstall">打开</button></div></div>
      <div class="set-row"><span class="k">存储</span><span class="v">${human(s.disk.used)} / ${human(s.disk.total)}</span></div>
      <div class="set-row"><span class="k">运行时间</span><span class="v">${s.uptime}</span></div>
    </div>
    <div class="set-group"><div class="set-row"><span class="k">会话</span><span class="v">${s.live ? 'Live · 只读介质' : '已安装 · 可写根分区'}</span></div>
      <div class="set-row"><span class="k">架构</span><span class="v">x86_64</span></div></div>
    <div class="btnbar">
      <button class="btn primary" id="sReboot">${icon('restart')} 重启</button>
      <button class="btn danger" id="sPower">${icon('power')} 关机</button>
    </div>`;
  dataStatus().then(t => { const el = $('#dataState'); if (el) el.textContent = t; });
  api('/api/guard/status').then(g => { const el = $('#guardState'); if (el) el.textContent = g.available ? (g.desktop_ok === false ? '需恢复' : '守护中') : '未就绪'; }).catch(() => { const el = $('#guardState'); if (el) el.textContent = '未就绪'; });
const _cb = document.getElementById('btnCompat');
if (_cb) _cb.addEventListener('click', openCompat);
const _pb = document.getElementById('btnPersist');
if (_pb) _pb.addEventListener('click', openPersist);
const _nb = document.getElementById('btnNetSet');
if (_nb) _nb.addEventListener('click', openNetworkSettings);
const _snd = document.getElementById('btnSound');
if (_snd) _snd.addEventListener('click', () => { closePanel(); openControl(); });
const _ds = document.getElementById('btnDevSet');
if (_ds) _ds.addEventListener('click', openDevices);
api('/api/audio').then(a => {
  const el = document.getElementById('setVol');
  if (el) el.textContent = a && a.ok ? (a.percent + '%' + (a.muted ? '（静音）' : '')) : ((a && a.error) || '不可用');
}).catch(() => {});
const _db = document.getElementById('btnDefaultsSet');
if (_db) _db.addEventListener('click', openDefaultApps);
const _aib = document.getElementById('btnAISet');
if (_aib) _aib.addEventListener('click', openAssistant);
const _gb = document.getElementById('btnGuard');
if (_gb) _gb.addEventListener('click', openGuard);
const _ib = document.getElementById('btnInstall');
if (_ib) _ib.addEventListener('click', openInstall);
const _sb = document.getElementById('btnStress');
if (_sb) _sb.addEventListener('click', startStressTest);
$('#swTheme').addEventListener('click', toggleTheme);
  $$('[data-motion-set]').forEach(b => b.addEventListener('click', () => {
    setMotion(b.dataset.motionSet);
    $$('[data-motion-set]').forEach(x => x.classList.toggle('on', x === b));
  }));
  const _fps = document.getElementById('btnFps');
  if (_fps) _fps.addEventListener('click', async () => {
    const el = document.getElementById('fpsVal');
    el.textContent = '测量中…';
    const fps = await measureFps(1200);
    el.textContent = `${fps} FPS${fps >= 50 ? ' · 流畅' : fps >= 30 ? ' · 可用' : ' · 偏慢'}`;
  });
  $('#sReboot').addEventListener('click', () => power('reboot'));
  $('#sPower').addEventListener('click', () => power('poweroff'));
  hydrate($('#panelBody'));
}

/* ---------------- 设置内的网络连接页 ---------------- */
let netSel = null;

function renderNetWifi(r) {
  const box = document.querySelector('#netCfgList');
  if (!box) return;
  if (r && r.ok === false) {
    box.innerHTML = `<div class="wifi-item">无线扫描失败：${escapeHtml(r.error || '未知错误')}</div>`;
    return;
  }
  const nets = (r && r.networks) || [];
  if (!nets.length) {
    box.innerHTML = '<div class="wifi-item">未发现 Wi-Fi（或无线网卡未启用）</div>';
    return;
  }
  box.innerHTML = nets.map((n, i) =>
    `<div class="wifi-item ${n.active ? 'sel' : ''} ${n.security ? 'lock' : ''}" data-netwifi="${i}">
      <span class="ssid">${escapeHtml(n.ssid || '(隐藏网络)')}</span>
      <span class="sig">${n.signal}%</span></div>`).join('');
  box.querySelectorAll('[data-netwifi]').forEach(el => {
    el.addEventListener('click', () => {
      box.querySelectorAll('.wifi-item').forEach(x => x.classList.remove('sel'));
      el.classList.add('sel');
      netSel = nets[Number(el.dataset.netwifi)];
      const pass = document.querySelector('#netCfgPass');
      if (pass) pass.focus();
    });
  });
}

async function loadNetPage(scan) {
  const box = document.querySelector('#netCfgList');
  if (box) box.innerHTML = '<div class="wifi-item">正在扫描 Wi-Fi…</div>';
  try {
    const [w, d] = await Promise.all([
      api('/api/net/wifi' + (scan ? '?scan=1' : '')).catch(() => ({ ok: false, networks: [], error: '无线服务不可用' })),
      api('/api/net/devices').catch(() => ({ ok: false, devices: [], error: '网络服务不可用' }))
    ]);
    const devices = d.devices || [];
    const eth = devices.find(x => x.type === 'ethernet');
    const wifiDev = devices.find(x => x.type === 'wifi');
    const wired = document.querySelector('#netCfgWired');
    if (wired) wired.textContent = eth ? (eth.state === 'connected' ? '已连接' : eth.state) : (d.ok ? '无有线网卡' : '未知');
    const ip = document.querySelector('#netCfgIp');
    if (ip) ip.textContent = d.ip || '--';
    const nm = document.querySelector('#netCfgNm');
    if (nm) nm.textContent = d.ok ? '运行中' : (d.error || '不可用');
    const cur = (w.networks || []).find(n => n.active);
    const ws = document.querySelector('#netCfgWifiState');
    if (ws) ws.textContent = cur ? cur.ssid : (wifiDev ? (w.wifi ? '未连接' : '无线已关闭') : (d.ok ? '无无线网卡' : '未知'));
    const devBox = document.querySelector('#netCfgDevs');
    if (devBox) {
      devBox.innerHTML = devices.length
        ? devices.map(x => `<div class="net-row"><span>${escapeHtml(x.device)} · ${escapeHtml(x.type)}</span><b>${escapeHtml(x.state)}</b></div>`).join('')
        : `<div class="wifi-item">${escapeHtml(d.error || '没有网络设备')}</div>`;
    }
    const err = document.querySelector('#netCfgErr');
    if (err) err.textContent = (d.error || w.error || '').trim();
    renderNetWifi(w);
  } catch (e) {
    if (box) box.innerHTML = '<div class="wifi-item">网络服务不可用</div>';
    const err = document.querySelector('#netCfgErr');
    if (err) err.textContent = String(e && e.message || e);
  }
}

async function openNetworkSettings() {
  openPanel('网络连接', '');
  $('#panelBody').innerHTML = `
    <div class="net-page">
      <div class="set-group">
        <div class="set-row"><span class="k">有线网络</span><div class="row-inline" style="width:auto">
          <span class="v" id="netCfgWired">检测中…</span><button class="pkgbtn" id="netCfgWiredUp">重连</button></div></div>
        <div class="set-row"><span class="k">IP 地址</span><span class="v" id="netCfgIp">--</span></div>
        <div class="set-row"><span class="k">NetworkManager</span><span class="v" id="netCfgNm">检测中…</span></div>
      </div>
      <div class="net-card"><div class="wifi-head"><span>网络设备</span><b>状态</b></div>
        <div id="netCfgDevs"><div class="wifi-item">读取中…</div></div>
      </div>
      <div class="net-err" id="netCfgErr"></div>
      <div class="net-card">
        <div class="wifi-head"><span>无线网络</span><b id="netCfgWifiState">扫描中…</b><button class="mini" id="netCfgScan">扫描</button></div>
        <div class="wifi-list" id="netCfgList"><div class="wifi-item">正在扫描…</div></div>
        <div class="wifi-join"><input id="netCfgPass" type="password" placeholder="Wi-Fi 密码（开放网络可留空）"><button class="mini" id="netCfgJoin">连接</button></div>
      </div>
      <div class="btnbar">
        <button class="btn primary" id="netCfgRepair">${icon('restart')} 修复网络</button>
        <button class="btn" id="netCfgRestartNm">重启 NetworkManager</button>
        <button class="btn" id="netCfgBack">${icon('back')} 返回设置</button>
      </div>
    </div>`;
  const back = document.getElementById('netCfgBack');
  if (back) back.addEventListener('click', openSettings);
  document.getElementById('netCfgScan').addEventListener('click', () => loadNetPage(true));
  document.getElementById('netCfgRepair').addEventListener('click', async () => {
    toast('正在修复网络…');
    const r = await api('/api/net/repair', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    const err = document.getElementById('netCfgErr');
    if (err) err.textContent = (r && r.log) || (r && r.error) || '修复请求失败';
    toast(r && r.ok ? '网络修复完成' : '修复失败');
    setTimeout(() => loadNetPage(false), 1200);
  });
  document.getElementById('netCfgRestartNm').addEventListener('click', async () => {
    toast('正在重启 NetworkManager…');
    const r = await api('/api/net/restart', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    toast(r && r.ok ? 'NetworkManager 已重启' : ('失败：' + ((r && r.log) || (r && r.error) || '未知错误')));
    setTimeout(() => loadNetPage(false), 2500);
  });
  document.getElementById('netCfgWiredUp').addEventListener('click', async () => {
    toast('正在重连有线网络…');
    const r = await api('/api/net/wired/up', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    toast(r && r.ok ? '有线网络已连接' : ('失败：' + ((r && r.error) || '未知错误')));
    if (r && r.ok) setTimeout(() => loadNetPage(false), 1200);
  });
  document.getElementById('netCfgJoin').addEventListener('click', async () => {
    if (!netSel) { toast('先选一个 Wi-Fi'); return; }
    const pass = document.getElementById('netCfgPass');
    toast('正在连接 ' + (netSel.ssid || ''));
    const r = await api('/api/net/wifi/connect', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ssid: netSel.ssid, password: pass ? pass.value : '' })
    }).catch(() => null);
    toast(r && r.ok ? '已连接 ' + netSel.ssid : ('连接失败：' + ((r && r.error) || '未知错误')));
    if (r && r.ok) setTimeout(() => loadNetPage(false), 1200);
  });
  await loadNetPage(true);
}

/* ---------------- 磁盘管理 ---------------- */
function _diskBadge(t) {
  return `<span class="badge">${escapeHtml(t)}</span>`;
}
function _fmtId(path) { return 'fmt-' + path.replace(/[^A-Za-z0-9]/g, ''); }

async function openDisks() {
  openPanel('磁盘管理', `<button class="pbtn" id="devRefresh" title="刷新">${icon('restart')}</button>`);
  $('#panelBody').innerHTML = `
    <div class="store-note">查看分区表、挂载、格式化、检查文件系统、改卷标、擦除签名与 SMART。危险操作需要输入设备名确认；系统盘会被锁定。</div>
    <div class="disk-sum" id="diskSum">正在读取磁盘…</div>
    <div class="disklist" id="devList"></div>
    <pre class="store-log" id="devLog" hidden></pre>
    <div class="ask-mask" id="askMask" hidden>
      <div class="ask-box">
        <h4 id="askTitle">确认操作</h4>
        <p id="askMsg"></p>
        <input id="askInput" autocomplete="off" spellcheck="false">
        <div class="ask-btns"><button class="mini ghost" id="askCancel">取消</button><button class="mini warn" id="askOk">确认</button></div>
      </div>
    </div>`;
  hydrate($('#panelBody'));
  const log = t => { const l = $('#devLog'); if (!l) return; l.hidden = false; l.textContent = t; };
  let disks = [];
  let busy = false;

  function askInput(title, message, value = '', placeholder = '') {
    return new Promise(resolve => {
      const mask = document.getElementById('askMask');
      const t = document.getElementById('askTitle');
      const m = document.getElementById('askMsg');
      const inp = document.getElementById('askInput');
      const ok = document.getElementById('askOk');
      const cancel = document.getElementById('askCancel');
      if (!mask || !inp) { resolve(null); return; }
      t.textContent = title;
      m.textContent = message;
      inp.value = value;
      inp.placeholder = placeholder || '';
      mask.hidden = false;
      setTimeout(() => { inp.focus(); inp.select(); }, 30);
      const done = v => {
        mask.hidden = true;
        ok.removeEventListener('click', onOk);
        cancel.removeEventListener('click', onCancel);
        inp.removeEventListener('keydown', onKey);
        mask.removeEventListener('click', onMask);
        resolve(v);
      };
      const onOk = () => done(inp.value);
      const onCancel = () => done(null);
      const onKey = e => {
        if (e.key === 'Enter') { e.preventDefault(); done(inp.value); }
        else if (e.key === 'Escape') { e.preventDefault(); done(null); }
      };
      const onMask = e => { if (e.target === mask) done(null); };
      ok.addEventListener('click', onOk);
      cancel.addEventListener('click', onCancel);
      inp.addEventListener('keydown', onKey);
      mask.addEventListener('click', onMask);
    });
  }

  async function askConfirm(path, what) {
    const name = path.split('/').pop();
    const typed = await askInput('危险操作确认',
      `将清空 ${path} 上的数据，且不可恢复。请输入设备名 ${name} 确认：`, '', name);
    if (typed === null) return false;
    if (typed.trim() !== name) { toast('设备名不匹配，已取消'); return false; }
    return true;
  }

  function partActions(p) {
    const act = [];
    if (p.fstype) {
      act.push(p.mountpoint
        ? `<button class="mini" data-open="${p.path}">打开</button><button class="mini ghost" data-umount="${p.path}">卸载</button>`
        : `<button class="mini" data-mount="${p.path}">挂载</button>`);
      act.push(`<button class="mini ghost" data-fsck="${p.path}">检查</button>`);
      if (['ext4', 'vfat', 'exfat', 'ntfs'].includes(p.fstype))
        act.push(`<button class="mini ghost" data-label="${p.path}">卷标</button>`);
    }
    act.push(`<button class="mini ghost" data-wipe="${p.path}">擦除</button>`);
    act.push(`<button class="mini warn" data-fmt="${p.path}">格式化</button>`);
    return act.join('');
  }

  function partRow(p) {
    const fs = p.fstype ? _diskBadge(p.fstype) : _diskBadge('未格式化');
    const meta = [p.size_h, p.label ? ('卷标 ' + p.label) : '', p.mountpoint ? ('挂载 ' + p.mountpoint) : '未挂载']
      .filter(Boolean).join(' · ');
    return `<div class="partrow ${p.protected ? 'locked' : ''}">
      <div class="partmain"><b>${escapeHtml(p.name)}</b>${fs}<p>${escapeHtml(meta)}</p></div>
      <div class="partbtns">${partActions(p)}</div>
      <div class="fmt-host" id="${_fmtId(p.path)}"></div>
    </div>`;
  }

  function diskCard(d) {
    const title = d.model || d.name || d.path;
    const meta = [d.path, d.size_h, d.tran ? d.tran.toUpperCase() : '', d.pttype_h, `${d.partition_count} 个分区`]
      .filter(Boolean).join(' · ');
    const lock = d.protected ? _diskBadge('系统盘 · 已锁定') : (d.removable ? _diskBadge('可移动') : _diskBadge('内置'));
    const parts = (d.children || []).filter(p => p.type === 'part');
    const diskBtns = d.protected ? '' : `
      <button class="mini ghost" data-mklabel="${d.path}" data-scheme="gpt">重建 GPT</button>
      <button class="mini ghost" data-mklabel="${d.path}" data-scheme="msdos">重建 MBR</button>
      <button class="mini ghost" data-smart="${d.path}">SMART</button>
      <button class="mini ghost" data-eject="${d.path}">弹出整盘</button>`;
    return `<section class="diskcard">
      <div class="disk-head">
        <div class="devico ${d.removable ? 'usb' : ''}">${icon('disk')}</div>
        <div class="devmain"><b>${escapeHtml(title)}</b><p>${escapeHtml(meta)}</p></div>
        ${lock}
      </div>
      <div class="disk-actions">${diskBtns}</div>
      <div class="partlist">${parts.length ? parts.map(partRow).join('') : '<div class="pkgmsg">该磁盘还没有分区</div>'}</div>
    </section>`;
  }

  async function load(auto = true) {
    if (busy) return;
    busy = true;
    const d = await api('/api/disk/list?auto=' + (auto ? '1' : '0')).catch(() => null);
    busy = false;
    const box = $('#devList'), sum = $('#diskSum');
    if (!box) return;
    if (!d || !d.ok) {
      box.innerHTML = '<div class="pkgmsg">没有发现磁盘。<br><small>若刚插入 U 盘，请点右上角刷新。</small></div>';
      if (sum) sum.textContent = '磁盘服务不可用';
      log((d && d.error) || '磁盘服务不可用');
      return;
    }
    disks = d.disks || [];
    if (sum) sum.textContent = `${disks.length} 块磁盘 · ${(d.devices || []).filter(x => x.type === 'part').length} 个分区 · ${disks.filter(x => x.removable).length} 块可移动`;
    if (!disks.length) { box.innerHTML = '<div class="pkgmsg">没有发现磁盘设备。</div>'; return; }
    box.innerHTML = disks.map(diskCard).join('');
    hydrate(box);
  }

  const box = $('#devList');
  box.addEventListener('click', async e => {
    const el = e.target.closest('button');
    if (!el) return;
    const ds = el.dataset;
    if (ds.mount) {
      const r = await api('/api/disk/mount', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.mount }) }).catch(() => null);
      log(r && r.ok ? `已挂载 ${ds.mount} → ${r.mountpoint}` : ('挂载失败：' + ((r && r.error) || '未知错误')));
      load(false);
    } else if (ds.umount) {
      const r = await api('/api/disk/unmount', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.umount }) }).catch(() => null);
      log(r && r.ok ? ('已卸载 ' + ds.umount) : ('卸载失败：' + ((r && r.error) || '未知错误')));
      load(false);
    } else if (ds.open) {
      const p = disks.flatMap(x => x.children || []).find(x => x.path === ds.open);
      if (p && p.mountpoint) openFiles(p.mountpoint);
    } else if (ds.fmt) {
      const host = document.getElementById(_fmtId(ds.fmt));
      if (host) host.innerHTML = `<div class="fmtbox">
        <select class="fmt-type"><option value="ext4">ext4（Linux）</option><option value="vfat">FAT32（通用/U盘）</option><option value="exfat">exFAT（大文件/U盘）</option><option value="ntfs">NTFS（Windows）</option><option value="swap">swap（交换分区）</option></select>
        <input class="fmt-label" placeholder="卷标（可留空）" maxlength="15">
        <button class="mini warn" data-fsubmit="${ds.fmt}">确认格式化</button>
        <button class="mini ghost" data-fcancel="${ds.fmt}">取消</button>
      </div>`;
    } else if (ds.fcancel) {
      const host = document.getElementById(_fmtId(ds.fcancel));
      if (host) host.innerHTML = '';
    } else if (ds.fsubmit) {
      const host = document.getElementById(_fmtId(ds.fsubmit));
      const type = host.querySelector('.fmt-type').value;
      const label = host.querySelector('.fmt-label').value;
      if (!await askConfirm(ds.fsubmit, '格式化为 ' + type.toUpperCase())) return;
      log('正在格式化 ' + ds.fsubmit + ' …');
      const r = await api('/api/disk/format', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.fsubmit, fstype: type, label, confirm: ds.fsubmit.split('/').pop() }) }).catch(() => null);
      log(r && r.ok ? `格式化完成：${ds.fsubmit} → ${r.fstype}${r.label ? ' · ' + r.label : ''}\n${r.log || ''}` : ('格式化失败：' + ((r && r.error) || '未知错误')));
      toast(r && r.ok ? '格式化完成' : '格式化失败');
      load(false);
    } else if (ds.fsck) {
      toast('正在检查文件系统…');
      const r = await api('/api/disk/fsck', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.fsck }) }).catch(() => null);
      log((r && r.ok ? '检查完成：' : '检查失败：') + (r && (r.log || r.error) || '') + ' (' + ds.fsck + ')');
      toast(r && r.ok ? '检查完成' : '检查失败');
    } else if (ds.label) {
      const p = disks.flatMap(x => x.children || []).find(x => x.path === ds.label);
      const cur = (p && p.label) || '';
      const v = await askInput('修改卷标', '输入新卷标（字母/数字/空格，最多 15 字符）：', cur, '卷标');
      if (v === null) return;
      if (!await askConfirm(ds.label, '修改卷标')) return;
      const r = await api('/api/disk/label', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.label, label: v, confirm: ds.label.split('/').pop() }) }).catch(() => null);
      log(r && r.ok ? `卷标已改为 ${r.label}` : ('改卷标失败：' + ((r && r.error) || '未知错误')));
      load(false);
    } else if (ds.wipe) {
      if (!await askConfirm(ds.wipe, '擦除文件系统签名')) return;
      const r = await api('/api/disk/wipe', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.wipe, confirm: ds.wipe.split('/').pop() }) }).catch(() => null);
      log(r && r.ok ? ('已擦除 ' + ds.wipe + ' 的文件系统签名') : ('擦除失败：' + ((r && r.error) || '未知错误')));
      load(false);
    } else if (ds.mklabel) {
      const scheme = ds.scheme;
      if (!await askConfirm(ds.mklabel, '重建 ' + scheme.toUpperCase() + ' 分区表')) return;
      log('正在重建分区表 ' + ds.mklabel + ' …');
      const r = await api('/api/disk/mklabel', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.mklabel, scheme, confirm: ds.mklabel.split('/').pop() }) }).catch(() => null);
      log(r && r.ok ? (r.log || '分区表已重建') : ('重建失败：' + ((r && r.error) || '未知错误')));
      load(false);
    } else if (ds.smart) {
      toast('正在读取 SMART…');
      const r = await api('/api/disk/smart?device=' + encodeURIComponent(ds.smart)).catch(() => null);
      log(r && r.ok ? (r.log || 'SMART 无输出') : ('SMART 失败：' + ((r && r.error) || '未知错误')));
    } else if (ds.eject) {
      if (!await askConfirm(ds.eject, '弹出整块磁盘')) return;
      const r = await api('/api/disk/eject', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ device: ds.eject }) }).catch(() => null);
      log(r && r.ok ? ('已弹出 ' + ds.eject + '\n' + (r.log || '')) : ('弹出失败：' + ((r && r.error) || '未知错误')));
      load(false);
    }
  });

  const rf = $('#devRefresh');
  if (rf) rf.addEventListener('click', () => load(true));
  await load(true);
}

function openDevices() { return openDisks(); }

/* ---------------- media players ---------------- */
function fmtSize(n) {
  if (!n) return '';
  return n > 1024 * 1024 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
}

const MUSIC = {
  audio: null, items: [], index: -1, current: null,
  panelOpen: false, hasTrack: false, active: false,
};
const ISLAND = { el: null, title: null, sub: null, progress: null };

function musicAudio() {
  if (MUSIC.audio) return MUSIC.audio;
  const a = document.createElement('audio');
  a.id = 'novaAudio';
  a.preload = 'metadata';
  a.className = 'nova-audio';
  a.addEventListener('timeupdate', () => {
    updateMusicPanel();
    updateIsland();
  });
  a.addEventListener('play', () => { MUSIC.active = true; updateMusicPanel(); updateIsland(); });
  a.addEventListener('pause', () => { updateMusicPanel(); updateIsland(); });
  a.addEventListener('ended', () => {
    if (MUSIC.index >= 0 && MUSIC.index + 1 < MUSIC.items.length) playMusic(MUSIC.index + 1);
    else updateIsland();
  });
  a.addEventListener('error', () => toast('音频无法播放'));
  document.body.appendChild(a);
  MUSIC.audio = a;
  return a;
}

function setMusicTrack(index, autoplay = true) {
  const it = MUSIC.items[index];
  if (!it) return;
  const a = musicAudio();
  MUSIC.index = index;
  MUSIC.current = it;
  MUSIC.hasTrack = true;
  if (autoplay) MUSIC.active = true;
  a.src = '/api/fs/raw?path=' + encodeURIComponent(it.path);
  if (autoplay) a.play().catch(() => {});
  updateMusicPanel();
  updateIsland();
}

function playMusic(index) {
  setMusicTrack(index, true);
}

function toggleMusic() {
  const a = musicAudio();
  if (!MUSIC.current) {
    if (MUSIC.items.length) setMusicTrack(0, true);
    return;
  }
  if (a.paused) a.play().catch(() => {}); else a.pause();
}

function musicNext(delta) {
  if (!MUSIC.items.length) return;
  const next = (MUSIC.index + delta + MUSIC.items.length) % MUSIC.items.length;
  setMusicTrack(next, true);
}

function updateMusicPanel() {
  const a = MUSIC.audio;
  const title = document.getElementById('nowName');
  if (!title) return;
  const it = MUSIC.current;
  document.getElementById('nowName').textContent = it ? it.name : '未选择歌曲';
  document.getElementById('nowSub').textContent = it ? it.path.replace(/\/[^/]+$/, '') : '/home/nova/Music · 本地媒体';
  const btn = document.getElementById('musicPlay');
  if (btn) btn.textContent = a && !a.paused ? '❚❚' : '▶';
  const disc = document.getElementById('disc');
  if (disc) disc.classList.toggle('spin', !!(a && !a.paused));
  const bar = document.getElementById('musicProgress');
  if (bar && a && isFinite(a.duration) && a.duration > 0) {
    bar.style.width = Math.min(100, (a.currentTime / a.duration) * 100) + '%';
  }
  $$('.track').forEach(x => x.classList.toggle('sel', Number(x.dataset.i) === MUSIC.index));
}

async function openMusicPlayer(initialPath = '') {
  MUSIC.panelOpen = true;
  openPanel('音乐', '');
  $('#panelBody').innerHTML = `
    <div class="media-player is-music">
      <div class="disc-wrap"><div class="disc" id="disc">♪</div></div>
      <div class="now-playing">
        <div class="now-title" id="nowName">未选择歌曲</div>
        <div class="now-sub" id="nowSub">/home/nova/Music · 本地媒体</div>
      </div>
      <div class="media-controls">
        <button class="mc-btn" id="musicPrev" title="上一首">⏮</button>
        <button class="mc-btn mc-main" id="musicPlay" title="播放/暂停">▶</button>
        <button class="mc-btn" id="musicNext" title="下一首">⏭</button>
      </div>
      <div class="track-progress"><i id="musicProgress"></i></div>
      <div class="playlist-head"><span>播放列表</span><span id="mediaCount"></span></div>
      <div class="playlist" id="playlist"><div class="media-empty">正在读取…</div></div>
    </div>`;
  const list = await api('/api/media/list?kind=music').catch(() => ({ items: [] }));
  const items = list.items || [];
  if (initialPath && !items.some(it => it.path === initialPath)) {
    items.unshift({ name: initialPath.split('/').pop(), path: initialPath, size: 0 });
  }
  MUSIC.items = items;
  const box = document.getElementById('playlist');
  const count = document.getElementById('mediaCount');
  if (count) count.textContent = items.length + ' 项';
  if (!items.length) {
    box.innerHTML = '<div class="media-empty">暂无音乐。把文件放进 /home/nova/Music 后重新打开。</div>';
    updateIsland();
    return;
  }
  box.innerHTML = items.map((it, i) => `
    <button class="track ${i === MUSIC.index ? 'sel' : ''}" data-i="${i}">
      <span class="track-ico">♪</span>
      <span class="track-meta"><b>${escapeHtml(it.name)}</b><em>${fmtSize(it.size)}</em></span>
    </button>`).join('');
  box.querySelectorAll('.track').forEach(el => el.addEventListener('click', () => playMusic(Number(el.dataset.i))));
  document.getElementById('musicPrev').addEventListener('click', () => musicNext(-1));
  document.getElementById('musicNext').addEventListener('click', () => musicNext(1));
  document.getElementById('musicPlay').addEventListener('click', toggleMusic);
  if (initialPath && MUSIC.current && MUSIC.current.path === initialPath && MUSIC.audio && MUSIC.audio.src) {
    updateMusicPanel();
  } else if (initialPath) {
    const idx = items.findIndex(it => it.path === initialPath);
    setMusicTrack(idx >= 0 ? idx : 0, true);
  } else if (MUSIC.current) {
    updateMusicPanel();
  } else {
    setMusicTrack(0, false);
  }
  updateIsland();
}

/* ---- 视频：自定义全屏，绕开 WebKitGTK 原生全屏黑屏 ---- */
function setVideoFullscreen(on) {
  const panel = $('#panel');
  const video = document.getElementById('mediaEl');
  if (!panel || !video) return;
  panel.classList.toggle('video-fs', !!on);
  document.body.classList.toggle('video-fs-active', !!on);
  const btn = document.getElementById('videoFsBtn');
  if (btn) btn.textContent = on ? '退出全屏' : '全屏';
  if (on) video.play().catch(() => {});
}

function toggleVideoFullscreen() {
  const panel = $('#panel');
  if (!panel) return;
  setVideoFullscreen(!panel.classList.contains('video-fs'));
}

async function openVideoPlayer(initialPath = '') {
  openPanel('视频', '');
  $('#panelBody').innerHTML = `
    <div class="media-player is-video">
      <div class="video-stage" id="videoStage">
        <video id="mediaEl" controls controlslist="nofullscreen" playsinline webkit-playsinline preload="metadata"></video>
        <button class="video-fs-btn" id="videoFsBtn" title="全屏">全屏</button>
      </div>
      <div class="now-playing">
        <div class="now-title" id="nowName">未选择视频</div>
        <div class="now-sub" id="nowSub">/home/nova/Videos · 本地媒体</div>
      </div>
      <div class="playlist-head"><span>播放列表</span><span id="mediaCount"></span></div>
      <div class="playlist" id="playlist"><div class="media-empty">正在读取…</div></div>
    </div>`;
  const list = await api('/api/media/list?kind=video').catch(() => ({ items: [] }));
  const items = list.items || [];
  if (initialPath && !items.some(it => it.path === initialPath)) {
    items.unshift({ name: initialPath.split('/').pop(), path: initialPath, size: 0 });
  }
  const box = document.getElementById('playlist');
  const count = document.getElementById('mediaCount');
  if (count) count.textContent = items.length + ' 项';
  if (!items.length) {
    box.innerHTML = '<div class="media-empty">暂无视频。把文件放进 /home/nova/Videos 后重新打开。</div>';
    return;
  }
  box.innerHTML = items.map((it, i) => `
    <button class="track" data-i="${i}">
      <span class="track-ico">▶</span>
      <span class="track-meta"><b>${escapeHtml(it.name)}</b><em>${fmtSize(it.size)}</em></span>
    </button>`).join('');
  const play = (i) => {
    const it = items[i];
    const el = document.getElementById('mediaEl');
    if (!it || !el) return;
    el.src = '/api/fs/raw?path=' + encodeURIComponent(it.path);
    el.play().catch(() => {});
    document.getElementById('nowName').textContent = it.name;
    document.getElementById('nowSub').textContent = it.path.replace(/\/[^/]+$/, '');
    $$('.track').forEach(x => x.classList.toggle('sel', Number(x.dataset.i) === i));
    setVideoFullscreen(false);
  };
  box.querySelectorAll('.track').forEach(el => el.addEventListener('click', () => play(Number(el.dataset.i))));
  document.getElementById('videoFsBtn').addEventListener('click', toggleVideoFullscreen);
  const initialIdx = initialPath ? items.findIndex(it => it.path === initialPath) : 0;
  play(initialIdx >= 0 ? initialIdx : 0);
}

async function openMediaPlayer(kind, initialPath = '') {
  if (kind === 'video') return openVideoPlayer(initialPath);
  return openMusicPlayer(initialPath);
}

/* 原生全屏如果仍被触发，退出并切到自定义全屏 */
['fullscreenchange', 'webkitfullscreenchange'].forEach(ev => document.addEventListener(ev, () => {
  const native = document.fullscreenElement || document.webkitFullscreenElement;
  if (native) {
    try {
      if (document.exitFullscreen) document.exitFullscreen();
      else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
    } catch (e) {}
    setVideoFullscreen(true);
  }
}));

/* ---------------- 灵动岛 ---------------- */
function updateIsland() {
  const el = document.getElementById('dynamicIsland');
  if (!el) return;
  const panelOpen = $('#panel') && $('#panel').classList.contains('open');
  const audio = MUSIC.audio;
  const title = document.getElementById('islandTitle');
  const sub = document.getElementById('islandSub');
  const bar = document.getElementById('islandProgress');
  if (AI_LOAD.active) {
    el.className = 'island ai expanded';
    if (title) title.textContent = 'AI 助手';
    if (sub) sub.textContent = AI_LOAD.stage + ' · ' + Math.round(AI_LOAD.progress) + '%';
    if (bar) bar.style.width = Math.max(2, Math.min(100, AI_LOAD.progress)) + '%';
  } else if (MUSIC.current && MUSIC.active) {
    el.className = 'island music expanded';
    if (title) title.textContent = MUSIC.current.name;
    if (sub) sub.textContent = audio && !audio.paused ? '正在后台播放' : '已暂停';
    const play = document.getElementById('islandPlay');
    if (play) play.textContent = audio && !audio.paused ? '❚❚' : '▶';
    if (bar && audio && isFinite(audio.duration) && audio.duration > 0) {
      bar.style.width = Math.min(100, (audio.currentTime / audio.duration) * 100) + '%';
    }
  } else if (panelOpen) {
    el.className = 'island appmode expanded';
    if (title) title.textContent = $('#panelTitle').textContent || 'ploxOS';
    if (sub) sub.textContent = '正在使用';
  } else {
    el.className = 'island collapsed';
  }
}

(function initIsland() {
  const main = document.getElementById('islandMain');
  if (main) main.addEventListener('click', () => {
    if (MUSIC.current) openMusicPlayer(MUSIC.current.path);
    else if ($('#panel').classList.contains('open')) closePanel();
  });
  const play = document.getElementById('islandPlay');
  if (play) play.addEventListener('click', e => { e.stopPropagation(); toggleMusic(); });
  const prev = document.getElementById('islandPrev');
  if (prev) prev.addEventListener('click', e => { e.stopPropagation(); musicNext(-1); });
  const next = document.getElementById('islandNext');
  if (next) next.addEventListener('click', e => { e.stopPropagation(); musicNext(1); });
  updateIsland();
})();

/* ---------------- 安装到磁盘 ---------------- */
let installSel = null;
let installTimer = null;

function installGB(n) {
  const v = Number(n || 0);
  return (v >= 10 ? v.toFixed(1) : v.toFixed(2)).replace(/\.0+$/, '') + ' GB';
}

async function openInstall() {
  openPanel('安装 ploxOS', '');
  $('#panelBody').innerHTML = `
    <div class="install-app">
      <div class="install-hero">
        <div class="install-hero-ico">${icon('disk')}</div>
        <div><h3>把 ploxOS 装到磁盘</h3><p>GPT 分区 · UEFI 启动 · 内置普通 initrd · /home 与 /opt 独立数据分区</p></div>
      </div>
      <div class="install-warn">安装会清空目标磁盘上的所有分区和数据，且不可恢复。请先备份重要文件。</div>
      <div class="install-block">
        <div class="install-block-head"><b>1. 选择目标磁盘</b><button class="mini" id="installRefresh">刷新</button></div>
        <div class="install-disks" id="installDisks"><div class="install-empty">正在读取磁盘…</div></div>
      </div>
      <div class="install-block" id="installPlanBlock" hidden>
        <div class="install-block-head"><b>2. 确认分区方案</b><span class="install-tag">GPT</span></div>
        <div id="installPlan"></div>
        <div class="install-warning" id="installPlanWarn" hidden></div>
      </div>
      <div class="install-block" id="installConfirmBlock" hidden>
        <div class="install-block-head"><b>3. 开始安装</b><span class="install-tag">一键</span></div>
        <div class="install-confirm">
          <div class="install-hint" style="margin:0">已选择目标磁盘，点击按钮立即开始；安装会清空该磁盘。</div>
          <button class="btn danger" id="installStart">开始安装（清空磁盘）</button>
        </div>
        <div class="install-hint">安装使用镜像内置的普通 initrd，无需现场重建，通常 4–6 分钟完成；请保持电源接通。</div>
      </div>
      <div class="install-progress" id="installProgress" hidden>
        <div class="install-progress-head"><b id="installStatus">准备安装…</b><span id="installElapsed"></span></div>
        <div class="install-bar"><i id="installBar"></i></div>
        <div class="install-phase" id="installPhase">等待开始</div>
        <pre class="install-log" id="installLog"></pre>
      </div>
      <div class="install-done" id="installDone" hidden>
        <b>安装完成</b>
        <p>可以重启进入已安装的 ploxOS。数据分区会自动挂载到 /data，并承载 /home 与 /opt。</p>
        <button class="btn primary" id="installReboot">${icon('restart')} 立即重启</button>
      </div>
    </div>`;
  hydrate($('#panelBody'));

  const disksBox = document.getElementById('installDisks');
  const planBlock = document.getElementById('installPlanBlock');
  const confirmBlock = document.getElementById('installConfirmBlock');
  const startBtn = document.getElementById('installStart');
  const progress = document.getElementById('installProgress');
  const logEl = document.getElementById('installLog');
  const statusEl = document.getElementById('installStatus');
  const elapsedEl = document.getElementById('installElapsed');
  const barEl = document.getElementById('installBar');
  const phaseEl = document.getElementById('installPhase');
  const doneBox = document.getElementById('installDone');

  const showPlan = async (disk) => {
    installSel = disk;
    document.querySelectorAll('.install-disk').forEach(x => x.classList.toggle('sel', x.dataset.disk === disk));
    planBlock.hidden = true; confirmBlock.hidden = true; startBtn.disabled = true;
    const p = await api('/api/install/plan?disk=' + encodeURIComponent(disk)).catch(() => null);
    if (!p || !p.ok) { toast('无法读取分区方案：' + ((p && p.error) || '未知错误')); return; }
    document.getElementById('installPlan').innerHTML = p.parts.map(x => `
      <div class="install-part"><span><b>${escapeHtml(x.name)}</b><em>${escapeHtml(x.role)}</em></span>
        <span class="install-size">${installGB(x.size_gb)} · ${escapeHtml(x.fs)}</span></div>`).join('') +
      `<div class="install-total"><span>磁盘总容量</span><b>${installGB(p.size_gb)}</b></div>`;
    const warn = document.getElementById('installPlanWarn');
    warn.hidden = !p.warning; warn.textContent = p.warning || '';
    planBlock.hidden = false; confirmBlock.hidden = false;
    startBtn.disabled = false;
  };

  const renderDisks = (r) => {
    const disks = (r && r.disks) || [];
    if (!disks.length) { disksBox.innerHTML = '<div class="install-empty">没有检测到可安装的磁盘。</div>'; return; }
    disksBox.innerHTML = disks.map(d => `
      <button class="install-disk ${d.installable ? '' : 'disabled'}" data-disk="${escapeHtml(d.path)}" ${d.installable ? '' : 'disabled'}>
        <span class="install-disk-ico">${icon('disk')}</span>
        <span class="install-disk-meta"><b>${escapeHtml(d.path)}</b><em>${installGB(d.size_gb)} · ${escapeHtml(d.model)}${d.tran ? ' · ' + escapeHtml(d.tran) : ''}</em></span>
        <span class="install-disk-tag">${d.live ? 'Live 介质' : (d.installable ? '可安装' : d.reason)}</span>
      </button>`).join('');
    disksBox.querySelectorAll('.install-disk[data-disk]').forEach(el => {
      if (el.disabled) return;
      el.addEventListener('click', () => showPlan(el.dataset.disk));
    });
  };

  const poll = async () => {
    const r = await api('/api/install/status').catch(() => null);
    if (!r) return;
    if (!document.getElementById('installStatus')) { clearInterval(installTimer); installTimer = null; return; }
    progress.hidden = false;
    statusEl.textContent = r.message || (r.running ? '正在安装…' : '安装状态');
    elapsedEl.textContent = r.running ? `已用时 ${r.elapsed}s` : (r.done ? '已结束' : '');
    const pct = r.done ? 100 : Math.max(0, Math.min(100, Number(r.phase) || 0));
    if (barEl) barEl.style.width = pct + '%';
    if (phaseEl) {
      phaseEl.textContent = r.phase_label ? `${pct}% · ${r.phase_label}` : '等待开始';
      phaseEl.classList.toggle('err', r.done && r.code !== 0);
    }
    logEl.textContent = (r.log || '').trim() || '等待安装器输出…';
    logEl.scrollTop = logEl.scrollHeight;
    if (r.done) {
      clearInterval(installTimer); installTimer = null;
      startBtn.disabled = true;
      doneBox.hidden = r.code !== 0;
      if (r.code !== 0) toast('安装失败，请查看日志');
    }
  };

  const load = async () => {
    if (installTimer) { clearInterval(installTimer); installTimer = null; }
    try {
      const r = await api('/api/install/disks');
      renderDisks(r);
      const st = await api('/api/install/status');
      if (st.running || st.done) {
        progress.hidden = false;
        if (st.disk) showPlan(st.disk);
        confirmBlock.hidden = true;
        poll();
        installTimer = setInterval(poll, 1200);
      }
    } catch (e) {
      disksBox.innerHTML = '<div class="install-empty">无法读取磁盘列表。</div>';
    }
  };

  document.getElementById('installRefresh').addEventListener('click', load);
  startBtn.addEventListener('click', async () => {
    if (!installSel) return;
    startBtn.disabled = true;
    statusEl.textContent = '正在启动安装器…';
    progress.hidden = false; logEl.textContent = '正在启动安装器…';
    const r = await api('/api/install/start', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ disk: installSel, confirm: 'ERASE' })
    }).catch(() => null);
    if (!r || !r.ok) {
      toast('安装未启动：' + ((r && r.error) || '未知错误'));
      startBtn.disabled = false;
      return;
    }
    if (installTimer) clearInterval(installTimer);
    installTimer = setInterval(poll, 1200);
    poll();
  });
  const reboot = document.getElementById('installReboot');
  if (reboot) reboot.addEventListener('click', async () => {
    await api('/api/install/reboot', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    toast('正在重启…');
  });
  await load();
}

/* ---------------- 系统压力测试 ---------------- */
let stressTimer = null;

async function startStressTest() {
  const el = document.getElementById('stressState');
  if (!el) return;
  const r = await api('/api/stress/start', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ seconds: 12 })
  }).catch(() => null);
  if (!r || !r.ok) { toast('压力测试未启动：' + ((r && r.error) || '未知错误')); return; }
  el.textContent = '测试中…';
  const tick = async () => {
    const st = await api('/api/stress/status').catch(() => null);
    const cur = document.getElementById('stressState');
    if (!st || !cur) { clearInterval(stressTimer); stressTimer = null; return; }
    if (st.running) {
      cur.textContent = `测试中 ${st.elapsed}s · CPU 峰值 ${st.peak_cpu}%`;
    } else if (st.done) {
      cur.textContent = `完成 · CPU ${st.peak_cpu}% / 内存 ${st.peak_mem}%`;
      clearInterval(stressTimer); stressTimer = null;
      toast('系统压力测试完成');
    }
  };
  if (stressTimer) clearInterval(stressTimer);
  stressTimer = setInterval(tick, 1000);
  tick();
}

/* ---------------- about ---------------- */
async function openAbout() {
  openPanel('关于', '');
  const s = await api('/api/stats');
  $('#panelBody').innerHTML = `
    <div class="about-hero">
      <div class="about-logo">N</div>
      <div><h3>ploxOS v4.18 · Pulse</h3><p>基于 Debian GNU/Linux 12 · x86_64 · Live / 安装版</p></div>
    </div>
    <div class="set-group">
      <div class="set-row"><span class="k">内核</span><span class="v">${s.kernel}</span></div>
      <div class="set-row"><span class="k">主机</span><span class="v" title="${s.host}">${s.host.length > 26 ? s.host.slice(0, 26) + '…' : s.host}</span></div>
      <div class="set-row"><span class="k">内存</span><span class="v">${human(s.mem.total)}</span></div>
      <div class="set-row"><span class="k">处理器</span><span class="v">${s.cores} 核</span></div>
      <div class="set-row"><span class="k">图形会话</span><span class="v">ploxOS Shell (Web) · Openbox · X11 · 本地 AI</span></div>
    </div>`;
}

/* ---------------- calculator ---------------- */
function openCalc() {
  openPanel('计算器', '');
  $('#panelBody').innerHTML = `
    <div class="set-group" style="padding:22px">
      <div class="search">${icon('calc')}<input id="calcIn" placeholder="例如 (12+8)*3 / 4" autofocus></div>
      <div id="calcOut" style="font-size:34px;font-weight:600;text-align:right;padding:18px 8px;font-variant-numeric:tabular-nums">0</div>
    </div>`;
  const run = async () => {
    const v = $('#calcIn').value.trim();
    if (!v) { $('#calcOut').textContent = '0'; return; }
    const r = await api('/api/calc', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ expr: v }) });
    $('#calcOut').textContent = r.ok ? r.value : '表达式错误';
  };
  $('#calcIn').addEventListener('input', run);
}

/* ---------------- theme & power ---------------- */
function toggleTheme() {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = state.theme;
  $('#themeState').textContent = state.theme === 'dark' ? '开启' : '关闭';
  $('#tileTheme').classList.toggle('on', state.theme === 'dark');
  const sw = $('#swTheme'); if (sw) sw.classList.toggle('on', state.theme === 'dark');
}

async function power(action) {
  const label = action === 'reboot' ? '重启' : '关机';
  if (!confirm(`确认${label}？`)) return;
  toast(`正在${label}，请稍候…`);
  const r = await api('/api/power', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ action }) }).catch(() => null);
  if (r && r.ok) {
    toast(`已发送${label}命令（${r.via || 'systemd'}）`);
  } else {
    const err = (r && r.error) || '命令未执行，可尝试长按电源键';
    toast(`${label}失败：${err}`);
    console.warn('power failed', r);
  }
}

/* 卡死恢复：先打 guard 的独立端口（不经过 server.py），失败再走主后端。 */
async function panicAll() {
  toast('正在重启所有应用…');
  let sent = false;
  try {
    await fetch('http://127.0.0.1:8766/panic', { method: 'POST', mode: 'no-cors', cache: 'no-store' });
    sent = true;
  } catch (e) { sent = false; }
  if (!sent) {
    try { await api('/api/panic', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }); }
    catch (e) { toast('恢复服务未响应，请按 Ctrl+Alt+R 或长按电源键'); }
  }
}

function toast(msg) {
  let t = $('.toast');
  if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add('show');
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('show'), 1800);
}

/* ---------------- events ---------------- */
document.addEventListener('click', e => {
  const open = e.target.closest('[data-open]');
  if (open) { openApp(open.dataset.open); return; }
});

$('#btnBack').addEventListener('click', closeApp);
$('#btnAssistant').addEventListener('click', () => openApp('assistant'));
$('#btnPanic').addEventListener('click', panicAll);
const _pf = document.getElementById('panicFloat');
let _pfTimer = null;
function pfWake() {
  if (!_pf) return;
  _pf.classList.remove('idle');
  clearTimeout(_pfTimer);
  _pfTimer = setTimeout(() => _pf.classList.add('idle'), 6000);
}
if (_pf) {
  _pf.addEventListener('click', panicAll);
  _pf.addEventListener('mouseenter', pfWake);
  _pf.addEventListener('pointerdown', pfWake);
  pfWake();
}
/* ---- 音量（ALSA） ---- */
let AUDIO = { ready: false, percent: 50, muted: false };
let audioTimer = null;

function paintAudio() {
  const pct = $('#volPct'), vol = $('#volume'), mute = $('#btnMute'), dev = $('#volDev');
  if (pct) pct.textContent = AUDIO.ready ? (AUDIO.percent + '%') : '—';
  if (vol) {
    vol.disabled = !AUDIO.ready;
    if (document.activeElement !== vol) vol.value = AUDIO.percent;
  }
  if (mute) mute.textContent = AUDIO.muted ? '取消静音' : '静音';
  if (dev && !AUDIO.ready) dev.textContent = '未检测到音频设备';
}

async function loadAudio(showError = false) {
  const d = await api('/api/audio').catch(() => null);
  const dev = $('#volDev'), mute = $('#btnMute');
  if (!d || !d.ok) {
    AUDIO.ready = false;
    if (dev) dev.textContent = (d && d.error) || '音频服务不可用';
    if (mute) mute.disabled = true;
    if (showError) toast((d && d.error) || '音频服务不可用');
    paintAudio();
    return;
  }
  AUDIO = { ready: true, percent: d.percent, muted: d.muted };
  if (mute) mute.disabled = false;
  if (dev) dev.textContent = `${d.control || '音量'} · 声卡 ${d.card}`;
  paintAudio();
}

async function setAudio(payload, showError = true) {
  const r = await api('/api/audio', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify(payload) }).catch(() => null);
  if (!r || !r.ok) {
    if (showError) toast('音量设置失败：' + ((r && r.error) || '未知错误'));
    loadAudio(false);
    return false;
  }
  AUDIO = { ready: true, percent: r.percent, muted: r.muted };
  paintAudio();
  return true;
}

async function refreshUsbBadge() {
  const d = await api('/api/disk/list?auto=0').catch(() => null);
  const em = $('#usbState');
  if (!em) return;
  if (!d || !d.ok) { em.textContent = '不可用'; return; }
  const n = (d.devices || []).filter(x => x.removable).length;
  em.textContent = n ? `${n} 个可移动设备` : '管理磁盘';
}

/* ---- 浮层自动收回：控制中心、右键菜单、悬浮恢复键 ---- */
const _ctl = document.getElementById('control');
let _ctlTimer = null;
function closeControl() {
  if (_ctl) _ctl.classList.remove('open');
  clearTimeout(_ctlTimer); _ctlTimer = null;
}
function openControl(autoHide = 15000) {
  if (!_ctl) return;
  _ctl.classList.add('open');
  loadAudio(false);
  refreshUsbBadge();
  clearTimeout(_ctlTimer);
  if (autoHide) _ctlTimer = setTimeout(closeControl, autoHide);
}
$('#btnControl').addEventListener('click', () => {
  if (_ctl && _ctl.classList.contains('open')) closeControl();
  else openControl();
});
$('#btnCloseCtl').addEventListener('click', closeControl);
/* 点空白处 / 点桌面 / 切窗口都收回控制中心 */
document.addEventListener('pointerdown', e => {
  if (!_ctl || !_ctl.classList.contains('open')) return;
  if (_ctl.contains(e.target) || e.target.closest('#btnControl') || e.target.closest('#tbNet')) return;
  closeControl();
}, true);
window.addEventListener('blur', closeControl);
document.addEventListener('visibilitychange', () => { if (document.hidden) closeControl(); });
$('#tileTheme').addEventListener('click', toggleTheme);
$('#btnReboot').addEventListener('click', () => power('reboot'));
$('#btnPower').addEventListener('click', () => power('poweroff'));
$('#brightness').addEventListener('input', e => {
  const v = e.target.value;
  document.documentElement.style.filter = v >= 90 ? 'none' : `brightness(${0.55 + v / 200})`;
});
const _vol = document.getElementById('volume');
if (_vol) {
  _vol.addEventListener('input', e => {
    const v = Number(e.target.value);
    const pct = document.getElementById('volPct');
    if (pct) pct.textContent = v + '%';
    clearTimeout(audioTimer);
    audioTimer = setTimeout(() => setAudio({ percent: v }, false), 220);
  });
}
const _mute = document.getElementById('btnMute');
if (_mute) _mute.addEventListener('click', () => {
  if (!AUDIO.ready) { loadAudio(true); return; }
  setAudio({ muted: !AUDIO.muted });
});

document.addEventListener('keydown', e => {
  if (e.ctrlKey && ['1', '2', '3', '4'].includes(e.key)) {
    e.preventDefault();
    const map = { 1: 'home', 2: 'apps', 3: 'files', 4: 'terminal' };
    const t = map[e.key];
    if (t === 'home') closePanel();
    else openApp(t === 'apps' ? 'apps' : t);
  }
  if (e.key === 'Escape') {
    if ($('#panel').classList.contains('video-fs')) setVideoFullscreen(false);
    else if ($('#panel').classList.contains('open')) closeApp();
    closeControl();
  }
  if ((e.key === 'f' || e.key === 'F') && document.getElementById('mediaEl')) {
    e.preventDefault();
    toggleVideoFullscreen();
  }
});

document.addEventListener('click', e => {
  const el = e.target.closest('[data-exec]');
  if (el && !el.dataset.open) { e.preventDefault(); launchExternal(decodeURIComponent(el.dataset.exec || '')); }
});

/* ---------------- boot ---------------- */
loadExternal().then(() => { renderHome(); hydrate(); });
renderHome();
/* 深链：?app=files 直接打开应用（便于自动化测试与从浏览器书签启动） */
try {
  const _app = new URLSearchParams(location.search).get('app');
  if (_app) setTimeout(() => {
    if (_app === 'compat') openCompat();
    else if (_app === 'net') openNetworkSettings();
    else if (_app === 'ctl') openControl();
    else if (_app === 'disks') openDisks();
    else if (_app === 'market') openMarket();
    else openApp(_app);
  }, 500);
} catch (e) {}
hydrate();
tickClock();
setInterval(tickClock, 20000);
refreshStats();
setInterval(refreshStats, 8000);
$('#tileWifi').addEventListener('click', e => {
  e.currentTarget.classList.toggle('on');
  toast('无线开关为界面演示，连接请使用设置中的网络');
});


/* ---------------- 面板指令轮询 ---------------- */
setInterval(async () => {
  if (document.hidden) return;
  try {
    const r = await api('/api/panel');
    if (r && r.panel) openApp(r.panel);
  } catch (e) { /* offline */ }
}, 1500);

/* ---------------- 小组件：布局 / 天气 / 日历 / 便签 ---------------- */
const CARDS = [
  { id: 'clock',    name: '时钟',     hint: '时间、日期与运行时长' },
  { id: 'stat',     name: '性能',     hint: 'CPU 与内存占用' },
  { id: 'store',    name: '存储',     hint: '根分区使用率' },
  { id: 'quick',    name: '快捷操作', hint: '文件 / 终端 / 浏览 / 设置' },
  { id: 'weather',  name: '天气',     hint: '扬州实时天气，支持降级示例' },
  { id: 'calendar', name: '日历',     hint: '当月月历，高亮今天' },
  { id: 'note',     name: '便签',     hint: '随手记录，自动保存在本机' },
];
const CARD_KEY = 'nova.widgets';

function cardLayout() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(CARD_KEY) || 'null'); } catch (e) { saved = null; }
  const on = new Map((saved || []).map(x => [x.id, x.on]));
  const order = (saved || []).map(x => x.id).filter(id => CARDS.some(c => c.id === id));
  CARDS.forEach(c => { if (!order.includes(c.id)) order.push(c.id); });
  return order.map(id => ({ id, on: on.has(id) ? !!on.get(id) : true }));
}

function saveCardLayout(layout) {
  try { localStorage.setItem(CARD_KEY, JSON.stringify(layout)); } catch (e) {}
}

function applyCardLayout() {
  const box = $('#widgets');
  if (!box) return;
  cardLayout().forEach(item => {
    const el = box.querySelector(`[data-card="${item.id}"]`);
    if (!el) return;
    el.classList.toggle('hidden', !item.on);
    box.appendChild(el);
  });
}

function openCardManager() {
  let layout = cardLayout();
  const draw = () => {
    openPanel('卡片管理', `<button class="pbtn" id="cmReset" title="恢复默认">${icon('restart')}</button>`);
    $('#panelBody').innerHTML = `
      <div class="store-note" style="margin-bottom:14px">勾选要显示的卡片，用 ↑ ↓ 调整顺序，改动立即生效并保存在本机。</div>
      ${layout.map((it, i) => {
        const meta = CARDS.find(c => c.id === it.id);
        return `<div class="cm-row" data-id="${it.id}">
          <div style="flex:1"><div class="cm-name">${meta.name}</div><div class="cm-hint">${meta.hint}</div></div>
          <button class="cm-btn" data-move="up" ${i === 0 ? 'disabled' : ''}>↑</button>
          <button class="cm-btn" data-move="down" ${i === layout.length - 1 ? 'disabled' : ''}>↓</button>
          <button class="cm-switch ${it.on ? 'on' : ''}" data-toggle aria-label="显示"></button>
        </div>`;
      }).join('')}`;
    hydrate($('#panelBody'));
  };
  draw();
  $('#panelTools').addEventListener('click', e => {
    if (e.target.closest('#cmReset')) {
      try { localStorage.removeItem(CARD_KEY); } catch (err) {}
      layout = cardLayout(); applyCardLayout(); draw();
    }
  });
  $('#panelBody').addEventListener('click', e => {
    const row = e.target.closest('.cm-row');
    if (!row) return;
    const idx = layout.findIndex(x => x.id === row.dataset.id);
    if (e.target.closest('[data-toggle]')) {
      layout[idx].on = !layout[idx].on;
    } else if (e.target.closest('[data-move="up"]') && idx > 0) {
      [layout[idx - 1], layout[idx]] = [layout[idx], layout[idx - 1]];
    } else if (e.target.closest('[data-move="down"]') && idx < layout.length - 1) {
      [layout[idx + 1], layout[idx]] = [layout[idx], layout[idx + 1]];
    } else {
      return;
    }
    saveCardLayout(layout);
    applyCardLayout();
    draw();
  });
}

async function loadWeather() {
  const t = $('#wTemp'); if (!t) return;
  try {
    const d = await api('/api/weather?city=' + encodeURIComponent('扬州'));
    if (!d || !d.ok) throw new Error('bad');
    t.textContent = Math.round(d.temp) + '°';
    $('#wCond').textContent = d.cond;
    $('#wCity').textContent = d.city + ' · ' + d.updated;
    $('#wWind').textContent = '风 ' + d.wind + ' km/h';
    $('#wHum').textContent = '湿度 ' + d.hum + '%';
    $('#wSrc').textContent = d.source === 'live' ? 'Open-Meteo 实时数据' : '离线示例（无网络时）';
  } catch (e) {
    t.textContent = '--°';
    $('#wCond').textContent = '暂时取不到';
    $('#wSrc').textContent = '联网后自动刷新';
  }
}

function renderCalendar() {
  const box = $('#calGrid'); if (!box) return;
  const now = new Date();
  const y = now.getFullYear(), m = now.getMonth();
  $('#calTitle').textContent = `${y} 年 ${m + 1} 月`;
  const start = (new Date(y, m, 1).getDay() + 6) % 7;
  const days = new Date(y, m + 1, 0).getDate();
  let html = '';
  for (let i = 0; i < start; i++) html += '<b class="mute"></b>';
  for (let d = 1; d <= days; d++) html += `<b class="${d === now.getDate() ? 'today' : ''}">${d}</b>`;
  box.innerHTML = html;
}

function initNote() {
  const pad = $('#notePad'); if (!pad) return;
  try { pad.value = localStorage.getItem('nova.note') || ''; } catch (e) {}
  pad.addEventListener('input', () => {
    try { localStorage.setItem('nova.note', pad.value); } catch (e) {}
  });
}

applyCardLayout();
$('#btnCards') && $('#btnCards').addEventListener('click', openCardManager);
loadWeather();
renderCalendar();
initNote();
setInterval(loadWeather, 15 * 60 * 1000);
setInterval(renderCalendar, 60 * 60 * 1000);


/* ---------------- 窗口整理 ---------------- */
document.addEventListener('click', async e => {
  const btn = e.target.closest('[data-act="tile"]');
  if (!btn) return;
  const r = await api('/api/windows/tile', { method: 'POST' }).catch(() => ({ ok: false }));
  toast(r.ok ? `已平铺 ${r.count || 0} 个窗口` : '没有可整理的窗口');
});

/* ---------------- 桌面：文件图标页（v3.9） ---------------- */
const DESK_PATH = '/home/nova/Desktop';
const deskState = {
  entries: [],
  pos: JSON.parse(localStorage.getItem('nova.deskpos') || '{}'),
  cur: 0,
  loaded: false,
};

function deskKind(name) {
  const n = (name || '').toLowerCase();
  if (n.endsWith('.csv') || n.endsWith('.xlsx') || n.endsWith('.xls') || n.endsWith('.gnumeric')) return ['sheet', 't-sheet', 'S'];
  if (n.endsWith('.pdf')) return ['pdf', 't-pdf', 'PDF'];
  if (n.endsWith('.png') || n.endsWith('.jpg') || n.endsWith('.jpeg') || n.endsWith('.webp')) return ['image', 't-img', ''];
  if (n.endsWith('.txt') || n.endsWith('.odt') || n.endsWith('.doc') || n.endsWith('.docx') || n.endsWith('.rtf')) return ['doc', 't-doc', 'TXT'];
  return ['file', 't-file', ''];
}

function saveDeskPos() {
  try { localStorage.setItem('nova.deskpos', JSON.stringify(deskState.pos)); } catch (e) {}
}

async function loadDesk(force) {
  if (deskState.loaded && !force) return;
  try {
    const data = await api(`/api/fs/list?path=${encodeURIComponent(DESK_PATH)}`);
    deskState.entries = data.entries || [];
    deskState.loaded = true;
  } catch (e) { deskState.entries = []; }
  renderDesk();
}

function renderDesk() {
  const wrap = $('#deskIcons');
  if (!wrap) return;
  const W = wrap.clientWidth || 900, H = wrap.clientHeight || 600;
  const colW = 104, rowH = 104;
  const cols = Math.max(1, Math.floor(W / colW));
  const rows = Math.max(1, Math.floor(H / rowH));
  let auto = 0;
  const cap = cols * rows;

  if (!deskState.entries.length) {
    wrap.innerHTML = `<div class="desk-empty">桌面是空的<br>右键 → 新建文本文件 / 新建文件夹</div>`;
    return;
  }

  wrap.innerHTML = deskState.entries.map(e => {
    let p = deskState.pos[e.name];
    if (!Array.isArray(p)) {
      p = [(auto % cols) * colW + 6, Math.floor(auto / cols) * rowH + 6];
      auto = (auto + 1) % Math.max(cap, 1);
    }
    const [ic, cls, badge] = e.type === 'dir' ? ['folder', 't-dir', ''] : deskKind(e.name);
    const x = Math.max(0, Math.min(p[0], W - 96));
    const y = Math.max(0, Math.min(p[1], H - 96));
    return `<div class="dicon" data-name="${e.name.replace(/"/g, '&quot;')}" data-path="${e.path}"
      data-type="${e.type}" style="left:${x}px;top:${y}px">
      <div class="tile ${cls}">${icon(ic)}${badge ? `<span class="badge">${badge}</span>` : ''}</div>
      <div class="nm">${e.name}</div></div>`;
  }).join('');

  $$('.dicon', wrap).forEach(el => bindDeskIcon(el));
}

function bindDeskIcon(el) {
  let sx = 0, sy = 0, ox = 0, oy = 0, moved = false, down = false;

  el.addEventListener('mousedown', ev => {
    if (ev.button !== 0) return;
    down = true; moved = false;
    sx = ev.clientX; sy = ev.clientY;
    ox = parseInt(el.style.left, 10) || 0;
    oy = parseInt(el.style.top, 10) || 0;
    $$('.dicon').forEach(d => d.classList.remove('sel'));
    el.classList.add('sel');
    ev.preventDefault();
  });

  window.addEventListener('mousemove', ev => {
    if (!down) return;
    const sc = window.__fitScale || 1;
    const dx = (ev.clientX - sx) / sc, dy = (ev.clientY - sy) / sc;
    if (!moved && Math.hypot(dx, dy) < 5) return;
    moved = true;
    el.classList.add('drag');
    const wrap = $('#deskIcons');
    const maxX = (wrap.clientWidth || 900) - 96;
    const maxY = (wrap.clientHeight || 600) - 96;
    el.style.left = Math.max(0, Math.min(ox + dx, maxX)) + 'px';
    el.style.top = Math.max(0, Math.min(oy + dy, maxY)) + 'px';
  });

  window.addEventListener('mouseup', ev => {
    if (!down) return;
    down = false;
    el.classList.remove('drag');
    if (moved) {
      deskState.pos[el.dataset.name] = [parseInt(el.style.left, 10), parseInt(el.style.top, 10)];
      saveDeskPos();
    }
  });

  el.addEventListener('dblclick', async () => {
    if (el.dataset.type === 'dir') return openFiles(el.dataset.path);
    try {
      await openPath(el.dataset.path);
    } catch (e) { toast('打开失败'); }
  });
}

function deskMenu(ev) {
  ev.preventDefault();
  const m = $('#dctx');
  if (!m) return;
  const w = 180, h = 196;
  const sc = window.__fitScale || 1;
  m.style.left = Math.max(0, Math.min(ev.clientX / sc, 1440 - w)) + 'px';
  m.style.top = Math.max(0, Math.min(ev.clientY / sc, 900 - h)) + 'px';
  m.classList.add('open');
}

async function deskCreate(kind) {
  const stamp = new Date().toTimeString().slice(0, 5).replace(':', '');
  if (kind === 'dir') {
    await api('/api/fs/mkdir', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ path: `${DESK_PATH}/新建文件夹` }),
    });
  } else {
    let name = `新建文本 ${stamp}.txt`;
    await api('/api/fs/write', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ path: `${DESK_PATH}/${name}`, content: '' }),
    });
  }
  deskState.loaded = false;
  await loadDesk(true);
  toast('已创建');
}

async function switchDesk(delta) {
  try {
    const d = await api('/api/desk/switch', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ delta }),
    });
    applyDesk(d.current);
  } catch (e) {}
}

function applyDesk(cur) {
  if (cur === deskState.cur && deskState.loaded) return;
  deskState.cur = cur;
  const home = $('#home'), desk = $('#desk');
  if (!home || !desk) return;
  const isDesk = cur !== 0;
  home.classList.toggle('active', !isDesk);
  desk.classList.toggle('active', isDesk);
  setPage(isDesk ? '桌面' : '主页');
  if (isDesk) loadDesk();
}

window.__setDesk = function (n) { deskState.loaded = false; applyDesk(Number(n) || 0); };

async function pollDesk() {
  try {
    const d = await api('/api/desk');
    if (d.current !== deskState.cur) applyDesk(d.current);
  } catch (e) {}
}

(function initDesk() {
  const deskEl = $('#desk');
  try {
    const d0 = Number(new URLSearchParams(location.search).get('d') || 0) || 0;
    if (d0) applyDesk(d0);
  } catch (e) {}
  if (!deskEl) return;
  deskEl.addEventListener('contextmenu', deskMenu);
  deskEl.addEventListener('mousedown', ev => {
    if (ev.target === deskEl || ev.target.id === 'deskIcons') {
      $$('.dicon').forEach(d => d.classList.remove('sel'));
      const m = $('#dctx');
      if (m) m.classList.remove('open');
    }
  });
  document.addEventListener('mousedown', ev => {
    const m = $('#dctx');
    if (m && !m.contains(ev.target) && !ev.target.closest('.dicon')) m.classList.remove('open');
  });
  const m = $('#dctx');
  if (m) {
    m.addEventListener('click', ev => {
      const act = ev.target.dataset && ev.target.dataset.dctx;
      if (!act) return;
      m.classList.remove('open');
      if (act === 'txt') deskCreate('txt');
      else if (act === 'dir') deskCreate('dir');
      else if (act === 'refresh') { deskState.loaded = false; loadDesk(true); }
      else if (act === 'home') api('/api/desk/switch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ to: 0 }) }).then(d => applyDesk(d.current));
    });
  }

  // 三指横划切换桌面（触摸屏/可透传触摸的触摸板）
  let tp = null;
  document.addEventListener('touchstart', ev => {
    if (ev.touches.length === 3) {
      const xs = [...ev.touches].map(t => t.clientX);
      tp = { x: xs.reduce((a, b) => a + b, 0) / 3, t: Date.now(), x2: 0 };
    } else if (ev.touches.length !== 3) {
      tp = null;
    }
  }, { passive: true });
  document.addEventListener('touchmove', ev => {
    if (tp && ev.touches.length === 3) {
      const xs = [...ev.touches].map(t => t.clientX);
      tp.x2 = xs.reduce((a, b) => a + b, 0) / 3;
    }
  }, { passive: true });
  document.addEventListener('touchend', ev => {
    if (tp && ev.touches.length === 0) {
      const dx = (tp.x2 || tp.x) - tp.x;
      if (Math.abs(dx) > 110 && Date.now() - tp.t < 900) switchDesk(dx > 0 ? 1 : -1);
      tp = null;
    }
  }, { passive: true });

  window.addEventListener('keydown', ev => {
    if (ev.ctrlKey && ev.altKey && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) {
      switchDesk(ev.key === 'ArrowRight' ? 1 : -1);
    }
  });

  setInterval(() => { if (!document.hidden) pollDesk(); }, 6000);
  pollDesk();
})();


/* ===== v4.3：全屏铺满，不再缩放/留边框 ===== */
(function () {
  window.__fitScale = 1;
  const stage = document.getElementById('stage');
  if (stage) { stage.style.transform = 'none'; stage.style.left = '0'; stage.style.top = '0'; }
})();


/* ---------------- 网络：Wi-Fi 扫描与连接 ---------------- */
let wifiSel = null;
function renderWifi(r) {
  const box = document.querySelector('#wifiList');
  if (!box) return;
  const nets = (r && r.networks) || [];
  if (!nets.length) {
    box.innerHTML = '<div class="wifi-item">未发现 Wi-Fi（或有线已连接）</div>';
    return;
  }
  box.innerHTML = nets.map((n, i) =>
    `<div class="wifi-item ${n.active ? 'sel' : ''} ${n.security ? 'lock' : ''}" data-wifi="${i}">
      <span class="ssid">${n.ssid || '(隐藏网络)'}</span>
      <span class="sig">${n.signal}%</span></div>`).join('');
  box.querySelectorAll('[data-wifi]').forEach(el => {
    el.addEventListener('click', () => {
      box.querySelectorAll('.wifi-item').forEach(x => x.classList.remove('sel'));
      el.classList.add('sel');
      wifiSel = nets[Number(el.dataset.wifi)];
      const pass = document.querySelector('#wifiPass');
      if (pass) pass.focus();
    });
  });
}

async function loadWifi(scan) {
  const box = document.querySelector('#wifiList');
  if (box) box.innerHTML = '<div class="wifi-item">正在扫描 Wi-Fi…</div>';
  try {
    const r = await api('/api/net/wifi' + (scan ? '?scan=1' : ''));
    renderWifi(r);
    try {
      const d = await api('/api/net/devices');
      const eth = (d.devices || []).find(x => x.type === 'ethernet');
      const wb = document.querySelector('#wiredState');
      if (wb) wb.textContent = eth ? (eth.state === 'connected' ? (eth.connection || '已连接') : '未连接') : '无有线网卡';
    } catch (e) {}
    const cur = (r.networks || []).find(n => n.active);
    const b = document.querySelector('#wifiSsid');
    if (b) b.textContent = cur ? cur.ssid : (r.wifi ? '未连接' : '无无线网卡');
  } catch (e) {
    if (box) box.innerHTML = '<div class="wifi-item">网络服务不可用</div>';
  }
}

async function joinWifi() {
  if (!wifiSel) { toast('先选一个 Wi-Fi'); return; }
  const passEl = document.querySelector('#wifiPass');
  const password = passEl ? passEl.value : '';
  toast('正在连接 ' + (wifiSel.ssid || ''));
  try {
    const r = await api('/api/net/wifi/connect', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ssid: wifiSel.ssid, password })
    });
    toast(r.ok ? '已连接 ' + wifiSel.ssid : ('连接失败：' + (r.error || '')));
    if (r.ok) setTimeout(() => loadWifi(false), 1200);
  } catch (e) { toast('连接失败'); }
}

document.addEventListener('click', e => {
  if (e.target.closest('#tbNet')) openNetworkSettings();
});
document.addEventListener('click', e => {
  if (e.target.closest('#btnWifiScan')) loadWifi(true);
  if (e.target.closest('#btnWifiJoin')) { closeControl(); openNetworkSettings(); }
  if (e.target.closest('#btnWiredUp')) {
    toast('正在连接有线网络…');
    api('/api/net/wired/up', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' })
      .then(r => { toast(r.ok ? '有线网络已连接' : ('失败：' + (r.error || ''))); setTimeout(() => loadWifi(false), 1500); })
      .catch(() => toast('连接失败'));
  }
});
