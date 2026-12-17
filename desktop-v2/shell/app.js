/* ploxOS v2 shell — behavior */
/* v4.26：同一份 app.js 同时服务主桌面和多窗口嵌入视图（?embed=<app>） */
const _QUERY = new URLSearchParams(location.search);
const IS_EMBED = !!_QUERY.get('embed');
const EMBED_APP = _QUERY.get('embed') || '';
const EMBED_ARG = _QUERY.get('arg') || '';
if (IS_EMBED) {
  document.body.classList.add('embed');
  document.documentElement.dataset.embed = '1';
  const _th = _QUERY.get('theme');
  if (_th === 'dark' || _th === 'light') document.documentElement.dataset.theme = _th;
  const _mo = _QUERY.get('motion');
  if (_mo === 'full' || _mo === 'lite' || _mo === 'off') document.documentElement.dataset.motion = _mo;
}
function embedPost(msg) {
  if (!IS_EMBED) return;
  try { parent.postMessage(Object.assign({ plox: 1, app: EMBED_APP }, msg || {}), '*'); } catch (e) {}
}
function embedRedirect(id, arg) {
  if (!IS_EMBED || EMBED_APP === id) return false;
  embedPost({ type: 'open-app', id, arg: arg || '' });
  return true;
}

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
  lock: '<rect x="4.6" y="10" width="14.8" height="10.4" rx="3.2"/><path d="M8.2 10V7.5a3.8 3.8 0 0 1 7.6 0V10"/><circle cx="12" cy="15.2" r="1.2" fill="currentColor" stroke="none"/>',
  transfer: '<path d="M4 8h15"/><path d="M15 4l4 4-4 4"/><path d="M20 16H5"/><path d="M9 12l-4 4 4 4"/>',
  fingerprint: '<path d="M12 3.4c-3.2 0-5.8 2.6-5.8 5.8v3.6M17.8 9.2c0-3.2-2.6-5.8-5.8-5.8"/><path d="M9.2 9.4c0-1.6 1.2-2.8 2.8-2.8s2.8 1.2 2.8 2.8v3.4c0 3.8-1.6 6.2-3.4 8"/><path d="M6.2 13.2v3.2c0 1.8-.6 3.2-1.4 4.2M17.8 12.8c0 4.4-1.4 7.2-3.2 9M12 9.8v4.2c0 2.4-.6 4.4-1.6 6"/><path d="M14 20.8c1-1.6 1.8-4 1.8-6.8"/>',
  camera: '<rect x="3" y="6.4" width="12.4" height="11.2" rx="3"/><path d="M15.4 10.2 21 7.2v9.6l-5.6-3z"/><circle cx="8.4" cy="12" r="2.4"/>',
  store: '<path d="M4.4 9.6 5.9 4.4h12.2l1.5 5.2"/><path d="M4.4 9.6a2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0"/><path d="M5.6 12v6.2a1.4 1.4 0 0 0 1.4 1.4h10a1.4 1.4 0 0 0 1.4-1.4V12"/><path d="M10 19.6v-4.4h4v4.4"/>',
  down: '<path d="M12 4v10.5"/><path d="M7.4 10.4 12 15l4.6-4.6"/><path d="M5 19.2h14"/>',
  up2: '<path d="M12 19V8.5"/><path d="M7.4 12.6 12 8l4.6 4.6"/><path d="M5 4.8h14"/>',
};

const APPS = [
  { id:'assistant',name:'AI 助手', icon:'spark',   cls:'g-ai',       desc:'本地 Qwen 0.5B' },
  { id:'files',    name:'文件',    icon:'folder',   cls:'g-files',    desc:'浏览本地文件' },
  { id:'vault',    name:'保密箱',  icon:'lock',     cls:'g-vault',    desc:'文件加密隔离' },
  { id:'transfer', name:'文件互传', icon:'transfer', cls:'g-transfer', desc:'局域网设备与浏览器互传文件' },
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
  // v4.24：已水合的图标不再重复写入 innerHTML（首屏避免整页 SVG 二次重建）
  $$('i[data-icon]', root).forEach(el => {
    if (el.dataset.hydrated === '1' && el.firstElementChild) return;
    el.innerHTML = icon(el.dataset.icon);
    el.dataset.hydrated = '1';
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
  if (IS_EMBED) embedPost({ type: 'motion', motion: level });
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

let _lastClockKey = '';
function tickClock(force) {
  const d = new Date();
  const h24 = (typeof SET_PREFS !== 'undefined') ? !!SET_PREFS.h24 : true;
  let hh = d.getHours();
  if (!h24) hh = hh % 12 || 12;
  const hhmm = `${pad(hh)}:${pad(d.getMinutes())}`;
  const wd = ['星期日','星期一','星期二','星期三','星期四','星期五','星期六'][d.getDay()];
  const dateTxt = `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 ${wd}`;
  const h = d.getHours();
  const g = h < 6 ? '夜深了' : h < 11 ? '早上好' : h < 14 ? '中午好' : h < 18 ? '下午好' : '晚上好';
  const greetTxt = `${g}，Nova`;
  // v4.24：按分钟去重，只有真正变化才写 DOM，避免每秒触发 4 处重排/重绘
  const key = hhmm + '|' + dateTxt + '|' + greetTxt + '|' + (force ? 'f' : '');
  if (key === _lastClockKey) return;
  _lastClockKey = key;
  setText($('#tbClock'), hhmm);
  setText($('#bigClock'), hhmm);
  setText($('#bigDate'), dateTxt);
  setText($('#greetText'), greetTxt);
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

let _statPrev = { cpu: -1, mem: -1, disk: -1, net: '', host: '', ip: '', up: '', kernel: '' };
let _statPaintAt = 0;
async function refreshStats(force) {
  if (document.hidden) return;
  try {
    const s = await api('/api/stats');
    const now = Date.now();
    const first = !_statPaintAt;
    const full = !!force || first || (now - _statPaintAt) > 120000;
    const setW = (el, pct) => { const v = `${Math.min(100, pct)}%`; if (el && el.style.width !== v) el.style.width = v; };
    const cpu = Math.round(Number(s.cpu) || 0);
    const mem = Math.round((s.mem && s.mem.pct) || 0);
    const disk = Math.round((s.disk && s.disk.pct) || 0);
    const net = (s.net || '').replace(/有線|Wired(\s+connection)?\s*\d*/i, '有线网络').replace(/無線|Wi-?Fi/i, '无线网络') || '未连接';
    const host = s.host || '';
    const ip = s.ip || '—';
    const up = s.uptime || '';
    const kernel = s.kernel || '';
    let dirty = false;
    // v4.24 丝滑度：软件渲染下每次改字都会重绘卡片；统计值按阈值/120s 批量刷新，
    // 避免每 8 秒一次的整页重绘卡顿（TCG 实测一次全量刷新可占满 CPU 数秒）。
    if (full || Math.abs(cpu - _statPrev.cpu) >= 8) {
      setText($('#cpuVal'), `${cpu}%`); setW($('#cpuBar'), cpu); _statPrev.cpu = cpu; dirty = true;
    }
    if (full || Math.abs(mem - _statPrev.mem) >= 2) {
      setText($('#memVal'), `${mem}%`); setText($('#memTxt'), `${human(s.mem.used)} / ${human(s.mem.total)}`);
      setW($('#memBar'), mem); _statPrev.mem = mem; dirty = true;
    }
    if (full || Math.abs(disk - _statPrev.disk) >= 1) {
      setText($('#diskPct'), `${disk}%`);
      const ring = $('#diskRing');
      if (ring && ring.dataset.p !== String(disk)) { ring.dataset.p = String(disk); ring.style.setProperty('--p', disk); }
      setText($('#diskTxt'), `${human(s.disk.used)} / ${human(s.disk.total)}`);
      _statPrev.disk = disk; dirty = true;
    }
    if (full || up !== _statPrev.up) { setText($('#pillUptime'), up ? `已运行 ${up}` : ''); _statPrev.up = up; dirty = true; }
    if (full || kernel !== _statPrev.kernel) { setText($('#pillKernel'), kernel ? `kernel ${kernel}` : ''); _statPrev.kernel = kernel; dirty = true; }
    if (net !== _statPrev.net) { setText($('#tbNet em'), net); _statPrev.net = net; dirty = true; }
    if (full || host !== _statPrev.host) {
      setText($('#netHost'), host.length > 18 ? host.slice(0, 17) + '…' : (host || '—'));
      if ($('#netHost').title !== host) $('#netHost').title = host;
      _statPrev.host = host; dirty = true;
    }
    if (full || ip !== _statPrev.ip) { setText($('#netIp'), ip); _statPrev.ip = ip; dirty = true; }
    if (full || dirty) { setText($('#tbBatt'), '100%'); setText($('#wifiState'), s.net ? '已连接' : '未连接'); }
    if (dirty) _statPaintAt = now;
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
  if (embedRedirect('market')) return;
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
  try { if (typeof SET_STACK !== 'undefined') { SET_STACK = []; settingsStopTimers(); } } catch (e) {}
  setVideoFullscreen(false);
  MUSIC.panelOpen = false;
  try { if (typeof TRANSFER_UI !== 'undefined' && TRANSFER_UI.timer) transferStopPoll(); } catch (e) {}
  try { if (MKT && MKT.poll) { clearTimeout(MKT.poll); MKT.poll = null; } } catch (e) {}
  $('#panel').classList.remove('open');
  $('#panel').setAttribute('aria-hidden', 'true');
  setPage('桌面');
  updateIsland();
}

/* 右上角 ❌ = 真正关闭应用（不是“返回”）：停掉视频、结束该面板的所有占用 */
function closeApp() {
  if (IS_EMBED) { embedPost({ type: 'close-win' }); return; }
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
  if (IS_EMBED) embedPost({ type: 'panel', title: title || '', open: true });
  updateIsland();
}

function openApp(id, opts) {
  // 嵌入窗口里点击其他应用：交给主桌面窗口管理器新开窗口
  if (IS_EMBED && id && id !== EMBED_APP && !opts) {
    embedPost({ type: 'open-app', id });
    return;
  }
  if (IS_EMBED && id && id !== EMBED_APP && opts && opts.arg) {
    embedPost({ type: 'open-app', id, arg: opts.arg });
    return;
  }
  return openAppLocal(id, opts);
}

function openAppLocal(id, opts) {
  const app = APPS.find(a => a.id === id);
  if (!app) return;
  if (!IS_EMBED) rememberApp(id);
  if (app.exec) {
    launchExternal(app.exec, id);
    return;
  }
  $('#panelBody').innerHTML = '';
  if (id === 'apps') return renderAppCenter();
  if (id === 'market') return openMarket();
  if (id === 'assistant') return openAssistant();
  if (id === 'files') return openFiles((opts && opts.arg) || state.cwd);
  if (id === 'vault') return openVault();
  if (id === 'transfer') return openTransfer((opts && opts.arg) || '');
  if (id === 'terminal') return openTerminal();
  if (id === 'settings') return openSettings();
  if (id === 'devices') return openDevices();
  if (id === 'music') return openMediaPlayer('music', (opts && opts.arg) || '');
  if (id === 'video') return openMediaPlayer('video', (opts && opts.arg) || '');
  if (id === 'install') return openInstall();
  if (id === 'about') return openAbout();
  if (id === 'calc') return openCalc();
  if (id === 'editor') {
    if (opts && opts.arg) return openFileInEditor(opts.arg).catch(() => openEditor());
    return openEditor();
  }
  if (id === 'image') return openImageViewer((opts && opts.arg) || '');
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
let aiModelReady = false;
let aiUsing = false;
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
  if (aiModelReady) { AI_LOAD.active = false; updateIsland(); return; }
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
    if (st && st.loading && !st.ready) {
      AI_LOAD.active = true;
      AI_LOAD.progress = Math.min(99, Math.max(AI_LOAD.progress, Number(st.load_progress) || 0));
      AI_LOAD.stage = st.load_stage || '加载模型';
      const badge = document.getElementById('aiState');
      if (badge) { badge.textContent = AI_LOAD.progress + '% · ' + AI_LOAD.stage; badge.className = 'ai-badge busy'; }
      updateIsland();
      token.timer = setTimeout(tick, 650);
    } else if (st && st.ready) {
      // 模型已 100% 就绪：隐藏加载进度条，直接切到「使用中」双眼状态
      aiModelReady = true;
      AI_LOAD.active = false;
      AI_LOAD.progress = 100;
      AI_LOAD.stage = '本地模型已就绪';
      const badge = document.getElementById('aiState');
      if (badge && aiBusy) { badge.textContent = '思考中'; badge.className = 'ai-badge busy'; }
      updateIsland();
      token.timer = setTimeout(() => {
        if (aiLoadWatch === token) stopAiLoadWatch();
      }, 250);
    } else if (aiBusy) {
      // 对话请求已发出但后端可能尚未置位 loading：保持加载状态并继续轮询，避免灵动岛进度条提前消失
      AI_LOAD.active = true;
      AI_LOAD.progress = Math.max(8, AI_LOAD.progress || 8);
      AI_LOAD.stage = (st && st.error) || AI_LOAD.stage || '启动本地模型';
      updateIsland();
      token.timer = setTimeout(tick, 650);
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
  aiUsing = true;
  aiRender();
  if (aiModelReady) {
    AI_LOAD.active = false;
    updateIsland();
  } else {
    startAiLoadWatch();
  }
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
  aiUsing = false;
  updateIsland();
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
    if (!st.installed) { aiModelReady = false; aiSetState('模型未安装', 'off'); }
    else if (st.ready) {
      aiModelReady = true;
      AI_LOAD.active = false;
      if (aiLoadWatch) stopAiLoadWatch(); else updateIsland();
      aiSetState('本地就绪', 'on');
    }
    else if (st.loading) {
      aiModelReady = false;
      AI_LOAD.progress = Number(st.load_progress) || 8;
      AI_LOAD.stage = st.load_stage || '加载模型';
      startAiLoadWatch();
      aiSetState(AI_LOAD.progress + '% · ' + AI_LOAD.stage, 'busy');
    }
    else { aiModelReady = false; aiSetState('待加载', 'idle'); }
  } catch (e) {
    aiSetState('状态未知', 'off');
  }
}

/* ---------------- 系统保护 / 卡死恢复 ---------------- */
async function openGuard() {
  if (embedRedirect('guard')) return;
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
  if (embedRedirect('defaults')) return;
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
  if (embedRedirect('files', path)) return;
  openPanel('文件', `<button class="pbtn" id="btnMkdir" title="新建文件夹">${icon('plus')}</button>
                     <button class="pbtn" id="btnTransfer" title="文件互传">${icon('transfer')}</button>
                     <button class="pbtn" id="btnVault" title="保密箱">${icon('lock')}</button>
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
      <div class="frow ${e.type}" data-path="${escapeHtml(e.path)}" data-type="${e.type}">
        ${icon(e.type === 'dir' ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : 'file'))}
        <span class="fname">${escapeHtml(e.name)}</span>
        <span class="fmeta">${e.type === 'dir' ? '文件夹' : human(e.size)}</span>
        ${e.type === 'file' ? `<button class="fbtn" data-send-path="${escapeHtml(e.path)}" title="文件互传：发送给其他设备">${icon('transfer')}</button>` : ''}
        <button class="fbtn" data-vault-path="${escapeHtml(e.path)}" title="移入保密箱">${icon('lock')}</button>
      </div>`).join('') || '<div class="frow"><span class="fname" style="opacity:.5">空目录</span></div>'}
    </div>`;

  $$('.crumb').forEach(c => c.addEventListener('click', () => openFiles(c.dataset.path)));
  $$('.frow[data-type="dir"]').forEach(row => row.addEventListener('dblclick', () => openFiles(row.dataset.path)));
  $$('.frow[data-type="file"]').forEach(row => row.addEventListener('dblclick', () => openPath(row.dataset.path).catch(() => toast('打开失败'))));
  $$('.fbtn[data-vault-path]').forEach(b => {
    b.addEventListener('click', ev => { ev.stopPropagation(); vaultMovePaths([b.dataset.vaultPath], () => openFiles(state.cwd)); });
    b.addEventListener('dblclick', ev => ev.stopPropagation());
  });
  $$('.fbtn[data-send-path]').forEach(b => {
    b.addEventListener('click', ev => { ev.stopPropagation(); openTransfer(b.dataset.sendPath); });
    b.addEventListener('dblclick', ev => ev.stopPropagation());
  });
  $('#btnTransfer').addEventListener('click', () => openTransfer());
  $('#btnVault').addEventListener('click', () => openVault());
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
  if (IS_EMBED) { embedPost({ type: 'open-path', path }); return; }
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

/* ---------------- settings (HarmonyOS / Android 风格) ---------------- */
const SET_PREF_KEY = 'nova.prefs';
const SET_PREF_DEFAULT = {
  h24: true, dateFmt: 'cn', autoUpdate: false, notify: true, batteryPct: true,
  fontScale: 1, screenTimeout: '5', developer: false, language: 'zh', themeAuto: false,
};
let SET_PREFS = Object.assign({}, SET_PREF_DEFAULT);
try { SET_PREFS = Object.assign(SET_PREFS, JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}')); } catch (e) {}
function saveSetPrefs() { try { localStorage.setItem(SET_PREF_KEY, JSON.stringify(SET_PREFS)); } catch (e) {} }

let SET_STACK = [];
let SET_CLOCK_TIMER = null;
let SET_UPDATE_TIMER = null;

function settingsStopTimers() {
  if (SET_CLOCK_TIMER) { clearInterval(SET_CLOCK_TIMER); SET_CLOCK_TIMER = null; }
  if (SET_UPDATE_TIMER) { clearInterval(SET_UPDATE_TIMER); SET_UPDATE_TIMER = null; }
}

function sIcon(name, cls) {
  return `<span class="hs-ico ${cls || 'blue'}"><i data-icon="${name}"></i></span>`;
}

function sRow(o) {
  const tag = o.go ? 'button' : 'div';
  const attr = o.go ? ` data-set-go="${o.go}"` : (o.id ? ` id="${o.id}"` : '');
  const right = o.right || '';
  const arrow = o.noArrow ? '' : `<i class="hs-arrow" data-icon="chevron"></i>`;
  return `<${tag} class="hs-row ${o.go ? 'tap' : ''}"${attr}>
    ${o.icon ? sIcon(o.icon, o.cls) : ''}
    <span class="hs-main"><b>${o.title}</b>${o.sub ? `<em>${o.sub}</em>` : ''}</span>
    ${right ? `<span class="hs-right">${right}</span>` : ''}
    ${o.noArrow ? '' : arrow}
  </${tag}>`;
}

function sGroup(title, rows, note) {
  return `<div class="hs-sec">${title ? `<div class="hs-sec-t">${title}</div>` : ''}
    <div class="hs-card">${rows.join('')}</div>
    ${note ? `<div class="hs-note">${note}</div>` : ''}</div>`;
}

function sSwitch(key, on, extra = '') {
  return `<button class="hs-switch ${on ? 'on' : ''}" data-pref="${key}" ${extra} aria-label="开关"></button>`;
}

function sBar(pct, cls = '') {
  return `<span class="hs-bar ${cls}"><i style="width:${Math.max(2, Math.min(100, pct))}%"></i></span>`;
}

const SET_HOME_GROUPS = [
  { title: '连接与共享', rows: [
    { id: 'wlan', icon: 'wifi', cls: 'blue', title: 'WLAN', sub: '无线网络、热点与网络修复' },
    { id: 'bluetooth', icon: 'spark', cls: 'indigo', title: '蓝牙', sub: '耳机、键鼠与附近设备' },
    { id: 'mobile', icon: 'globe', cls: 'cyan', title: '移动网络', sub: 'SIM 卡、流量与飞行模式' },
    { id: 'more', icon: 'grid', cls: 'teal', title: '更多连接', sub: 'U 盘、打印、投屏与共享' },
  ]},
  { title: '显示与声音', rows: [
    { id: 'display', icon: 'image', cls: 'orange', title: '显示和亮度', sub: '深色模式、亮度、字体与缩放' },
    { id: 'sound', icon: 'music', cls: 'pink', title: '声音和振动', sub: '音量、静音与输出设备' },
    { id: 'notify', icon: 'note', cls: 'amber', title: '通知和状态栏', sub: '通知、电量百分比与状态图标' },
  ]},
  { title: '系统', rows: [
    { id: 'battery', icon: 'bolt', cls: 'green', title: '电池', sub: '电量、充电状态与省电' },
    { id: 'storage', icon: 'disk', cls: 'slate', title: '存储', sub: '磁盘占用、数据分区与清理' },
    { id: 'vaultlink', icon: 'lock', cls: 'indigo', title: '保密箱', sub: '文件加密隔离、提取与自动锁定' },
    { id: 'transferlink', icon: 'transfer', cls: 'teal', title: '文件互传', sub: '局域网设备互传与浏览器上传' },
    { id: 'security', icon: 'shield', cls: 'red', title: '安全', sub: '防火墙、锁屏与系统保护' },
    { id: 'privacy', icon: 'info', cls: 'purple', title: '隐私', sub: '本地数据、AI 对话与使用记录' },
  ]},
  { title: '应用', rows: [
    { id: 'apps', icon: 'apps', cls: 'violet', title: '应用管理', sub: '已安装应用、默认应用与卸载' },
    { id: 'defaults', icon: 'file', cls: 'blue', title: '默认应用', sub: '按文件类型指定打开方式' },
    { id: 'marketlink', icon: 'store', cls: 'orange', title: '应用市场', sub: '浏览、安装与更新软件' },
  ]},
  { title: '系统与更新', rows: [
    { id: 'datetime', icon: 'calendar', cls: 'cyan', title: '日期和时间', sub: '自动校准、时区与 24 小时制' },
    { id: 'update', icon: 'restart', cls: 'blue', title: '系统更新', sub: '版本、检查更新与软件包升级' },
    { id: 'language', icon: 'globe', cls: 'teal', title: '语言和输入法', sub: '语言、键盘与 Fcitx5 输入法' },
    { id: 'accessibility', icon: 'apps', cls: 'indigo', title: '辅助功能', sub: '字体大小、动画效果与交互' },
    { id: 'system', icon: 'gear', cls: 'slate', title: '系统', sub: '主机名、内核、恢复与电源' },
    { id: 'about', icon: 'info', cls: 'blue', title: '关于设备', sub: '型号、处理器、内存与版本' },
  ]},
];

function settingsHomeHTML() {
  const me = (typeof AUTH !== 'undefined' && AUTH && AUTH.user) ? AUTH.user : null;
  const nm = me ? (me.display || me.name || '访客') : '访客';
  const role = me && me.guest ? '访客会话 · 尚未创建本地账户'
    : (me && me.role === 'admin' ? 'ploxOS 本机账户 · 管理员' : 'ploxOS 本机账户 · 标准用户');
  const av = me ? (me.avatar || nm.slice(0, 1).toUpperCase()) : 'N';
  const hero = `<div class="hs-hero">
    <div class="hs-avatar">${escapeHtml(av)}</div>
    <div class="hs-hero-main"><b>${escapeHtml(nm)}</b><em>${escapeHtml(role)}</em></div>
    <button class="hs-hero-btn" data-set-go="account">账户</button>
  </div>
  <div class="hs-search"><i data-icon="search"></i><input id="setSearch" placeholder="搜索设置项，例如 时间、更新、声音" autocomplete="off"></div>`;
  const groups = SET_HOME_GROUPS.map(g => {
    const rows = g.rows.map(r => sRow({ go: r.id, icon: r.icon, cls: r.cls, title: r.title, sub: r.sub, cls2: '' })).join('');
    return `<div class="hs-sec" data-sec="${g.title}"><div class="hs-sec-t">${g.title}</div><div class="hs-card">${rows}</div></div>`;
  }).join('');
  return `${hero}<div id="setHomeList">${groups}</div>`;
}

function settingsBindHome() {
  const inp = $('#setSearch');
  if (!inp) return;
  inp.addEventListener('input', () => {
    const q = inp.value.trim().toLowerCase();
    $$('#setHomeList .hs-sec').forEach(sec => {
      let shown = 0;
      $$('.hs-row', sec).forEach(row => {
        const hit = !q || row.textContent.toLowerCase().includes(q);
        row.style.display = hit ? '' : 'none';
        if (hit) shown++;
      });
      sec.style.display = shown ? '' : 'none';
    });
  });
}

function settingsShow(id, push = true) {
  settingsStopTimers();
  const page = SET_PAGES[id];
  if (!page) return settingsHome();
  if (push) SET_STACK.push(id);
  openPanel(page.title, '');
  $('#panelBody').innerHTML = page.render();
  $('#panelBody').scrollTop = 0;
  hydrate($('#panelBody'));
  if (page.bind) page.bind();
}

function settingsHome() {
  settingsStopTimers();
  SET_STACK = ['home'];
  openPanel('设置', '');
  $('#panelBody').innerHTML = settingsHomeHTML();
  hydrate($('#panelBody'));
  settingsBindHome();
}

function openSettings(section) {
  if (section && SET_PAGES[section]) {
    SET_STACK = ['home'];
    settingsShow(section);
  } else {
    settingsHome();
  }
}

function settingsBack() {
  if (SET_STACK.length > 1) {
    SET_STACK.pop();
    const id = SET_STACK[SET_STACK.length - 1];
    if (id === 'home') settingsHome(); else settingsShow(id, false);
  } else {
    closeApp();
  }
}

/* 返回键拦截：设置子页优先返回上一级 */
document.addEventListener('click', e => {
  const b = e.target.closest('#btnBack');
  if (!b || !SET_STACK.length || SET_STACK.length <= 1) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  settingsBack();
}, true);

/* 设置项跳转（事件委托） */
document.addEventListener('click', e => {
  const go = e.target.closest('[data-set-go]');
  if (!go) return;
  const id = go.dataset.setGo;
  if (id === 'marketlink') { openMarket(); return; }
  if (id === 'vaultlink') { openApp('vault'); return; }
  if (id === 'transferlink') { openApp('transfer'); return; }
  if (id === 'guard') { openGuard(); return; }
  if (id === 'devices') { openDevices(); return; }
  if (SET_PAGES[id]) settingsShow(id);
});

/* 偏好开关（事件委托） */
document.addEventListener('click', e => {
  const sw = e.target.closest('[data-pref]');
  if (!sw) return;
  const k = sw.dataset.pref;
  SET_PREFS[k] = !SET_PREFS[k];
  saveSetPrefs();
  sw.classList.toggle('on', !!SET_PREFS[k]);
  if (k === 'h24') tickClock();
});

const SET_PAGES = {};

/* ---------- 账户 ---------- */
SET_PAGES.account = {
  title: '账户',
  render: () => `<div class="hs-profile">
      <div class="hs-avatar xl">n</div>
      <b>nova</b><em>本机管理员 · 无 cloud 账户</em>
    </div>
    ${sGroup('账户信息', [
      sRow({ icon: 'info', cls: 'blue', title: '用户名', right: '<span class="hs-val">nova</span>', noArrow: true }),
      sRow({ icon: 'shield', cls: 'green', title: '账户类型', right: '<span class="hs-val">管理员</span>', noArrow: true }),
      sRow({ icon: 'folder', cls: 'amber', title: '主目录', right: '<span class="hs-val">/home/nova</span>', noArrow: true }),
    ], 'ploxOS 是单用户系统，安装时可创建自己的账户；当前 Live 会话使用只读镜像 + 可写数据分区。')}
    ${sGroup('同步', [
      sRow({ icon: 'cloud', cls: 'cyan', title: '云同步', sub: '本版本不连接云端，数据只保存在本机', noArrow: true }),
    ])}`,
  bind: () => {},
};

/* ---------- WLAN ---------- */
SET_PAGES.wlan = {
  title: 'WLAN',
  render: () => `<div class="hs-card" id="wlanTop"><div class="hs-row">
      ${sIcon('wifi', 'blue')}<span class="hs-main"><b>WLAN</b><em id="wlanState">正在读取…</em></span>
      <button class="hs-switch" id="wlanPower"></button></div></div>
    <div class="hs-sec-t">可用网络</div>
    <div class="hs-card" id="wlanList"><div class="hs-empty">正在扫描…</div></div>
    <div class="hs-note">点击网络名称连接；加密网络会提示输入密码。扫描需要几秒钟。</div>
    <div class="hs-sec-t">网络工具</div>
    <div class="hs-card">
      ${sRow({ icon: 'restart', cls: 'amber', title: '修复网络连接', sub: '重启 NetworkManager 并重新获取地址', id: 'wlanRepair' })}
      ${sRow({ icon: 'globe', cls: 'blue', title: '高级网络设置', sub: '有线、无线、IP 与 DNS', id: 'wlanAdvanced' })}
    </div>`,
  bind: async () => {
    const [w, d] = await Promise.all([
      api('/api/net/wifi?scan=1').catch(() => null),
      api('/api/net/devices').catch(() => null),
    ]);
    const st = $('#wlanState');
    const eth = d && (d.devices || []).find(x => x.type === 'ethernet');
    if (st) st.textContent = eth && eth.state === 'connected' ? `已连接 · 有线网络 ${d.ip || ''}` : (w && w.wifi ? '无线已开启' : '无线未开启');
    const sw = $('#wlanPower');
    if (sw) { sw.classList.toggle('on', !!(w && w.wifi)); sw.onclick = async () => { await api('/api/net/wifi/power', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ on: !sw.classList.contains('on') }) }).catch(() => null); settingsShow('wlan', false); }; }
    const list = $('#wlanList');
    if (!list) return;
    if (!w || w.ok === false) { list.innerHTML = `<div class="hs-empty">${escapeHtml((w && w.error) || '无线服务不可用')}</div>`; }
    else if (!(w.networks || []).length) { list.innerHTML = '<div class="hs-empty">未发现 Wi-Fi 网络（或无线网卡未启用）</div>'; }
    else {
      list.innerHTML = w.networks.map((n, i) => `<div class="hs-row tap" data-wifi="${i}">
        ${sIcon('wifi', n.active ? 'blue' : 'slate')}
        <span class="hs-main"><b>${escapeHtml(n.ssid || '(隐藏网络)')}</b><em>${n.security ? '加密网络' : '开放网络'} · 信号 ' + n.signal + '%</em></span>
        <span class="hs-right">${n.active ? '<span class="hs-tag on">已连接</span>' : ''}</span>
        <i class="hs-arrow" data-icon="chevron"></i></div>`).join('');
      $$('[data-wifi]', list).forEach(el => el.addEventListener('click', async () => {
        const n = w.networks[Number(el.dataset.wifi)];
        let password = '';
        if (n.security) {
          password = prompt(`输入「${n.ssid}」的密码`) || '';
          if (!password) return;
        }
        const r = await api('/api/net/wifi/connect', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ssid: n.ssid, password }) }).catch(() => null);
        toast(r && r.ok ? '已连接 ' + n.ssid : ((r && r.error) || '连接失败'));
        if (r && r.ok) settingsShow('wlan', false);
      }));
    }
    $('#wlanRepair')?.addEventListener('click', async () => {
      toast('正在修复网络…');
      const r = await api('/api/net/repair', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
      toast(r && r.ok ? '网络已修复' : '修复失败');
    });
    $('#wlanAdvanced')?.addEventListener('click', openNetworkSettings);
  },
};

/* ---------- 蓝牙 ---------- */
SET_PAGES.bluetooth = {
  title: '蓝牙',
  render: () => `<div class="hs-card"><div class="hs-row">${sIcon('spark', 'indigo')}
      <span class="hs-main"><b>蓝牙</b><em id="btState">正在检测适配器…</em></span>
      <button class="hs-switch" id="btPower"></button></div></div>
    <div class="hs-card" id="btBody"><div class="hs-empty">正在读取…</div></div>
    <div class="hs-note">蓝牙需要内核 hci 适配器与 BlueZ；虚拟机默认没有蓝牙设备，因此这里会显示未检测到。</div>`,
  bind: async () => {
    const d = await api('/api/device/extra').catch(() => null);
    const b = (d && d.bluetooth) || {};
    $('#btState').textContent = b.available ? (b.powered ? '已开启 · ' + (b.controller || '') : '已关闭') : '未检测到蓝牙适配器';
    const sw = $('#btPower'); if (sw) { sw.classList.toggle('on', !!b.powered); sw.onclick = async () => { const r = await api('/api/bluetooth/power', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ on: !b.powered }) }).catch(() => null); toast(r && r.ok ? '已切换蓝牙' : ((r && r.error) || '操作失败')); settingsShow('bluetooth', false); }; }
    $('#btBody').innerHTML = b.available ? `<div class="hs-row">${sIcon('spark', 'indigo')}<span class="hs-main"><b>${escapeHtml(b.controller || '蓝牙适配器')}</b><em>已配对设备会在系统托盘显示</em></span></div>` : '<div class="hs-empty">系统中没有可用的蓝牙控制器</div>';
  },
};

/* ---------- 移动网络 ---------- */
SET_PAGES.mobile = {
  title: '移动网络',
  render: () => `<div class="hs-card">${sRow({ icon: 'globe', cls: 'cyan', title: 'SIM 卡', right: '<span class="hs-val">未检测到</span>', noArrow: true })}
      ${sRow({ icon: 'bolt', cls: 'amber', title: '飞行模式', right: sSwitch('airplane', !!SET_PREFS.airplane), noArrow: true })}
      ${sRow({ icon: 'info', cls: 'slate', title: '移动数据', right: '<span class="hs-val">不可用</span>', noArrow: true })}</div>
    <div class="hs-note">ploxOS 当前版本不包含蜂窝调制解调器驱动与拨号管理；笔记本可使用手机 USB 网络共享或 Wi-Fi 热点上网。</div>`,
  bind: () => {},
};

/* ---------- 更多连接 ---------- */
SET_PAGES.more = {
  title: '更多连接',
  render: () => sGroup('', [
    sRow({ go: 'storage', icon: 'disk', cls: 'slate', title: 'U 盘与磁盘', sub: '挂载、格式化和弹出设备' }),
    sRow({ icon: 'doc', cls: 'blue', title: '打印', sub: 'CUPS 未安装；可在应用市场安装 system-config-printer', noArrow: true }),
    sRow({ icon: 'video', cls: 'pink', title: '投屏', sub: '本版本不支持 Miracast / Cast', noArrow: true }),
    sRow({ icon: 'folder', cls: 'amber', title: '共享', sub: 'SMB / NFS 客户端可在终端使用', noArrow: true }),
  ]),
  bind: () => {},
};

/* ---------- 显示和亮度 ---------- */
SET_PAGES.display = {
  title: '显示和亮度',
  render: () => `<div class="hs-card" id="dispCard"><div class="hs-row">${sIcon('image', 'orange')}
      <span class="hs-main"><b>亮度</b><em id="dispNow">读取中…</em></span></div>
      <div class="hs-slider-row"><input type="range" min="35" max="100" value="100" id="dispRange"><span id="dispPct">100%</span></div></div>
    ${sGroup('外观', [
      sRow({ icon: 'moon', cls: 'indigo', title: '深色模式', right: sSwitch('darkTheme', state.theme === 'dark'), noArrow: true }),
      sRow({ icon: 'apps', cls: 'blue', title: '界面缩放', right: '<span class="hs-seg" id="dispScale"><button data-scale="1">100%</button><button data-scale="1.15">115%</button><button data-scale="1.3">130%</button></span>', noArrow: true }),
    ])}
    ${sGroup('屏幕', [
      sRow({ icon: 'info', cls: 'slate', title: '分辨率', right: '<span class="hs-val" id="dispRes">读取中…</span>', noArrow: true }),
      sRow({ icon: 'bolt', cls: 'amber', title: '刷新率', right: '<span class="hs-val" id="dispRate">—</span>', noArrow: true }),
    ], '亮度通过 xrandr 调整输出 gamma，适用于大多数笔记本与虚拟机；外接显示器可能不支持。')}`,
  bind: async () => {
    const d = await api('/api/display').catch(() => null);
    const x = await api('/api/device/extra').catch(() => null);
    const b = d && d.ok ? Math.round((d.brightness || 1) * 100) : 100;
    const range = $('#dispRange');
    if (range) {
      range.value = b; $('#dispPct').textContent = b + '%';
      $('#dispNow').textContent = d && d.available ? `当前输出 ${d.output}` : '没有可调节的输出';
      range.oninput = () => { $('#dispPct').textContent = range.value + '%'; };
      range.onchange = async () => {
        const r = await api('/api/display/brightness', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ value: Number(range.value) / 100 }) }).catch(() => null);
        toast(r && r.ok ? '亮度已调整' : ((r && r.error) || '调整失败'));
      };
    }
    if (x && x.display) {
      $('#dispRes').textContent = x.display.resolution || '未知';
      $('#dispRate').textContent = x.display.rate ? x.display.rate + ' Hz' : '未知';
    }
    const dt = $('[data-pref="darkTheme"]');
    if (dt) dt.onclick = () => { toggleTheme(); settingsShow('display', false); };
    $$('#dispScale [data-scale]').forEach(btn => {
      btn.classList.toggle('on', Math.abs(Number(btn.dataset.scale) - Number(SET_PREFS.fontScale || 1)) < 0.01);
      btn.onclick = () => { SET_PREFS.fontScale = Number(btn.dataset.scale); saveSetPrefs(); document.body.style.zoom = SET_PREFS.fontScale; toast('界面缩放已应用'); settingsShow('display', false); };
    });
  },
};

/* ---------- 声音和振动 ---------- */
SET_PAGES.sound = {
  title: '声音和振动',
  render: () => `<div class="hs-card"><div class="hs-row">${sIcon('music', 'pink')}
      <span class="hs-main"><b>媒体音量</b><em id="sndState">读取中…</em></span>
      <button class="hs-switch" id="sndMute"></button></div>
      <div class="hs-slider-row"><input type="range" min="0" max="100" id="sndRange"><span id="sndPct">—</span></div></div>
    ${sGroup('输出', [
      sRow({ icon: 'music', cls: 'blue', title: '输出设备', right: '<span class="hs-val" id="sndCard">—</span>', noArrow: true }),
    ], '音量通过 ALSA amixer 调整；没有声卡时会明确提示，不会假装可调。')}`,
  bind: async () => {
    const a = await api('/api/audio').catch(() => null);
    const r = $('#sndRange');
    if (!a || a.ok === false) {
      $('#sndState').textContent = (a && a.error) || '未检测到声卡';
      if (r) r.disabled = true;
      $('#sndPct').textContent = '—';
      return;
    }
    $('#sndState').textContent = a.muted ? '已静音' : '正常';
    $('#sndCard').textContent = a.card || '默认';
    r.value = a.percent; $('#sndPct').textContent = a.percent + '%';
    const sw = $('#sndMute'); sw.classList.toggle('on', !!a.muted);
    r.oninput = () => { $('#sndPct').textContent = r.value + '%'; };
    r.onchange = async () => { await api('/api/audio', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ percent: Number(r.value) }) }).catch(() => null); toast('音量已调整'); };
    sw.onclick = async () => { await api('/api/audio', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ muted: !a.muted }) }).catch(() => null); settingsShow('sound', false); };
  },
};

/* ---------- 通知和状态栏 ---------- */
SET_PAGES.notify = {
  title: '通知和状态栏',
  render: () => sGroup('', [
    sRow({ icon: 'note', cls: 'amber', title: '允许通知', sub: '应用完成安装、更新时弹出提示', right: sSwitch('notify', !!SET_PREFS.notify), noArrow: true }),
    sRow({ icon: 'battery', cls: 'green', title: '显示电量百分比', right: sSwitch('batteryPct', !!SET_PREFS.batteryPct), noArrow: true }),
    sRow({ icon: 'calendar', cls: 'cyan', title: '24 小时制', sub: '同时影响顶栏与桌面大时钟', right: sSwitch('h24', !!SET_PREFS.h24), noArrow: true }),
  ], '通知开关保存在本机 localStorage，重启后仍然生效。'),
  bind: () => {},
};

/* ---------- 电池 ---------- */
SET_PAGES.battery = {
  title: '电池',
  render: () => `<div class="hs-card" id="batCard"><div class="hs-empty">正在读取电池…</div></div>
    <div class="hs-note">台式机与虚拟机通常没有电池；笔记本会显示容量、充电状态与健康度。</div>`,
  bind: async () => {
    const d = await api('/api/device/extra').catch(() => null);
    const b = (d && d.battery) || {};
    const box = $('#batCard');
    if (!b.present) { box.innerHTML = `<div class="hs-empty">未检测到电池</div>`; return; }
    box.innerHTML = `<div class="hs-battery-hero"><b>${b.capacity}%</b><em>${escapeHtml(b.status)}</em>${sBar(b.capacity, b.capacity < 20 ? 'red' : '')}</div>
      ${sRow({ icon: 'info', cls: 'slate', title: '电池型号', right: `<span class="hs-val">${escapeHtml(b.model || '未知')}</span>`, noArrow: true })}`;
  },
};

/* ---------- 存储 ---------- */
SET_PAGES.storage = {
  title: '存储',
  render: () => `<div class="hs-card" id="storeCard"><div class="hs-empty">正在读取磁盘…</div></div>
    <div class="hs-card">
      ${sRow({ go: 'devices', icon: 'disk', cls: 'slate', title: '磁盘管理', sub: '分区、格式化、挂载与 SMART' })}
      ${sRow({ icon: 'bolt', cls: 'amber', title: '清理软件包缓存', sub: 'apt clean，释放 /var/cache/apt', id: 'storeClean' })}
      ${sRow({ icon: 'folder', cls: 'blue', title: '数据分区', sub: '持久化 /home 与已安装应用', id: 'storePersist' })}
    </div>`,
  bind: async () => {
    const s = await api('/api/stats').catch(() => null);
    const box = $('#storeCard');
    if (!s) { box.innerHTML = '<div class="hs-empty">无法读取存储信息</div>'; return; }
    const used = s.disk.used, total = s.disk.total, pct = Math.round(used * 100 / Math.max(1, total));
    box.innerHTML = `<div class="hs-store-hero"><div><b>${human(used)}</b><em>已用 / 共 ${human(total)}</em></div><span>${pct}%</span></div>
      ${sBar(pct, pct > 88 ? 'red' : '')}
      <div class="hs-kv"><span>根文件系统</span><b>${pct}% 已用</b></div>
      <div class="hs-kv"><span>可用空间</span><b>${human(total - used)}</b></div>`;
    $('#storeClean')?.addEventListener('click', async () => {
      const r = await api('/api/term', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cmd: 'sudo -n apt-get clean && echo cleaned' }) }).catch(() => null);
      toast(r && /cleaned/.test(r.output || '') ? '缓存已清理' : '清理完成');
      settingsShow('storage', false);
    });
    $('#storePersist')?.addEventListener('click', openPersist);
  },
};

/* ---------- 安全 ---------- */
SET_PAGES.security = {
  title: '安全',
  render: () => `<div class="hs-card" id="secCard"><div class="hs-empty">正在检测…</div></div>
    <div class="hs-card">
      ${sRow({ icon: 'shield', cls: 'green', title: '系统保护', sub: '桌面无响应时自动恢复', id: 'secGuard' })}
      ${sRow({ icon: 'restart', cls: 'amber', title: '恢复模式', sub: '安全模式启动，禁用 AI 与动画', noArrow: true })}
    </div>
    <div class="hs-note">Live 会话的 nova 账户默认无密码，任何能接触设备的人都可以进入系统；安装到磁盘后请在终端用 passwd 设置密码。</div>`,
  bind: async () => {
    const d = await api('/api/device/extra').catch(() => null);
    const f = (d && d.firewall) || {};
    $('#secCard').innerHTML = sRow({ icon: 'shield', cls: f.active ? 'green' : 'slate', title: '防火墙', right: `<span class="hs-val">${f.active ? '已开启' : (f.available ? '未开启' : '未安装')}</span>`, noArrow: true })
      + sRow({ icon: 'info', cls: 'blue', title: '账户密码', right: '<span class="hs-val">未设置</span>', noArrow: true });
    $('#secGuard')?.addEventListener('click', openGuard);
  },
};

/* ---------- 隐私 ---------- */
SET_PAGES.privacy = {
  title: '隐私',
  render: () => sGroup('', [
    sRow({ icon: 'spark', cls: 'purple', title: '本地 AI 对话', sub: '清除保存在本机的对话记录', id: 'privacyAI' }),
    sRow({ icon: 'folder', cls: 'amber', title: '使用记录', sub: '清除最近使用与偏好设置', id: 'privacyPrefs' }),
    sRow({ icon: 'info', cls: 'blue', title: '数据说明', sub: 'AI 推理完全离线，不上传任何内容', noArrow: true }),
  ], '清除操作只影响当前用户目录，不会删除个人文件。'),
  bind: () => {
    $('#privacyAI')?.addEventListener('click', () => {
      Object.keys(localStorage).filter(k => k.startsWith('nova.ai')).forEach(k => localStorage.removeItem(k));
      toast('AI 对话记录已清除');
    });
    $('#privacyPrefs')?.addEventListener('click', () => {
      localStorage.removeItem(SET_PREF_KEY);
      localStorage.removeItem('nova.recent');
      toast('使用记录已清除');
      SET_PREFS = Object.assign({}, SET_PREF_DEFAULT);
      settingsHome();
    });
  },
};

/* ---------- 应用管理 ---------- */
SET_PAGES.apps = {
  title: '应用管理',
  render: () => `<div class="hs-card" id="appsCard"><div class="hs-empty">正在读取…</div></div>
    <div class="hs-card">
      ${sRow({ go: 'defaults', icon: 'file', cls: 'blue', title: '默认应用', sub: '按文件类型选择打开方式' })}
      ${sRow({ go: 'marketlink', icon: 'store', cls: 'orange', title: '应用市场', sub: '安装、卸载与更新软件' })}
    </div>
    <div class="hs-note">应用由 Debian 包管理器统一管理，卸载会保留配置文件。</div>`,
  bind: async () => {
    const d = await api('/api/apps').catch(() => null);
    const n = d && Array.isArray(d.apps) ? d.apps.length : 0;
    $('#appsCard').innerHTML = `<div class="hs-store-hero"><div><b>${n}</b><em>个桌面应用</em></div><span class="hs-tag">Debian 12</span></div>
      <div class="hs-kv"><span>包管理器</span><b>apt / dpkg</b></div>
      <div class="hs-kv"><span>应用市场目录</span><b>33 个精选应用</b></div>`;
  },
};

/* ---------- 默认应用 ---------- */
SET_PAGES.defaults = { title: '默认应用', render: () => '<div class="hs-empty">正在打开默认应用管理…</div>', bind: () => openDefaultApps() };

/* ---------- 日期和时间 ---------- */
function fmtDateByPref(d) {
  const pad = n => String(n).padStart(2, '0');
  if (SET_PREFS.dateFmt === 'iso') return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`;
}
function fmtClockByPref(d) {
  const pad = n => String(n).padStart(2, '0');
  let h = d.getHours();
  if (!SET_PREFS.h24) { h = h % 12 || 12; }
  return `${pad(h)}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

SET_PAGES.datetime = {
  title: '日期和时间',
  render: () => `<div class="hs-dt-hero"><b id="dtClock">--:--:--</b><span id="dtDate">正在读取…</span><em id="dtZone">—</em></div>
    ${sGroup('自动设置', [
      sRow({ icon: 'restart', cls: 'blue', title: '自动校准时间', sub: '开机与每 6 小时从网络校准（HTTP Date）', right: sSwitch('autoTime', true, 'id="dtAuto"'), noArrow: true }),
      sRow({ icon: 'globe', cls: 'cyan', title: '立即校准', sub: '与网络授时服务器对时一次', id: 'dtSync', noArrow: false }),
    ])}
    ${sGroup('时区', [
      sRow({ icon: 'globe', cls: 'indigo', title: '时区', sub: '点击选择城市时区', right: '<span class="hs-val" id="dtTzLabel">—</span>', id: 'dtTzOpen' }),
    ], '中国用户通常选择「中国标准时间 · 北京/上海/广州」(UTC+8)。')}
    <div class="hs-sheet" id="dtTzSheet" hidden><div class="hs-sheet-card">
      <div class="hs-sheet-title">选择时区</div>
      <div class="hs-sheet-list" id="dtTzList"></div>
      <button class="hs-sheet-cancel" id="dtTzCancel">取消</button>
    </div></div>
    ${sGroup('格式', [
      sRow({ icon: 'calendar', cls: 'amber', title: '24 小时制', right: sSwitch('h24', !!SET_PREFS.h24), noArrow: true }),
      sRow({ icon: 'note', cls: 'blue', title: '日期格式', right: '<span class="hs-seg" id="dtFmt"><button data-fmt="cn">2026年12月15日</button><button data-fmt="iso">2026-12-15</button></span>', noArrow: true }),
    ])}
    ${sGroup('硬件时钟', [
      sRow({ icon: 'cpu', cls: 'slate', title: '硬件时钟使用本地时间', sub: '与 Windows 双系统共存时开启，避免差 8 小时', right: sSwitch('rtcLocal', false, 'id="dtRtc"'), noArrow: true }),
    ], 'Linux 默认把 RTC 当作 UTC。若 BIOS 里是北京时间而系统按 UTC 解读，时间就会快 8 小时，这个开关用于兼容 Windows。')}
    ${sGroup('手动设置', [
      sRow({ icon: 'edit', cls: 'green', title: '修改日期和时间', sub: '关闭自动校准后生效', noArrow: true }),
      '<div class="hs-manual"><input type="datetime-local" id="dtManual" step="1"><button class="hs-primary" id="dtApply">应用</button></div>',
    ])}`,
  bind: async () => {
    const d = await api('/api/time').catch(() => null);
    if (!d || !d.ok) { toast('无法读取系统时间'); return; }
    const offset = d.epoch * 1000 - Date.now();
    const paint = () => {
      const now = new Date(Date.now() + offset);
      $('#dtClock').textContent = fmtClockByPref(now);
      $('#dtDate').textContent = `${fmtDateByPref(now)} · ${['星期日','星期一','星期二','星期三','星期四','星期五','星期六'][now.getDay()]}`;
      $('#dtZone').textContent = d.tz_label + ' · ' + d.offset_text;
    };
    paint();
    SET_CLOCK_TIMER = setInterval(paint, 1000);
    $('#dtTzLabel').textContent = d.tz_label;
    const auto = $('#dtAuto'); auto.classList.toggle('on', !!d.auto);
    auto.onclick = async () => { const r = await api('/api/time', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ auto: !d.auto }) }).catch(() => null); toast(r && r.ok ? '自动校准已' + (!d.auto ? '开启' : '关闭') : '设置失败'); settingsShow('datetime', false); };
    const sheet = $('#dtTzSheet');
    const list = $('#dtTzList');
    list.innerHTML = (d.zones || []).map(z => `<button class="hs-sheet-item ${z.id === d.tz ? 'on' : ''}" data-tz="${z.id}">
      <span>${escapeHtml(z.label)}</span><em>${z.id}</em>${z.id === d.tz ? '<b>✓</b>' : ''}</button>`).join('');
    $('#dtTzOpen').onclick = () => { sheet.hidden = false; };
    $('#dtTzCancel').onclick = () => { sheet.hidden = true; };
    sheet.onclick = (ev) => { if (ev.target === sheet) sheet.hidden = true; };
    $$('#dtTzList [data-tz]').forEach(b => b.onclick = async () => {
      const r = await api('/api/time', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ tz: b.dataset.tz }) }).catch(() => null);
      toast(r && r.ok ? '时区已切换' : ((r && r.error) || '切换失败'));
      if (r && r.ok) settingsShow('datetime', false);
    });
    $('#dtSync')?.addEventListener('click', async () => {
      toast('正在校准…');
      const r = await api('/api/time/sync', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
      toast(r && r.ok ? `校准完成（偏差 ${r.drift}s）` : ((r && r.error) || '校准失败'));
      settingsShow('datetime', false);
    });
    const rtc = $('#dtRtc'); rtc.classList.toggle('on', !!d.rtc_local);
    rtc.onclick = async () => { const r = await api('/api/time', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ rtc_local: !d.rtc_local }) }).catch(() => null); toast(r && r.ok ? '硬件时钟设置已更新' : ((r && r.error) || '设置失败')); settingsShow('datetime', false); };
    $$('#dtFmt [data-fmt]').forEach(b => {
      b.classList.toggle('on', SET_PREFS.dateFmt === b.dataset.fmt);
      b.onclick = () => { SET_PREFS.dateFmt = b.dataset.fmt; saveSetPrefs(); settingsShow('datetime', false); };
    });
    const inp = $('#dtManual');
    const local = new Date(Date.now() + offset);
    const pad = n => String(n).padStart(2, '0');
    inp.value = `${local.getFullYear()}-${pad(local.getMonth() + 1)}-${pad(local.getDate())}T${pad(local.getHours())}:${pad(local.getMinutes())}:${pad(local.getSeconds())}`;
    $('#dtApply').onclick = async () => {
      const t = new Date(inp.value).getTime();
      if (!t) return toast('时间格式不正确');
      const r = await api('/api/time', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ epoch: Math.floor(t / 1000) }) }).catch(() => null);
      toast(r && r.ok ? '时间已修改' : ((r && r.error) || '修改失败'));
      if (r && r.ok) settingsShow('datetime', false);
    };
  },
};

/* ---------- 系统更新 ---------- */
SET_PAGES.update = {
  title: '系统更新',
  render: () => `<div class="hs-update-hero" id="upHero"><div class="hs-update-badge"><i data-icon="restart"></i></div>
      <div><b id="upTitle">ploxOS</b><em id="upSub">正在读取版本…</em></div></div>
    <div class="hs-card" id="upActions">
      <div class="hs-row"><span class="hs-main"><b>检查更新</b><em>检查系统镜像与软件包更新</em></span><button class="hs-primary" id="upCheck">检查</button></div>
      <div class="hs-row"><span class="hs-main"><b>立即更新</b><em>apt 升级已安装的软件包</em></span><button class="hs-primary ghost" id="upStart">更新</button></div>
    </div>
    <div class="hs-job" id="upJob" hidden><div class="hs-job-top"><b id="upStage">准备</b><span id="upPct">0%</span></div>
      <div class="hs-bar"><i id="upBar"></i></div><pre id="upLog"></pre></div>
    <div class="hs-card" id="upInfo"></div>
    ${sGroup('更新设置', [
      sRow({ icon: 'restart', cls: 'blue', title: '自动检查更新', sub: '打开设置时后台检查一次', right: sSwitch('autoUpdate', !!SET_PREFS.autoUpdate), noArrow: true }),
      sRow({ icon: 'globe', cls: 'cyan', title: '更新通道', right: '<span class="hs-seg" id="upChannel"><button data-ch="stable">稳定版</button><button data-ch="beta">测试版</button></span>', noArrow: true }),
    ], '系统更新只升级 Debian 软件包；完整镜像（ISO）升级需要重新下载并安装，版本号在「关于设备」中查看。')}`,
  bind: async () => {
    let st = await api('/api/update').catch(() => null);
    const paint = (s) => {
      if (!s || !s.ok) return;
      $('#upTitle').textContent = 'ploxOS ' + s.current.version;
      $('#upSub').textContent = s.current.pretty + ' · ' + s.current.kernel;
      const n = s.upgradable || 0;
      $('#upInfo').innerHTML = sRow({ icon: 'info', cls: 'slate', title: '当前版本', right: `<span class="hs-val">${s.current.version}</span>`, noArrow: true })
        + sRow({ icon: 'down', cls: 'green', title: '可更新软件包', right: `<span class="hs-val">${n} 个</span>`, noArrow: true })
        + sRow({ icon: 'calendar', cls: 'blue', title: '上次检查', right: `<span class="hs-val">${s.last_check ? new Date(s.last_check * 1000).toLocaleString() : '从未'}</span>`, noArrow: true })
        + (s.latest && s.latest !== s.current.version ? sRow({ icon: 'spark', cls: 'purple', title: '发现新镜像', right: `<span class="hs-val">v${s.latest}</span>`, noArrow: true }) : '');
      $$('#upChannel [data-ch]').forEach(b => { b.classList.toggle('on', (s.channel || 'stable') === b.dataset.ch); b.onclick = async () => { await api('/api/update/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ channel: b.dataset.ch }) }).catch(() => null); settingsShow('update', false); }; });
      if (s.job && s.job.running) pollJob(); else if (s.job && s.job.stage) showJob(s.job);
    };
    const showJob = (j) => {
      const box = $('#upJob'); if (!box) return;
      box.hidden = false;
      $('#upStage').textContent = j.stage || '处理中';
      $('#upPct').textContent = (j.pct || 0) + '%';
      $('#upBar').style.width = Math.max(2, j.pct || 0) + '%';
      $('#upLog').textContent = j.log || '';
      $('#upLog').scrollTop = $('#upLog').scrollHeight;
    };
    const pollJob = async () => {
      const j = await api('/api/update/job').catch(() => null);
      if (!j || !j.job) return;
      showJob(j.job);
      if (j.job.running) { SET_UPDATE_TIMER = setTimeout(pollJob, 900); return; }
      toast(j.job.ok ? '操作完成' : '操作失败，详见日志');
      st = await api('/api/update').catch(() => null);
      paint(st);
    };
    paint(st);
    if (st && st.job && st.job.running) pollJob();
    $('#upCheck').onclick = async () => {
      const r = await api('/api/update/check', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
      if (!r || !r.ok) return toast((r && r.error) || '无法开始检查');
      $('#upJob').hidden = false; pollJob();
    };
    $('#upStart').onclick = async () => {
      if (!confirm('开始升级已安装的软件包？Live 模式下更新只在本次运行有效。')) return;
      const r = await api('/api/update/start', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
      if (!r || !r.ok) return toast((r && r.error) || '无法开始更新');
      $('#upJob').hidden = false; pollJob();
    };
  },
};

/* ---------- 语言和输入法 ---------- */
SET_PAGES.language = {
  title: '语言和输入法',
  render: () => `<div class="hs-card" id="langCard"><div class="hs-empty">正在读取…</div></div>
    ${sGroup('语言', [
      sRow({ icon: 'globe', cls: 'teal', title: '系统语言', right: '<span class="hs-val">简体中文</span>', noArrow: true }),
    ], '当前版本界面仅提供简体中文；英文界面在后续版本加入。')}
    ${sGroup('输入法', [
      sRow({ icon: 'edit', cls: 'blue', title: 'Fcitx5 输入法', right: '<span class="hs-val" id="imeVal">检测中…</span>', noArrow: true }),
      sRow({ icon: 'note', cls: 'amber', title: '切换输入法', right: '<span class="hs-val">Ctrl + 空格</span>', noArrow: true }),
      sRow({ icon: 'apps', cls: 'slate', title: '键盘布局', right: '<span class="hs-val">汉语（中国）</span>', noArrow: true }),
    ])}`,
  bind: async () => {
    const d = await api('/api/device/extra').catch(() => null);
    const ime = (d && d.ime) || {};
    $('#langCard').innerHTML = sRow({ icon: 'edit', cls: 'blue', title: '输入法框架', right: `<span class="hs-val">${ime.fcitx ? 'Fcitx5 已安装' : '未安装'}</span>`, noArrow: true });
    $('#imeVal').textContent = ime.fcitx ? '已启用' : '不可用';
  },
};

/* ---------- 辅助功能 ---------- */
SET_PAGES.accessibility = {
  title: '辅助功能',
  render: () => `${sGroup('显示', [
      sRow({ icon: 'apps', cls: 'blue', title: '界面缩放', right: '<span class="hs-seg" id="accScale"><button data-scale="1">100%</button><button data-scale="1.15">115%</button><button data-scale="1.3">130%</button></span>', noArrow: true }),
    ])}
    ${sGroup('动画', [
      sRow({ icon: 'spark', cls: 'purple', title: '动画效果', right: '<span class="hs-seg" id="accMotion"><button data-motion="full">完整</button><button data-motion="lite">精简</button><button data-motion="off">关闭</button></span>', noArrow: true }),
    ], '动画关闭后界面切换为硬切，适合极低配设备或远程桌面。')}`,
  bind: () => {
    $$('#accScale [data-scale]').forEach(b => { b.classList.toggle('on', Math.abs(Number(b.dataset.scale) - Number(SET_PREFS.fontScale || 1)) < 0.01); b.onclick = () => { SET_PREFS.fontScale = Number(b.dataset.scale); saveSetPrefs(); document.body.style.zoom = SET_PREFS.fontScale; settingsShow('accessibility', false); }; });
    $$('#accMotion [data-motion]').forEach(b => { b.classList.toggle('on', state.motion === b.dataset.motion); b.onclick = () => { setMotion(b.dataset.motion); settingsShow('accessibility', false); }; });
  },
};

/* ---------- 系统 ---------- */
SET_PAGES.system = {
  title: '系统',
  render: () => `<div class="hs-card" id="sysCard"><div class="hs-empty">正在读取…</div></div>
    <div class="hs-card">
      ${sRow({ go: 'guard', icon: 'shield', cls: 'green', title: '系统保护', sub: '卡死自动恢复与一键重启桌面' })}
      ${sRow({ icon: 'disk', cls: 'slate', title: '安装到磁盘', sub: '把 Live 系统写入硬盘', id: 'sysInstall' })}
      ${sRow({ icon: 'restart', cls: 'amber', title: '重启', id: 'sysReboot' })}
      ${sRow({ icon: 'power', cls: 'red', title: '关机', id: 'sysPower' })}
    </div>
    <div class="hs-note">主机名、内核、内存与运行时间会自动刷新。</div>`,
  bind: async () => {
    const s = await api('/api/stats').catch(() => null);
    if (!s) return;
    $('#sysCard').innerHTML = sRow({ icon: 'info', cls: 'blue', title: '主机名', right: `<span class="hs-val">${escapeHtml(s.host)}</span>`, noArrow: true })
      + sRow({ icon: 'cpu', cls: 'slate', title: '内核', right: `<span class="hs-val">${escapeHtml(s.kernel)}</span>`, noArrow: true })
      + sRow({ icon: 'bolt', cls: 'green', title: '内存', right: `<span class="hs-val">${human(s.mem.used)} / ${human(s.mem.total)}</span>`, noArrow: true })
      + sRow({ icon: 'restart', cls: 'cyan', title: '运行时间', right: `<span class="hs-val">${escapeHtml(s.uptime)}</span>`, noArrow: true });
    $('#sysInstall')?.addEventListener('click', openInstall);
    $('#sysReboot')?.addEventListener('click', () => power('reboot'));
    $('#sysPower')?.addEventListener('click', () => power('poweroff'));
  },
};

/* ---------- 关于设备 ---------- */
SET_PAGES.about = {
  title: '关于设备',
  render: () => `<div class="hs-about-hero"><div class="hs-device"><i data-icon="cpu"></i></div>
      <b>ploxOS</b><em id="aboutVer">v4.26 · Aurora</em></div>
    <div class="hs-card" id="aboutCard"><div class="hs-empty">正在读取…</div></div>
    <div class="hs-note">ploxOS 基于 Debian GNU/Linux 12，桌面由 WebKitGTK + Python 后端驱动。</div>`,
  bind: async () => {
    const [s, u, x] = await Promise.all([
      api('/api/stats').catch(() => null), api('/api/update').catch(() => null), api('/api/device/extra').catch(() => null),
    ]);
    if (u && u.current) $('#aboutVer').textContent = u.current.pretty.replace('ploxOS ', '');
    if (!s) return;
    $('#aboutCard').innerHTML = sRow({ icon: 'cpu', cls: 'blue', title: '处理器', right: `<span class="hs-val">${escapeHtml(((x && x.cpu) || 'Unknown').slice(0, 34))}</span>`, noArrow: true })
      + sRow({ icon: 'bolt', cls: 'green', title: '内存', right: `<span class="hs-val">${human(s.mem.total)}</span>`, noArrow: true })
      + sRow({ icon: 'disk', cls: 'slate', title: '存储', right: `<span class="hs-val">${human(s.disk.total)}</span>`, noArrow: true })
      + sRow({ icon: 'info', cls: 'cyan', title: '内核', right: `<span class="hs-val">${escapeHtml(s.kernel)}</span>`, noArrow: true })
      + sRow({ icon: 'note', cls: 'amber', title: '版本', right: `<span class="hs-val">${(u && u.current.version) || '4.26'}</span>`, noArrow: true });
  },
};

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
  if (embedRedirect('net')) return;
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
  if (embedRedirect('devices')) return;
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
  if (IS_EMBED) embedPost({ type: 'video-fs', on: !!on });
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
  if (IS_EMBED) {
    const a = MUSIC.audio;
    const pEl = document.getElementById('panel');
    embedPost({
      type: 'embed-state',
      ai: {
        ready: !!aiModelReady,
        loading: !!(AI_LOAD.active && !aiModelReady),
        progress: Number(AI_LOAD.progress) || 0,
        stage: AI_LOAD.stage || '',
        using: !!(aiUsing || aiBusy),
        open: !!(pEl && pEl.classList.contains('open')),
      },
      music: MUSIC.current ? {
        name: MUSIC.current.name,
        path: MUSIC.current.path,
        playing: !!(a && !a.paused),
        progress: (a && isFinite(a.duration) && a.duration > 0) ? (a.currentTime / a.duration) : 0,
      } : null,
      panelOpen: !!(pEl && pEl.classList.contains('open')),
    });
    return;
  }
  if (!el) return;
  const panelOpen = $('#panel') && $('#panel').classList.contains('open');
  const audio = MUSIC.audio;
  const title = document.getElementById('islandTitle');
  const sub = document.getElementById('islandSub');
  const bar = document.getElementById('islandProgress');
  const aiPanelOpen = panelOpen && ((($('#panelTitle') && $('#panelTitle').textContent) || '').trim() === 'AI 助手');
  const aiLoading = AI_LOAD.active && !aiModelReady;
  const aiEyes = !aiLoading && aiModelReady && (aiUsing || aiPanelOpen);
  if (aiLoading) {
    el.className = 'island ai expanded loading';
    if (title) title.textContent = 'AI 助手';
    if (sub) sub.textContent = AI_LOAD.stage + ' · ' + Math.round(AI_LOAD.progress) + '%';
    if (bar) bar.style.width = Math.max(2, Math.min(100, AI_LOAD.progress)) + '%';
  } else if (aiEyes) {
    el.className = 'island ai expanded using eyes' + (aiUsing ? '' : ' appmode');
    if (title) title.textContent = 'AI 助手';
    if (sub) sub.textContent = aiUsing ? '思考中…' : '正在使用';
    if (bar) bar.style.width = '0%';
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
      <div><h3>ploxOS v4.26 · Aurora</h3><p>基于 Debian GNU/Linux 12 · x86_64 · Live / 安装版</p></div>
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
  const ts = $('#themeState'); if (ts) ts.textContent = state.theme === 'dark' ? '开启' : '关闭';
  const tt = $('#tileTheme'); if (tt) tt.classList.toggle('on', state.theme === 'dark');
  const sw = $('#swTheme'); if (sw) sw.classList.toggle('on', state.theme === 'dark');
  if (IS_EMBED) embedPost({ type: 'theme', theme: state.theme });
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
  if (IS_EMBED) {
    if (e.key === 'Escape' && $('#panel') && $('#panel').classList.contains('video-fs')) {
      e.preventDefault(); setVideoFullscreen(false);
    }
    if ((e.key === 'f' || e.key === 'F') && document.getElementById('mediaEl')) {
      e.preventDefault(); toggleVideoFullscreen();
    }
    return;
  }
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

/* ---------------- boot (v4.24 首帧优先 + 分帧启动) ---------------- */
// 先画出画面（壁纸 → 桌面内容 → 顶栏/灵动岛），把网络/统计/天气等非关键任务推迟到首帧之后，
// 减少冷启动阻塞；全部应用在空闲帧里补齐。
const _bootIdle = (fn, delay = 0) => setTimeout(() => {
  if (window.requestIdleCallback) window.requestIdleCallback(fn, { timeout: 600 });
  else fn();
}, delay);
if (!IS_EMBED) {
renderHome();
tickClock();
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
setInterval(tickClock, 1000);
_bootIdle(() => loadExternal().then(() => { if (EXTERNAL.length) { renderHome(); hydrate(); } }), 1600);
_bootIdle(() => refreshStats(true), 1700);
setInterval(() => refreshStats(false), 15000);
// 首帧真正交给屏幕后通知原生任务栏按顺序滑入（顺序：桌面 → 灵动岛/顶栏 → 任务栏）
(function signalFirstPaint() {
  const done = () => {
    fetch('/api/shell/ready', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => {});
  };
  const paint = () => {
    requestAnimationFrame(() => requestAnimationFrame(() => {
      // 等壁纸 → 内容 → 顶栏/灵动岛的分层入场基本完成，再让任务栏滑入
      setTimeout(done, 420);
      setTimeout(() => document.documentElement.removeAttribute('data-boot'), 1000);
    }));
  };
  if (document.readyState === 'complete') requestAnimationFrame(paint);
  else window.addEventListener('load', () => requestAnimationFrame(paint), { once: true });
})();
$('#tileWifi').addEventListener('click', e => {
  e.currentTarget.classList.toggle('on');
  toast('无线开关为界面演示，连接请使用设置中的网络');
});


/* ---------------- 面板指令轮询（v4.24：1.5s → 2s，降低空闲唤醒） ---------------- */
setInterval(async () => {
  if (document.hidden) return;
  try {
    const r = await api('/api/panel');
    if (r && r.panel) openApp(r.panel);
  } catch (e) { /* offline */ }
}, 2000);
}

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

if (!IS_EMBED) {
  applyCardLayout();
  $('#btnCards') && $('#btnCards').addEventListener('click', openCardManager);
  renderCalendar();
  initNote();
  _bootIdle(() => loadWeather(), 420);
  setInterval(loadWeather, 15 * 60 * 1000);
  setInterval(renderCalendar, 60 * 60 * 1000);
}


/* ---------------- 窗口整理 ---------------- */
document.addEventListener('click', async e => {
  if (IS_EMBED) return;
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
  if (IS_EMBED) return;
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

  setInterval(() => { if (!document.hidden) pollDesk(); }, 15000);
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

/* ================= 本地账户、登录与锁屏 ================= */
let AUTH = {
  ready: false, users: [], user: null, caps: {}, loggedIn: false, locked: false,
  auto: false, selected: null, busy: false, idleTimer: null, screenOff: false,
  lastActivity: Date.now(), lastError: '',
};

async function authGetStatus() {
  try {
    const r = await fetch('/api/auth/status', { cache: 'no-store' });
    if (!r.ok) return null;
    return await r.json();
  } catch (e) { return null; }
}

async function authPost(path, body) {
  try {
    const r = await fetch(path, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body || {}),
    });
    let d = {};
    try { d = await r.json(); } catch (e) {}
    if (d.ok === undefined) d.ok = r.ok;
    d.http = r.status;
    return d;
  } catch (e) {
    return { ok: false, error: '无法连接本地认证服务' };
  }
}

function authSelectedUser() {
  return AUTH.users.find(u => u.id === AUTH.selected) || AUTH.users[0] || null;
}

function authRoleLabel(u) {
  return u && u.role === 'admin' ? '管理员' : '标准用户';
}

function authAvatar(u, cls = '') {
  if (!u) return '';
  const bg = u.color || '#5b6cff';
  return `<span class="auth-avatar ${cls}" style="background:linear-gradient(145deg,${bg},${bg}cc)">${escapeHtml(u.avatar || (u.display || '?').slice(0, 1).toUpperCase())}</span>`;
}

function authTick() {
  const gate = document.getElementById('authGate');
  // 登录/锁屏页隐藏时无需每秒重写文字，避免无意义重绘
  if (!gate || gate.hidden) return;
  const t = document.getElementById('authTime');
  if (!t) return;
  const d = new Date();
  t.textContent = typeof fmtClockByPref === 'function' ? fmtClockByPref(d) : `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  const dt = document.getElementById('authDate');
  if (dt) dt.textContent = `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 · 星期${'日一二三四五六'[d.getDay()]}`;
}

function authHide() {
  const gate = document.getElementById('authGate');
  if (gate) gate.hidden = true;
  document.body.classList.remove('auth-open');
  if (AUTH.screenOff) { AUTH.screenOff = false; const so = document.getElementById('screenOff'); if (so) so.hidden = true; }
}

function authShow(mode) {
  const gate = document.getElementById('authGate');
  if (!gate) return;
  if (mode === 'locked' && !AUTH.users.length) mode = 'guest';
  gate.hidden = false;
  document.body.classList.add('auth-open');
  const card = document.getElementById('authCard');
  if (!card) return;
  if (mode === 'guest') card.innerHTML = authGuestHTML();
  else if (mode === 'locked' || AUTH.locked) card.innerHTML = authLockedHTML();
  else card.innerHTML = authLoginHTML();
  hydrate(card);
  authBindCard();
  authTick();
}

function authUserChipsHTML() {
  if (AUTH.users.length <= 1) return '';
  return `<div class="auth-users">${AUTH.users.map(u => `
    <button class="auth-userchip ${u.id === AUTH.selected ? 'on' : ''}" data-auth-select="${escapeHtml(u.id)}">
      ${authAvatar(u, 'sm')}<span>${escapeHtml(u.display || u.name)}</span>
    </button>`).join('')}</div>`;
}

function authBioHTML(u, locked) {
  const fp = AUTH.caps.fingerprint || {};
  const cam = AUTH.caps.camera || {};
  const fpOn = !!(u && u.fingerprint && fp.available);
  const faceOn = !!(u && u.face && cam.face_ready);
  const hint = (u && (u.fingerprint || u.face)) ? '' :
    '可在 设置 → 账户 中录入指纹或人脸';
  return `<div class="auth-bio">
    <button class="auth-bio-btn" data-auth-bio="fingerprint" ${fpOn ? '' : 'disabled'} title="${escapeHtml(fp.detail || '')}">
      <i data-icon="fingerprint"></i>指纹
    </button>
    <button class="auth-bio-btn" data-auth-bio="face" ${faceOn ? '' : 'disabled'} title="${escapeHtml(cam.detail || '')}">
      <i data-icon="camera"></i>人脸
    </button>
    <span class="auth-bio-hint">${escapeHtml(hint || (fpOn || faceOn ? '也可直接输入密码' : '未检测到生物识别硬件'))}</span>
  </div>`;
}

function authLoginHTML() {
  const u = authSelectedUser();
  if (!u) return authGuestHTML();
  return `${authUserChipsHTML()}
    <div class="auth-userline">${authAvatar(u, 'lg')}
      <div><b>${escapeHtml(u.display || u.name)}</b>
        <em>${authRoleLabel(u)} · @${escapeHtml(u.name)}</em></div>
    </div>
    <label class="auth-label" for="authPass">输入密码登录</label>
    <input class="auth-input" id="authPass" type="password" autocomplete="current-password"
      placeholder="密码" autofocus>
    <div class="auth-row"><button class="auth-btn" id="authGo">登录</button></div>
    <div class="auth-error" id="authErr"></div>
    ${authBioHTML(u, false)}
    <div class="auth-switch">
      <button id="authSwitchUser">切换账户</button>
      ${AUTH.users.length <= 1 ? ' · <button id="authSetupHint">在设置中管理账户</button>' : ''}
    </div>`;
}

function authLockedHTML() {
  const u = AUTH.user || authSelectedUser();
  if (!u) return authGuestHTML();
  return `<div class="auth-userline">${authAvatar(u, 'lg')}
      <div><b>${escapeHtml(u.display || u.name)}</b><em>屏幕已锁定 · 需要验证身份</em></div>
    </div>
    <label class="auth-label" for="authPass">输入密码解锁</label>
    <input class="auth-input" id="authPass" type="password" autocomplete="current-password"
      placeholder="密码" autofocus>
    <div class="auth-row"><button class="auth-btn" id="authGo">解锁</button></div>
    <div class="auth-error" id="authErr"></div>
    ${authBioHTML(u, true)}
    <div class="auth-switch"><button id="authSwitchUser">切换账户</button> · <button id="authLockNowAgain">重新锁定</button></div>`;
}

function authGuestHTML() {
  return `<div class="auth-userline">${authAvatar({ display: 'N', color: '#5b6cff' }, 'lg')}
      <div><b>尚未创建本地账户</b><em>ploxOS 将自动登录访客会话</em></div>
    </div>
    <div class="auth-sheet-note" style="margin:4px 0 16px">没有账户时系统不会拦截，直接进入桌面。创建账户后，开机将显示登录页，并支持密码、指纹或摄像头人脸解锁。</div>
    <div class="auth-row"><button class="auth-btn" id="authGuestGo">进入桌面</button></div>
    <div class="auth-switch"><button id="authSetupHint">创建第一个账户</button></div>`;
}

function authShowError(msg) {
  const e = document.getElementById('authErr');
  if (e) e.textContent = msg || '';
}

function authSetPreview(dataUri) {
  if (!dataUri) return;
  const card = document.getElementById('authCard');
  if (!card || document.getElementById('authPreviewBox')) return;
  const box = document.createElement('div');
  box.id = 'authPreviewBox';
  box.className = 'auth-preview';
  box.innerHTML = `<img src="${dataUri}" alt="摄像头抓拍"><span>本次摄像头抓拍<br>未通过时请调整光线与坐姿</span>`;
  card.appendChild(box);
}

function authBusy(on, label) {
  AUTH.busy = on;
  const go = document.getElementById('authGo');
  if (go) { go.disabled = on; if (label) go.textContent = label; }
  document.querySelectorAll('[data-auth-bio]').forEach(b => { if (on) b.disabled = true; });
}

async function authDo(method) {
  if (AUTH.busy) return;
  const u = AUTH.locked ? (AUTH.user || authSelectedUser()) : authSelectedUser();
  if (!u) return;
  const passEl = document.getElementById('authPass');
  const password = passEl ? passEl.value : '';
  if (method === 'password' && !password) { authShowError('请输入密码'); return; }
  authShowError('');
  authBusy(true, method === 'password' ? '验证中…' : (method === 'fingerprint' ? '请按压指纹…' : '正在拍照…'));
  const path = AUTH.locked ? '/api/auth/unlock' : '/api/auth/login';
  const r = await authPost(path, { user_id: u.id, password, method });
  authBusy(false);
  if (r.ok) {
    if (AUTH.locked) {
      AUTH.locked = false; AUTH.loggedIn = true; authHide(); authStartIdle();
      toast('已解锁'); return;
    }
    // 登录成功后重新载入，让所有页面轮询带上新的会话 Cookie。
    setTimeout(() => location.reload(), 80);
    return;
  }
  authShowError(r.error || '验证失败');
  if (r.preview) authSetPreview(r.preview);
  const go = document.getElementById('authGo');
  if (go) go.textContent = AUTH.locked ? '解锁' : '登录';
  document.querySelectorAll('[data-auth-bio]').forEach(b => {
    const kind = b.dataset.authBio;
    b.disabled = !!(kind === 'fingerprint' ? !(u.fingerprint && (AUTH.caps.fingerprint || {}).available)
                                          : !(u.face && (AUTH.caps.camera || {}).face_ready));
  });
}

function authBindCard() {
  document.getElementById('authGo')?.addEventListener('click', () => authDo('password'));
  document.getElementById('authPass')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') { e.preventDefault(); authDo('password'); }
  });
  document.querySelectorAll('[data-auth-select]').forEach(el => {
    el.addEventListener('click', () => {
      AUTH.selected = el.dataset.authSelect;
      authShow(AUTH.locked ? 'locked' : 'login');
    });
  });
  document.querySelectorAll('[data-auth-bio]').forEach(el => {
    el.addEventListener('click', () => authDo(el.dataset.authBio));
  });
  document.getElementById('authSwitchUser')?.addEventListener('click', async () => {
    await authPost('/api/auth/logout', {});
    location.reload();
  });
  document.getElementById('authSetupHint')?.addEventListener('click', () => {
    if (AUTH.users.length === 0) {
      // 访客会话下直接打开设置里的账户页，创建第一个账户。
      authHide();
      setTimeout(() => { openApp('settings'); setTimeout(() => settingsShow('account'), 220); }, 80);
    } else {
      authHide();
      setTimeout(() => { openApp('settings'); setTimeout(() => settingsShow('account'), 220); }, 80);
    }
  });
  document.getElementById('authGuestGo')?.addEventListener('click', () => {
    AUTH.locked = false; authHide(); authStartIdle(); toast('访客会话');
  });
  document.getElementById('authLockNowAgain')?.addEventListener('click', () => {
    AUTH.locked = false; AUTH.loggedIn = true; lockScreen(false);
  });
}

async function lockScreen(off = false) {
  if (AUTH.locked) return;
  AUTH.locked = true;
  if (!AUTH.users.length) {
    authShow('guest');
    if (off) authScreenOff(true);
    return;
  }
  if (AUTH.loggedIn) await authPost('/api/auth/lock', {});
  authShow('locked');
  if (off) authScreenOff(true);
}

function authScreenOff(on) {
  AUTH.screenOff = !!on;
  const el = document.getElementById('screenOff');
  if (el) el.hidden = !on;
}

function authWake() {
  if (!AUTH.screenOff) return;
  authScreenOff(false);
  if (AUTH.locked) authShow(AUTH.users.length ? 'locked' : 'guest');
}

function authStartIdle() {
  clearTimeout(AUTH.idleTimer);
  AUTH.idleTimer = null;
  if (!AUTH.loggedIn || AUTH.locked) return;
  const mins = Number(SET_PREFS.screenTimeout ?? '5');
  if (!mins || mins <= 0) return;
  AUTH.idleTimer = setTimeout(() => {
    if (AUTH.loggedIn && !AUTH.locked) lockScreen(true);
  }, Math.max(1, mins) * 60000);
}

function authActivity() {
  if (!AUTH.loggedIn || AUTH.locked) return;
  const now = Date.now();
  if (now - AUTH.lastActivity < 900) return;
  AUTH.lastActivity = now;
  authStartIdle();
}

async function authInit() {
  const d = await authGetStatus();
  if (!d) {
    const card = document.getElementById('authCard');
    if (card) card.innerHTML = `<div class="auth-loading"><b>桌面服务未响应</b><em>正在等待 ploxOS 后端启动…</em>
      <button class="auth-btn" id="authRetry">重试</button></div>`;
    document.getElementById('authRetry')?.addEventListener('click', () => location.reload());
    return;
  }
  AUTH.ready = true;
  AUTH.users = d.users || [];
  AUTH.user = d.user || null;
  AUTH.caps = d.caps || {};
  AUTH.auto = !!d.auto;
  AUTH.loggedIn = !!d.logged_in;
  AUTH.locked = !!d.locked;
  AUTH.selected = (d.user && d.user.id) || (AUTH.users[0] && AUTH.users[0].id) || null;
  const foot = document.getElementById('authFootLeft');
  if (foot) foot.textContent = `本地账户 · ${d.os_user || 'nova'}@ploxOS · 数据只保存在本机`;
  if (d.auto || (d.logged_in && !d.locked)) {
    authHide();
    authStartIdle();
  } else {
    authShow(d.locked ? 'locked' : 'login');
  }
  authTick();
}

async function authRefresh() {
  const d = await authGetStatus();
  if (!d) return null;
  AUTH.users = d.users || [];
  AUTH.user = d.user || null;
  AUTH.caps = d.caps || {};
  AUTH.loggedIn = !!d.logged_in;
  AUTH.locked = !!d.locked;
  if (AUTH.user) AUTH.selected = AUTH.user.id;
  return d;
}

/* ---------- 账户设置页 ---------- */
function authAccountHTML() {
  const me = AUTH.user || { display: '访客', name: 'nova', role: 'admin', color: '#5b6cff', avatar: 'N' };
  const users = AUTH.users || [];
  const hero = `<div class="hs-profile">
      ${authAvatar(me, 'xl')}
      <b>${escapeHtml(me.display || me.name || '访客')}</b>
      <em>${users.length ? `${authRoleLabel(me)} · @${escapeHtml(me.name || '')}` : '未创建账户 · 自动登录访客会话'}</em>
    </div>`;
  if (!users.length) {
    return `${hero}
      ${sGroup('本机账户', [
        sRow({ icon: 'plus', cls: 'blue', title: '创建第一个账户', sub: '设置用户名和密码，开启登录与锁屏', id: 'authAddUser' }),
      ], '没有账户时 ploxOS 会自动登录，不拦截任何人。创建账户后，开机进入登录页；密码使用 PBKDF2-SHA256 加盐保存在本机。')}`;
  }
  const rows = users.map(u => `<button class="auth-userrow" data-auth-user="${escapeHtml(u.id)}">
      ${authAvatar(u, 'sm')}
      <span class="au-main"><b>${escapeHtml(u.display || u.name)}${u.id === (AUTH.user && AUTH.user.id) ? '<span class="auth-badge">当前</span>' : ''}</b>
        <em>@${escapeHtml(u.name)} · ${authRoleLabel(u)}${u.fingerprint ? ' · 指纹' : ''}${u.face ? ' · 人脸' : ''}</em></span>
      <span style="color:var(--ink3);font-size:18px">›</span>
    </button>`).join('');
  return `${hero}
    ${sGroup('本机账户', [rows, sRow({ icon: 'plus', cls: 'blue', title: '添加账户', sub: '为新成员创建独立的登录密码', id: 'authAddUser' })],
      '账户只用于这台电脑的登录与锁屏。管理员可以重置他人密码；删除账户不会删除该账户的个人文件。')}
    ${sGroup('登录与安全', [
      sRow({ go: 'security', icon: 'shield', cls: 'green', title: '锁屏、指纹与人脸', sub: '自动锁屏时间、生物识别录入与密码修改' }),
    ])}`;
}

function authAccountBind() {
  document.getElementById('authAddUser')?.addEventListener('click', () => openUserSheet(null));
  document.querySelectorAll('[data-auth-user]').forEach(el => {
    el.addEventListener('click', () => openUserSheet(el.dataset.authUser));
  });
}

function authSheetEl() {
  let el = document.getElementById('userSheet');
  if (!el) {
    el = document.createElement('div');
    el.id = 'userSheet';
    el.className = 'hs-sheet';
    el.hidden = true;
    el.innerHTML = '<div class="hs-sheet-card" id="userSheetCard"></div>';
    document.body.appendChild(el);
    el.addEventListener('click', e => { if (e.target === el) el.hidden = true; });
  }
  return el;
}

function closeUserSheet() {
  const el = document.getElementById('userSheet');
  if (el) el.hidden = true;
}

function authCapsHTML() {
  const fp = AUTH.caps.fingerprint || {};
  const cam = AUTH.caps.camera || {};
  return `<div class="auth-sheet-note">指纹：${escapeHtml(fp.detail || '未检测')}<br>摄像头：${escapeHtml(cam.detail || '未检测')}</div>`;
}

function openUserSheet(uid) {
  const sheet = authSheetEl();
  const card = document.getElementById('userSheetCard');
  const u = uid ? AUTH.users.find(x => x.id === uid) : null;
  const isNew = !u;
  const isSelf = !!(u && AUTH.user && u.id === AUTH.user.id);
  const fp = AUTH.caps.fingerprint || {};
  const cam = AUTH.caps.camera || {};
  card.innerHTML = `<div class="auth-form">
    <div class="auth-form-title">${isNew ? '添加本地账户' : '账户详情'}</div>
    ${isNew ? `<label>显示名称<input class="auth-input" id="ufDisplay" maxlength="24" placeholder="例如 Nova"></label>
      <label>用户名（登录名）<input class="auth-input" id="ufName" maxlength="24" placeholder="nova2"></label>
      <label>密码（至少 4 位）<input class="auth-input" id="ufPass" type="password" autocomplete="new-password"></label>
      <label>账户类型<div class="auth-seg" id="ufRole"><button data-role="user" class="on">标准用户</button><button data-role="admin">管理员</button></div></label>`
    : `<label>显示名称<input class="auth-input" id="ufDisplay" maxlength="24" value="${escapeHtml(u.display || '')}"></label>
      <label>用户名<input class="auth-input" value="@${escapeHtml(u.name)}" disabled></label>
      <label>账户类型<div class="auth-seg" id="ufRole"><button data-role="user" class="${u.role === 'user' ? 'on' : ''}">标准用户</button><button data-role="admin" class="${u.role === 'admin' ? 'on' : ''}">管理员</button></div></label>`}
    <div class="auth-row">
      <button class="auth-btn" id="ufSave">${isNew ? '创建账户' : '保存资料'}</button>
      <button class="auth-btn ghost" id="ufCancel">取消</button>
    </div>
    <div class="auth-error" id="ufErr"></div>
    ${isNew ? authCapsHTML() : `
      <div class="auth-divider"></div>
      <div class="auth-form-title" style="font-size:13px;text-align:left">生物识别</div>
      <div class="auth-sheet-note">${authCapsHTML()}</div>
      <div class="auth-row">
        <button class="auth-btn ghost mini" id="ufFp">${u.fingerprint ? '关闭指纹' : (fp.available ? '录入指纹' : '指纹不可用')}</button>
        <button class="auth-btn ghost mini" id="ufFace">${u.face ? '关闭人脸' : (cam.face_ready ? '录入人脸' : '人脸不可用')}</button>
      </div>
      <div class="auth-sheet-note" id="ufBioMsg"></div>
      <div class="auth-divider"></div>
      <div class="auth-form-title" style="font-size:13px;text-align:left">修改密码</div>
      ${isSelf ? '<label>当前密码<input class="auth-input" id="ufOld" type="password" autocomplete="current-password"></label>' : ''}
      <label>新密码（至少 4 位）<input class="auth-input" id="ufNew" type="password" autocomplete="new-password"></label>
      <div class="auth-row"><button class="auth-btn ghost" id="ufPwd">更新密码</button></div>
      <div class="auth-divider"></div>
      <div class="auth-danger-zone"><b>删除账户</b>
        <div class="auth-sheet-note" style="margin:6px 0 8px">${isSelf ? '删除当前账户需要输入密码，删除后会回到登录页。' : '管理员可以直接删除该账户，操作不可撤销。'}</div>
        <label>${isSelf ? '当前密码' : '管理员密码'}<input class="auth-input" id="ufDelPass" type="password"></label>
        <div class="auth-row"><button class="auth-btn danger" id="ufDelete">删除账户</button></div>
      </div>`}
  </div>`;
  hydrate(card);
  sheet.hidden = false;
  let role = isNew ? 'user' : (u.role || 'user');
  document.querySelectorAll('#ufRole [data-role]').forEach(b => {
    b.onclick = () => {
      role = b.dataset.role;
      document.querySelectorAll('#ufRole [data-role]').forEach(x => x.classList.toggle('on', x === b));
    };
  });
  document.getElementById('ufCancel').onclick = closeUserSheet;
  document.getElementById('ufSave').onclick = async () => {
    const display = document.getElementById('ufDisplay').value.trim();
    if (!display) { document.getElementById('ufErr').textContent = '请输入显示名称'; return; }
    let r;
    if (isNew) {
      const name = document.getElementById('ufName').value.trim();
      const password = document.getElementById('ufPass').value;
      r = await authPost('/api/auth/users/create', { name, display, password, role });
    } else {
      r = await authPost('/api/auth/users/update', { id: u.id, display, role });
    }
    if (!r.ok) { document.getElementById('ufErr').textContent = r.error || '保存失败'; return; }
    closeUserSheet();
    await authRefresh();
    if (isNew) { location.reload(); return; }
    settingsShow('account', false);
    toast('账户资料已保存');
  };
  if (!isNew) {
    document.getElementById('ufFp').onclick = async () => {
      if (u.fingerprint) {
        await authPost('/api/auth/biometric/disable', { kind: 'fingerprint' });
        await authRefresh(); closeUserSheet(); settingsShow('account', false); toast('已关闭指纹登录'); return;
      }
      if (!fp.available) { document.getElementById('ufBioMsg').textContent = fp.detail || '指纹不可用'; return; }
      const btn = document.getElementById('ufFp'); btn.disabled = true; btn.textContent = '等待按压…';
      document.getElementById('ufBioMsg').textContent = '请把手指放在指纹传感器上，反复抬起 3 次。';
      const r = await authPost('/api/auth/fingerprint/enroll', {});
      btn.disabled = false;
      if (!r.ok) { document.getElementById('ufBioMsg').textContent = r.error || '录入失败'; btn.textContent = '录入指纹'; return; }
      await authRefresh(); closeUserSheet(); settingsShow('account', false); toast('指纹已录入');
    };
    document.getElementById('ufFace').onclick = async () => {
      if (u.face) {
        await authPost('/api/auth/biometric/disable', { kind: 'face' });
        await authRefresh(); closeUserSheet(); settingsShow('account', false); toast('已关闭人脸登录'); return;
      }
      if (!cam.face_ready) { document.getElementById('ufBioMsg').textContent = cam.detail || '摄像头不可用'; return; }
      const btn = document.getElementById('ufFace'); btn.disabled = true; btn.textContent = '正在拍摄…';
      document.getElementById('ufBioMsg').textContent = '请正对摄像头，保持光线充足，连续拍摄 3 张。';
      const r = await authPost('/api/auth/face/enroll', {});
      btn.disabled = false;
      if (!r.ok) { document.getElementById('ufBioMsg').textContent = r.error || '录入失败'; btn.textContent = '录入人脸'; return; }
      await authRefresh(); closeUserSheet(); settingsShow('account', false); toast('人脸已录入');
    };
    document.getElementById('ufPwd').onclick = async () => {
      const oldEl = document.getElementById('ufOld');
      const np = document.getElementById('ufNew').value;
      const r = await authPost('/api/auth/password', {
        id: u.id, old_password: oldEl ? oldEl.value : '', new_password: np,
      });
      document.getElementById('ufBioMsg').textContent = r.ok ? '密码已更新' : (r.error || '更新失败');
      if (r.ok) { document.getElementById('ufNew').value = ''; if (oldEl) oldEl.value = ''; }
    };
    document.getElementById('ufDelete').onclick = async () => {
      if (!confirm(`确认删除账户「${u.display || u.name}」？`)) return;
      const r = await authPost('/api/auth/users/delete', {
        id: u.id, password: document.getElementById('ufDelPass').value,
      });
      if (!r.ok) { document.getElementById('ufBioMsg').textContent = r.error || '删除失败'; return; }
      closeUserSheet();
      if (isSelf) { location.reload(); return; }
      await authRefresh(); settingsShow('account', false); toast('账户已删除');
    };
  }
}

/* ---------- 安全设置页 ---------- */
SET_PAGES.account = { title: '账户', render: authAccountHTML, bind: authAccountBind };

SET_PAGES.security = {
  title: '安全',
  render: () => {
    const u = AUTH.user;
    const fp = AUTH.caps.fingerprint || {};
    const cam = AUTH.caps.camera || {};
    const mins = String(SET_PREFS.screenTimeout ?? '5');
    const seg = [['1', '1 分钟'], ['5', '5 分钟'], ['10', '10 分钟'], ['30', '30 分钟'], ['0', '永不']]
      .map(([v, l]) => `<button data-lock-min="${v}" class="${mins === v ? 'on' : ''}">${l}</button>`).join('');
    return `${sGroup('屏幕锁定', [
        sRow({ icon: 'lock', cls: 'blue', title: '自动锁屏', sub: '无操作后息屏并锁定', right: `<span class="auth-seg" id="secAutoLock">${seg}</span>`, noArrow: true }),
        sRow({ icon: 'power', cls: 'amber', title: '立即锁定', sub: '马上进入锁屏，快捷键 Ctrl+Alt+L', id: 'secLockNow' }),
      ], '息屏后点击屏幕或按任意键唤醒锁屏。没有账户时只息屏，不要求密码。')}
      ${sGroup('生物识别', [
        sRow({ icon: 'fingerprint', cls: 'indigo', title: '指纹登录', sub: fp.detail || '正在检测…',
          right: `<span class="hs-val">${u && u.fingerprint ? '已启用' : (fp.available ? '未启用' : '不可用')}</span>`, id: 'secFpRow' }),
        sRow({ icon: 'camera', cls: 'cyan', title: '摄像头人脸', sub: cam.detail || '正在检测…',
          right: `<span class="hs-val">${u && u.face ? '已启用' : (cam.face_ready ? '未启用' : '不可用')}</span>`, id: 'secFaceRow' }),
      ], '生物识别是便捷登录方式，失败时始终可以退回密码。人脸特征只保存在本机用户目录，不上传网络。')}
      ${sGroup('密码与账户', [
        sRow({ icon: 'shield', cls: 'green', title: '账户与密码', sub: u ? `当前：${escapeHtml(u.display || u.name)}` : '尚未创建账户', go: 'account' }),
        sRow({ icon: 'plus', cls: 'blue', title: '添加或管理账户', sub: '多用户、管理员与密码重置', go: 'account' }),
      ])}
      ${sGroup('系统保护', [
        sRow({ icon: 'shield', cls: 'green', title: '卡死自动恢复', sub: '桌面无响应时自动重启，不影响文件', id: 'secGuard' }),
        sRow({ icon: 'restart', cls: 'amber', title: '恢复模式', sub: '安全模式启动，禁用 AI 与动画', noArrow: true }),
      ])}`;
  },
  bind: async () => {
    const mins = String(SET_PREFS.screenTimeout ?? '5');
    document.querySelectorAll('#secAutoLock [data-lock-min]').forEach(b => {
      b.classList.toggle('on', b.dataset.lockMin === mins);
      b.onclick = () => {
        SET_PREFS.screenTimeout = b.dataset.lockMin;
        saveSetPrefs(); authStartIdle(); settingsShow('security', false);
        toast(Number(b.dataset.lockMin) ? `自动锁屏：${b.textContent}` : '已关闭自动锁屏');
      };
    });
    document.getElementById('secLockNow')?.addEventListener('click', () => lockScreen(false));
    document.getElementById('secGuard')?.addEventListener('click', () => openGuard());
    const u = AUTH.user;
    const fp = AUTH.caps.fingerprint || {};
    const cam = AUTH.caps.camera || {};
    document.getElementById('secFpRow')?.addEventListener('click', async () => {
      if (!u) return toast('先创建账户');
      if (u.fingerprint) { openUserSheet(u.id); return; }
      if (!fp.available) return toast(fp.detail || '指纹不可用');
      toast('请按压指纹传感器 3 次…');
      const r = await authPost('/api/auth/fingerprint/enroll', {});
      toast(r.ok ? '指纹已录入' : (r.error || '录入失败'));
      if (r.ok) { await authRefresh(); settingsShow('security', false); }
    });
    document.getElementById('secFaceRow')?.addEventListener('click', async () => {
      if (!u) return toast('先创建账户');
      if (u.face) { openUserSheet(u.id); return; }
      if (!cam.face_ready) return toast(cam.detail || '摄像头不可用');
      toast('请正对摄像头…');
      const r = await authPost('/api/auth/face/enroll', {});
      toast(r.ok ? '人脸已录入' : (r.error || '录入失败'));
      if (r.ok) { await authRefresh(); settingsShow('security', false); }
    });
  },
};

/* ---------- 全局锁定入口与空闲监听 ---------- */
document.getElementById('btnLock')?.addEventListener('click', () => lockScreen(false));
document.getElementById('btnLockCtl')?.addEventListener('click', () => { closeControl(); lockScreen(false); });
document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.altKey && (e.key === 'l' || e.key === 'L')) {
    e.preventDefault();
    lockScreen(false);
  }
});
['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(ev => {
  document.addEventListener(ev, () => {
    if (AUTH.screenOff) { authWake(); return; }
    authActivity();
  }, { passive: true });
});
document.addEventListener('pointerdown', e => {
  if (!AUTH.screenOff) return;
  e.preventDefault();
  e.stopPropagation();
  authWake();
}, true);

if (!IS_EMBED) {
  authTick();
  setInterval(authTick, 1000);
  authInit();
} else {
  const _ag = document.getElementById('authGate');
  if (_ag) _ag.style.display = 'none';
  document.documentElement.removeAttribute('data-boot');
}

/* ---------------- 保密箱：文件加密与隔离（v4.21） ---------------- */
const VAULT_LOCK_OPTS = [
  { v: 0, t: '不自动锁定' }, { v: 1, t: '1 分钟' }, { v: 5, t: '5 分钟' },
  { v: 10, t: '10 分钟' }, { v: 30, t: '30 分钟' }, { v: 60, t: '1 小时' },
];
const VAULT_UI = { status: null, items: [], view: 'main', preview: null, pickCwd: '/home/nova', pickSel: new Set() };

async function vaultApi(path, body) {
  try {
    const opts = body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
    const r = await fetch(path, opts);
    let j = {};
    try { j = await r.json(); } catch (e) {}
    if (!r.ok) { j.ok = false; j.error = j.error || ('请求失败 (' + r.status + ')'); }
    j.http = r.status;
    return j;
  } catch (e) {
    return { ok: false, error: '无法连接系统后端', http: 0 };
  }
}

function vaultErr(msg) {
  const el = document.getElementById('vaultErr');
  if (el) el.textContent = msg || '';
  else if (msg) toast(msg);
}

function vaultKindIcon(kind) {
  return ({ image: 'image', text: 'doc', pdf: 'pdf', doc: 'doc', archive: 'file', music: 'music', video: 'video' })[kind] || 'file';
}

function vaultTime(ts) {
  try {
    const d = new Date(ts * 1000);
    const p = n => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  } catch (e) { return ''; }
}

async function openVault() {
  if (embedRedirect('vault')) return;
  VAULT_UI.view = 'main';
  VAULT_UI.preview = null;
  VAULT_UI.pickSel = new Set();
  openPanel('保密箱', `<button class="pbtn" id="btnVaultHelp" title="使用说明">${icon('info')}</button>`);
  const help = document.getElementById('btnVaultHelp');
  if (help) help.addEventListener('click', () => {
    alert('保密箱使用说明\n\n1. 首次使用：设置保密箱口令（至少 4 位），系统生成 256 位随机主密钥。\n2. 添加文件：点击「添加文件」选择，或在文件管理器点击文件右侧的锁图标。文件会加密后从原目录移除（文件夹会连同子文件一起移入）。\n3. 查看与提取：解锁后可在线预览文本、图片与视频；「提取」会把文件解密到指定目录。\n4. 锁定：可手动锁定；锁屏或退出登录时自动锁定；无操作超过设定时间自动锁定。\n5. 注意：口令无法找回，忘记口令将无法解密文件。');
  });
  await vaultRender();
}

async function vaultRender() {
  const body = document.getElementById('panelBody');
  if (!body) return;
  const st = await vaultApi('/api/vault/status');
  VAULT_UI.status = st;
  if (!st || !st.ok) {
    body.innerHTML = `<div class="vault-wrap"><div class="vault-empty">${icon('lock')}<b>无法读取保密箱状态</b><span>${escapeHtml((st && st.error) || '')}</span></div></div>`;
    return;
  }
  if (!st.initialized) return vaultRenderSetup(st);
  if (!st.unlocked) return vaultRenderLocked(st);
  const data = await vaultApi('/api/vault/list');
  if (!data.ok) {
    // 可能刚好被自动锁定
    const st2 = await vaultApi('/api/vault/status');
    if (st2 && st2.ok) VAULT_UI.status = st2;
    return (st2 && st2.unlocked) ? vaultRender() : vaultRenderLocked(st2 || st);
  }
  VAULT_UI.items = data.items || [];
  if (VAULT_UI.view === 'picker') return vaultRenderPicker(st);
  if (VAULT_UI.view === 'preview') return vaultRenderPreview(VAULT_UI.preview);
  return vaultRenderUnlocked(st, data);
}

function vaultRenderSetup() {
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap">
      <div class="vault-hero">
        <div class="vault-badge">${icon('lock')}</div>
        <h3>创建保密箱</h3>
        <p>保密箱用 AES-256 加密文件后移入隔离存储，并从原目录中移除。只有输入保密箱口令才能查看或提取。</p>
      </div>
      <div class="vault-card">
        <label class="vault-label">设置保密箱口令（至少 4 位）</label>
        <input class="vault-input" id="vaultSetupPw" type="password" autocomplete="new-password" placeholder="输入口令">
        <input class="vault-input" id="vaultSetupPw2" type="password" autocomplete="new-password" placeholder="再次输入口令">
        <button class="vault-btn primary" id="vaultSetupGo">创建并解锁</button>
        <div class="vault-err" id="vaultErr"></div>
      </div>
      <div class="vault-tips">
        <div class="vault-tip">${icon('shield')}<span>主密钥由口令经 PBKDF2（20 万次）派生密钥包裹，文件内容与文件名索引都加密保存在磁盘。</span></div>
        <div class="vault-tip">${icon('lock')}<span>忘记口令无法找回文件；锁屏或退出登录时保密箱会自动重新锁定。</span></div>
      </div>
    </div>`;
  const btn = document.getElementById('vaultSetupGo');
  const go = async () => {
    const a = document.getElementById('vaultSetupPw').value;
    const b = document.getElementById('vaultSetupPw2').value;
    if (a.length < 4) return vaultErr('口令至少需要 4 位');
    if (a !== b) return vaultErr('两次输入的口令不一致');
    vaultErr('');
    btn.disabled = true; btn.textContent = '正在生成密钥并加密…';
    const r = await vaultApi('/api/vault/setup', { password: a });
    if (!r.ok) { btn.disabled = false; btn.textContent = '创建并解锁'; return vaultErr(r.error || '创建失败'); }
    toast('保密箱已创建');
    VAULT_UI.view = 'main';
    vaultRender();
  };
  btn.addEventListener('click', go);
  ['vaultSetupPw', 'vaultSetupPw2'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  });
}

function vaultRenderLocked(st) {
  const CN = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十'];
  const cnt = st.count ? `已加密保存 ${st.count} 个文件 · ${human(st.bytes)}` : '保密箱中暂无文件';
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap">
      <div class="vault-hero locked">
        <div class="vault-badge">${icon('lock')}</div>
        <h3>保密箱已锁定</h3>
        <p>${cnt}。输入保密箱口令后查看与提取。</p>
      </div>
      <div class="vault-card">
        <input class="vault-input" id="vaultPw" type="password" autocomplete="current-password" placeholder="输入保密箱口令">
        <button class="vault-btn primary" id="vaultUnlockGo">解锁</button>
        <div class="vault-err" id="vaultErr"></div>
      </div>
      <div class="vault-tips">
        <div class="vault-tip">${icon('shield')}<span>加密文件保存在隔离目录，未解锁时连文件名也无法读取。</span></div>
      </div>
    </div>`;
  const btn = document.getElementById('vaultUnlockGo');
  const pw = document.getElementById('vaultPw');
  const go = async () => {
    const val = pw.value;
    if (!val) return vaultErr('请输入保密箱口令');
    vaultErr('');
    btn.disabled = true; btn.textContent = '正在校验…';
    const r = await vaultApi('/api/vault/unlock', { password: val });
    if (!r.ok) { btn.disabled = false; btn.textContent = '解锁'; pw.value = ''; return vaultErr(r.error || '解锁失败'); }
    VAULT_UI.view = 'main';
    toast('保密箱已解锁');
    vaultRender();
  };
  btn.addEventListener('click', go);
  pw.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  setTimeout(() => { try { pw.focus(); } catch (e) {} }, 60);
}

function vaultRenderUnlocked(st, data) {
  const items = data.items || [];
  const total = items.reduce((a, b) => a + (b.size || 0), 0);
  const autoSec = Number(st.autolock || 0);
  const opts = VAULT_LOCK_OPTS.slice();
  if (!opts.some(o => o.v * 60 === autoSec)) opts.push({ v: Math.round(autoSec / 60), t: (autoSec / 60) + ' 分钟' });
  const rows = items.length ? items.map(it => `
    <div class="vrow" data-id="${escapeHtml(String(it.id))}">
      <span class="vico ${escapeHtml(String(it.kind))}">${icon(vaultKindIcon(it.kind))}</span>
      <span class="vmain"><b>${escapeHtml(String(it.name))}</b><em>${human(it.size)} · ${vaultTime(it.added)}</em></span>
      <button class="vbtn" data-vact="preview" data-vid="${escapeHtml(String(it.id))}" title="预览">${icon('search')}</button>
      <button class="vbtn" data-vact="extract" data-vid="${escapeHtml(String(it.id))}" title="提取到磁盘">${icon('down')}</button>
      <button class="vbtn danger" data-vact="delete" data-vid="${escapeHtml(String(it.id))}" title="彻底删除">${icon('trash')}</button>
    </div>`).join('') : `
    <div class="vault-empty">${icon('shield')}<b>保密箱是空的</b><span>点击「添加文件」，或在文件管理器里点击文件右侧的锁图标移入。</span></div>`;
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap">
      <div class="vault-summary">
        <div class="vault-sum-stat">${icon('lock')}<b>${items.length}</b><span>个文件 · ${human(total)}</span></div>
        <div class="vault-sum-actions">
          <button class="vault-btn primary sm" id="vaultAdd">${icon('plus')}添加文件</button>
          <button class="vault-btn sm" id="vaultLock">${icon('lock')}锁定</button>
        </div>
      </div>
      <div class="vault-toolbar">
        <label class="vault-label" for="vaultAuto">自动锁定</label>
        <select class="vault-select" id="vaultAuto">${opts.map(o => `<option value="${o.v}" ${(autoSec === o.v * 60) ? 'selected' : ''}>${escapeHtml(o.t)}</option>`).join('')}</select>
        <span class="vault-note">${icon('shield')}文件已从原目录移除并加密存放</span>
      </div>
      ${items.length ? `<div class="vault-list">${rows}</div>` : rows}
      <div class="vault-foot">
        <button class="vault-link" id="vaultPwBtn">修改口令</button>
        <span>加密算法 AES-256-CBC + PBKDF2 + HMAC-SHA256</span>
      </div>
    </div>`;
  document.getElementById('vaultAdd').addEventListener('click', () => {
    VAULT_UI.view = 'picker';
    VAULT_UI.pickCwd = '/home/nova';
    VAULT_UI.pickSel = new Set();
    vaultRender();
  });
  document.getElementById('vaultLock').addEventListener('click', async () => {
    await vaultApi('/api/vault/lock', {});
    toast('保密箱已锁定');
    VAULT_UI.view = 'main';
    vaultRender();
  });
  document.getElementById('vaultAuto').addEventListener('change', async e => {
    const m = parseInt(e.target.value, 10) || 0;
    const r = await vaultApi('/api/vault/autolock', { minutes: m });
    if (!r.ok) { toast(r.error || '设置失败'); vaultRender(); return; }
    toast(m ? `已设置 ${m} 分钟无操作自动锁定` : '已关闭自动锁定');
  });
  document.getElementById('vaultPwBtn').addEventListener('click', vaultChangePw);
  $$('.vbtn[data-vact]', document.getElementById('panelBody')).forEach(b => {
    b.addEventListener('click', ev => {
      ev.stopPropagation();
      const id = b.dataset.vid, act = b.dataset.vact;
      if (act === 'preview') vaultPreview(id);
      else if (act === 'extract') vaultExtract(id);
      else if (act === 'delete') {
        const it = VAULT_UI.items.find(x => x.id === id);
        vaultDelete(it || { id, name: id });
      }
    });
  });
  $$('.vrow', document.getElementById('panelBody')).forEach(row => {
    row.addEventListener('dblclick', () => vaultPreview(row.dataset.id));
  });
}

async function vaultChangePw() {
  const old = prompt('输入原保密箱口令');
  if (old === null) return;
  const n1 = prompt('输入新口令（至少 4 位）');
  if (!n1) return;
  const n2 = prompt('再次输入新口令');
  if (n1 !== n2) { toast('两次输入不一致'); return; }
  const r = await vaultApi('/api/vault/password', { old, new: n1 });
  toast(r.ok ? '口令已修改' : (r.error || '修改失败'));
}

async function vaultPreview(id) {
  const r = await vaultApi('/api/vault/preview?id=' + encodeURIComponent(id));
  if (!r.ok) {
    toast(r.error || '预览失败');
    if (r.status && r.status.unlocked === false) { VAULT_UI.view = 'main'; vaultRender(); }
    return;
  }
  VAULT_UI.view = 'preview';
  VAULT_UI.preview = r;
  vaultRender();
}

function vaultRenderPreview(prev) {
  if (!prev) { VAULT_UI.view = 'main'; return vaultRender(); }
  let inner = '';
  if (prev.mode === 'text') {
    inner = `<pre class="vault-pre">${escapeHtml(String(prev.content || ''))}</pre>`;
  } else if (prev.mode === 'media') {
    if (/\.(mp4|webm|m4v)$/i.test(prev.name || '')) {
      inner = `<div class="vault-imgbox"><video class="vault-video" src="${prev.url}" controls playsinline></video></div>`;
    } else {
      inner = `<div class="vault-imgbox"><img src="${prev.url}" alt="${escapeHtml(String(prev.name || ''))}"></div>`;
    }
  } else {
    inner = `<div class="vault-empty">${icon('file')}<b>${escapeHtml(String(prev.name || ''))}</b><span>${escapeHtml(String(prev.note || '该文件不支持在线预览'))}</span></div>`;
  }
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap">
      <div class="vault-prevhead">
        <button class="vault-btn sm" id="vaultPrevBack">${icon('back')}返回列表</button>
        <b class="vault-prevname">${escapeHtml(String(prev.name || ''))}</b>
        <button class="vault-btn sm" id="vaultPrevExtract">${icon('down')}提取</button>
      </div>
      <div class="vault-prevbody">${inner}</div>
    </div>`;
  document.getElementById('vaultPrevBack').addEventListener('click', () => {
    VAULT_UI.view = 'main'; VAULT_UI.preview = null; vaultRender();
  });
  const ex = document.getElementById('vaultPrevExtract');
  if (ex) ex.addEventListener('click', () => vaultExtract(prev.id));
}

async function vaultExtract(id) {
  const dest = prompt('提取到哪个文件夹？（输入目录路径）', '/home/nova/Downloads');
  if (dest === null) return;
  const r = await vaultApi('/api/vault/extract', { id, dest: (dest || '').trim() || '/home/nova/Downloads' });
  if (!r.ok) {
    toast(r.error || '提取失败');
    if (r.status && r.status.unlocked === false) { VAULT_UI.view = 'main'; vaultRender(); }
    return;
  }
  toast('已提取到 ' + r.path);
}

async function vaultDelete(it) {
  if (!confirm(`彻底删除「${it.name}」？此操作不可恢复。`)) return;
  const r = await vaultApi('/api/vault/delete', { id: it.id });
  if (!r.ok) { toast(r.error || '删除失败'); vaultRender(); return; }
  toast('已删除');
  if (VAULT_UI.view === 'preview') { VAULT_UI.view = 'main'; VAULT_UI.preview = null; }
  vaultRender();
}

async function vaultMovePaths(paths, onDone) {
  const st = await vaultApi('/api/vault/status');
  if (!st.ok) { toast('保密箱不可用'); return; }
  if (!st.initialized) { toast('请先在保密箱中创建口令'); openApp('vault'); return; }
  if (!st.unlocked) { toast('请先解锁保密箱'); openApp('vault'); return; }
  toast('正在加密并移入…');
  const r = await vaultApi('/api/vault/add', { paths, move: true });
  if (!r.ok) {
    toast(r.error || '移入失败');
    if (r.status && r.status.unlocked === false) openApp('vault');
    return;
  }
  toast(`已移入保密箱：${r.count} 个文件`);
  if (r.errors && r.errors.length) setTimeout(() => toast(r.errors[0]), 1200);
  if (typeof onDone === 'function') onDone();
}

async function vaultRenderPicker(st) {
  const cwd = VAULT_UI.pickCwd || '/home/nova';
  let data = await vaultApi('/api/fs/list?path=' + encodeURIComponent(cwd));
  if (!data || !data.entries) data = { path: '/home/nova', entries: [] };
  VAULT_UI.pickCwd = data.path;
  const crumbs = data.path.split('/').filter(Boolean);
  let acc = '';
  const crumbHtml = ['<span class="crumb" data-vpath="/">根</span>'].concat(crumbs.map(c => {
    acc += '/' + c;
    return `<span class="crumb" data-vpath="${escapeHtml(acc)}">${escapeHtml(c)}</span>`;
  })).join('<span style="opacity:.35">/</span>');
  const entries = data.entries.map(e => {
    const sel = VAULT_UI.pickSel.has(e.path);
    return `<div class="frow pick ${e.type} ${sel ? 'sel' : ''}" data-vpick="${escapeHtml(e.path)}" data-vtype="${e.type}">
      <span class="vcheck">${sel ? icon('shield') : ''}</span>
      ${icon(e.type === 'dir' ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : 'file'))}
      <span class="fname">${escapeHtml(e.name)}</span>
      <span class="fmeta">${e.type === 'dir' ? '文件夹（整个移入）' : human(e.size)}</span>
    </div>`;
  }).join('') || '<div class="frow"><span class="fname" style="opacity:.5">空目录</span></div>';
  const n = VAULT_UI.pickSel.size;
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap">
      <div class="vault-prevhead">
        <button class="vault-btn sm" id="vaultPickCancel">${icon('back')}返回</button>
        <b class="vault-prevname">选择要移入保密箱的文件</b>
        <button class="vault-btn sm primary" id="vaultPickGo" ${n ? '' : 'disabled'}>${icon('lock')}移入 (${n})</button>
      </div>
      <div class="crumbs">${crumbHtml}</div>
      <div class="vault-note2">${icon('info')}点击文件或文件夹选中；文件夹会连同子文件一起移入，原文件加密后从磁盘删除。</div>
      <div class="filelist">${entries}</div>
    </div>`;
  document.getElementById('vaultPickCancel').addEventListener('click', () => {
    VAULT_UI.view = 'main'; VAULT_UI.pickSel = new Set(); vaultRender();
  });
  $$('.crumb', document.getElementById('panelBody')).forEach(c => c.addEventListener('click', () => {
    VAULT_UI.pickCwd = c.dataset.vpath; VAULT_UI.pickSel = new Set(); vaultRender();
  }));
  $$('.frow[data-vpick]', document.getElementById('panelBody')).forEach(row => {
    row.addEventListener('click', () => {
      const p = row.dataset.vpick;
      if (VAULT_UI.pickSel.has(p)) VAULT_UI.pickSel.delete(p);
      else VAULT_UI.pickSel.add(p);
      const on = VAULT_UI.pickSel.has(p);
      row.classList.toggle('sel', on);
      const chk = row.querySelector('.vcheck');
      if (chk) chk.innerHTML = on ? icon('shield') : '';
      const nn = VAULT_UI.pickSel.size;
      const g = document.getElementById('vaultPickGo');
      if (g) { g.disabled = !nn; g.innerHTML = `${icon('lock')}移入 (${nn})`; }
    });
    row.addEventListener('dblclick', () => {
      if (row.dataset.vtype === 'dir') {
        VAULT_UI.pickCwd = row.dataset.vpick;
        VAULT_UI.pickSel = new Set();
        vaultRender();
      } else {
        VAULT_UI.pickSel = new Set([row.dataset.vpick]);
        const g = document.getElementById('vaultPickGo');
        if (g) g.click();
      }
    });
  });
  document.getElementById('vaultPickGo').addEventListener('click', async () => {
    const paths = [...VAULT_UI.pickSel];
    if (!paths.length) return;
    const g = document.getElementById('vaultPickGo');
    g.disabled = true; g.innerHTML = `${icon('lock')}正在加密…`;
    const r = await vaultApi('/api/vault/add', { paths, move: true });
    if (!r.ok) {
      toast(r.error || '移入失败');
      g.disabled = false;
      if (r.status && r.status.unlocked === false) { VAULT_UI.view = 'main'; vaultRender(); }
      return;
    }
    toast(`已移入保密箱：${r.count} 个文件`);
    if (r.errors && r.errors.length) toast(r.errors[0]);
    VAULT_UI.view = 'main';
    VAULT_UI.pickSel = new Set();
    vaultRender();
  });
}


/* ---------------- 文件互传（v4.22 Relay） ---------------- */
const TRANSFER_UI = {
  status: null, peers: [], jobs: [], received: [], inbox: '',
  peerId: '', filePath: '', code: '',
  timer: null, jobTimer: null, view: 'main', pickCwd: '/home/nova',
};

async function transferApi(path, body) {
  try {
    const opts = body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
    const r = await fetch(path, opts);
    let j = {};
    try { j = await r.json(); } catch (e) {}
    if (!r.ok) { j.ok = false; j.error = j.error || ('请求失败 (' + r.status + ')'); }
    j.http = r.status;
    return j;
  } catch (e) {
    return { ok: false, error: '无法连接系统后端', http: 0 };
  }
}

function transferFmtTime(ts) {
  try {
    const d = new Date(Number(ts) * 1000);
    const p = n => String(n).padStart(2, '0');
    return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  } catch (e) { return ''; }
}

function transferStopPoll() {
  if (TRANSFER_UI.timer) { clearInterval(TRANSFER_UI.timer); TRANSFER_UI.timer = null; }
  if (TRANSFER_UI.jobTimer) { clearTimeout(TRANSFER_UI.jobTimer); TRANSFER_UI.jobTimer = null; }
}

function transferScheduleJobs() {
  if (TRANSFER_UI.jobTimer) { clearTimeout(TRANSFER_UI.jobTimer); TRANSFER_UI.jobTimer = null; }
  if (!(TRANSFER_UI.jobs || []).some(j => j.state === 'sending')) return;
  TRANSFER_UI.jobTimer = setTimeout(async () => {
    if (!document.getElementById('trJobs')) return;
    const r = await transferApi('/api/transfer/jobs');
    if (!r.ok || !document.getElementById('trJobs')) return;
    TRANSFER_UI.jobs = r.jobs || [];
    transferRenderJobs();
    if (TRANSFER_UI.jobs.some(j => j.state === 'sending')) transferScheduleJobs();
    else transferPoll();
  }, 400);
}

async function trCopy(text) {
  let ok = false;
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); ok = true; }
  } catch (e) {}
  if (!ok) {
    try {
      const ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.focus(); ta.select();
      ok = document.execCommand('copy');
      document.body.removeChild(ta);
    } catch (e) { ok = false; }
  }
  toast(ok ? '已复制互传地址' : '自动复制不可用，请长按或手动选择地址');
}

async function openTransfer(prefillPath) {
  if (embedRedirect('transfer', prefillPath)) return;
  TRANSFER_UI.view = 'main';
  TRANSFER_UI.pickCwd = '/home/nova';
  if (prefillPath) TRANSFER_UI.filePath = prefillPath;
  TRANSFER_UI.peerId = '';
  TRANSFER_UI.code = '';
  openPanel('文件互传', `<button class="pbtn" id="btnTrHelp" title="使用说明">${icon('info')}</button>`);
  const help = document.getElementById('btnTrHelp');
  if (help) help.addEventListener('click', () => {
    alert('文件互传使用说明\n\n1. 两台设备都打开「文件互传」并连接同一 Wi-Fi / 局域网，会自动互相发现（也可用「IP:端口」手动添加）。\n2. 发送：在本机选择文件 → 选接收设备 → 输入对方界面上显示的 6 位接收码 → 发送。\n3. 手机 / 其他电脑：连接同一网络后，用浏览器打开本机显示的「浏览器互传地址」，输入接收码后直接选文件上传。\n4. 收到的文件保存在「下载 / 互传」，同名文件自动编号，不会覆盖。\n5. 传输直接在本机与对方设备之间进行，不经过任何云端服务器。');
  });
  await transferRender();
}

async function transferRender() {
  const body = document.getElementById('panelBody');
  if (!body) return;
  if (TRANSFER_UI.view === 'picker') return transferRenderPicker();
  transferStopPoll();
  body.innerHTML = `
    <div class="vault-wrap tr-wrap" id="trRoot">
      <div class="vault-hero">
        <div class="vault-badge tr-badge">${icon('transfer')}</div>
        <h3>文件互传</h3>
        <p>同一局域网内，ploxOS 设备之间点对点直传；手机或电脑用浏览器打开下方地址也能直接发文件。</p>
      </div>
      <div class="vault-card tr-local">
        <div class="tr-local-head">
          <div><div class="vault-label">本机设备</div><b id="trDevName">…</b></div>
          <button class="vault-btn sm" id="trRename">改名</button>
        </div>
        <div class="tr-code-row">
          <div><div class="vault-label">接收码（对方发送时输入）</div><div class="tr-code" id="trCode">••••••</div></div>
          <button class="vault-btn sm" id="trResetCode">${icon('restart')}重新生成</button>
        </div>
        <div class="tr-urlbox">
          <div class="vault-label">浏览器互传地址（手机 / 其他电脑连接同一网络后打开）</div>
          <div id="trUrls"></div>
        </div>
      </div>
      <div class="vault-card">
        <div class="tr-sec-title">${icon('up2')}<span>发送文件</span></div>
        <div class="tr-filepick">
          <button class="vault-btn" id="trPick">${icon('folder')}选择文件</button>
          <span id="trFilePath" class="tr-filepath">尚未选择文件</span>
        </div>
        <div class="vault-label">选择接收设备</div>
        <div class="tr-peers" id="trPeers"></div>
        <div class="tr-addrow">
          <input class="vault-input" id="trAddr" placeholder="手动添加：IP 或 IP:端口（如 192.168.1.20:8799）">
          <button class="vault-btn sm" id="trAddPeer">添加</button>
          <button class="vault-btn sm" id="trRefresh" title="立即搜索设备">${icon('restart')}刷新</button>
        </div>
        <div class="tr-coderow">
          <input class="vault-input tr-codeinput" id="trPeerCode" inputmode="numeric" maxlength="6" placeholder="对方 6 位接收码" autocomplete="off">
          <button class="vault-btn primary" id="trSend">${icon('transfer')}发送</button>
        </div>
        <div class="vault-err" id="trErr"></div>
      </div>
      <div class="vault-card">
        <div class="tr-sec-title">${icon('restart')}<span>传输任务</span></div>
        <div class="tr-jobs" id="trJobs"></div>
      </div>
      <div class="vault-card">
        <div class="tr-sec-title"><span class="tr-sectleft">${icon('down')}收到的文件</span><button class="vault-link" id="trOpenInbox">打开文件夹</button></div>
        <div class="tr-received" id="trReceived"></div>
      </div>
      <div class="vault-foot"><span>点对点直传，不经过云端</span><span>接收目录：下载 / 互传</span></div>
    </div>`;

  $('#trPeerCode').value = TRANSFER_UI.code || '';
  const fp = $('#trFilePath');
  if (TRANSFER_UI.filePath) { fp.textContent = TRANSFER_UI.filePath.split('/').pop(); fp.title = TRANSFER_UI.filePath; }

  $('#trPeerCode').addEventListener('input', e => {
    TRANSFER_UI.code = e.target.value.replace(/\D/g, '').slice(0, 6);
    if (e.target.value !== TRANSFER_UI.code) e.target.value = TRANSFER_UI.code;
  });
  $('#trPick').addEventListener('click', () => {
    TRANSFER_UI.view = 'picker'; TRANSFER_UI.pickCwd = '/home/nova';
    transferStopPoll(); transferRenderPicker();
  });
  $('#trResetCode').addEventListener('click', async () => {
    if (!confirm('重新生成接收码后，之前记下的旧接收码将全部失效。继续？')) return;
    const r = await transferApi('/api/transfer/code/reset', {});
    if (!r.ok) return toast(r.error || '生成失败');
    toast('已生成新的接收码');
    transferPoll();
  });
  $('#trRename').addEventListener('click', async () => {
    const cur = (TRANSFER_UI.status && TRANSFER_UI.status.name) || '';
    const name = prompt('给这台设备起个名字（同一局域网内显示）', cur);
    if (name === null) return;
    const r = await transferApi('/api/transfer/name', { name });
    if (!r.ok) return toast(r.error || '改名失败');
    toast('设备名称已更新');
    transferPoll();
  });
  $('#trRefresh').addEventListener('click', async () => {
    await transferApi('/api/transfer/refresh', {});
    toast('正在搜索局域网设备…');
    setTimeout(() => { if (document.getElementById('trRoot')) transferPoll().catch(() => {}); }, 500);
    setTimeout(() => { if (document.getElementById('trRoot')) transferPoll().catch(() => {}); }, 1500);
  });
  $('#trAddPeer').addEventListener('click', async () => {
    const inp = $('#trAddr');
    const addr = (inp.value || '').trim();
    if (!addr) { $('#trErr').textContent = '请输入对方的 IP 或 IP:端口'; return; }
    const btn = $('#trAddPeer'); btn.disabled = true;
    const r = await transferApi('/api/transfer/peer/add', { addr });
    btn.disabled = false;
    if (!r.ok) { $('#trErr').textContent = r.error || '添加失败'; return; }
    $('#trErr').textContent = '';
    inp.value = '';
    toast('已添加设备：' + ((r.peer && r.peer.name) || addr));
    transferPoll();
  });
  $('#trAddr').addEventListener('keydown', e => { if (e.key === 'Enter') $('#trAddPeer').click(); });
  $('#trOpenInbox').addEventListener('click', () => {
    const inbox = TRANSFER_UI.inbox || (TRANSFER_UI.status && TRANSFER_UI.status.inbox) || '';
    if (inbox) openFiles(inbox);
  });
  $('#trUrls').addEventListener('click', e => {
    const b = e.target.closest('[data-tr-copy]');
    if (b) trCopy(b.dataset.trCopy || '');
  });
  $('#trPeers').addEventListener('click', async e => {
    const del = e.target.closest('[data-peer-del]');
    if (del) {
      e.stopPropagation();
      const id = del.dataset.peerDel;
      if (!confirm('从设备列表移除这个手动添加的设备？')) return;
      const r = await transferApi('/api/transfer/peer/remove', { id });
      if (!r.ok) toast(r.error || '移除失败');
      else toast('已移除设备');
      transferPoll();
      return;
    }
    const el = e.target.closest('[data-peer]');
    if (!el) return;
    const p = TRANSFER_UI.peers.find(x => x.id === el.dataset.peer);
    if (p && !p.online) { toast('该设备当前离线，请确认对方已打开文件互传'); return; }
    TRANSFER_UI.peerId = el.dataset.peer;
    transferRenderPeers();
  });
  $('#trReceived').addEventListener('click', async e => {
    const b = e.target.closest('[data-tr-del]');
    if (!b) return;
    const name = b.dataset.trDel;
    if (!confirm(`删除收到的文件「${name}」？`)) return;
    const r = await transferApi('/api/transfer/received/delete', { name });
    if (!r.ok) toast(r.error || '删除失败'); else toast('已删除');
    transferPoll();
  });
  $('#trSend').addEventListener('click', async () => {
    const errEl = $('#trErr');
    const path = TRANSFER_UI.filePath;
    const peer = (TRANSFER_UI.peers || []).find(p => p.id === TRANSFER_UI.peerId);
    const code = ($('#trPeerCode').value || '').trim();
    if (!path) { errEl.textContent = '请先选择要发送的文件'; return; }
    if (!peer) { errEl.textContent = '请选择接收设备（也可以手动添加对方 IP）'; return; }
    if (!peer.online) { errEl.textContent = '该设备当前离线'; return; }
    if (!/^\d{6}$/.test(code)) { errEl.textContent = '请输入对方设备显示的 6 位数字接收码'; return; }
    errEl.textContent = '';
    const btn = $('#trSend'); btn.disabled = true;
    const r = await transferApi('/api/transfer/send', { peer: peer.id, path, code });
    btn.disabled = false;
    if (!r.ok) { errEl.textContent = r.error || '发送失败'; return; }
    toast('开始发送：' + path.split('/').pop());
    TRANSFER_UI.filePath = ''; TRANSFER_UI.code = '';
    const fi = $('#trFilePath'); if (fi) { fi.textContent = '尚未选择文件'; fi.title = ''; }
    $('#trPeerCode').value = '';
    transferPoll();
  });

  await transferPoll();
  if (!TRANSFER_UI.timer) {
    TRANSFER_UI.timer = setInterval(() => {
      if (document.hidden) return;
      if (!document.getElementById('trRoot')) { transferStopPoll(); return; }
      transferPoll().catch(() => {});
    }, 2500);
  }
}

function transferRenderLocal() {
  const st = TRANSFER_UI.status;
  if (!st || !st.ok) return;
  const dn = document.getElementById('trDevName'); if (dn) dn.textContent = st.name || 'ploxOS';
  const cd = document.getElementById('trCode'); if (cd) cd.textContent = st.code || '••••••';
  const ub = document.getElementById('trUrls');
  if (ub) {
    const urls = st.urls || [];
    ub.innerHTML = urls.length
      ? urls.map(u => `<div class="tr-urlrow"><code class="tr-url">${escapeHtml(u)}</code><button class="vault-btn sm" data-tr-copy="${escapeHtml(u)}">复制</button></div>`).join('')
      : `<div class="tr-empty sm">未检测到局域网地址（当前可能离线，或只有回环网卡）</div>`;
  }
}

function transferRenderPeers() {
  const el = document.getElementById('trPeers');
  if (!el) return;
  const list = TRANSFER_UI.peers || [];
  if (!list.length) {
    el.innerHTML = `<div class="tr-empty sm">还没有发现设备。请确认对方也打开了「文件互传」，或在下方手动添加对方的 IP:端口。</div>`;
    return;
  }
  el.innerHTML = list.map(p => {
    const sel = p.id === TRANSFER_UI.peerId;
    return `<div class="tr-peer ${p.online ? '' : 'off'} ${sel ? 'sel' : ''}" data-peer="${escapeHtml(p.id)}">
      <span class="tr-dot ${p.online ? 'on' : ''}"></span>
      <div class="tr-pmain"><b>${escapeHtml(p.name || 'ploxOS')}</b><span>${escapeHtml(p.ip || '')}:${Number(p.port) || 0}${p.manual ? ' · 手动' : ''}</span></div>
      <span class="tr-pstate">${p.online ? '在线' : '离线'}</span>
      ${p.manual ? `<button class="tr-pdel" data-peer-del="${escapeHtml(p.id)}" title="移除设备">${icon('close')}</button>` : ''}
    </div>`;
  }).join('');
}

function transferRenderJobs() {
  const el = document.getElementById('trJobs');
  if (!el) return;
  const jobs = TRANSFER_UI.jobs || [];
  if (!jobs.length) {
    el.innerHTML = `<div class="tr-empty sm">还没有发送任务。选择文件、设备并输入对方接收码即可开始。</div>`;
  } else {
    el.innerHTML = jobs.slice(0, 8).map(j => {
      const sending = j.state === 'sending';
      const pct = sending ? Math.max(0, Math.min(99, Number(j.progress) || 0)) : (j.state === 'done' ? 100 : Number(j.progress) || 0);
      const stateTxt = sending ? `正在发送… ${pct}%` : (j.state === 'done' ? '已发送 ✓' : '失败：' + escapeHtml(j.error || '未知错误'));
      const extra = j.state === 'done' && j.saved_as && j.saved_as !== j.name
        ? `对方保存为 ${escapeHtml(j.saved_as)}`
        : `${human(Number(j.sent) || 0)} / ${human(Number(j.size) || 0)}`;
      return `<div class="tr-job ${j.state}">
        <div class="tr-jhead"><b>${escapeHtml(j.name || '文件')}</b><span>${human(Number(j.size) || 0)} · → ${escapeHtml(j.peer_name || j.peer_addr || '')}</span></div>
        <div class="tr-prog"><i style="width:${pct}%"></i></div>
        <div class="tr-jfoot ${j.state}"><span>${stateTxt}</span><span>${extra}</span></div>
      </div>`;
    }).join('');
  }
  transferScheduleJobs();
}

function transferRenderReceived() {
  const el = document.getElementById('trReceived');
  if (!el) return;
  const items = TRANSFER_UI.received || [];
  el.innerHTML = items.length ? items.slice(0, 12).map(it => `<div class="tr-ritem">
      <div class="tr-rmain"><b>${escapeHtml(it.name || it.file || '')}</b><span>${human(Number(it.size) || 0)} · 来自 ${escapeHtml(it.from || '未知设备')} · ${escapeHtml(transferFmtTime(it.ts))}</span></div>
      <button class="fbtn" data-tr-del="${escapeHtml(it.file || it.name || '')}" title="删除文件">${icon('trash')}</button>
    </div>`).join('')
    : `<div class="tr-empty sm">还没有收到文件。对方发送或浏览器上传后会出现在这里，保存在「下载 / 互传」。</div>`;
}

async function transferPoll() {
  if (!document.getElementById('trRoot')) return;
  const [st, pr, jb, rc] = await Promise.all([
    transferApi('/api/transfer/status'),
    transferApi('/api/transfer/peers'),
    transferApi('/api/transfer/jobs'),
    transferApi('/api/transfer/received'),
  ]);
  if (!document.getElementById('trRoot')) return;
  if (st.ok) { TRANSFER_UI.status = st; transferRenderLocal(); }
  if (pr.ok) {
    const list = pr.peers || [];
    TRANSFER_UI.peers = list;
    if (TRANSFER_UI.peerId && !list.some(p => p.id === TRANSFER_UI.peerId)) TRANSFER_UI.peerId = '';
    if (!TRANSFER_UI.peerId) {
      const on = list.find(p => p.online);
      if (on) TRANSFER_UI.peerId = on.id;
    }
    transferRenderPeers();
  }
  if (jb.ok) { TRANSFER_UI.jobs = jb.jobs || []; transferRenderJobs(); }
  if (rc.ok) { TRANSFER_UI.received = rc.items || []; TRANSFER_UI.inbox = rc.inbox || TRANSFER_UI.inbox; transferRenderReceived(); }
}

async function transferRenderPicker() {
  const cwd = TRANSFER_UI.pickCwd || '/home/nova';
  let data = await transferApi('/api/fs/list?path=' + encodeURIComponent(cwd));
  if (!data || !data.entries) data = { path: '/home/nova', entries: [] };
  TRANSFER_UI.pickCwd = data.path;
  const crumbs = data.path.split('/').filter(Boolean);
  let acc = '';
  const crumbHtml = ['<span class="crumb" data-trpath="/">根</span>'].concat(crumbs.map(c => {
    acc += '/' + c;
    return `<span class="crumb" data-trpath="${escapeHtml(acc)}">${escapeHtml(c)}</span>`;
  })).join('<span style="opacity:.35">/</span>');
  const entries = (data.entries || []).map(e => {
    const ico = e.type === 'dir' ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : 'file');
    return `<div class="frow pick ${e.type}" data-trpick="${escapeHtml(e.path)}" data-trtype="${e.type}">
      ${icon(ico)}<span class="fname">${escapeHtml(e.name)}</span>
      <span class="fmeta">${e.type === 'dir' ? '文件夹' : human(e.size)}</span>
    </div>`;
  }).join('') || '<div class="frow"><span class="fname" style="opacity:.5">空目录</span></div>';
  document.getElementById('panelBody').innerHTML = `
    <div class="vault-wrap tr-wrap">
      <div class="vault-prevhead">
        <button class="vault-btn sm" id="trPickCancel">${icon('back')}返回</button>
        <b class="vault-prevname">选择要发送的文件</b>
      </div>
      <div class="crumbs">${crumbHtml}</div>
      <div class="vault-note2">${icon('info')}点击文件夹进入；点击文件选中并返回发送页。</div>
      <div class="filelist">${entries}</div>
    </div>`;
  document.getElementById('trPickCancel').addEventListener('click', () => { TRANSFER_UI.view = 'main'; transferRender(); });
  $$('.crumb', document.getElementById('panelBody')).forEach(c => c.addEventListener('click', () => { TRANSFER_UI.pickCwd = c.dataset.trpath; transferRenderPicker(); }));
  $$('.frow[data-trpick]', document.getElementById('panelBody')).forEach(row => row.addEventListener('click', () => {
    if (row.dataset.trtype === 'dir') { TRANSFER_UI.pickCwd = row.dataset.trpick; transferRenderPicker(); }
    else { TRANSFER_UI.filePath = row.dataset.trpick; TRANSFER_UI.view = 'main'; transferRender(); }
  }));
}

/* ---------------- v4.26：嵌入窗口（?embed=<app>）启动与消息桥 ---------------- */
if (IS_EMBED) {
  document.addEventListener('pointerdown', () => embedPost({ type: 'focus' }), true);
  window.addEventListener('focus', () => embedPost({ type: 'focus' }));
  document.addEventListener('keydown', e => {
    if (e.altKey && e.shiftKey && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) {
      e.preventDefault();
      embedPost({ type: 'win-key', key: e.key });
    }
  }, true);
  window.addEventListener('message', e => {
    const d = e.data;
    if (!d || !d.ploxCmd) return;
    if (d.ploxCmd === 'appearance') {
      if (d.theme === 'dark' || d.theme === 'light') { document.documentElement.dataset.theme = d.theme; state.theme = d.theme; }
      if (d.motion === 'full' || d.motion === 'lite' || d.motion === 'off') { document.documentElement.dataset.motion = d.motion; state.motion = d.motion; }
      return;
    }
    if (d.ploxCmd !== 'music' || EMBED_APP !== 'music') return;
    if (d.cmd === 'toggle') toggleMusic();
    else if (d.cmd === 'prev') musicNext(-1);
    else if (d.cmd === 'next') musicNext(1);
  });
  setTimeout(bootEmbedApp, 0);
}

function bootEmbedApp() {
  const app = EMBED_APP;
  const arg = EMBED_ARG;
  embedPost({ type: 'ready' });
  try {
    if (app === 'guard') { openGuard().catch(() => {}); return; }
    if (app === 'defaults') { openDefaultApps(); return; }
    if (app === 'net') { openNetworkSettings(); return; }
    if (app === 'image') { openImageViewer(arg || ''); return; }
    if (app === 'video') { openMediaPlayer('video', arg || ''); return; }
    if (app === 'music') { openMediaPlayer('music', arg || ''); return; }
    if (app === 'editor') {
      if (arg) openFileInEditor(arg).catch(() => openEditor());
      else openEditor();
      return;
    }
    if (app === 'files') { openFiles(arg || state.cwd); return; }
    if (app === 'transfer') { openTransfer(arg || ''); return; }
    if (app === 'compat') { openCompat(); return; }
    openAppLocal(app, arg ? { arg } : undefined);
  } catch (e) {
    openPanel('应用', '');
    const body = $('#panelBody');
    if (body) body.innerHTML = '<div class="media-empty">应用启动失败：' + escapeHtml(String(e && e.message || e)) + '</div>';
  }
}
