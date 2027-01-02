/* ploxOS v2 shell — behavior */
/* v4.28 Nexus：同一份 app.js 同时服务主桌面和多窗口嵌入视图（?embed=<app>） */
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
  check: '<path d="m5 12.5 4.4 4.4L19 7.2"/>',
  download: '<path d="M12 4v11"/><path d="m7.4 10.6 4.6 4.6 4.6-4.6"/><path d="M4.6 19.4h14.8"/>',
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
  copy: '<rect x="8" y="8" width="12" height="12" rx="2.4"/><path d="M16 8V6.4A2.4 2.4 0 0 0 13.6 4H6.4A2.4 2.4 0 0 0 4 6.4v7.2A2.4 2.4 0 0 0 6.4 16H8"/>',
  more: '<circle cx="5" cy="12" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.5" fill="currentColor" stroke="none"/>',
  fingerprint: '<path d="M12 3.4c-3.2 0-5.8 2.6-5.8 5.8v3.6M17.8 9.2c0-3.2-2.6-5.8-5.8-5.8"/><path d="M9.2 9.4c0-1.6 1.2-2.8 2.8-2.8s2.8 1.2 2.8 2.8v3.4c0 3.8-1.6 6.2-3.4 8"/><path d="M6.2 13.2v3.2c0 1.8-.6 3.2-1.4 4.2M17.8 12.8c0 4.4-1.4 7.2-3.2 9M12 9.8v4.2c0 2.4-.6 4.4-1.6 6"/><path d="M14 20.8c1-1.6 1.8-4 1.8-6.8"/>',
  camera: '<rect x="3" y="6.4" width="12.4" height="11.2" rx="3"/><path d="M15.4 10.2 21 7.2v9.6l-5.6-3z"/><circle cx="8.4" cy="12" r="2.4"/>',
  printer: '<path d="M7 8V3.8h10V8"/><rect x="3.4" y="8" width="17.2" height="8.4" rx="2.4"/><path d="M7 13h10v7.4H7z"/><circle cx="17" cy="11.2" r=".8" fill="currentColor" stroke="none"/>',
  code: '<path d="m8.4 7.6-4.8 4.4 4.8 4.4"/><path d="m15.6 7.6 4.8 4.4-4.8 4.4"/><path d="m13.6 5.4-3.2 13.2"/>',
  store: '<path d="M4.4 9.6 5.9 4.4h12.2l1.5 5.2"/><path d="M4.4 9.6a2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0 2.4 2.4 0 0 0 4.8 0"/><path d="M5.6 12v6.2a1.4 1.4 0 0 0 1.4 1.4h10a1.4 1.4 0 0 0 1.4-1.4V12"/><path d="M10 19.6v-4.4h4v4.4"/>',
  down: '<path d="M12 4v10.5"/><path d="M7.4 10.4 12 15l4.6-4.6"/><path d="M5 19.2h14"/>',
  up2: '<path d="M12 19V8.5"/><path d="M7.4 12.6 12 8l4.6 4.6"/><path d="M5 4.8h14"/>',
  wine: '<path d="M7.5 3.5h9l-.8 6.1a3.9 3.9 0 0 1-7.4 0z"/><path d="M12 13.5v6"/><path d="M8.6 20h6.8"/><path d="M8.2 7h7.6"/>',
  bt: '<path d="M7.2 7.2 16.4 16a.6.6 0 0 1 0 .8l-4.6 4v-17.6l4.6 4a.6.6 0 0 1 0 .8L7.2 16.8"/>',
  sun: '<circle cx="12" cy="12" r="3.6"/><path d="M12 2.8v2.2M12 19v2.2M2.8 12H5M19 12h2.2M5.5 5.5l1.6 1.6M16.9 16.9l1.6 1.6M18.5 5.5l-1.6 1.6M7.1 16.9l-1.6 1.6"/>',
  volume: '<path d="M4 9.4h3.4L12 5.6v12.8l-4.6-3.8H4z"/><path d="M15.4 9a4.4 4.4 0 0 1 0 6"/><path d="M17.8 6.6a7.7 7.7 0 0 1 0 10.8"/>',
};

const APPS = [
  { id:'assistant',name:'AI 助手', icon:'spark',   cls:'g-ai',       desc:'PloxAI 0.8B v13F5' },
  { id:'files',    name:'文件',    icon:'folder',   cls:'g-files',    desc:'浏览本地文件' },
  { id:'vault',    name:'保密箱',  icon:'lock',     cls:'g-vault',    desc:'文件加密隔离' },
  { id:'transfer', name:'文件互传', icon:'transfer', cls:'g-transfer', desc:'局域网设备与浏览器互传文件' },
  { id:'apps',     name:'应用中心', icon:'apps',    cls:'g-apps',     desc:'全部应用' },
  { id:'market',   name:'应用市场', icon:'store',   cls:'g-market',   desc:'浏览、安装与卸载软件' },
  { id:'terminal', name:'终端',    icon:'terminal', cls:'g-term',     desc:'真实 Bash 会话' },
  { id:'browser',  name:'浏览器',  icon:'globe',    cls:'g-browser',  desc:'Vega · 极光视觉与 AI 网页总结' },
  { id:'settings', name:'设置',    icon:'gear',     cls:'g-settings', desc:'外观与电源' },
  { id:'calc',     name:'计算器',  icon:'calc',     cls:'g-calc',     desc:'表达式求值' },
  { id:'editor',   name:'文本编辑', icon:'edit',    cls:'g-editor',   desc:'新建与保存文本' },
  { id:'image',    name:'图片',    icon:'image',   cls:'g-image',    desc:'查看本地图片' },
  { id:'screenshot', name:'截图工具', icon:'image', cls:'g-image',    desc:'截取当前屏幕并保存' },
  { id:'ppt',      name:'演示文稿', icon:'doc',     cls:'g-doc',      desc:'内置 PPTX 查看器' },
  { id:'writer',   name:'文档',    icon:'doc',     cls:'g-doc',      desc:'AbiWord 文字处理', exec:'abiword' },
  { id:'sheetapp', name:'表格',    icon:'sheet',   cls:'g-sheet',    desc:'Gnumeric 电子表格', exec:'gnumeric' },
  { id:'pdf',      name:'PDF',     icon:'pdf',     cls:'g-pdf',      desc:'Evince 阅读器', exec:'evince' },
  { id:'mailapp',  name:'邮件',    icon:'mail',    cls:'g-mail',     desc:'Claws Mail（轻量客户端）', exec:'claws-mail' },
  { id:'devices',   name:'磁盘管理', icon:'disk',    cls:'g-install',  desc:'分区表、格式化、挂载、检查与 SMART' },
  { id:'music',    name:'音乐',    icon:'music',   cls:'g-music',    desc:'本地音乐播放器' },
  { id:'video',    name:'视频',    icon:'video',   cls:'g-video',    desc:'本地视频播放器' },
  { id:'install',  name:'安装',    icon:'disk',    cls:'g-install',  desc:'安装到磁盘' },
  { id:'about',    name:'关于',    icon:'info',     cls:'g-about',    desc:'版本与硬件信息' },
  { id:'printer',  name:'打印',    icon:'printer',  cls:'g-market',    desc:'CUPS 打印机与打印队列' },
  { id:'devtools', name:'开发者',  icon:'code',     cls:'g-term',     desc:'系统监视器、日志、沙箱与会话' },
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
/* v4.55 修复：嵌入窗口（设置 iframe）启动时按 URL 实际主题同步 state.theme，
   避免 state.theme 固定为 light 造成 toggleTheme/set_theme 判断与实际 DOM 相反。 */
if (IS_EMBED) {
  const _bootTheme = document.documentElement.dataset.theme;
  if (_bootTheme === 'dark' || _bootTheme === 'light') state.theme = _bootTheme;
}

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
  // v4.49：全系统固定 24 小时制（顶栏、桌面大时钟、锁屏、灵动岛、任务栏一致）
  const hhmm = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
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

/* ---------- v4.59：桌面存储卡片（轮播全部磁盘卷，不再固定根盘） ---------- */
let STORAGE_VOLS = [];
let STORAGE_IDX = 0;
let STORAGE_LAST_ID = '';
let STORAGE_TIMER = null;

function _syncStorageCardFromVolumes(vols) {
  if (!Array.isArray(vols) || !vols.length) return;
  STORAGE_VOLS = vols.slice();
  const keep = STORAGE_LAST_ID ? STORAGE_VOLS.findIndex(v => v && v.id === STORAGE_LAST_ID) : -1;
  if (keep >= 0) STORAGE_IDX = keep;
  if (!Number.isFinite(STORAGE_IDX) || STORAGE_IDX < 0 || STORAGE_IDX >= STORAGE_VOLS.length) STORAGE_IDX = 0;
  renderStorageCard();
}

function renderStorageCard() {
  const card = $('#storeCard');
  const vols = STORAGE_VOLS;
  if (!card || !vols.length) return;
  const idx = ((Number(STORAGE_IDX) || 0) % vols.length + vols.length) % vols.length;
  STORAGE_IDX = idx;
  const v = vols[idx] || {};
  STORAGE_LAST_ID = v.id || '';
  const mounted = !!v.mounted;
  const pct = mounted ? Math.max(0, Math.min(100, Math.round(Number(v.pct) || 0))) : 0;
  setText($('#diskPct'), mounted ? `${pct}%` : '--');
  setText($('#diskPctLabel'), mounted ? '已用' : '未挂载');
  setText($('#diskKind'), fmVolKind(v));
  const ring = $('#diskRing');
  if (ring) {
    ring.dataset.p = String(pct);
    ring.style.setProperty('--p', pct);
    ring.classList.toggle('unmounted', !mounted);
  }
  setText($('#diskName'), `${v.name || '磁盘'}${v.readonly ? ' · 只读' : ''}`);
  setText($('#diskTxt'), mounted
    ? `${v.used_h || '0 B'} / ${v.total_h || v.size_h || ''} · 剩 ${v.free_h || ''}`
    : `未挂载 · ${v.size_h || ''} · 点击挂载`);
  card.title = mounted
    ? `${v.name || '磁盘'}（${v.subtitle || v.device || ''}）· ${v.used_h || ''} / ${v.total_h || ''}\n点击打开文件管理`
    : `${v.name || '磁盘'} · 未挂载 · ${v.size_h || ''}\n点击管理磁盘`;
  card.dataset.volId = v.id || '';
  card.dataset.volIndex = String(idx);
  card.dataset.volCount = String(vols.length);
  card.dataset.mounted = mounted ? '1' : '0';
  const dots = $('#diskDots');
  if (dots) {
    dots.innerHTML = vols.length > 1 ? vols.map((x, i) => {
      const on = i === idx;
      return `<button type="button" class="store-dot${on ? ' on' : ''}" data-store-idx="${i}" title="${escapeHtml(x.name || '磁盘')} · ${x.mounted ? (x.pct || 0) + '%' : '未挂载'}" aria-label="查看${escapeHtml(x.name || '磁盘')}"${on ? ' aria-current="true"' : ''}></button>`;
    }).join('') : '';
  }
}

async function refreshStorageCard(force) {
  if (IS_EMBED) return;
  if (force) FM_VOLUMES_AT = 0;
  const vols = await fmFetchVolumes(!!force);
  if (Array.isArray(vols) && vols.length) {
    _syncStorageCardFromVolumes(vols);
  }
}

function initStorageCard() {
  if (IS_EMBED) return;
  const card = $('#storeCard');
  if (!card || card.dataset.bound === '1') return;
  card.dataset.bound = '1';
  const openSelected = () => {
    const v = STORAGE_VOLS[STORAGE_IDX];
    if (!v) return;
    if (v.mounted && v.path) openFiles(v.path);
    else if (v.device) fmMountAndOpen(v.device);
    else openFiles('');
  };
  card.addEventListener('click', ev => {
    const dot = ev.target.closest('.store-dot');
    if (dot) {
      ev.stopPropagation();
      STORAGE_IDX = Number(dot.dataset.storeIdx) || 0;
      renderStorageCard();
      return;
    }
    openSelected();
  });
  card.addEventListener('keydown', ev => {
    if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openSelected(); }
    else if (ev.key === 'ArrowRight' && STORAGE_VOLS.length > 1) { ev.preventDefault(); STORAGE_IDX = (STORAGE_IDX + 1) % STORAGE_VOLS.length; renderStorageCard(); }
    else if (ev.key === 'ArrowLeft' && STORAGE_VOLS.length > 1) { ev.preventDefault(); STORAGE_IDX = (STORAGE_IDX - 1 + STORAGE_VOLS.length) % STORAGE_VOLS.length; renderStorageCard(); }
  });
  if (STORAGE_TIMER) clearInterval(STORAGE_TIMER);
  STORAGE_TIMER = setInterval(() => {
    if (document.hidden || !STORAGE_VOLS.length || STORAGE_VOLS.length < 2) return;
    STORAGE_IDX = (STORAGE_IDX + 1) % STORAGE_VOLS.length;
    renderStorageCard();
  }, 6000);
  refreshStorageCard(true);
  setInterval(() => refreshStorageCard(false), 30000);
}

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
    if (!STORAGE_VOLS.length && (full || Math.abs(disk - _statPrev.disk) >= 1)) {
      setText($('#diskPct'), `${disk}%`);
      const ring = $('#diskRing');
      if (ring && ring.dataset.p !== String(disk)) { ring.dataset.p = String(disk); ring.style.setProperty('--p', disk); }
      setText($('#diskTxt'), `${human(s.disk.used)} / ${human(s.disk.total)}`);
      setText($('#diskName'), '系统盘');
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
  const ci = typeof customAppIcon === 'function' ? customAppIcon(app.id) : null;
  const ico = ci ? `<span class="app-emoji">${escapeHtml(ci.emoji)}</span>` : icon(app.icon);
  const style = ci && ci.color ? ` style="background:${escapeHtml(ci.color.bg || '')};color:${escapeHtml(ci.color.fg || '#fff')}"` : '';
  return `<button class="app" data-open="${app.id}" data-exec="${encodeURIComponent(app.exec || '')}" data-name="${app.name}">
    <div class="app-ico ${app.cls}"${style}>${ico}</div>
    <span>${app.name}</span></button>`;
}

function renderHome() {
  const grid = $('#homeApps');
  if (!grid) return;
  grid.innerHTML = homeApps().map(a => appButton(a)).join('');
  hydrate();
}


/* ---------------- external apps ---------------- */
// 这些是系统内部辅助入口或已经由内置应用卡片覆盖的程序，不再重复铺进应用中心。
const SYSTEM_HIDDEN_IDS = new Set([
  'firefox-esr', 'netsurf-gtk', 'netsurf-gtk3', 'plox-browser', 'abiword', 'gnumeric', 'claws-mail',
  'org.gnome.Evince', 'org.gnome.Evince-previewer',
  'gcr-prompter', 'gcr-viewer', 'notification-daemon',
  'nm-applet', 'nm-connection-editor', 'obconf', 'openbox',
  'onboard-settings', 'fcitx5-configtool', 'org.fcitx.Fcitx5',
  'python3.11', 'xdg-desktop-portal-gtk'
]);

function extAppMeta(a) {
  if (a && a.wine) return { icon: 'wine', cls: 'g-wine' };
  if (a && a.ohos) return { icon: 'apps', cls: 'g-apps' };
  const s = ((a.icon || '') + ' ' + (a.exec || '') + ' ' + (a.name || '') + ' ' + (a.id || '')).toLowerCase();
  if (/netsurf|firefox|chrom|browser|web/.test(s)) return { icon: 'globe', cls: 'g-browser' };
  if (/mail|thunderbird|claws/.test(s)) return { icon: 'mail', cls: 'g-mail' };
  if (/video|vlc|mpv|obs|media/.test(s)) return { icon: 'video', cls: 'g-video' };
  if (/music|audio|rhythm|audacity/.test(s)) return { icon: 'music', cls: 'g-music' };
  if (/image|gimp|inkscape|krita|scan|photo|shot/.test(s)) return { icon: 'image', cls: 'g-image' };
  if (/pdf|okular|evince|book|calibre/.test(s)) return { icon: 'pdf', cls: 'g-pdf' };
  if (/sheet|calc|excel|gnumeric|libreoffice-calc/.test(s)) return { icon: 'sheet', cls: 'g-sheet' };
  if (/writer|word|doc|abiword|libreoffice/.test(s)) return { icon: 'doc', cls: 'g-doc' };
  if (/disk|gparted|partition|format/.test(s)) return { icon: 'disk', cls: 'g-install' };
  if (/wine|compat/.test(s)) return { icon: 'wine', cls: 'g-wine' };
  if (/term|htop|git|vim|python|sqlite|geany|code|meld/.test(s)) return { icon: 'terminal', cls: 'g-term' };
  if (/game|mine|sudoku|card|chess/.test(s)) return { icon: 'grid', cls: 'g-apps' };
  if (/chart|graph|calc/.test(s)) return { icon: 'calc', cls: 'g-calc' };
  return { icon: 'grid', cls: 'g-apps' };
}

async function loadExternal(force = false) {
  try {
    const d = await api('/api/apps' + (force ? '?fresh=1' : ''));
    const seen = new Set();
    const mapOne = (a, source, idx) => {
      if (!a) return null;
      const rawId = String(a.id || ('app-' + idx));
      const name = String(a.name || '').trim();
      const exec = String(a.exec || '').trim();
      if (!name || !exec) return null;
      if (source === 'system' && SYSTEM_HIDDEN_IDS.has(rawId)) return null;
      const exe = exec.split(/\s+/)[0].split('/').pop().toLowerCase();
      const key = 'name:' + name.toLowerCase();
      // Wine 应用使用独立的 wrapper 入口，按名称/ID 去重即可；不能因为都调用 wine 而互相顶掉。
      if (seen.has(key) || (!a.wine && exe && seen.has('exe:' + exe))) return null;
      seen.add(key);
      if (!a.wine && exe) seen.add('exe:' + exe);
      const meta = extAppMeta(a);
      return {
        id: (source === 'system' ? 'sys-' : 'ext-') + rawId.replace(/[^a-zA-Z0-9_.-]/g, '-'),
        name, icon: meta.icon, cls: meta.cls,
        desc: a.desc || (a.wine ? 'Windows 应用（Wine）' : (a.ohos ? '鸿蒙 HAP 应用（兼容层）' : (source === 'system' ? '系统已安装应用' : '已安装应用'))),
        exec, source, rawId, wine: !!a.wine, ohos: !!a.ohos
      };
    };
    // custom（添加应用/数据盘应用）优先，system（Debian 包/应用市场安装）补充。
    EXTERNAL = [
      ...(d.custom || []).map((a, i) => mapOne(a, 'custom', i)),
      ...(d.system || []).map((a, i) => mapOne(a, 'system', i))
    ].filter(Boolean);
  } catch (e) { if (!Array.isArray(EXTERNAL)) EXTERNAL = []; }
}

function extButton(app) {
  return `<button class="app" data-exec="${encodeURIComponent(app.exec || '')}" data-open="${app.id}">
    <div class="app-ico ${app.cls}">${icon(app.icon)}</div><span>${app.name}</span></button>`;
}

async function launchExternal(exec, appId) {
  if (!exec) return;
  if (appId) rememberApp(appId);
  const r = await api('/api/app', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ exec, app: appId || '' }) }).catch(() => ({ ok: false }));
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
    if (j.job.ok) { await loadExternal(true); renderHome(); hydrate(); }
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
  const defPfx = (d.prefixes || []).find(x => x.default) || null;
  const pfxReady = defPfx ? !!defPfx.initialized : false;
  $('#panelBody').innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">已解包应用</span><span class="v">${d.app_count} 个</span></div>
      <div class="set-row"><span class="k">应用目录</span><span class="v">${d.apps_root}</span></div>
      <div class="set-row"><span class="k">Windows 兼容层</span><span class="v" id="compatWineState">${wine}</span></div>
      <div class="set-row"><span class="k">Wine 默认前缀</span><span class="v" id="compatPrefixState">${pfxReady ? '已初始化' : (d.prefix_exists ? '已创建 · 待初始化' : '未创建')}</span></div>
      <div class="set-row"><span class="k">持久化</span><span class="v">${d.persist ? '已启用' : '未启用'}</span></div>
    </div>
    <div class="store-note">兼容层给 /opt/nova-apps 下解包的程序补齐库路径，并支持 AppImage 与 Windows 程序。${persistNote}</div>
    <div class="search" style="margin-top:12px">${icon('folder')}<input id="compatPath" placeholder="文件路径，例如 /home/nova/下载/x.AppImage、x.exe / x.msi 或 .deb"></div>
    <div class="quick-grid" style="grid-template-columns:1fr 1fr;margin-top:12px">
      <button id="btnWine"><i data-icon="bolt"></i><em>${d.wine_installed ? '重新安装 / 修复 Wine' : '安装 Wine（持久）'}</em></button>
      <button id="btnWineCheck"><i data-icon="shield"></i><em>Wine 自检</em></button>
      <button id="compatPfxInit"><i data-icon="shield"></i><em>初始化 / 修复当前前缀</em></button>
      <button id="btnRunWin"><i data-icon="terminal"></i><em>运行 EXE / MSI</em></button>
      <button id="btnRunAppImage"><i data-icon="apps"></i><em>运行 AppImage</em></button>
      <button id="btnRunDeb"><i data-icon="plus"></i><em>安装 deb</em></button>
    </div>
    <label class="chk-line" style="margin-top:8px"><input type="checkbox" id="compatForce"> 32 位程序缺少 i386 库时仍尝试运行</label>
    <div class="dev-sec-title">Windows 应用（自动显示在应用中心与任务栏）<span class="dev-hint" id="wineAppsCount">${(d.wine_apps || []).length} 个</span></div>
    <div class="wine-apps" id="compatWineApps"></div>
    <div class="quick-grid" style="grid-template-columns:1fr 1fr;margin-top:8px">
      <button id="btnScanWine"><i data-icon="search"></i><em>扫描当前前缀的 Windows 程序</em></button>
      <button id="btnRegisterWine"><i data-icon="plus"></i><em>登记上方路径的 EXE</em></button>
    </div>
    <div class="dev-sec-title">Wine 组件安装面板 <span class="dev-hint" id="compatPfxTag">前缀：default</span></div>
    <div class="compat-comps" id="compatComps"><div class="media-empty">读取组件状态…</div></div>
    <div class="dev-sec-title">Wine 前缀（不同软件独立隔离）</div>
    <div class="compat-pfx-row">
      <select id="compatPrefixSel"></select>
      <button class="mini" id="compatPfxNew">新建</button>
      <button class="mini" id="compatPfxBak">备份</button>
      <button class="mini" id="compatPfxReset">重置</button>
      <button class="mini danger" id="compatPfxDel">删除</button>
    </div>
    <div class="dev-note" id="compatArchNote"></div>
    <div class="btnbar" style="margin-top:6px"><button class="btn sm" id="compatPeBtn">检测 EXE 为 32/64 位</button></div>
    <div class="dev-note" id="compatPeOut"></div>
    <pre class="store-log" id="compatProg" hidden></pre>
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
    const pfxEl = document.getElementById('compatPrefixState');
    if (pfxEl && s) {
      const dp = (s.prefixes || []).find(x => x.default);
      pfxEl.textContent = dp && dp.initialized ? '已初始化' : (dp ? '已创建 · 待初始化' : '未创建');
    }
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
  $('#compatPfxInit').addEventListener('click', async () => {
    const name = (document.getElementById('compatPrefixSel') && document.getElementById('compatPrefixSel').value) || 'default';
    note('正在初始化 / 修复 Wine 前缀「' + name + '」…');
    const r = await post({ action: 'prefix-init', name });
    note(r && r.log ? ('前缀：' + name + (r.ok ? ' 已就绪' : ' 未完成') + '\n' + r.log) : ((r && r.error) || '初始化失败'));
    if (r && r.ok) toast('Wine 前缀已就绪：' + name);
    await refreshWineState();
    COMP_STATE = await api('/api/compat/state').catch(() => COMP_STATE);
    renderComps();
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

  // ---- v4.28：Wine 组件面板、前缀隔离、PE 位数检测 ----
  let COMP_STATE = await api('/api/compat/state').catch(() => null);
  let compPoll = null;
  const selPfx = () => (document.getElementById('compatPrefixSel') && document.getElementById('compatPrefixSel').value) || 'default';
  const pfxTag = () => { const t = document.getElementById('compatPfxTag'); if (t) t.textContent = '前缀：' + selPfx(); };
  const compProgress = async () => {
    const r = await api('/api/compat/component/progress').catch(() => null);
    const j = (r && r.job) || null;
    const el = document.getElementById('compatProg');
    if (j && el) { el.hidden = false; el.textContent = (j.log || '') + (j.running ? '\n正在安装 ' + (j.component || '') + '…' : '\n' + (j.ok ? '组件安装完成' : '组件安装失败')); el.scrollTop = el.scrollHeight; }
    if (!j || !j.running) {
      if (compPoll) { clearInterval(compPoll); compPoll = null; }
      COMP_STATE = await api('/api/compat/state').catch(() => COMP_STATE);
      if (j && j.ok) toast('Wine 组件已安装到前缀 ' + (j.prefix || 'default'));
      renderComps();
    }
  };
  const renderComps = () => {
    const box = document.getElementById('compatComps'); if (!box) return;
    const prefixes = (COMP_STATE && COMP_STATE.prefixes) || [];
    const ps = document.getElementById('compatPrefixSel');
    const curPfx = selPfx();
    if (ps) {
      const names = prefixes.map(p => p.name);
      if (!names.includes('default')) names.unshift('default');
      ps.innerHTML = names.map(n => {
        const p = prefixes.find(x => x.name === n);
        return `<option value="${escapeHtml(n)}" ${n === curPfx ? 'selected' : ''}>${escapeHtml(n)}${p ? ' · ' + human(p.size || 0) : ' · 新建'}</option>`;
      }).join('');
    }
    pfxTag();
    const pdata = prefixes.find(p => p.name === selPfx());
    const installed = new Set((pdata && pdata.components) || []);
    const comps = (COMP_STATE && COMP_STATE.components) || [];
    box.innerHTML = comps.map(c => {
      const isIn = installed.has(c.id);
      return `<div class="compat-comp">
        <div class="compat-comp-main"><b>${escapeHtml(c.name)}</b><em>${escapeHtml(c.desc || '')} · ${escapeHtml(c.size || '')}</em></div>
        <button class="mini ${isIn ? '' : 'primary'}" data-comp="${escapeHtml(c.id)}" ${isIn ? 'disabled' : ''}>${isIn ? '已安装' : '一键安装'}</button>
      </div>`;
    }).join('') || '<div class="media-empty">暂无组件</div>';
    $$('[data-comp]', box).forEach(b => b.addEventListener('click', async () => {
      const r = await post({ action: 'install-component', component: b.dataset.comp, prefix: selPfx() });
      if (!r) return note('组件安装请求失败');
      if (!r.ok && !r.running) return note(r.error || '组件安装失败');
      if (r.job && r.job.log) { const e = document.getElementById('compatProg'); e.hidden = false; e.textContent = r.job.log; }
      if (compPoll) clearInterval(compPoll);
      compPoll = setInterval(compProgress, 1400);
      compProgress();
    }));
    const an = document.getElementById('compatArchNote');
    if (an) an.textContent = (COMP_STATE && COMP_STATE.arch_i386) ? '已启用 i386 架构库（可运行 32 位与 64 位 Windows 程序）。' : '未启用 i386 架构库：32 位 Windows 程序会提示缺少 wine32；64 位程序可直接运行。';
    const del = document.getElementById('compatPfxDel');
    if (del) del.disabled = selPfx() === 'default';
  };
  let WINE_APPS = (d.wine_apps || []).slice();
  const renderWineApps = (apps) => {
    if (Array.isArray(apps)) WINE_APPS = apps;
    const box = document.getElementById('compatWineApps'); if (!box) return;
    const cnt = document.getElementById('wineAppsCount'); if (cnt) cnt.textContent = WINE_APPS.length + ' 个';
    box.innerHTML = WINE_APPS.length ? WINE_APPS.map(a => `<div class="wine-app-row" data-wid="${escapeHtml(a.id)}">
        <span class="wine-ico">${icon('wine')}</span>
        <span class="wine-meta"><b>${escapeHtml(a.name)}</b><em>${escapeHtml(a.desc || 'Windows 应用')}</em></span>
        <button class="mini primary" data-wine-run="${escapeHtml(a.id)}">启动</button>
        <button class="mini" data-wine-del="${escapeHtml(a.id)}">移除</button>
      </div>`).join('') : '<div class="media-empty">还没有登记 Windows 应用。运行一个 EXE，或点下方「扫描当前前缀」自动发现。</div>';
    hydrate(box);
    $$('[data-wine-run]', box).forEach(btn => btn.addEventListener('click', async () => {
      const app = WINE_APPS.find(x => x.id === btn.dataset.wineRun); if (!app) return;
      btn.disabled = true;
      const r = await launchExternal(app.exec, 'ext-' + app.id);
      btn.disabled = false;
    }));
    $$('[data-wine-del]', box).forEach(btn => btn.addEventListener('click', async () => {
      const r = await post({ action: 'unregister-app', id: btn.dataset.wineDel });
      if (r && r.ok) { renderWineApps(r.apps || []); await loadExternal(true); toast('已从应用中心移除'); }
      else note((r && r.error) || '移除失败');
    }));
  };
  const refreshWineApps = async () => {
    const r = await post({ action: 'scan-apps', prefix: selPfx() }).catch(() => null);
    if (r && r.ok) {
      renderWineApps(r.apps || []);
      await loadExternal(true);
      const added = (r.registered || []).length;
      if (added) { renderHome(); hydrate(); toast('已自动登记 ' + added + ' 个 Windows 应用到应用中心'); }
      note(added ? '扫描完成：新增 ' + r.registered.join('、') + '。已显示在应用中心。' : '扫描完成：没有新的 Windows 程序（已登记的会保留）。');
    } else {
      const s2 = await api('/api/compat').catch(() => null);
      if (s2) renderWineApps(s2.wine_apps || []);
    }
  };
  renderWineApps(WINE_APPS);
  document.getElementById('btnScanWine')?.addEventListener('click', refreshWineApps);
  document.getElementById('btnRegisterWine')?.addEventListener('click', async () => {
    if (!p()) return note('先填写 .exe 文件路径');
    const r = await post({ action: 'register-app', path: p(), prefix: selPfx() });
    if (r && r.ok) {
      note('已登记 Windows 应用：' + r.app.name + '，现在可以在应用中心启动。');
      renderWineApps(r.apps || []);
      await loadExternal(true); renderHome(); hydrate();
      toast('已加入应用中心：' + r.app.name);
    } else note('登记失败：' + ((r && r.error) || '未知错误'));
  });
  const pfxChange = document.getElementById('compatPrefixSel');
  if (pfxChange) pfxChange.addEventListener('change', renderComps);
  document.getElementById('compatPfxNew')?.addEventListener('click', async () => {
    const name = prompt('新前缀名称（字母/数字/-_，例如 game1）');
    if (!name) return;
    const r = await post({ action: 'prefix-create', name });
    note(r && r.ok ? ('已创建独立前缀：' + name + '（后台初始化中，首次运行程序前会自动等待就绪）') : ((r && r.error) || '创建失败'));
    if (r && r.ok) { COMP_STATE = await api('/api/compat/state').catch(() => COMP_STATE); if (pfxChange) pfxChange.value = name; renderComps(); }
  });
  document.getElementById('compatPfxBak')?.addEventListener('click', async () => {
    const r = await post({ action: 'prefix-backup', name: selPfx() });
    note(r && r.ok ? '前缀已备份：' + (r.path || r.backup || '') : ((r && r.error) || '备份失败'));
  });
  document.getElementById('compatPfxReset')?.addEventListener('click', async () => {
    if (!confirm('重置前缀「' + selPfx() + '」？其中的 Windows 软件与组件需要重新安装，已备份不受影响。')) return;
    const r = await post({ action: 'prefix-reset', name: selPfx() });
    note(r && r.ok ? '前缀已重置：' + selPfx() : ((r && r.error) || '重置失败'));
    COMP_STATE = await api('/api/compat/state').catch(() => COMP_STATE); renderComps();
  });
  document.getElementById('compatPfxDel')?.addEventListener('click', async () => {
    if (selPfx() === 'default') return;
    if (!confirm('删除前缀「' + selPfx() + '」及其中的所有 Windows 软件数据？')) return;
    const r = await post({ action: 'prefix-delete', name: selPfx() });
    note(r && r.ok ? '已删除前缀：' + selPfx() : ((r && r.error) || '删除失败'));
    if (r && r.ok && pfxChange) pfxChange.value = 'default';
    COMP_STATE = await api('/api/compat/state').catch(() => COMP_STATE); renderComps();
  });
  document.getElementById('compatPeBtn')?.addEventListener('click', async () => {
    if (!p()) return note('先填写 .exe 文件路径');
    const r = await post({ action: 'pe-info', path: p() });
    const out = document.getElementById('compatPeOut');
    if (!r || !r.ok) { if (out) out.textContent = '检测失败：' + ((r && r.error) || '未知错误'); return; }
    const archTxt = r.arch === 'x64' ? '64 位 (x86-64)' : (r.arch === 'x86' ? '32 位 (x86)' : '未知架构');
    if (out) out.textContent = `${r.name || p()}：${archTxt} · i386 库${r.i386_enabled ? '已启用' : '未启用'}` + (r.warning ? '\n' + r.warning : '');
  });
  renderComps();

  const oldRunWin = document.getElementById('btnRunWin');
  if (oldRunWin) {
    const clone = oldRunWin.cloneNode(true);
    oldRunWin.parentNode.replaceChild(clone, oldRunWin);
    clone.addEventListener('click', async () => {
      if (!p()) return note('先填写 .exe 文件路径');
      const r = await post({ action: 'run-win', path: p(), prefix: selPfx(), force: !!(document.getElementById('compatForce') || {}).checked });
      if (r && r.ok) {
        const appTxt = r.app ? ('\n已登记应用：' + r.app.name + '（应用中心 → Windows 应用）') : (r.register_error ? ('\n登记失败：' + r.register_error) : (/\.msi$/i.test(p()) ? '\nMSI 安装包：按安装向导完成后，可再扫描前缀登记应用' : ''));
        const warnTxt = r.prefix_warning ? ('\n提示：' + r.prefix_warning) : '';
        const archTxt = r.pe && r.pe.arch && r.pe.arch !== 'unknown' ? ('\n架构：' + r.pe.arch) : '';
        const tail = r.log_tail ? ('\n运行日志（' + (r.log || '/tmp/nova-wine-run.log') + '）：\n' + r.log_tail) : '';
        const quick = r.warning ? ('\n' + r.warning) : '';
        if (r.started === false) note('已登记应用，Wine 前缀准备中（前缀：' + (r.prefix || selPfx()) + '）：' + (r.path || p()) + archTxt + appTxt + warnTxt + quick);
        else note('已交给 Wine 启动（前缀：' + (r.prefix || selPfx()) + '）：' + (r.path || p()) + archTxt + appTxt + warnTxt + quick + tail);
        if (r.app) { await loadExternal(true); renderHome(); hydrate(); }
        await refreshWineState();
        const s3 = await api('/api/compat').catch(() => null);
        if (s3) renderWineApps(s3.wine_apps || []);
        if (r.app) toast('已加入应用中心：' + r.app.name + (r.started === false ? '（Wine 前缀准备中）' : ''));
      } else note('失败：' + ((r && r.error) || '未知错误') + (r && r.pe ? '\n程序架构：' + r.pe.arch : ''));
    });
  }
  if (COMP_STATE && COMP_STATE.job && COMP_STATE.job.running) {
    compPoll = setInterval(compProgress, 1400);
    compProgress();
  }

  if (d.wine_running) {
    note('Wine 正在后台安装，显示最新进度…');
    compatPoll = setInterval(wineTick, 1200);
    wineTick();
  }
}

/* ---------------- v4.67 鸿蒙 HAP 兼容层 Phase 2.5（Mira） ---------------- */
let OHOS_STATE = { apps: [], app_count: 0 };

function ohosRuntimeLabel(a) {
  if (a && a.supported) return 'WebAbility · 可兼容运行';
  const r = (a && a.runtime) || 'metadata_only';
  if (r === 'arkts') return 'ArkTS / ArkUI · 待接入原生运行时';
  if (r === 'native') return '原生库 · 待接入转译运行时';
  return '仅元数据 / 兼容性预览';
}

async function openOhosCompat() {
  openPanel('鸿蒙兼容层', `<button class="pbtn" id="ohosRefresh" title="刷新鸿蒙兼容层状态">${icon('restart')}</button>`);
  $('#panelBody').innerHTML = `
    <div id="ohosPanel" data-ohos-panel="1">
      <div class="set-group" id="ohosSummary">
        <div class="set-row"><span class="k">兼容层状态</span><span class="v">正在读取…</span></div>
      </div>
      <div class="store-note" id="ohosNote">正在读取鸿蒙 HAP 兼容层状态…</div>
      <div class="dev-sec-title">安装 / 检测 HAP 应用包</div>
      <div class="search">${icon('folder')}<input id="ohosPath" aria-label="HAP 文件路径" placeholder="HAP 文件路径，例如 /home/nova/下载/demo.hap"></div>
      <div class="ohos-locale-row" style="display:flex;align-items:center;gap:10px;margin-top:10px">
        <label for="ohosLocale" style="font-size:13px;opacity:.8">资源语言</label>
        <select id="ohosLocale" aria-label="资源语言" style="flex:1;padding:8px 10px;border-radius:10px;background:rgba(255,255,255,.08);color:inherit;border:1px solid rgba(255,255,255,.16)">
          <option value="default">自动（中文优先）</option>
        </select>
      </div>
      <div class="quick-grid" style="grid-template-columns:1fr 1fr;margin-top:12px">
        <button id="btnOhosInspect" aria-label="检测 HAP"><i data-icon="search"></i><em>检测 HAP</em></button>
        <button id="btnOhosInstall" aria-label="安装 HAP"><i data-icon="plus"></i><em>安装 HAP</em></button>
      </div>
      <div class="dev-note" id="ohosInspectOut">先填写 .hap 路径并点击「检测 HAP」查看元数据、Ability 与兼容级别。</div>
      <div class="dev-sec-title">批量兼容性报告</div>
      <div class="search">${icon('folder')}<input id="ohosReportDir" aria-label="HAP 目录" placeholder="HAP 目录，例如 /home/nova/下载/hap（仅静态扫描）"></div>
      <div class="quick-grid" style="grid-template-columns:1fr;margin-top:10px">
        <button id="btnOhosReport" aria-label="生成兼容性报告"><i data-icon="note"></i><em>生成并保存报告</em></button>
      </div>
      <pre class="store-log" id="ohosReportOut" hidden style="white-space:pre-wrap;max-height:200px;overflow:auto"></pre>
      <div class="dev-sec-title">已安装的鸿蒙应用 <span class="dev-hint" id="ohosAppCount">0 个</span></div>
      <div class="ohos-list" id="ohosAppList"><div class="media-empty">正在读取已安装应用…</div></div>
      <div class="dev-note" id="ohosLaunchOut"></div>
    </div>`;
  hydrate($('#panelBody'));
  const post = (body) => api('/api/ohos', { method: 'POST',
    headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }).catch(() => null);
  const out = () => document.getElementById('ohosInspectOut');
  const setOut = (t) => { const el = out(); if (el) el.innerHTML = t; };

  function renderOhosInspect(meta) {
    if (!meta) { setOut('没有可显示的检测结果'); return; }
    const abil = (meta.abilities || []).map(a =>
      `<li><b>${escapeHtml(a.label || a.name)}</b> <code>${escapeHtml(a.name || '')}</code> · ${escapeHtml(a.type || 'page')}</li>`).join('') ||
      '<li>未声明 Ability</li>';
    const perms = (meta.permissions || []).map(p => escapeHtml(p.name)).join('、') || '未声明权限';
    const abis = (meta.native_libs || []).map(x => escapeHtml(x)).join('、');
    const runtime = ohosRuntimeLabel(meta);
    const cls = meta.supported ? 'ok' : 'warn';
    const ark = meta.arkts_info || {};
    const pagesDecl = (meta.pages_declared || ark.pages_declared || []).map(x => escapeHtml(x)).join('、');
    const listJoin = (arr, n) => (arr || []).slice(0, n || 6).map(x => escapeHtml(x)).join('、') || '未检测到';
    const resInfo = meta.resource_index ? `官方编译资源表已解码（${Number(meta.resource_string_count || 0)} 条字符串）` : '未检测到官方编译资源表';
    const arkBlock = meta.has_arkts ? `<div class="ohos-kv"><span>ArkTS 静态诊断</span><em>${escapeHtml(ark.format || 'PANDA')} · ${Number(ark.bytecode_bytes || 0)} 字节 · ${Number(ark.module_count || 0)} 个源码模块 · 不执行字节码</em></div>
      <div class="ohos-kv"><span>声明页面</span><code>${pagesDecl || '—'}</code></div>
      <div class="ohos-kv"><span>系统 Kit（${(ark.kits || []).length}）</span><em><code>${listJoin(ark.kits, 8)}</code></em></div>
      <div class="ohos-kv"><span>ArkUI 组件（${(ark.ui_components || []).length}）</span><em><code>${listJoin(ark.ui_components, 10)}</code></em></div>` : '';
    setOut(`<div class="ohos-result" data-ohos-inspect="1">
      <div class="ohos-result-head"><b>${escapeHtml(meta.app_name || meta.bundle_name || '')}</b>
        <span class="ohos-badge ${cls}">${escapeHtml(runtime)}</span></div>
      <div class="ohos-kv"><span>Bundle</span><code>${escapeHtml(meta.bundle_name || '')}</code></div>
      <div class="ohos-kv"><span>版本</span><em>${escapeHtml(meta.version_name || '0')} (${escapeHtml(String(meta.version_code || 0))})</em></div>
      <div class="ohos-kv"><span>清单</span><em>${escapeHtml(meta.manifest_kind === 'fa' ? 'config.json（FA 模型）' : 'module.json（Stage 模型）')} · API ${escapeHtml(String(meta.min_api || 0))} → ${escapeHtml(String(meta.target_api || 0))}</em></div>
      <div class="ohos-kv"><span>入口 Ability</span><code>${escapeHtml(meta.main_element || '—')}</code></div>
      <div class="ohos-kv"><span>Ability（${(meta.abilities || []).length}）</span><ul>${abil}</ul></div>
      <div class="ohos-kv"><span>权限</span><em>${perms}</em></div>
      <div class="ohos-kv"><span>资源解析</span><em>${escapeHtml(resInfo)}</em></div>
      <div class="ohos-kv"><span>当前资源语言</span><em>${escapeHtml(meta.locale || 'default')}${(meta.available_locales || []).length ? ' · 可用：' + escapeHtml((meta.available_locales || []).join(', ')) : ''}</em></div>
      ${arkBlock}
      ${abis ? `<div class="ohos-kv"><span>原生库 ABI</span><em><code>${abis}</code> · ${Number(meta.native_file_count || 0)} 个 .so（已安装，不执行）</em></div>` : ''}
      <div class="ohos-reason">${escapeHtml(meta.runtime_reason || '')}</div>
    </div>`);
  }

  function renderOhosApps(apps) {
    const box = document.getElementById('ohosAppList');
    const cnt = document.getElementById('ohosAppCount');
    if (cnt) cnt.textContent = ((apps || []).length) + ' 个';
    if (!box) return;
    if (!(apps || []).length) {
      box.innerHTML = '<div class="media-empty" data-ohos-empty="1">尚未安装鸿蒙 HAP 应用。填写本机 .hap 路径后点击「安装 HAP」。</div>';
      return;
    }
    box.innerHTML = apps.map(a => {
      const ico = a.icon_url
        ? `<img class="ohos-ico" src="${escapeHtml(a.icon_url)}" alt="">`
        : '<span class="ohos-ico ohos-ico-ph">鸿</span>';
      const cls = a.supported ? 'ok' : 'warn';
      const abis = (a.native_libs || []).map(x => escapeHtml(x)).join('、');
      return `<div class="ohos-card" data-bundle="${escapeHtml(a.bundle)}">
        <div class="ohos-card-head">${ico}<div class="ohos-card-title"><b>${escapeHtml(a.app_name || a.bundle)}</b>
          <span>${escapeHtml(a.bundle)} · v${escapeHtml(a.version_name || '0')} (${escapeHtml(String(a.version_code || 0))})</span></div></div>
        <div class="ohos-badge ${cls}">${escapeHtml(ohosRuntimeLabel(a))}</div>
        ${abis ? `<div class="ohos-kv"><span>原生库 ABI</span><em><code>${abis}</code> · 已安装未执行</em></div>` : ''}
        <p class="ohos-reason">${escapeHtml(a.runtime_reason || '')}</p>
        <div class="ohos-acts">
          <button class="btn sm ohos-run" data-bundle="${escapeHtml(a.bundle)}" aria-label="启动鸿蒙应用：${escapeHtml(a.app_name || a.bundle)}">启动</button>
          <button class="btn sm danger ohos-del" data-bundle="${escapeHtml(a.bundle)}" aria-label="卸载鸿蒙应用：${escapeHtml(a.app_name || a.bundle)}">卸载</button>
        </div>
      </div>`;
    }).join('');
  }

  async function refreshOhos() {
    const d = await api('/api/ohos').catch(() => null);
    if (!d || !d.ok) {
      const s = document.getElementById('ohosSummary');
      if (s) s.innerHTML = '<div class="set-row"><span class="k">兼容层状态</span><span class="v">读取失败</span></div>';
      return null;
    }
    OHOS_STATE = d;
    const apps = d.apps || [];
    const summary = document.getElementById('ohosSummary');
    if (summary) summary.innerHTML = `
      <div class="set-row"><span class="k">兼容层阶段</span><span class="v" id="ohosPhase">Phase 2.5 · 多语言资源 + 批量兼容报告 + ArkTS 静态诊断</span></div>
      <div class="set-row"><span class="k">WebAbility 运行</span><span class="v" id="ohosWebState">${d.runtime && d.runtime.web_ability ? '已就绪' : '不可用'}</span></div>
      <div class="set-row"><span class="k">原生 ArkTS / ArkUI</span><span class="v" id="ohosArkState">尚未接入（已支持多语言资源、批量兼容报告与 ArkTS 静态诊断）</span></div>
      <div class="set-row"><span class="k">已安装 HAP</span><span class="v" id="ohosCount">${apps.length} 个</span></div>
      <div class="set-row"><span class="k">应用目录</span><span class="v">${escapeHtml(d.apps_dir || '')}</span></div>`;
    const note = document.getElementById('ohosNote');
    if (note) note.textContent = d.note || '';
    renderOhosApps(apps);
    return d;
  }

  function syncLocaleSelect(meta) {
    const sel = document.getElementById('ohosLocale');
    if (!sel || !meta) return;
    const avail = meta.available_locales || [];
    if (avail.length) {
      sel.innerHTML = avail.map(l => `<option value="${escapeHtml(l)}">${escapeHtml(l === 'default' ? '自动（中文优先）' : l)}</option>`).join('');
      sel.value = meta.locale || 'default';
    }
  }

  async function doInspect() {
    const path = (document.getElementById('ohosPath')?.value || '').trim();
    if (!path) { setOut('请先填写 .hap 文件路径'); return; }
    const loc = document.getElementById('ohosLocale')?.value || 'default';
    setOut('正在解析 HAP 清单、Ability 与兼容级别…');
    const r = await post({ action: 'inspect', path, locale: loc });
    if (!r || !r.ok) { setOut('检测失败：' + escapeHtml((r && r.error) || '未知错误')); return; }
    syncLocaleSelect(r.inspect);
    renderOhosInspect(r.inspect);
  }

  async function doReport() {
    const dir = (document.getElementById('ohosReportDir')?.value || '').trim();
    const box = document.getElementById('ohosReportOut');
    if (!dir) { setOut('请先填写包含 .hap 的目录'); return; }
    if (box) { box.hidden = false; box.textContent = '正在静态扫描目录并生成兼容性报告…'; }
    const r = await post({ action: 'report', dir, save: true });
    if (!r || !r.ok) {
      if (box) box.textContent = '报告生成失败：' + ((r && r.error) || '未知错误');
      return;
    }
    const rep = r.report || {};
    const saved = r.saved || {};
    const summary = `扫描 ${rep.count || 0} 个 HAP（成功 ${rep.ok_count || 0}，失败 ${rep.failed_count || 0}）`;
    if (box) box.textContent = `报告已生成：${summary}\nMarkdown：${saved.markdown || '未保存'}\nJSON：${saved.json || '未保存'}\n\n${(r.markdown || '').split('\n').slice(0, 14).join('\n')}`;
    toast('鸿蒙兼容性报告已生成');
  }

  async function doInstall() {
    const path = (document.getElementById('ohosPath')?.value || '').trim();
    if (!path) { setOut('请先填写 .hap 文件路径'); return; }
    setOut('正在校验并安装 HAP 到鸿蒙兼容层…');
    const r = await post({ action: 'install', path });
    if (!r || !r.ok) { setOut('安装失败：' + escapeHtml((r && r.error) || '未知错误')); return; }
    await refreshOhos();
    renderOhosInspect(r.app || r.installed || null);
    try {
      if (typeof loadExternal === 'function') await loadExternal(true);
      if (typeof renderHome === 'function') renderHome();
      hydrate($('#panelBody'));
    } catch (e) {}
    toast('已安装鸿蒙应用：' + ((r.app || r.installed || {}).app_name || ''));
  }

  async function doLaunch(bundle) {
    const box = document.getElementById('ohosLaunchOut');
    const r = await post({ action: 'launch', bundle });
    if (!r || !r.ok) {
      if (box) box.textContent = '启动失败：' + ((r && r.error) || '未知错误');
      toast('启动失败');
      return;
    }
    const msg = r.mode === 'web_ability'
      ? `已通过 WebAbility 兼容模式启动：${r.app_name}`
      : `已打开兼容性说明：${r.app_name}（${r.reason || '原生运行时尚未接入'}）`;
    if (box) box.textContent = msg;
    toast(r.mode === 'web_ability' ? '正在以 WebAbility 模式启动…' : '已打开鸿蒙兼容性说明');
  }

  async function doUninstall(bundle, name) {
    const r = await post({ action: 'uninstall', bundle });
    if (!r || !r.ok) { toast('卸载失败：' + ((r && r.error) || '未知错误')); return; }
    await refreshOhos();
    try {
      if (typeof loadExternal === 'function') await loadExternal(true);
      if (typeof renderHome === 'function') renderHome();
      hydrate($('#panelBody'));
    } catch (e) {}
    toast('已卸载：' + (name || bundle));
  }

  document.getElementById('ohosRefresh')?.addEventListener('click', async () => { await refreshOhos(); toast('鸿蒙兼容层状态已刷新'); });
  document.getElementById('btnOhosInspect')?.addEventListener('click', doInspect);
  document.getElementById('btnOhosInstall')?.addEventListener('click', doInstall);
  document.getElementById('btnOhosReport')?.addEventListener('click', doReport);
  document.getElementById('ohosLocale')?.addEventListener('change', () => { doInspect(); });
  document.getElementById('ohosAppList')?.addEventListener('click', async (e) => {
    const runBtn = e.target.closest('.ohos-run');
    if (runBtn) { await doLaunch(runBtn.dataset.bundle || ''); return; }
    const delBtn = e.target.closest('.ohos-del');
    if (delBtn) {
      const card = delBtn.closest('.ohos-card');
      const name = card?.querySelector('.ohos-card-title b')?.textContent || delBtn.dataset.bundle || '';
      await doUninstall(delBtn.dataset.bundle || '', name);
    }
  });
  await refreshOhos();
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
function setPage(name) { const el = $('#tbPage'); if (el) el.textContent = name; }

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
  if (v) { try { if (!v.paused) v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {} }
  if (window.__panelJobs) window.__panelJobs = null;
  if (typeof VIDEO_STATE !== 'undefined') { VIDEO_STATE.current = null; VIDEO_STATE.playing = false; VIDEO_STATE.progress = 0; VIDEO_STATE.index = -1; VIDEO_STATE.items = []; }
  if (typeof VIDEO_CTL !== 'undefined') { VIDEO_CTL.el = null; VIDEO_CTL.toggle = null; VIDEO_CTL.next = null; }
  closePanel();
  const body = $('#panelBody');
  if (body) body.innerHTML = '';
  $('#panelTitle').textContent = '桌面';
  $('#panelTools').innerHTML = '';
  hydrate($('#panelTools'));
  updateIsland();
}

const PANEL_CLOSE_HTML = `<button class="pbtn pclose" id="panelClose" title="关闭应用">${icon('close')}</button>`;

function openPanel(title, tools = '') {
  $('#panelTitle').textContent = title;
  const _pb = $('#panelBody');
  if (_pb) _pb.classList.remove('has-fm');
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
  if (id === 'apps') return renderAppCenter(true);
  if (id === 'market') return openMarket();
  if (id === 'assistant') return openAssistant();
  if (id === 'files') return openFiles((opts && opts.arg) || '');
  if (id === 'vault') return openVault();
  if (id === 'transfer') return openTransfer((opts && opts.arg) || '');
  if (id === 'terminal') return openTerminal();
  if (id === 'settings') return openSettings();
  if (id === 'devices') return openDevices();
  if (id === 'printer') return openPrinter();
  if (id === 'devtools') return openDevTools();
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
  if (id === 'ppt') return openPresentation((opts && opts.arg) || '');
  if (id === 'browser') {
    openPanel('浏览器', '');
    $('#panelBody').innerHTML = `<div class="set-group"><div class="set-row"><span class="k">ploxOS 浏览器正在启动…</span></div></div>`;
    api('/api/launch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ app: 'browser' }) });
    toast('已启动 ploxOS 浏览器');
    return;
  }
  openPanel(app.name, '');
}

/* ---------------- v4.51：AI 提问窗口（对话/操作模式、模型库、API） ---------------- */
const AI_KEY = 'nova.ai.history';
const AI_MSG_LIMIT = 40;
let aiHistory = [];
let aiSessions = [];
let aiSessionsActive = '';
let aiSessionsLoaded = false;
let aiSessionPanelOpen = false;
let aiSessionSearch = '';
let aiSessionRenameId = '';
let aiSessionSaveTimer = null;
let aiSessionActionBusy = false;
let aiBusy = false;
let aiLoadWatch = null;
const AI_LOAD = { active: false, progress: 0, stage: '' };
let aiModelReady = false;
let aiUsing = false;
let aiCfg = { mode: 'chat', backend: 'local', api_base: '', api_model: '', api_key_set: false, model: '', web_search: 'auto', think: 'auto' };
let aiModelsState = { loaded: false, models: [], recommended: [], jobs: [], active: null, storage: '', free_bytes: 0 };
let aiSheetTab = 'models';
let aiPlanPreview = false;
try { aiPlanPreview = localStorage.getItem('nova.ai.planPreview') === '1'; } catch (e) {}
let aiPendingPlan = null;
let aiOperateWatch = null;
let aiTaskCardTimer = null;
let aiTaskHistory = [];
let aiTaskHistoryAt = 0;
let aiRerunBusy = false;
try {
  const saved = JSON.parse(localStorage.getItem(AI_KEY) || '[]');
  if (Array.isArray(saved)) aiHistory = saved.filter(m => m && (m.role === 'user' || m.role === 'assistant') && m.content).slice(-AI_MSG_LIMIT);
} catch (e) { aiHistory = []; }

function aiCacheActive() {
  try { localStorage.setItem(AI_KEY, JSON.stringify(aiHistory.slice(-AI_MSG_LIMIT))); } catch (e) {}
}
function aiSessionTitleFrom(msgs) {
  const list = Array.isArray(msgs) ? msgs : [];
  const u = list.find(m => m && m.role === 'user' && String(m.content || '').trim());
  if (!u) return '新对话';
  const raw = String(u.content || '').replace(/\s+/g, ' ').trim();
  return raw ? (raw.slice(0, 28) + (raw.length > 28 ? '…' : '')) : '新对话';
}
function aiSessionPreviewFrom(msgs) {
  const list = Array.isArray(msgs) ? msgs : [];
  for (let i = list.length - 1; i >= 0; i--) {
    const m = list[i];
    if (m && m.role === 'user' && String(m.content || '').trim()) return String(m.content || '').replace(/\s+/g, ' ').trim().slice(0, 90);
  }
  for (let i = list.length - 1; i >= 0; i--) {
    const m = list[i];
    if (m && String(m.content || '').trim()) return String(m.content || '').replace(/\s+/g, ' ').trim().slice(0, 90);
  }
  return '还没有消息';
}
function aiFindSession(id) {
  return (aiSessions || []).find(s => s && s.id === id) || null;
}
function aiSortSessions() {
  aiSessions.sort((a, b) => (Number(!!a.pinned) === Number(!!b.pinned) ? 0 : (a.pinned ? -1 : 1)) ||
    (Number(b.updated_at || 0) - Number(a.updated_at || 0)));
}
function aiUpdateSessionBadge() {
  const count = document.getElementById('aiSessionCount');
  if (count) count.textContent = String((aiSessions || []).length);
  const cur = document.getElementById('aiSessionCurrent');
  if (cur) {
    const s = aiFindSession(aiSessionsActive);
    const title = (s && s.title) || '新对话';
    cur.textContent = '💬 ' + title;
    cur.title = '当前对话：' + title;
    cur.setAttribute('aria-label', '当前对话：' + title);
  }
}
async function aiSessionPost(payload) {
  try {
    return await api('/api/ai/sessions', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload || {}) });
  } catch (e) { return null; }
}
async function aiPersistActiveNow() {
  if (!aiSessionsActive) return null;
  const id = aiSessionsActive;
  const r = await aiSessionPost({ action: 'save', id, messages: aiHistory.slice(-AI_MSG_LIMIT) });
  if (r && r.ok && r.session) {
    const sm = aiFindSession(id);
    if (sm) {
      sm.title = r.session.title || sm.title;
      sm.updated_at = r.session.updated_at || sm.updated_at;
      sm.message_count = r.session.message_count;
      sm.preview = r.session.preview;
      sm.pinned = !!r.session.pinned;
      aiSortSessions();
    }
    aiUpdateSessionBadge();
    if (aiSessionPanelOpen) aiRenderSessionList();
  }
  return r;
}
async function aiFlushSessionSave() {
  if (aiSessionSaveTimer) { clearTimeout(aiSessionSaveTimer); aiSessionSaveTimer = null; }
  if (!aiSessionsActive) return null;
  return await aiPersistActiveNow();
}
function aiSave() {
  aiCacheActive();
  if (!aiSessionsActive) return;
  const sm = aiFindSession(aiSessionsActive);
  if (sm) {
    sm.message_count = aiHistory.length;
    sm.preview = aiSessionPreviewFrom(aiHistory);
    sm.updated_at = Date.now() / 1000;
    if (!sm.title || sm.title === '新对话') {
      const t = aiSessionTitleFrom(aiHistory);
      if (t && t !== '新对话') sm.title = t;
    }
    aiSortSessions();
  }
  if (aiSessionSaveTimer) clearTimeout(aiSessionSaveTimer);
  aiSessionSaveTimer = setTimeout(() => { aiSessionSaveTimer = null; aiPersistActiveNow(); }, 180);
  aiUpdateSessionBadge();
}
async function aiEnsureSessions(force) {
  if (aiSessionsLoaded && !force) return true;
  let r = null;
  try { r = await api('/api/ai/sessions'); } catch (e) { r = null; }
  if (!r || !r.ok) { aiSessionsLoaded = true; return false; }
  aiSessions = Array.isArray(r.sessions) ? r.sessions : [];
  aiSessionsActive = r.active_id || '';
  if (r.active && Array.isArray(r.active.messages)) {
    aiHistory = r.active.messages.slice(-AI_MSG_LIMIT);
    aiCacheActive();
  } else if (!aiSessions.length) {
    // 首次运行：把旧版单会话 localStorage 历史迁移为第一个持久化对话
    const legacy = aiHistory.slice(-AI_MSG_LIMIT);
    const created = await aiSessionPost({ action: 'create', title: aiSessionTitleFrom(legacy), messages: legacy });
    if (created && created.ok) {
      aiSessions = created.sessions || aiSessions;
      aiSessionsActive = created.active_id || (created.session && created.session.id) || '';
      aiHistory = legacy;
      aiCacheActive();
    }
  }
  aiSessionsLoaded = true;
  aiSortSessions();
  aiUpdateSessionBadge();
  if (aiSessionPanelOpen) aiRenderSessionList();
  return true;
}
function aiRenderSessionList() {
  const list = document.getElementById('aiSessionList');
  const total = document.getElementById('aiSessionTotal');
  aiSortSessions();
  const q = String(aiSessionSearch || '').trim().toLowerCase();
  const shown = (aiSessions || []).filter(s => !q || ((String(s.title || '') + ' ' + String(s.preview || '')).toLowerCase().includes(q)));
  if (total) total.textContent = q ? (shown.length + ' / ' + aiSessions.length) : String(aiSessions.length);
  if (list) {
    list.innerHTML = shown.length ? shown.map(s => {
      const id = escapeHtml(s.id || '');
      const title = escapeHtml(s.title || '新对话');
      const pinned = !!s.pinned;
      const cur = s.id === aiSessionsActive;
      const cnt = Number(s.message_count) || 0;
      const prev = escapeHtml(String(s.preview || '').replace(/\s+/g, ' ').slice(0, 64));
      const pinLabel = pinned ? '取消置顶' : '置顶对话';
      return '<div class="ai-sess-row' + (cur ? ' on' : '') + (pinned ? ' pinned' : '') + '" role="listitem" data-sess-id="' + id + '">' +
        '<button type="button" class="ai-sess-main" data-ai-session-open="' + id + '" aria-label="切换对话：' + title + '">' +
          '<b>' + (pinned ? '📌 ' : '') + title + (cur ? ' <em>当前</em>' : '') + '</b><span>' + cnt + ' 条消息 · ' + prev + '</span></button>' +
        '<div class="ai-sess-acts">' +
          '<button type="button" data-ai-session-pin="' + id + '" aria-label="' + pinLabel + '：' + title + '">' + (pinned ? '取消置顶' : '置顶') + '</button>' +
          '<button type="button" data-ai-session-rename="' + id + '" aria-label="重命名对话：' + title + '">重命名</button>' +
          '<button type="button" data-ai-session-del="' + id + '" aria-label="删除对话：' + title + '">删除</button>' +
        '</div></div>';
    }).join('') : '<div class="ai-sess-empty">' + (q ? '没有匹配的对话' : '暂无对话，点击「新对话」开始') + '</div>';
  }
  aiUpdateSessionBadge();
}
function aiSessionRenameCancel() {
  aiSessionRenameId = '';
  const wrap = document.getElementById('aiSessionRenameWrap');
  if (wrap) wrap.hidden = true;
}
function aiSessionRenameStart(id) {
  const sm = aiFindSession(id);
  if (!sm) return;
  aiSessionRenameId = id;
  const wrap = document.getElementById('aiSessionRenameWrap');
  const inp = document.getElementById('aiSessionRenameInput');
  if (wrap) wrap.hidden = false;
  if (inp) { inp.value = sm.title || ''; setTimeout(() => { try { inp.focus(); inp.select(); } catch (e) {} }, 40); }
}
async function aiSessionRenameSave() {
  const id = aiSessionRenameId;
  if (!id || aiSessionActionBusy) return;
  const inp = document.getElementById('aiSessionRenameInput');
  const title = String((inp && inp.value) || '').trim();
  if (!title) { if (typeof toast === 'function') toast('标题不能为空'); return; }
  aiSessionActionBusy = true;
  try {
    const r = await aiSessionPost({ action: 'rename', id, title });
    if (r && r.ok) {
      aiSessions = r.sessions || aiSessions;
      aiSessionRenameCancel();
      aiRenderSessionList();
      if (typeof toast === 'function') toast('已重命名对话');
    } else if (typeof toast === 'function') toast('重命名失败：' + ((r && r.error) || '未知错误'));
  } finally { aiSessionActionBusy = false; }
}
async function aiSessionPin(id) {
  if (!id || aiSessionActionBusy) return;
  const sm = aiFindSession(id);
  if (!sm) return;
  aiSessionActionBusy = true;
  try {
    const r = await aiSessionPost({ action: 'pin', id, pinned: !sm.pinned });
    if (r && r.ok) {
      aiSessions = r.sessions || aiSessions;
      aiRenderSessionList();
      if (typeof toast === 'function') toast(sm.pinned ? '已取消置顶' : '已置顶对话');
    } else if (typeof toast === 'function') toast('置顶失败：' + ((r && r.error) || '未知错误'));
  } finally { aiSessionActionBusy = false; }
}
async function aiSessionSwitch(id) {
  if (!id || id === aiSessionsActive || aiSessionActionBusy) return;
  if (aiBusy) { if (typeof toast === 'function') toast('当前回答进行中，请稍后再切换对话'); return; }
  aiSessionActionBusy = true;
  try {
    await aiFlushSessionSave();
    const r = await aiSessionPost({ action: 'activate', id });
    if (!r || !r.ok) { if (typeof toast === 'function') toast('切换对话失败：' + ((r && r.error) || '未知错误')); return; }
    aiSessions = r.sessions || aiSessions;
    aiSessionsActive = r.active_id || id;
    aiHistory = ((r.active && r.active.messages) || []).slice(-AI_MSG_LIMIT);
    aiCacheActive();
    aiPendingPlan = null;
    aiRenderPlanCard();
    aiRender();
    aiRenderSessionList();
    aiUpdateSessionBadge();
    if (typeof toast === 'function') toast('已切换到对话：' + ((r.session && r.session.title) || '新对话'));
  } finally { aiSessionActionBusy = false; }
}
async function aiSessionNew() {
  if (aiBusy) { if (typeof toast === 'function') toast('当前回答进行中，请稍后再新建对话'); return; }
  if (aiSessionActionBusy) return;
  if (!aiHistory.length && aiSessionsActive) { if (typeof toast === 'function') toast('当前已是新对话'); return; }
  aiSessionActionBusy = true;
  try {
    await aiFlushSessionSave();
    const r = await aiSessionPost({ action: 'create', title: '新对话', messages: [] });
    if (r && r.ok) {
      aiSessions = r.sessions || aiSessions;
      aiSessionsActive = r.active_id || (r.session && r.session.id) || '';
      aiHistory = [];
      aiCacheActive();
      aiPendingPlan = null;
      aiRenderPlanCard();
      aiRender();
      aiRenderSessionList();
      aiUpdateSessionBadge();
      if (typeof toast === 'function') toast('已新建对话');
    } else if (typeof toast === 'function') toast('新建对话失败：' + ((r && r.error) || '未知错误'));
  } finally { aiSessionActionBusy = false; }
}
async function aiSessionDelete(id) {
  if (!id || aiSessionActionBusy) return;
  const wasActive = id === aiSessionsActive;
  if (aiBusy && wasActive) { if (typeof toast === 'function') toast('当前回答进行中，暂不能删除该对话'); return; }
  aiSessionActionBusy = true;
  try {
    await aiFlushSessionSave();
    const r = await aiSessionPost({ action: 'delete', id });
    if (!r || !r.ok) { if (typeof toast === 'function') toast('删除对话失败：' + ((r && r.error) || '未知错误')); return; }
    aiSessions = r.sessions || [];
    if (wasActive) {
      aiSessionsActive = r.active_id || '';
      aiHistory = ((r.active && r.active.messages) || []).slice(-AI_MSG_LIMIT);
      aiCacheActive();
      aiPendingPlan = null;
      aiRenderPlanCard();
    }
    if (!aiSessions.length) {
      aiSessionsActive = '';
      aiHistory = [];
      aiCacheActive();
      aiSessionActionBusy = false;
      await aiSessionNew();
      return;
    }
    aiRender();
    aiRenderSessionList();
    aiUpdateSessionBadge();
    if (typeof toast === 'function') toast('已删除对话');
  } finally { aiSessionActionBusy = false; }
}
async function aiToggleSessionsPanel(force) {
  const next = typeof force === 'boolean' ? force : !aiSessionPanelOpen;
  const panel = document.getElementById('aiSessionsPanel');
  const btn = document.getElementById('aiSessionsBtn');
  if (!next) {
    aiSessionPanelOpen = false;
    if (panel) panel.hidden = true;
    if (btn) btn.setAttribute('aria-expanded', 'false');
    aiSessionRenameCancel();
    return;
  }
  await aiFlushSessionSave();
  await aiEnsureSessions(true);
  aiSessionPanelOpen = true;
  if (panel) panel.hidden = false;
  if (btn) btn.setAttribute('aria-expanded', 'true');
  aiRenderSessionList();
}
function aiExportSession() {
  const sm = aiFindSession(aiSessionsActive);
  const title = (sm && sm.title) || 'ploxOS 对话';
  const lines = ['# ploxOS AI 对话 · ' + title, '', '导出时间：' + new Date().toLocaleString('zh-CN'), ''];
  aiHistory.forEach(m => {
    lines.push(m.role === 'user' ? '## 你' : '## ploxOS');
    lines.push('');
    lines.push(String(m.content || ''));
    lines.push('');
    if (Array.isArray(m.sources) && m.sources.length) {
      m.sources.forEach((x, i) => lines.push((i + 1) + '. [' + (x.title || x.url || '来源') + '](' + (x.url || '') + ')'));
      lines.push('');
    }
  });
  const fname = 'ploxOS-对话-' + title.replace(/[\\/:*?"<>|]+/g, '_').slice(0, 30) + '.md';
  try {
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = fname;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { try { URL.revokeObjectURL(a.href); a.remove(); } catch (e) {} }, 600);
    if (typeof toast === 'function') toast('已导出当前对话：' + fname);
  } catch (e) { if (typeof toast === 'function') toast('导出失败：' + ((e && e.message) || '未知错误')); }
}
async function aiClearActiveConversation() {
  if (aiBusy) return;
  aiHistory = [];
  aiCacheActive();
  aiPendingPlan = null;
  aiRenderPlanCard();
  if (aiSessionSaveTimer) { clearTimeout(aiSessionSaveTimer); aiSessionSaveTimer = null; }
  let r = null;
  if (aiSessionsActive) r = await aiSessionPost({ action: 'clear', id: aiSessionsActive });
  if (r && r.ok) {
    aiSessions = r.sessions || aiSessions;
    const sm = aiFindSession(aiSessionsActive);
    if (sm && r.session) { sm.title = r.session.title || '新对话'; sm.preview = '还没有消息'; sm.message_count = 0; }
  }
  aiRender();
  aiRenderSessionList();
  aiUpdateSessionBadge();
  if (typeof toast === 'function') toast('当前对话已清空');
}
function aiMode() { return aiCfg && aiCfg.mode === 'operate' ? 'operate' : 'chat'; }
function aiWebMode() {
  const v = String((aiCfg && aiCfg.web_search) || 'auto').toLowerCase();
  return (v === 'on' || v === 'off') ? v : 'auto';
}
function aiThinkMode() {
  const v = String((aiCfg && aiCfg.think) || 'auto').toLowerCase();
  return (v === 'on' || v === 'off') ? v : 'auto';
}
function aiWebLabel(mode) { return mode === 'on' ? '联网·开启' : (mode === 'off' ? '联网·关闭' : '联网·自动'); }
function aiThinkLabel(mode) { return mode === 'on' ? '思考·开启' : (mode === 'off' ? '思考·关闭' : '思考·自动'); }
function aiMessageHtml(text) {
  return escapeHtml(String(text || '')).replace(/\[(\d{1,2})\]/g, '<span class="ai-cite">[$1]</span>');
}
function aiFmtBytes(n) {
  n = Number(n) || 0;
  if (n >= 1073741824) return (n / 1073741824).toFixed(2) + ' GB';
  if (n >= 1048576) return (n / 1048576).toFixed(1) + ' MB';
  if (n >= 1024) return (n / 1024).toFixed(1) + ' KB';
  return n + ' B';
}
function aiScroll() {
  const box = document.getElementById('aiChat');
  if (box) box.scrollTop = box.scrollHeight;
}
function aiRenderQuick() {
  const quick = document.getElementById('aiQuick');
  if (!quick) return;
  const list = aiMode() === 'operate' ? [
    ['打开设置', '打开设置'],
    ['打开计算器', '打开计算器'],
    ['写一段文字', '在文本编辑器里写一段自我介绍'],
  ] : [
    ['联网搜最新', '搜索一下 Python 的最新稳定版本是多少？'],
    ['介绍系统', '介绍一下 ploxOS 有哪些功能'],
    ['安装到硬盘', '怎么把 ploxOS 安装到硬盘？'],
    ['终端命令', '帮我写一个查看磁盘占用的终端命令'],
  ];
  quick.innerHTML = list.map(x => `<button type="button" data-ai-prompt="${escapeHtml(x[1])}">${escapeHtml(x[0])}</button>`).join('');
}
function aiRender() {
  const box = document.getElementById('aiChat');
  if (!box) return;
  const op = aiMode() === 'operate';
  if (!aiHistory.length) {
    box.innerHTML = `<div class="ai-empty">
      <div class="ai-empty-orb">${icon('spark')}</div>
      <b>${op ? 'AI 操作模式' : 'ploxOS 提问窗口'}</b>
      <p>${op
        ? '输入想让 AI 电脑完成的任务。任务会在隔离的「AI 工作台」里执行，只会操作隔离工作台内可用的内置 Web 应用（原生应用除外），不会碰你当前的工作桌面。'
        : '0.8B 本地模型就在这台电脑上运行，支持自动/开启/关闭联网搜索、按需深度思考，也可以在「模型 / API」中下载或导入更多 GGUF 模型。'}</p>
      <div class="ai-feats">${op
        ? '<span>🧭 五步统一流程</span><span>🧩 25 个内置应用接口</span><span>🛡 隔离执行</span>'
        : '<span>🧠 0.8B 本地推理</span><span>🌐 联网搜索 + 来源</span><span>⚡ 按需思考</span>'}</div>
    </div>`;
  } else {
    box.innerHTML = aiHistory.map(m => {
      const srcs = (m.role === 'assistant' && Array.isArray(m.sources)) ? m.sources.filter(x => x && x.url) : [];
      const searchUsed = !!(m.search && m.search.used);
      const searchNote = (m.role === 'assistant' && m.search && m.search.enabled && !m.search.used && m.search.query)
        ? `<div class="ai-search-note">${escapeHtml(m.search.error || '联网搜索没有找到结果，已由本地模型直接回答')}</div>` : '';
      const srcHtml = srcs.length ? `<div class="ai-sources">
          <div class="ai-src-head"><span>${searchUsed ? '🌐 联网来源' : '参考来源'} · ${srcs.length} 条</span>${m.search && m.search.query ? `<em>${escapeHtml(String(m.search.query).slice(0, 42))}</em>` : ''}</div>
          ${srcs.map((x, i) => `<a class="ai-src" href="${escapeHtml(String(x.url || ''))}" target="_blank" rel="noopener noreferrer" data-ai-src="${escapeHtml(String(x.url || ''))}">
            <b><i>${i + 1}</i>${escapeHtml(String(x.title || x.url || '').slice(0, 80))}</b>
            <span>${escapeHtml(String(x.snippet || '').slice(0, 120))}</span>
            <em>${escapeHtml(String(x.site || '').slice(0, 40))}</em>
          </a>`).join('')}
        </div>` : '';
      return `
      <div class="ai-msg ${m.role}">
        <div class="ai-who">${m.role === 'user' ? '你' : (m.action === 'goto-ai' ? 'AI 操作层' : 'ploxOS')}${m.role === 'assistant' && searchUsed ? '<span class="ai-who-tag">已联网</span>' : ''}</div>
        <div class="ai-text">${aiMessageHtml(m.content)}</div>
        ${searchNote}
        ${srcHtml}
        ${m.role === 'assistant' && m.action === 'goto-ai' ? `<button type="button" class="ai-goto-btn" data-ai-goto="1">查看 AI 工作台 →</button>` : ''}
      </div>`;
    }).join('');
  }
  if (aiBusy) {
    const busyText = aiMode() === 'chat' && aiWebMode() !== 'off' ? '正在搜索并思考…' : '';
    box.insertAdjacentHTML('beforeend',
      `<div class="ai-msg assistant ai-typing" id="aiTyping"><div class="ai-who">ploxOS${busyText ? ' · ' + busyText : ''}</div><div class="ai-text"><i></i><i></i><i></i></div></div>`);
  }
  aiScroll();
}
function aiSetState(text, tone) {
  const el = document.getElementById('aiState');
  if (!el) return;
  el.textContent = text;
  el.className = 'ai-badge' + (tone ? ' ' + tone : '');
}
function aiUpdateModeUI() {
  const mode = aiMode();
  const app = document.getElementById('aiApp');
  if (app) app.querySelectorAll('[data-ai-mode]').forEach(b => b.classList.toggle('on', b.dataset.aiMode === mode));
  const input = document.getElementById('aiInput');
  if (input) input.placeholder = mode === 'operate'
    ? '描述要 AI 在 AI 工作台完成的任务…（Enter 发送）'
    : '问点什么…（Enter 发送，Shift+Enter 换行）';
  const ws = aiWebMode(), th = aiThinkMode();
  const webBtn = document.getElementById('aiWebToggle');
  if (webBtn) {
    webBtn.style.display = mode === 'operate' ? 'none' : '';
    webBtn.dataset.mode = ws;
    webBtn.classList.toggle('on', ws === 'on');
    webBtn.classList.toggle('off', ws === 'off');
    const label = webBtn.querySelector('span'); if (label) label.textContent = aiWebLabel(ws);
    webBtn.title = ws === 'auto' ? '联网搜索：自动（时效/事实问题自动搜索，点击切换为总是开启）'
      : (ws === 'on' ? '联网搜索：总是开启（点击切换为关闭）' : '联网搜索：关闭（点击切换为自动）');
  }
  const thinkBtn = document.getElementById('aiThinkToggle');
  if (thinkBtn) {
    thinkBtn.style.display = mode === 'operate' ? 'none' : '';
    thinkBtn.dataset.mode = th;
    thinkBtn.classList.toggle('on', th === 'on');
    thinkBtn.classList.toggle('off', th === 'off');
    const label = thinkBtn.querySelector('span'); if (label) label.textContent = aiThinkLabel(th);
    thinkBtn.title = th === 'auto' ? '深度思考：自动按问题复杂度开启（点击切换为总是开启）'
      : (th === 'on' ? '深度思考：总是开启（点击切换为关闭）' : '深度思考：关闭（点击切换为自动）');
  }
  const planBtn = document.getElementById('aiPlanToggle');
  if (planBtn) {
    planBtn.style.display = mode === 'operate' ? '' : 'none';
    planBtn.dataset.mode = aiPlanPreview ? 'on' : 'off';
    planBtn.classList.toggle('on', !!aiPlanPreview);
    const plabel = planBtn.querySelector('span');
    if (plabel) plabel.textContent = aiPlanPreview ? '先预览计划·开' : '先预览计划';
    planBtn.title = aiPlanPreview ? '先预览计划：已开启（点击切换为直接执行）' : '先预览计划：已关闭（点击切换为确认后执行）';
  }
  const hint = document.getElementById('aiHint');
  if (hint) {
    if (mode === 'operate') hint.textContent = '操作模式：任务在隔离的 AI 工作台执行，不会切换或操作你的当前桌面；可开启「先预览计划」确认后再执行。';
    else {
      const netTxt = ws === 'off' ? '联网已关闭' : (ws === 'on' ? '总是联网搜索' : '联网自动');
      const thTxt = th === 'off' ? '思考关闭' : (th === 'on' ? '总是思考' : '思考自动');
      hint.textContent = (aiCfg.backend === 'api'
        ? '当前使用 API 接口回答（模型：' + (aiCfg.api_model || '未配置') + '）'
        : '0.8B 模型在本机运行，首次回答会加载模型') + ' · ' + netTxt + ' · ' + thTxt + '。';
    }
  }
  const modeHint = document.getElementById('aiModeHint');
  if (modeHint) modeHint.textContent = mode === 'operate' ? '让 AI 操作隔离工作台' : (aiCfg.backend === 'api' ? 'API 对话' : '本地模型对话');
  aiRenderQuick();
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
      aiModelReady = true;
      AI_LOAD.active = false;
      AI_LOAD.progress = 100;
      AI_LOAD.stage = '本地模型已就绪';
      const badge = document.getElementById('aiState');
      if (badge) {
        if (aiBusy) { badge.textContent = '思考中'; badge.className = 'ai-badge busy'; }
        else { badge.textContent = '本地就绪'; badge.className = 'ai-badge on'; }
      }
      updateIsland();
      token.timer = setTimeout(() => { if (aiLoadWatch === token) stopAiLoadWatch(); }, 250);
    } else if (aiBusy) {
      AI_LOAD.active = true;
      AI_LOAD.progress = Math.max(8, AI_LOAD.progress || 8);
      AI_LOAD.stage = (st && st.error) || AI_LOAD.stage || '启动本地模型';
      updateIsland();
      token.timer = setTimeout(tick, 650);
    } else {
      AI_LOAD.stage = (st && st.error) || '模型未就绪';
      AI_LOAD.progress = 0;
      updateIsland();
      token.timer = setTimeout(() => { if (aiLoadWatch === token) stopAiLoadWatch(); }, 1400);
    }
  };
  tick();
}

async function aiRefreshConfig() {
  try {
    const c = await api('/api/ai/config');
    if (c && c.ok) aiCfg = c;
  } catch (e) {}
  return aiCfg;
}
async function aiRefreshStatus() {
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 8000);
    const st = await api('/api/ai/status', { signal: ctrl.signal });
    clearTimeout(timer);
    const model = document.getElementById('aiModel');
    if (aiCfg.backend === 'api') {
      aiModelReady = !!(aiCfg.api_base && aiCfg.api_model);
      AI_LOAD.active = false;
      if (aiLoadWatch) stopAiLoadWatch();
      if (model) model.textContent = 'API · ' + (aiCfg.api_model || '未配置') + (aiCfg.api_base ? ' · ' + aiCfg.api_base : '');
      aiSetState(aiModelReady ? 'API 已配置' : 'API 未配置', aiModelReady ? 'on' : 'off');
      return st || null;
    }
    if (model && st && st.model) model.textContent = st.model + (st.runtime ? ' · ' + String(st.runtime).toUpperCase() : '') + ' · 本机推理';
    if (!st || !st.installed) { aiModelReady = false; aiSetState('模型未安装', 'off'); }
    else if (st.ready) {
      aiModelReady = true;
      AI_LOAD.active = false;
      if (aiLoadWatch) stopAiLoadWatch(); else updateIsland();
      aiSetState('本地就绪', 'on');
    } else if (st.loading) {
      aiModelReady = false;
      AI_LOAD.progress = Number(st.load_progress) || 8;
      AI_LOAD.stage = st.load_stage || '加载模型';
      startAiLoadWatch();
      aiSetState(AI_LOAD.progress + '% · ' + AI_LOAD.stage, 'busy');
    } else { aiModelReady = false; aiSetState('待加载', 'idle'); }
    return st;
  } catch (e) {
    aiSetState('状态未知', 'off');
    return null;
  }
}

async function aiSendChat(value) {
  const input = document.getElementById('aiInput');
  if (input) input.value = '';
  aiBusy = true;
  aiUsing = true;
  aiRender();
  const send = document.getElementById('aiSend');
  if (send) send.disabled = true;
  const webMode = aiWebMode(), thinkMode = aiThinkMode();
  aiSetState(webMode !== 'off' ? '搜索 / 思考中' : '思考中', 'busy');
  if (aiCfg.backend === 'api') { AI_LOAD.active = false; updateIsland(); }
  else if (aiModelReady) { AI_LOAD.active = false; updateIsland(); }
  else startAiLoadWatch();
  try {
    const r = await api('/api/ai/chat', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ messages: aiHistory.slice(-20), mode: 'chat', web_search: webMode, think: thinkMode })
    });
    aiBusy = false;
    if (r && r.ok) {
      const item = { role: 'assistant', content: r.reply };
      if (Array.isArray(r.sources) && r.sources.length) {
        item.sources = r.sources.slice(0, 4).map(x => ({
          title: String(x.title || '').slice(0, 90), url: String(x.url || '').slice(0, 260),
          snippet: String(x.snippet || '').slice(0, 140), site: String(x.site || '').slice(0, 40)
        })).filter(x => x.url);
      }
      if (r.search) item.search = {
        mode: r.search.mode || webMode, enabled: !!r.search.enabled, used: !!r.search.used,
        query: String(r.search.query || '').slice(0, 120), error: String(r.search.error || '').slice(0, 120),
        count: Number(r.search.count) || 0
      };
      aiHistory.push(item);
      aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
      aiSave();
      if (r.search && r.search.used) aiSetState('已联网 · ' + (r.backend === 'api' ? 'API' : '本地') + '就绪', 'on');
      else if (r.backend === 'api') aiSetState('API 就绪', 'on');
      else aiSetState('本地就绪', 'on');
    } else {
      aiHistory.push({ role: 'assistant', content: '错误：' + ((r && r.error) || '模型暂时不可用') });
      aiSetState(aiCfg.backend === 'api' ? 'API 错误' : '未就绪', 'off');
    }
  } catch (e) {
    aiBusy = false;
    aiHistory.push({ role: 'assistant', content: '⚠️ 无法连接 AI 服务，请稍后重试。' });
    aiSetState('连接失败', 'off');
  }
  aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
  aiSave();
  aiRender();
  aiUsing = false;
  updateIsland();
  if (send) send.disabled = false;
  if (input) input.focus();
}

function aiPlanRiskLabel(risk) {
  return risk === 'high' ? '高风险' : (risk === 'low' ? '只读' : '中风险');
}
function aiRenderPlanCard() {
  const card = document.getElementById('aiPlanCard');
  if (!card) return;
  const p = aiPendingPlan;
  if (!p || !p.plan_id) {
    card.hidden = true;
    card.innerHTML = '';
    return;
  }
  const steps = Array.isArray(p.steps) ? p.steps : [];
  const sourceLabel = p.source === 'rule' ? '规则计划' : '模型动态计划';
  const writeCount = Number(p.write_count) || 0;
  const effects = Array.isArray(p.effects) ? p.effects : [];
  card.hidden = false;
  card.className = 'ai-plan-card';
  card.innerHTML =
    '<div class="ai-plan-head"><b>执行计划预览</b><em>' + escapeHtml(sourceLabel) + ' · ' + steps.length + ' 步' +
      (writeCount ? ' · ' + writeCount + ' 步写入/修改' : '') + '</em>' +
      '<span class="ai-plan-goal">' + escapeHtml(p.goal || '') + '</span></div>' +
    '<div class="ai-plan-steps">' + steps.map((st, i) => {
      const risk = st.risk || (st.write ? 'medium' : 'low');
      const tag = st.write ? ('写入 · ' + aiPlanRiskLabel(risk)) : '只读';
      const sub = [st.app_name || st.app || '', st.path || ''].filter(Boolean).join(' · ');
      return '<div class="ai-plan-row risk-' + escapeHtml(risk) + '" role="listitem" aria-label="' +
        escapeHtml((i + 1) + '. ' + (st.title || st.action || '') + '（' + tag + '）') + '">' +
        '<i class="ai-plan-num">' + (i + 1) + '</i>' +
        '<div class="ai-plan-main"><b>' + escapeHtml(st.title || st.action || '') + '</b>' +
        (sub ? '<span>' + escapeHtml(sub) + '</span>' : '') + '</div>' +
        '<em class="ai-plan-tag">' + escapeHtml(tag) + '</em></div>';
    }).join('') + '</div>' +
    (effects.length ? '<div class="ai-plan-effects"><b>预计影响</b>' + effects.map(x => '<span>' + escapeHtml(x) + '</span>').join('') + '</div>' : '') +
    '<div class="ai-plan-note">确认后才会在隔离 AI 工作台开始执行；取消不会产生任务或文件副作用。</div>' +
    '<div class="ai-plan-foot"><button type="button" class="btn primary" id="aiPlanConfirm" aria-label="确认执行计划">确认执行</button>' +
      '<button type="button" class="btn" id="aiPlanCancel" aria-label="取消计划">取消</button></div>';
}
async function aiRequestPlan(value) {
  const input = document.getElementById('aiInput');
  if (input) input.value = '';
  aiBusy = true;
  aiUsing = true;
  aiRender();
  const send = document.getElementById('aiSend');
  if (send) send.disabled = true;
  aiSetState('生成计划', 'busy');
  try {
    const r = await api('/api/ai/plan', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ goal: value })
    });
    aiBusy = false;
    aiUsing = false;
    if (r && r.ok && r.plan) {
      aiPendingPlan = r.plan;
      aiHistory.push({ role: 'assistant', content: '已生成执行计划：共 ' + (r.plan.steps_count || 0) + ' 步' +
        (r.plan.write_count ? '，其中 ' + r.plan.write_count + ' 步会写入或修改数据' : '，均为只读操作') +
        '。请在下方计划卡片中确认执行或取消。', action: 'plan' });
      aiSetState('等待确认', 'on');
    } else {
      aiPendingPlan = null;
      aiHistory.push({ role: 'assistant', content: '⚠️ 无法生成执行计划：' + ((r && r.error) || '未知错误') });
      aiSetState('计划失败', 'off');
    }
  } catch (e) {
    aiBusy = false;
    aiUsing = false;
    aiPendingPlan = null;
    aiHistory.push({ role: 'assistant', content: '⚠️ 无法连接 AI 操作层服务。' });
    aiSetState('连接失败', 'off');
  }
  aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
  aiSave();
  aiRender();
  aiRenderPlanCard();
  updateIsland();
  if (send) send.disabled = false;
  if (input) input.focus();
}

async function aiDeliverTaskMessage(sessionId, msg) {
  if (sessionId && sessionId !== aiSessionsActive && aiSessionsActive) {
    const r = await aiSessionPost({ action: 'append', id: sessionId, messages: [msg] });
    if (r && r.ok) {
      aiSessions = r.sessions || aiSessions;
      aiRenderSessionList();
      aiUpdateSessionBadge();
      return true;
    }
  }
  aiHistory.push(msg);
  aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
  aiSave();
  aiRender();
  aiRenderSessionList();
  return true;
}

function aiWatchOperate(jobId) {
  if (!jobId) return;
  if (aiOperateWatch && aiOperateWatch.timer) clearTimeout(aiOperateWatch.timer);
  const token = { id: jobId, timer: null, done: false, sessionId: aiSessionsActive };
  aiOperateWatch = token;
  const tick = async () => {
    if (aiOperateWatch !== token || token.done) return;
    let r = null;
    try { r = await api('/api/ai/operate/status?job=' + encodeURIComponent(jobId)); } catch (e) {}
    if (aiOperateWatch !== token || token.done) return;
    const job = r && r.job;
    if (job) {
      if (job.status === 'running') {
        aiSetState('操作中 · ' + (job.stage || '执行'), 'busy');
        token.timer = setTimeout(tick, 1200);
        return;
      }
      token.done = true;
      let msg = null;
      if (job.status === 'done') {
        msg = { role: 'assistant', content: '操作任务完成：' + (job.summary || '已完成'), action: 'goto-ai' };
        aiSetState('操作完成', 'on');
      } else if (job.status === 'cancelled') {
        msg = { role: 'assistant', content: '操作任务已取消：' + (job.summary || '任务已取消'), action: 'goto-ai' };
        aiSetState('已取消', 'off');
      } else {
        msg = { role: 'assistant', content: '⚠️ 操作任务未完成：' + (job.error || job.summary || '未知错误'), action: 'goto-ai' };
        aiSetState('操作失败', 'off');
      }
      await aiDeliverTaskMessage(token.sessionId, msg);
      aiRenderSheet();
      return;
    }
    token.timer = setTimeout(tick, 1500);
  };
  tick();
}

async function aiSendOperate(value) {
  if (aiPlanPreview) return aiRequestPlan(value);
  const input = document.getElementById('aiInput');
  if (input) input.value = '';
  aiBusy = true;
  aiUsing = true;
  aiRender();
  const send = document.getElementById('aiSend');
  if (send) send.disabled = true;
  aiSetState('创建任务', 'busy');
  try {
    const r = await api('/api/ai/operate', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ goal: value })
    });
    aiBusy = false;
    aiUsing = false;
    if (r && r.ok) {
      aiHistory.push({ role: 'assistant', content: '已启动操作任务：' + value + '\n' + (r.reply || 'AI 会在隔离的 AI 工作台里执行；可在本窗口和灵动岛查看进度与当前步骤。'), action: 'goto-ai' });
      aiSetState('任务已启动', 'busy');
      const jobId = r.job && r.job.id;
      if (jobId) aiWatchOperate(jobId);
      else aiSetState('执行中', 'busy');
    } else {
      aiHistory.push({ role: 'assistant', content: '⚠️ 无法启动操作任务：' + ((r && r.error) || '未知错误') });
      aiSetState('启动失败', 'off');
    }
  } catch (e) {
    aiBusy = false;
    aiUsing = false;
    aiHistory.push({ role: 'assistant', content: '⚠️ 无法连接 AI 操作层服务。' });
    aiSetState('连接失败', 'off');
  }
  aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
  aiSave();
  aiRender();
  updateIsland();
  if (send) send.disabled = false;
  if (input) input.focus();
}

async function aiSend(text) {
  const value = String(text || '').trim();
  if (!value || aiBusy) return;
  aiHistory.push({ role: 'user', content: value });
  aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
  aiSave();
  if (aiMode() === 'operate') return aiSendOperate(value);
  return aiSendChat(value);
}

async function aiLoadModels() {
  try {
    const r = await api('/api/ai/models');
    if (r && r.ok) {
      aiModelsState = {
        loaded: true,
        models: r.models || [],
        recommended: r.recommended || [],
        jobs: r.jobs || [],
        active: r.active || null,
        storage: r.storage || '',
        free_bytes: r.free_bytes || 0,
      };
      if (r.config && r.config.ok) aiCfg = r.config;
    }
  } catch (e) {}
  return aiModelsState;
}
function aiRenderJobsHtml() {
  const jobs = aiModelsState.jobs || [];
  if (!jobs.length) return '<div class="ai-sec-note">暂无下载或导入任务</div>';
  return jobs.map(j => {
    const pct = Math.max(0, Math.min(100, Number(j.pct) || 0));
    const label = j.status === 'running' ? (j.pct ? pct + '%' : aiFmtBytes(j.bytes)) : (j.status === 'done' ? '已完成' : '失败');
    const detail = j.error ? escapeHtml(j.error) : (j.status === 'running'
      ? aiFmtBytes(j.bytes) + (j.total ? ' / ' + aiFmtBytes(j.total) : ' / 计算大小')
      : (j.status === 'done' ? aiFmtBytes(j.bytes) + ' · 已加入模型库' : ''));
    return `<div class="ai-job"><div class="ai-job-top"><span>${escapeHtml(j.name || j.kind || '模型任务')}</span><em class="${j.status === 'error' ? 'bad' : (j.status === 'done' ? 'ok' : '')}">${escapeHtml(label)}</em></div>
      <div class="ai-bar"><i style="width:${j.status === 'done' ? 100 : pct}%"></i></div>
      <div class="ai-sec-note">${detail}</div></div>`;
  }).join('');
}
function aiUpdateJobListDom() {
  const el = document.getElementById('aiJobList');
  if (el) el.innerHTML = aiRenderJobsHtml();
}
function aiPollModelJob(jobId) {
  if (!jobId) return;
  const tick = async () => {
    let r = null;
    try { r = await api('/api/ai/models/job?id=' + encodeURIComponent(jobId)); } catch (e) {}
    const job = r && r.job;
    if (!job) return;
    const jobs = aiModelsState.jobs || [];
    const idx = jobs.findIndex(x => x.id === jobId);
    if (idx >= 0) jobs[idx] = job; else jobs.unshift(job);
    aiModelsState.jobs = jobs;
    aiUpdateJobListDom();
    if (job.status === 'running') {
      setTimeout(tick, 600);
      return;
    }
    if (job.status === 'done') toast('模型已加入模型库：' + (job.model_id || job.name));
    else toast('错误：' + (job.error || '模型任务失败'));
    await aiLoadModels();
    aiRenderSheet();
    aiRefreshConfig().then(() => { aiRefreshStatus(); });
  };
  tick();
}

function aiSheetModelsHtml() {
  const st = aiModelsState || {};
  const active = st.active || {};
  const models = st.models || [];
  const recs = st.recommended || [];
  const modelRows = models.length ? models.map(m => `
    <div class="ai-model-row ${m.active ? 'on' : ''}">
      <div class="ai-model-info"><b>${escapeHtml(m.name)}</b><span>${m.source === 'user' ? '导入 / 下载' : '内置'} · ${aiFmtBytes(m.size)}</span></div>
      ${m.active ? '<span class="ai-mini-tag on">使用中</span>' : `<button type="button" class="ai-mini-btn" data-ai-model-select="${escapeHtml(m.id)}">使用</button>`}
      ${m.removable ? `<button type="button" class="ai-mini-btn danger" data-ai-model-remove="${escapeHtml(m.id)}">删除</button>` : ''}
    </div>`).join('') : '<div class="ai-sec-note">未发现本地 GGUF 模型</div>';
  const recRows = recs.length ? recs.map(r => `
    <div class="ai-rec-row">
      <div class="ai-model-info"><b>${escapeHtml(r.name)}</b><span>${escapeHtml(String(r.size_mb || 0))} MB · ${escapeHtml(r.note || '')}</span></div>
      <button type="button" class="ai-mini-btn primary" data-ai-download-url="${escapeHtml(r.url)}" data-ai-download-name="${escapeHtml((r.id || 'model') + '.gguf')}">下载</button>
    </div>`).join('') : '';
  if (!st.loaded) return '<div class="ai-sec-note">正在读取模型库…</div>';
  return `
    <div class="ai-sec">
      <div class="ai-sec-title">当前本地模型</div>
      <div class="ai-model-now"><b>${escapeHtml(active.name || aiCfg.model || '未检测')}</b>
        <span>${active.source === 'user' ? '模型库' : '内置'}${active.size ? ' · ' + aiFmtBytes(active.size) : ''}</span></div>
      <div class="ai-sec-note">模型目录：${escapeHtml(st.storage || '')} · 可用空间 ${aiFmtBytes(st.free_bytes || 0)}</div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">已安装模型 <span class="ai-sec-count">${models.length}</span></div>
      <div class="ai-model-list">${modelRows}</div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">下载更多模型</div>
      ${recRows}
      <div class="ai-inline-form"><input id="aiDlUrl" placeholder="粘贴 GGUF 直链 https://…"><button type="button" class="ai-mini-btn primary" id="aiDlCustom">下载</button></div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">导入本地模型</div>
      <div class="ai-inline-form"><input id="aiImportPath" placeholder="/home/nova/models/xxx.gguf"><button type="button" class="ai-mini-btn primary" id="aiImportBtn">导入</button></div>
      <div class="ai-sec-note">填入已有 .gguf 文件路径，系统会校验并复制到模型库；内置模型不会重复复制。</div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">下载 / 导入任务</div>
      <div id="aiJobList">${aiRenderJobsHtml()}</div>
    </div>`;
}
function aiSheetApiHtml() {
  const backend = aiCfg.backend === 'api' ? 'api' : 'local';
  const keyPh = aiCfg.api_key_set ? '已保存密钥（留空保持不变）' : 'sk-…（可留空，用于本地免鉴权接口）';
  const ws = aiWebMode(), th = aiThinkMode();
  const seg = (attr, cur, opts) => `<div class="ai-mini-seg">${opts.map(o => `<button type="button" class="${cur === o[0] ? 'on' : ''}" ${attr}="${o[0]}">${o[1]}</button>`).join('')}</div>`;
  return `
    <div class="ai-sec">
      <div class="ai-sec-title">联网与思考</div>
      <div class="ai-pref-row"><span>🌐 联网搜索</span>
        ${seg('data-ai-web-set', ws, [['auto', '自动'], ['on', '总是开启'], ['off', '关闭']])}</div>
      <div class="ai-pref-row"><span>⚡ 深度思考</span>
        ${seg('data-ai-think-set', th, [['auto', '自动'], ['on', '总是开启'], ['off', '关闭']])}</div>
      <div class="ai-sec-note">自动联网会为最新资讯、天气、版本、价格等时效与事实问题先搜索网页，再把结果和来源交给模型；普通讲解保持离线。深度思考仅按问题复杂度启用，不拖慢日常问答。</div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">对话后端</div>
      <div class="ai-backend-row">
        <button type="button" class="ai-mini-btn ${backend === 'local' ? 'on' : ''}" data-ai-backend="local">本地模型（llama.cpp）</button>
        <button type="button" class="ai-mini-btn ${backend === 'api' ? 'on' : ''}" data-ai-backend="api">API 接口（OpenAI 兼容）</button>
      </div>
      <div class="ai-sec-note">本地模型完全离线；API 模式会把对话内容发送到下面配置的接口。</div>
    </div>
    <div class="ai-sec">
      <div class="ai-sec-title">OpenAI 兼容接口</div>
      <label class="ai-field"><span>Base URL</span><input id="aiApiBase" placeholder="例如 https://api.openai.com/v1" value="${escapeHtml(aiCfg.api_base || '')}"></label>
      <label class="ai-field"><span>模型名</span><input id="aiApiModel" placeholder="例如 gpt-4o-mini / deepseek-chat" value="${escapeHtml(aiCfg.api_model || '')}"></label>
      <label class="ai-field"><span>API Key</span><input id="aiApiKey" type="password" autocomplete="off" placeholder="${escapeHtml(keyPh)}"></label>
      <div class="ai-btn-row">
        <button type="button" class="ai-mini-btn primary" id="aiApiSave">保存 API 配置</button>
        <button type="button" class="ai-mini-btn" id="aiApiTest">测试接口</button>
        ${aiCfg.api_key_set ? '<button type="button" class="ai-mini-btn danger" id="aiApiClearKey">清除已存密钥</button>' : ''}
      </div>
      <div id="aiApiResult" class="ai-sec-note">密钥只保存在本机 ~/.config/ploxos/ai.json（权限 600），不会回显到页面或日志。</div>
    </div>`;
}
function aiRenderSheet() {
  const body = document.getElementById('aiSheetBody');
  if (!body) return;
  const sheet = document.getElementById('aiSheet');
  if (sheet) sheet.querySelectorAll('[data-ai-tab]').forEach(b => b.classList.toggle('on', b.dataset.aiTab === aiSheetTab));
  body.innerHTML = aiSheetTab === 'api' ? aiSheetApiHtml() : aiSheetModelsHtml();
}
async function aiStartModelDownload(url, name) {
  if (!url) { toast('请输入模型下载地址'); return; }
  const r = await api('/api/ai/models/download', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ url, name })
  });
  if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '无法开始下载')); return; }
  toast('开始下载模型：' + ((r.job && r.job.name) || name));
  if (r.job && r.job.id) aiPollModelJob(r.job.id);
  aiModelsState.jobs = [r.job].concat(aiModelsState.jobs || []);
  aiUpdateJobListDom();
}
async function aiDoImportModel() {
  const el = document.getElementById('aiImportPath');
  const p = el ? el.value.trim() : '';
  if (!p) { toast('请输入 .gguf 文件路径'); return; }
  const r = await api('/api/ai/models/import', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ path: p })
  });
  if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '导入失败')); return; }
  if (r.existing) { toast('该模型已在模型库中'); await aiLoadModels(); aiRenderSheet(); return; }
  toast('开始导入模型…');
  if (r.job && r.job.id) aiPollModelJob(r.job.id);
  aiModelsState.jobs = [r.job].concat(aiModelsState.jobs || []);
  aiUpdateJobListDom();
}
function aiBindSheet(sheet) {
  if (!sheet || sheet.dataset.bound) return;
  sheet.dataset.bound = '1';
  sheet.addEventListener('click', async e => {
    const tabBtn = e.target.closest('[data-ai-tab]');
    if (tabBtn) {
      aiSheetTab = tabBtn.dataset.aiTab === 'api' ? 'api' : 'models';
      aiRenderSheet();
      if (aiSheetTab === 'models') aiLoadModels().then(aiRenderSheet);
      return;
    }
    if (e.target.closest('#aiSheetClose')) return aiCloseSheet();
    const sel = e.target.closest('[data-ai-model-select]');
    if (sel) {
      const r = await api('/api/ai/models/select', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: sel.dataset.aiModelSelect }) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '切换模型失败')); return; }
      toast('已切换到模型：' + (r.active && r.active.name ? r.active.name : sel.dataset.aiModelSelect));
      await aiRefreshConfig(); await aiLoadModels(); await aiRefreshStatus(); aiRenderSheet();
      return;
    }
    const rem = e.target.closest('[data-ai-model-remove]');
    if (rem) {
      const id = rem.dataset.aiModelRemove;
      if (!confirm('确定从模型库删除「' + id + '」吗？内置模型不会受影响。')) return;
      const r = await api('/api/ai/models/remove', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id }) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '删除失败')); return; }
      toast('已删除模型：' + id);
      await aiRefreshConfig(); await aiLoadModels(); await aiRefreshStatus(); aiRenderSheet();
      return;
    }
    const dl = e.target.closest('[data-ai-download-url]');
    if (dl) { await aiStartModelDownload(dl.dataset.aiDownloadUrl, dl.dataset.aiDownloadName || ''); return; }
    if (e.target.closest('#aiDlCustom')) {
      const inp = document.getElementById('aiDlUrl');
      await aiStartModelDownload(inp ? inp.value.trim() : '', '');
      return;
    }
    if (e.target.closest('#aiImportBtn')) { await aiDoImportModel(); return; }
    const wsBtn = e.target.closest('[data-ai-web-set]');
    if (wsBtn) {
      const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ web_search: wsBtn.dataset.aiWebSet }) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '保存失败')); return; }
      aiCfg = r; aiUpdateModeUI(); aiRenderSheet();
      return;
    }
    const thBtn = e.target.closest('[data-ai-think-set]');
    if (thBtn) {
      const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ think: thBtn.dataset.aiThinkSet }) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '保存失败')); return; }
      aiCfg = r; aiUpdateModeUI(); aiRenderSheet();
      return;
    }
    const be = e.target.closest('[data-ai-backend]');
    if (be) {
      const backend = be.dataset.aiBackend === 'api' ? 'api' : 'local';
      const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ backend }) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '切换失败')); return; }
      aiCfg = r;
      aiUpdateModeUI(); aiRenderSheet(); aiRefreshStatus();
      toast(backend === 'api' ? '已切换到 API 接口后端' : '已切换到本地模型后端');
      return;
    }
    if (e.target.closest('#aiApiSave')) {
      const base = (document.getElementById('aiApiBase') || {}).value || '';
      const modelName = (document.getElementById('aiApiModel') || {}).value || '';
      const keyVal = (document.getElementById('aiApiKey') || {}).value || '';
      const payload = { backend: 'api', api_base: base.trim(), api_model: modelName.trim() };
      if (keyVal.trim()) payload.api_key = keyVal.trim();
      const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) });
      if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '保存失败')); return; }
      aiCfg = r;
      toast('API 配置已保存（密钥不会回显）');
      aiUpdateModeUI(); aiRenderSheet(); aiRefreshStatus();
      return;
    }
    if (e.target.closest('#aiApiTest')) {
      const box = document.getElementById('aiApiResult');
      if (box) { box.textContent = '正在测试接口…'; box.className = 'ai-sec-note'; }
      const payload = {
        api_base: ((document.getElementById('aiApiBase') || {}).value || '').trim(),
        api_model: ((document.getElementById('aiApiModel') || {}).value || '').trim(),
        api_key: ((document.getElementById('aiApiKey') || {}).value || '').trim(),
      };
      const r = await api('/api/ai/config/test', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) });
      if (box) {
        if (r && r.ok) { box.textContent = '连接成功（' + (r.latency_ms || 0) + ' ms）：' + (r.reply || 'OK'); box.className = 'ai-sec-note ok'; }
        else { box.textContent = '错误：' + ((r && r.error) || '接口测试失败'); box.className = 'ai-sec-note bad'; }
      }
      return;
    }
    if (e.target.closest('#aiApiClearKey')) {
      const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ clear_api_key: true }) });
      if (r && r.ok) { aiCfg = r; toast('已清除已保存的 API Key'); aiRenderSheet(); aiRefreshStatus(); }
      return;
    }
  });
}
function aiCloseSheet() {
  const sheet = document.getElementById('aiSheet');
  if (sheet) sheet.remove();
}
function aiOpenSheet(tab) {
  aiSheetTab = tab === 'api' ? 'api' : 'models';
  let sheet = document.getElementById('aiSheet');
  if (!sheet) {
    sheet = document.createElement('div');
    sheet.id = 'aiSheet';
    sheet.className = 'ai-sheet';
    sheet.innerHTML = `<div class="ai-sheet-card">
      <div class="ai-sheet-head"><b>模型与 API</b>
        <div class="ai-tabs"><button type="button" data-ai-tab="models">本地模型</button><button type="button" data-ai-tab="api">API 接口</button></div>
        <button type="button" class="ai-sheet-close" id="aiSheetClose" aria-label="关闭">×</button></div>
      <div class="ai-sheet-body" id="aiSheetBody"></div>
    </div>`;
    const app = document.getElementById('aiApp');
    if (app) app.appendChild(sheet);
    aiBindSheet(sheet);
  }
  aiRenderSheet();
  if (aiSheetTab === 'models') aiLoadModels().then(() => { if (document.getElementById('aiSheet')) aiRenderSheet(); });
  else aiRefreshConfig().then(() => { if (document.getElementById('aiSheet')) aiRenderSheet(); });
}
function bindAIAssistant() {
  const app = document.getElementById('aiApp');
  if (!app) return;
  app.querySelectorAll('[data-ai-mode]').forEach(b => b.addEventListener('click', async () => {
    const mode = b.dataset.aiMode === 'operate' ? 'operate' : 'chat';
    if (aiMode() === mode) return;
    const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ mode }) });
    if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '切换模式失败')); return; }
    aiCfg = r;
    aiUpdateModeUI();
    aiRender();
    toast(mode === 'operate' ? '已切换到操作模式：AI 会在隔离工作台执行任务' : '已切换到对话模式');
  }));
  const input = document.getElementById('aiInput');
  const send = document.getElementById('aiSend');
  if (send) send.addEventListener('click', () => aiSend(input ? input.value : ''));
  if (input) {
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        aiSend(input.value);
      }
    });
    input.addEventListener('input', () => {
      try { input.style.height = 'auto'; input.style.height = Math.min(120, input.scrollHeight) + 'px'; } catch (err) {}
    });
    setTimeout(() => { try { input.focus(); } catch (err) {} }, 120);
  }
  const webBtn = document.getElementById('aiWebToggle');
  if (webBtn) webBtn.addEventListener('click', async () => {
    if (aiMode() === 'operate') return;
    const next = { auto: 'on', on: 'off', off: 'auto' }[aiWebMode()] || 'auto';
    const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ web_search: next }) });
    if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '切换联网模式失败')); return; }
    aiCfg = r; aiUpdateModeUI();
    toast('联网搜索：' + (next === 'auto' ? '自动' : (next === 'on' ? '总是开启' : '关闭')));
  });
  const planToggle = document.getElementById('aiPlanToggle');
  if (planToggle) planToggle.addEventListener('click', () => {
    if (aiMode() !== 'operate') return;
    aiPlanPreview = !aiPlanPreview;
    try { localStorage.setItem('nova.ai.planPreview', aiPlanPreview ? '1' : '0'); } catch (err) {}
    aiUpdateModeUI();
    if (typeof toast === 'function') toast(aiPlanPreview ? '已开启「先预览计划」：确认后才会执行' : '已关闭「先预览计划」：直接执行任务');
  });
  const thinkBtn = document.getElementById('aiThinkToggle');
  if (thinkBtn) thinkBtn.addEventListener('click', async () => {
    if (aiMode() === 'operate') return;
    const next = { auto: 'on', on: 'off', off: 'auto' }[aiThinkMode()] || 'auto';
    const r = await api('/api/ai/config', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ think: next }) });
    if (!r || !r.ok) { toast('错误：' + ((r && r.error) || '切换思考模式失败')); return; }
    aiCfg = r; aiUpdateModeUI();
    toast('深度思考：' + (next === 'auto' ? '自动' : (next === 'on' ? '总是开启' : '关闭')));
  });
  const taskCard = document.getElementById('aiTaskCard');
  if (taskCard) taskCard.addEventListener('click', async e => {
    const b = e.target.closest('[data-task-act]');
    if (!b) return;
    const act = b.dataset.taskAct;
    if (act === 'desk') {
      if (IS_EMBED) embedPost({ type: 'goto-ai-desk' });
      else if (typeof switchWorkspace === 'function' && typeof AI_WS_INDEX !== 'undefined') switchWorkspace(AI_WS_INDEX);
    } else if (act === 'end') {
      b.disabled = true;
      try {
        if (window.parent && window.parent !== window && typeof window.parent.ploxAIEndTask === 'function') {
          await window.parent.ploxAIEndTask();
        } else {
          let res = null;
          try {
            res = await api('/api/ai/operate/cancel', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' });
          } catch (err) {}
          if (!res || !res.ok) {
            res = await api('/api/ai/task/end', { method: 'POST', headers: { 'content-type': 'application/json' },
              body: JSON.stringify({ status: 'cancelled', summary: '用户取消任务' }) });
          }
        }
      } catch (err) {}
      b.disabled = false;
      aiTaskCardTick(true);
    } else if (act === 'rerun') {
      const goal = b.dataset.goal || ((aiTaskHostSnapshot() && aiTaskHostSnapshot().goal) || '') ||
        ((aiTaskHistory[0] && aiTaskHistory[0].goal) || '');
      if (!goal || aiRerunBusy) return;
      b.disabled = true;
      await aiRerunTask(goal);
      b.disabled = false;
      aiTaskCardTick(true);
    }
  });
  const planCard = document.getElementById('aiPlanCard');
  if (planCard) planCard.addEventListener('click', async e => {
    if (e.target.closest('#aiPlanCancel')) {
      const p = aiPendingPlan;
      aiPendingPlan = null;
      aiRenderPlanCard();
      if (p) {
        aiHistory.push({ role: 'assistant', content: '已取消执行计划：' + (p.goal || '') + '（未执行任何操作）。' });
        aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
        aiSave();
        aiRender();
      }
      aiSetState('计划已取消', 'off');
      if (typeof toast === 'function') toast('已取消执行计划，未改动任何文件');
      return;
    }
    if (!e.target.closest('#aiPlanConfirm')) return;
    const p = aiPendingPlan;
    if (!p || !p.plan_id || aiBusy) return;
    const btn = e.target.closest('#aiPlanConfirm');
    if (btn) btn.disabled = true;
    aiBusy = true;
    aiSetState('确认计划', 'busy');
    try {
      const r = await api('/api/ai/operate', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ goal: p.goal, plan_id: p.plan_id, source: 'plan' })
      });
      aiBusy = false;
      if (r && r.ok) {
        aiPendingPlan = null;
        aiRenderPlanCard();
        aiHistory.push({ role: 'assistant', content: '已确认执行计划：' + (p.goal || '') + '\n' + (r.reply || 'AI 会在隔离的 AI 工作台里执行；可在本窗口和灵动岛查看进度与当前步骤。'), action: 'goto-ai' });
        aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
        aiSave();
        aiRender();
        aiSetState('任务已启动', 'busy');
        const jobId = r.job && r.job.id;
        if (jobId) aiWatchOperate(jobId);
        if (window.parent && window.parent !== window && typeof window.parent.ploxAISyncTask === 'function') {
          try { window.parent.ploxAISyncTask(); } catch (err) {}
        }
      } else {
        if (btn) btn.disabled = false;
        if (typeof toast === 'function') toast('无法确认计划：' + ((r && r.error) || '未知错误'));
        aiSetState('启动失败', 'off');
      }
    } catch (err) {
      aiBusy = false;
      if (btn) btn.disabled = false;
      if (typeof toast === 'function') toast('无法连接 AI 操作层服务');
      aiSetState('连接失败', 'off');
    }
  });
  const sessionsBtn = document.getElementById('aiSessionsBtn');
  if (sessionsBtn) sessionsBtn.addEventListener('click', () => aiToggleSessionsPanel());
  const sessionCurrent = document.getElementById('aiSessionCurrent');
  if (sessionCurrent) sessionCurrent.addEventListener('click', () => aiToggleSessionsPanel());
  const sessionsPanel = document.getElementById('aiSessionsPanel');
  if (sessionsPanel) sessionsPanel.addEventListener('click', async e => {
    if (e.target.closest('#aiSessionNew')) { await aiSessionNew(); return; }
    if (e.target.closest('#aiSessionExport')) { aiExportSession(); return; }
    if (e.target.closest('#aiSessionClose')) { await aiToggleSessionsPanel(false); return; }
    if (e.target.closest('#aiSessionRenameSave')) { await aiSessionRenameSave(); return; }
    if (e.target.closest('#aiSessionRenameCancel')) { aiSessionRenameCancel(); return; }
    const openB = e.target.closest('[data-ai-session-open]');
    if (openB) { await aiSessionSwitch(openB.dataset.aiSessionOpen); return; }
    const pinB = e.target.closest('[data-ai-session-pin]');
    if (pinB) { await aiSessionPin(pinB.dataset.aiSessionPin); return; }
    const renB = e.target.closest('[data-ai-session-rename]');
    if (renB) { aiSessionRenameStart(renB.dataset.aiSessionRename); return; }
    const delB = e.target.closest('[data-ai-session-del]');
    if (delB) { await aiSessionDelete(delB.dataset.aiSessionDel); return; }
  });
  const sessSearch = document.getElementById('aiSessionSearch');
  if (sessSearch) sessSearch.addEventListener('input', e => { aiSessionSearch = e.target.value || ''; aiRenderSessionList(); });
  const sessRenameInput = document.getElementById('aiSessionRenameInput');
  if (sessRenameInput) sessRenameInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') { e.preventDefault(); aiSessionRenameSave(); }
    else if (e.key === 'Escape') { aiSessionRenameCancel(); }
  });
  const clear = document.getElementById('aiClear');
  if (clear) clear.addEventListener('click', () => { aiClearActiveConversation(); });
  const sheetBtn = document.getElementById('aiOpenSheet');
  if (sheetBtn) sheetBtn.addEventListener('click', () => {
    const s = document.getElementById('aiSheet');
    if (s) aiCloseSheet(); else aiOpenSheet('models');
  });
  const quick = document.getElementById('aiQuick');
  if (quick) quick.addEventListener('click', e => {
    const b = e.target.closest('[data-ai-prompt]');
    if (b) aiSend(b.dataset.aiPrompt);
  });
  const chat = document.getElementById('aiChat');
  if (chat) chat.addEventListener('click', e => {
    const src = e.target.closest('[data-ai-src]');
    if (src) {
      e.preventDefault();
      const u = src.dataset.aiSrc || '';
      if (!/^https?:\/\//i.test(u)) return;
      if (window.open) window.open(u, '_blank');
      else location.href = u;
      return;
    }
    if (!e.target.closest('[data-ai-goto]')) return;
    if (IS_EMBED) embedPost({ type: 'goto-ai-desk' });
    else if (typeof switchWorkspace === 'function' && typeof AI_WS_INDEX !== 'undefined') switchWorkspace(AI_WS_INDEX);
  });
}

function aiTaskHostSnapshot() {
  try {
    if (window.parent && window.parent !== window && typeof window.parent.ploxAITaskSnapshot === 'function') {
      return window.parent.ploxAITaskSnapshot();
    }
  } catch (e) {}
  return null;
}
async function aiFetchTaskHistory() {
  try {
    const r = await api('/api/ai/history');
    if (r && r.ok && Array.isArray(r.items)) {
      aiTaskHistory = r.items;
      aiTaskHistoryAt = Date.now();
    }
  } catch (e) {}
  return aiTaskHistory;
}
function aiTaskSourceLabel(source) {
  const s = String(source || '').trim();
  if (s === 'history') return '历史重跑';
  if (s === 'ai_chat') return 'AI 对话';
  if (s === 'plox_agent') return 'AI 操作';
  if (s === 'plan') return '计划确认';
  return s ? s : '';
}
function aiRenderTaskCard(t, latest) {
  const card = document.getElementById('aiTaskCard');
  if (!card) return;
  const live = !!(t && t.id && t.status && t.status !== 'idle');
  const hist = latest || (aiTaskHistory && aiTaskHistory[0]) || null;
  const src = live ? t : hist;
  if (!src || !src.id || !src.goal || (src.status || 'done') === 'idle') { card.hidden = true; card.innerHTML = ''; return; }
  const fromHistory = !live;
  const state = src.status || 'done';
  const active = state === 'active' && !fromHistory;
  const pct = Math.max(0, Math.min(100, Number(src.progress) || 0));
  const phase = Number(src.phase) || 0;
  const phaseTotal = Number(src.phase_total) || 5;
  const allSteps = Array.isArray(src.steps) ? src.steps : [];
  const steps = allSteps.slice(fromHistory ? -3 : -8);
  let stepText = String(src.current_step || '').trim();
  if (!stepText && allSteps.length) {
    const last = allSteps[allSteps.length - 1];
    stepText = String((last && (last.text || last.detail)) || '').trim();
  }
  const baseState = state === 'done' ? '已完成' : (state === 'cancelled' ? '已取消' : '未完成');
  const stateText = active ? ((phase ? phase + '/' + phaseTotal + ' · ' : '') + Math.round(pct) + '%')
    : (fromHistory ? '最近 · ' + baseState : baseState);
  const statusLine = active ? stepText : (src.summary || src.error || stepText || '');
  const ts = Number(src.finished_at || src.recorded_at || 0);
  let timeText = '';
  if (!active && ts > 0) {
    try {
      const d = new Date(ts * 1000);
      const pad = n => String(n).padStart(2, '0');
      timeText = pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
    } catch (e) { timeText = ''; }
  }
  const rerunGoal = String(src.goal || '').trim();
  const sourceText = aiTaskSourceLabel(src.source || (fromHistory ? 'history' : ''));
  card.hidden = false;
  card.className = 'ai-task-card ' + state + (fromHistory ? ' from-history' : '');
  card.innerHTML =
    '<div class="aitc-head"><span class="aitc-dot"></span><b>AI 任务</b><em>' + escapeHtml(stateText) + '</em>' +
      (sourceText ? '<span class="aitc-src' + (String(src.source || '') === 'history' ? ' rerun' : '') + '">' + escapeHtml(sourceText) + '</span>' : '') +
      (timeText ? '<span class="aitc-meta">' + escapeHtml(timeText) + '</span>' : '') +
      '<span class="aitc-goal">' + escapeHtml(src.goal || '') + '</span></div>' +
    '<div class="aitc-bar"><i style="width:' + (active ? Math.max(3, pct) : (state === 'done' ? 100 : pct)) + '%"></i></div>' +
    (statusLine ? '<div class="aitc-step">' + escapeHtml(statusLine) + '</div>' : '') +
    (steps.length ? '<div class="aitc-steps">' + steps.map(st =>
      '<div class="aitc-row ' + (st.ok === false ? 'fail' : (st.kind === 'result' ? 'result' : '')) + '">' +
      '<i></i><span>' + escapeHtml(st.text || st.action || '') + '</span></div>').join('') + '</div>' : '') +
    '<div class="aitc-foot"><button type="button" data-task-act="desk">查看 AI 工作台</button>' +
      (active ? '<button type="button" class="end" data-task-act="end">取消任务</button>' :
        (rerunGoal ? '<button type="button" class="primary" data-task-act="rerun" data-goal="' + escapeHtml(rerunGoal) + '">再运行一次</button>' : '')) +
    '</div>';
}
let aiTaskCardSig = '';
async function aiTaskCardTick(force) {
  let t = aiTaskHostSnapshot();
  if (!t && window.parent === window) {
    try { t = await api('/api/ai/task'); } catch (e) { t = null; }
  }
  if (!t) t = null;
  const hasLive = !!(t && t.id && t.status && t.status !== 'idle');
  if (!hasLive && window.parent === window) {
    const now = Date.now();
    if (force || !aiTaskHistoryAt || now - aiTaskHistoryAt > 2500) {
      await aiFetchTaskHistory();
    }
  }
  const latest = aiTaskHistory && aiTaskHistory.length ? aiTaskHistory[0] : null;
  const src = hasLive ? t : latest;
  const steps = Array.isArray(src && src.steps) ? src.steps.slice(-8) : [];
  const sig = src && src.id ? JSON.stringify([hasLive ? 'live' : 'history', src.id, src.status || '',
    src.source || '', Math.round(Number(src.progress) || 0), src.phase || 0, src.current_step || '', src.goal || '',
    src.summary || '', src.error || '', src.finished_at || src.recorded_at || '',
    steps.map(st => [st.kind || '', st.ok === false ? 0 : 1, st.text || st.action || ''])]) : 'idle';
  if (sig === aiTaskCardSig && !force) return;
  aiTaskCardSig = sig;
  aiRenderTaskCard(hasLive ? t : null, latest);
}
async function aiRerunTask(goal) {
  const g = String(goal || '').trim();
  if (!g || aiRerunBusy) return false;
  aiRerunBusy = true;
  aiSetState('创建任务', 'busy');
  try {
    const r = await api('/api/ai/operate', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ goal: g, source: 'history' })
    });
    if (r && r.ok) {
      aiHistory.push({ role: 'assistant', content: '已重跑历史任务：' + g + '\n' + (r.reply || 'AI 会在隔离的 AI 工作台里执行；可在本窗口和灵动岛查看进度与当前步骤。'), action: 'goto-ai' });
      aiHistory = aiHistory.slice(-AI_MSG_LIMIT);
      aiSave();
      aiRender();
      aiSetState('任务已启动', 'busy');
      const jobId = r.job && r.job.id;
      if (jobId) aiWatchOperate(jobId); else aiSetState('执行中', 'busy');
      if (window.parent && window.parent !== window && typeof window.parent.ploxAISyncTask === 'function') {
        try { window.parent.ploxAISyncTask(); } catch (e) {}
      }
      if (typeof toast === 'function') toast('已重跑任务：' + g);
      return true;
    }
    if (typeof toast === 'function') toast('重跑失败：' + ((r && r.error) || '未知错误'));
    aiSetState('启动失败', 'off');
    return false;
  } catch (e) {
    if (typeof toast === 'function') toast('无法连接 AI 操作层服务');
    aiSetState('连接失败', 'off');
    return false;
  } finally {
    aiRerunBusy = false;
  }
}
function aiStartTaskCardWatch() {
  if (aiTaskCardTimer) clearInterval(aiTaskCardTimer);
  aiTaskCardTick(true);
  aiTaskCardTimer = setInterval(() => { aiTaskCardTick(); }, 500);
}

async function openAssistant() {
  openPanel('AI 提问', '');
  $('#panelBody').innerHTML = `
    <div class="ai-app ai-app-v2" id="aiApp">
      <div class="ai-head">
        <div class="ai-avatar">${icon('spark')}</div>
        <div class="ai-id"><b>ploxOS 提问窗口 <em>v4.67</em></b><span id="aiModel">正在检测模型…</span></div>
        <span class="ai-badge" id="aiState">检测中</span>
        <button type="button" class="ai-toolbtn" id="aiSessionsBtn" aria-expanded="false" aria-label="对话记录" title="对话记录（多会话）">${icon('note')}<span>对话</span><b class="ai-sess-count" id="aiSessionCount">0</b></button>
        <button type="button" class="ai-toolbtn" id="aiOpenSheet" title="模型库与 API 设置">${icon('gear')}<span>模型 / API</span></button>
        <button type="button" class="ai-toolbtn ai-icon-only" id="aiClear" title="清空对话">${icon('trash')}</button>
      </div>
      <div class="ai-modebar">
        <div class="ai-seg" role="group" aria-label="AI 模式">
          <button type="button" data-ai-mode="chat" class="on">💬 对话模式</button>
          <button type="button" data-ai-mode="operate">🖥 操作模式</button>
        </div>
        <button type="button" class="ai-chip" id="aiWebToggle" data-mode="auto" title="联网搜索：自动">🌐 <span>联网·自动</span></button>
        <button type="button" class="ai-chip" id="aiThinkToggle" data-mode="auto" title="深度思考：自动">⚡ <span>思考·自动</span></button>
        <button type="button" class="ai-chip" id="aiPlanToggle" data-mode="off" title="先预览计划：已关闭" style="display:none">🧭 <span>先预览计划</span></button>
        <button type="button" class="ai-chip ai-session-chip" id="aiSessionCurrent" aria-label="当前对话：新对话" title="当前对话">💬 新对话</button>
        <span class="ai-mode-hint" id="aiModeHint"></span>
      </div>
      <div class="ai-sessions" id="aiSessionsPanel" hidden>
        <div class="ai-sess-head">
          <b>对话记录 <em id="aiSessionTotal">0</em></b>
          <span class="ai-sess-head-acts">
            <button type="button" id="aiSessionNew" aria-label="新建对话">＋ 新对话</button>
            <button type="button" id="aiSessionExport" aria-label="导出当前对话">导出</button>
            <button type="button" id="aiSessionClose" aria-label="收起对话列表">收起</button>
          </span>
        </div>
        <div class="ai-sess-search"><input id="aiSessionSearch" type="search" maxlength="80" placeholder="搜索对话标题或内容…" aria-label="搜索对话" autocomplete="off"></div>
        <div class="ai-sess-rename" id="aiSessionRenameWrap" hidden>
          <input id="aiSessionRenameInput" type="text" maxlength="40" placeholder="输入新的对话标题" aria-label="对话新标题" autocomplete="off">
          <button type="button" id="aiSessionRenameSave" aria-label="保存对话标题">保存</button>
          <button type="button" id="aiSessionRenameCancel" aria-label="取消重命名">取消</button>
        </div>
        <div class="ai-sess-list" id="aiSessionList" role="list" aria-label="对话列表"></div>
      </div>
      <div class="ai-plan-card" id="aiPlanCard" hidden></div>
      <div class="ai-task-card" id="aiTaskCard" hidden></div>
      <div class="ai-chat" id="aiChat"></div>
      <div class="ai-quick" id="aiQuick"></div>
      <div class="ai-compose">
        <textarea id="aiInput" rows="2" placeholder="问点什么…（Enter 发送，Shift+Enter 换行）"></textarea>
        <button class="btn primary" id="aiSend">发送</button>
      </div>
      <div class="ai-hint" id="aiHint">模型在本机离线运行，首次回答会加载模型，可能需要几十秒。</div>
    </div>`;
  hydrate($('#panelBody'));
  aiBusy = false;
  aiUsing = false;
  aiModelReady = false;
  if (aiLoadWatch) stopAiLoadWatch();
  aiSessionPanelOpen = false;
  aiSessionSearch = '';
  aiSessionRenameId = '';
  bindAIAssistant();
  aiStartTaskCardWatch();
  await aiEnsureSessions();
  aiRender();
  aiRenderSessionList();
  await aiRefreshConfig();
  aiUpdateModeUI();
  aiRender();
  const st = await aiRefreshStatus();
  if (st && aiCfg.backend === 'api' && aiCfg.api_model) aiSetState('API 已配置', 'on');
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
let APP_CENTER_TIMER = null;
let APP_CENTER_TOKEN = 0;

function renderAppCenter(doRefresh = false) {
  const token = ++APP_CENTER_TOKEN;
  if (APP_CENTER_TIMER) { clearInterval(APP_CENTER_TIMER); APP_CENTER_TIMER = null; }
  openPanel('应用中心', `<button class="pbtn" id="btnAppRefresh" title="刷新应用列表">${icon('restart')}</button><button class="pbtn" id="btnAppCustom" title="自定义图标与大小">${icon('image')}</button><button class="pbtn" id="btnAddApp" title="添加应用">${icon('plus')}</button>`);
  const openWins = (typeof window.ploxOpenWindows === 'function' ? window.ploxOpenWindows() : []) || [];
  const hist = (typeof window.ploxHistory === 'function' ? window.ploxHistory() : []) || [];
  const historyOnly = hist.filter(h => !openWins.some(w => w.id === h.id)).slice(0, 6);
  const extCards = EXTERNAL.map(a => {
    const label = a.ohos ? '鸿蒙' : (a.wine ? 'Wine' : (a.source === 'system' ? '系统' : '已安装'));
    return `<div class="appcard extapp" data-extid="${escapeHtml(a.id)}" data-exec="${encodeURIComponent(a.exec || '')}" data-name="${escapeHtml(a.name)}" data-desc="${escapeHtml(a.desc || '')}">
      <div class="app-ico ${a.cls}">${icon(a.icon)}</div>
      <div><h4>${escapeHtml(a.name)}<em class="app-src">${label}</em></h4><p>${escapeHtml(a.desc || '已安装应用')}</p></div>
    </div>`;
  }).join('');
  $('#panelBody').innerHTML = `
    <div class="search">${icon('search')}<input id="appSearch" placeholder="搜索应用"></div>
    ${openWins.length || historyOnly.length ? `<div class="recent-split">
      <div class="recent-col"><div class="recent-head"><b>打开中的窗口</b><span>${openWins.length}</span></div>
        <div class="recent-list">${openWins.length ? openWins.map(w => `<button class="recent-pill" data-wm-focus="${escapeHtml(w.id)}"><b>${escapeHtml(w.title || w.name)}</b><em>${w.min ? '已最小化' : '运行中'}</em></button>`).join('') : '<em class="recent-empty">没有打开的窗口</em>'}</div></div>
      <div class="recent-col"><div class="recent-head"><b>历史使用记录</b><span>${hist.length}</span></div>
        <div class="recent-list">${historyOnly.length ? historyOnly.map(h => `<button class="recent-pill hist" data-open="${escapeHtml(h.id)}"><b>${escapeHtml(h.name)}</b><em>历史</em></button>`).join('') : '<em class="recent-empty">暂无历史记录</em>'}</div></div>
    </div>` : ''}
    <div class="appcards" id="appCards">${APPS.map(a => {
      const ci = customAppIcon(a.id);
      const ico = ci ? `<span class="app-emoji">${escapeHtml(ci.emoji)}</span>` : icon(a.icon);
      const st = ci && ci.color ? ` style="background:${escapeHtml(ci.color.bg || '')};color:${escapeHtml(ci.color.fg || '#fff')}"` : '';
      return `<div class="appcard" data-open="${a.id}" data-name="${escapeHtml(a.name)}" data-desc="${escapeHtml(a.desc)}">
        <div class="app-ico ${a.cls}"${st}>${ico}</div>
        <div><h4>${a.name}</h4><p>${a.desc}</p></div>
      </div>`;
    }).join('')}
      <div class="appcard" id="cardCompat" data-name="兼容层" data-desc="Wine 组件 / 前缀隔离 / AppImage">
        <div class="app-ico g-net">${icon('bolt')}</div>
        <div><h4>兼容层</h4><p>Wine 组件 / 前缀隔离 / AppImage</p></div>
      </div>
      <div class="appcard" id="cardOhosCompat" data-name="鸿蒙兼容层" data-desc="HarmonyOS HAP 安装 / Ability 解析 / WebAbility 运行">
        <div class="app-ico g-apps">${icon('apps')}</div>
        <div><h4>鸿蒙兼容层</h4><p>HAP 安装 / Ability 解析 / WebAbility 运行</p></div>
      </div>
      ${EXTERNAL.length ? `<div class="ext-head"><b>已安装应用</b><span>来自应用市场与系统 · ${EXTERNAL.length} 个</span></div>` : ''}
      ${extCards}
    </div>`;
  const filterCards = q => {
    let visibleExt = 0;
    $$('#appCards .appcard').forEach(card => {
      const hay = ((card.dataset.name || '') + ' ' + (card.dataset.desc || '') + ' ' + (card.textContent || '')).toLowerCase();
      const show = !q || hay.includes(q);
      card.style.display = show ? '' : 'none';
      if (show && card.dataset.extid) visibleExt++;
    });
    $$('#appCards .ext-head').forEach(h => { h.style.display = visibleExt ? '' : 'none'; });
  };
  $('#btnAddApp').addEventListener('click', openStore);
  $('#btnAppCustom')?.addEventListener('click', openAppIconCustomizer);
  $('#btnAppRefresh')?.addEventListener('click', async () => {
    const b = $('#btnAppRefresh'); if (b) b.disabled = true;
    await loadExternal(true);
    if ($('#appCards')) renderAppCenter(false);
    toast('应用列表已刷新');
  });
  const _cc = document.getElementById('cardCompat');
  if (_cc) _cc.addEventListener('click', openCompat);
  const _co = document.getElementById('cardOhosCompat');
  if (_co) _co.addEventListener('click', openOhosCompat);
  $$('[data-wm-focus]', $('#panelBody')).forEach(b => b.addEventListener('click', () => {
    if (window.ploxWMFocus) window.ploxWMFocus(b.dataset.wmFocus);
  }));
  $('#appSearch').addEventListener('input', e => filterCards(e.target.value.trim().toLowerCase()));
  // 打开时强制拉取最新 desktop 入口（应用市场刚刚安装的包无需重启即可显示）。
  if (doRefresh) {
    loadExternal(true).then(() => {
      if (token === APP_CENTER_TOKEN && document.getElementById('appCards')) renderAppCenter(false);
    });
  }
  // 应用中心保持打开时每 4 秒检查一次已安装应用列表，覆盖在其他窗口刚安装/卸载的情况。
  APP_CENTER_TIMER = setInterval(async () => {
    if (token !== APP_CENTER_TOKEN || !document.getElementById('appCards') || !$('#panel').classList.contains('open')) {
      clearInterval(APP_CENTER_TIMER); APP_CENTER_TIMER = null; return;
    }
    const sigBefore = EXTERNAL.map(x => x.id + '|' + x.name + '|' + x.exec).join('\n');
    await loadExternal(true);
    const sigAfter = EXTERNAL.map(x => x.id + '|' + x.name + '|' + x.exec).join('\n');
    if (sigBefore !== sigAfter && token === APP_CENTER_TOKEN && document.getElementById('appCards')) renderAppCenter(false);
  }, 4000);
}

function openAppIconCustomizer() {
  openPanel('图标与大小', '');
  let selected = APPS[0].id;
  const draw = () => {
    const map = appIconMap();
    const cur = map[selected] || {};
    $('#panelBody').innerHTML = `
      <div class="defaults-note">为任意应用设置 Emoji 图标与配色，并调节主屏图标大小；修改即时生效并保存到本机。</div>
      <div class="set-group" style="padding:12px">
        <div class="hs-row"><span class="hs-main"><b>图标大小</b><em id="icoSizeVal">${Number(SET_PREFS.iconSize) || 76} px</em></span>
          <input type="range" min="48" max="88" step="4" value="${Number(SET_PREFS.iconSize) || 76}" id="icoSizeRange" style="flex:1.2"></div>
      </div>
      <div class="set-group" style="padding:12px" id="icoPicker">
        <div class="ico-app-grid">${APPS.map(a => {
          const m = map[a.id] || {};
          const ico = m.emoji || '＋';
          const st = m.color ? ` style="background:${escapeHtml(m.color.bg || '')};color:${escapeHtml(m.color.fg || '#fff')}"` : '';
          return `<button class="ico-app-btn ${a.id === selected ? 'sel' : ''}" data-ico-app="${a.id}">
            <span class="ico-preview"${st}>${escapeHtml(ico)}</span><em>${escapeHtml(a.name)}</em></button>`;
        }).join('')}</div>
      </div>
      <div class="set-group" style="padding:12px">
        <div class="set-row"><span class="k">已选应用</span><span class="v">${escapeHtml((APPS.find(a => a.id === selected) || {}).name || selected)}</span></div>
        <div class="search" style="margin:8px 0">${icon('edit')}<input id="icoEmoji" maxlength="4" placeholder="输入 Emoji 或 1~2 个字符，例如 🎵 或 A" value="${escapeHtml(cur.emoji || '')}"></div>
        <div class="ico-color-row">${APP_ICON_COLORS.map((c, i) => `<button class="ico-color ${JSON.stringify(cur.color || '') === JSON.stringify(c) ? 'sel' : ''}" data-ico-color="${i}" style="background:${c.bg};color:${c.fg}">A</button>`).join('')}</div>
        <div class="btnbar" style="margin-top:10px">
          <button class="btn primary" id="icoSave">保存图标</button>
          <button class="btn" id="icoReset">恢复默认</button>
        </div>
      </div>`;
    hydrate($('#panelBody'));
    let chosenColor = cur.color || APP_ICON_COLORS[0];
    $('#icoSizeRange').addEventListener('input', e => {
      SET_PREFS.iconSize = Number(e.target.value); saveSetPrefs(); applyUiPrefs();
      const v = $('#icoSizeVal'); if (v) v.textContent = e.target.value + ' px';
    });
    $$('[data-ico-app]', $('#panelBody')).forEach(b => b.addEventListener('click', () => { selected = b.dataset.icoApp; draw(); }));
    $$('[data-ico-color]', $('#panelBody')).forEach(b => b.addEventListener('click', () => {
      chosenColor = APP_ICON_COLORS[Number(b.dataset.icoColor)] || APP_ICON_COLORS[0];
      $$('[data-ico-color]').forEach(x => x.classList.toggle('sel', x === b));
    }));
    $('#icoSave').addEventListener('click', () => {
      const emoji = ($('#icoEmoji').value || '').trim();
      if (!emoji) return toast('请输入 Emoji 或字符');
      const map = appIconMap(); map[selected] = { emoji, color: chosenColor };
      try { localStorage.setItem(APP_ICON_KEY, JSON.stringify(map)); } catch (e) {}
      toast('图标已保存'); renderHome(); draw();
    });
    $('#icoReset').addEventListener('click', () => {
      const map = appIconMap(); delete map[selected];
      try { localStorage.setItem(APP_ICON_KEY, JSON.stringify(map)); } catch (e) {}
      toast('已恢复默认图标'); renderHome(); draw();
    });
  };
  draw();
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
  { id:'ppt',    label:'演示文稿',    exts:['pptx','ppsx','potx','ppt'] },
  { id:'archive',label:'压缩包',      exts:['zip','tar','gz','xz','7z','rar'] },
];
const DEFAULT_APPS = {
  image:'image', video:'video', music:'music', text:'editor',
  pdf:'pdf', doc:'writer', sheet:'sheetapp', ppt:'ppt', archive:'system'
};
const HANDLER_NAMES = {
  image:'图片查看器', video:'视频播放器', music:'音乐播放器', editor:'文本编辑',
  pdf:'PDF（Evince）', writer:'文档（AbiWord）', sheetapp:'表格（Gnumeric）', ppt:'演示文稿（内置）', system:'系统默认'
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
  const options = ['image','video','music','editor','pdf','writer','sheetapp','ppt','system'];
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

/* ---------------- files（v4.62 Yuki：此电脑磁盘视图 + 搜索排序 + 批量操作 + 复制/剪切/粘贴/拖拽 + 回收站 + 属性） ---------------- */
let FM_VOLUMES = [];
let FM_VOL_STATS = null;
let FM_VOLUMES_AT = 0;
let FM_HIST = [];
let FM_FUT = [];
let FM_LAST_LOC = '__volumes__';
function fmDefaultView() { return { q: '', sort: 'name', order: 'asc', hidden: false, recursive: false }; }
let FM_VIEW = fmDefaultView();
let FM_TABS = [];
let FM_TAB_ACTIVE = -1;
let FM_RENAME = null;
let FM_TRASH = { items: [], total: 0, total_size_h: '0 B' };
let FM_TRASH_AT = 0;
let FM_TRASH_LOADED = false;
let FM_SELECTION = new Set();
let FM_SEL_ANCHOR = '';
let FM_TRASH_SELECTION = new Set();
let FM_TRASH_ANCHOR = '';
let FM_CLIPBOARD = null;
let FM_DRAG_PATHS = [];
let FM_PASTE_BUSY = false;
let FM_KEY_BOUND = false;
let FM_SEARCH_TIMER = null;
const FM_QUICK = [
  { name: '主文件夹', path: '/home/nova', icon: 'home' },
  { name: '桌面', path: '/home/nova/Desktop', icon: 'folder' },
  { name: '下载', path: '/home/nova/Downloads', icon: 'download' },
  { name: '图片', path: '/home/nova/Pictures', icon: 'image' },
  { name: '音乐', path: '/home/nova/Music', icon: 'music' },
  { name: '视频', path: '/home/nova/Videos', icon: 'video' },
];
const FM_SORT_LABELS = { name: '名称', size: '大小', mtime: '修改时间', type: '类型' };


/* ---------- v4.62 Yuki：文件管理器多标签页（会话内内存状态，不写磁盘） ---------- */
function fmTabLabel(loc) {
  if (!loc || loc === '__volumes__') return '此电脑';
  if (loc === '__trash__') return '回收站';
  if (loc === '/') return '根目录';
  const segs = String(loc).split('/').filter(Boolean);
  return segs.length ? segs[segs.length - 1] : String(loc);
}
function fmEnsureTabs() {
  if (!FM_TABS.length) {
    FM_TABS = [{ loc: FM_LAST_LOC || '__volumes__', hist: [], fut: [], view: Object.assign(fmDefaultView(), FM_VIEW || {}) }];
    FM_TAB_ACTIVE = 0;
  }
  if (FM_TAB_ACTIVE < 0 || FM_TAB_ACTIVE >= FM_TABS.length) FM_TAB_ACTIVE = 0;
}
function fmSaveActiveTab() {
  if (!FM_TABS.length) return;
  if (FM_TAB_ACTIVE < 0 || FM_TAB_ACTIVE >= FM_TABS.length) FM_TAB_ACTIVE = 0;
  const t = FM_TABS[FM_TAB_ACTIVE];
  if (!t) return;
  t.loc = FM_LAST_LOC;
  t.hist = FM_HIST.slice();
  t.fut = FM_FUT.slice();
  t.view = Object.assign({}, FM_VIEW);
}
function fmLoadActiveTab() {
  if (!FM_TABS.length) return;
  if (FM_TAB_ACTIVE < 0 || FM_TAB_ACTIVE >= FM_TABS.length) FM_TAB_ACTIVE = 0;
  const t = FM_TABS[FM_TAB_ACTIVE] || {};
  FM_LAST_LOC = t.loc || '__volumes__';
  FM_HIST = Array.isArray(t.hist) ? t.hist.slice() : [];
  FM_FUT = Array.isArray(t.fut) ? t.fut.slice() : [];
  FM_VIEW = Object.assign(fmDefaultView(), t.view || {});
}
function fmClearTabSelection() {
  FM_SELECTION.clear();
  FM_TRASH_SELECTION.clear();
  FM_SEL_ANCHOR = '';
  FM_TRASH_ANCHOR = '';
  FM_DRAG_PATHS = [];
}
function fmTabsBarHtml() {
  fmEnsureTabs();
  const tabs = FM_TABS.map((t, i) => {
    const on = i === FM_TAB_ACTIVE;
    const label = fmTabLabel(t.loc);
    const full = t.loc && t.loc !== '__volumes__' && t.loc !== '__trash__' ? (t.loc + ' · ' + label) : label;
    return `<div class="fm-tab ${on ? 'on' : ''}" data-fm-tab-index="${i}" data-fm-tab-loc="${escapeHtml(t.loc || '')}">
      <button type="button" role="tab" class="fm-tab-main" data-fm-tab-open="${i}" aria-selected="${on ? 'true' : 'false'}" aria-label="标签页 ${i + 1} · ${escapeHtml(label)}" title="${escapeHtml(full)}"><span class="fm-tab-label">${escapeHtml(label)}</span></button>
      <button type="button" class="fm-tab-close" data-fm-tab-close="${i}" aria-label="关闭标签页 ${i + 1}" title="关闭标签页（Ctrl+W）">×</button>
    </div>`;
  }).join('');
  return `<div class="fm-tabs" id="fmTabs" role="tablist" aria-label="文件管理器标签页">
    <div class="fm-tabstrip">${tabs}</div>
    <div class="fm-tabs-actions">
      <button type="button" class="fm-tab-add" id="fmTabDup" title="复制当前路径为新标签" aria-label="复制当前路径为新标签">${icon('copy')}<span>复制标签</span></button>
      <button type="button" class="fm-tab-add" id="fmTabNew" title="新建标签页（Ctrl+T）" aria-label="新建标签页">${icon('plus')}<span>新建标签</span></button>
    </div>
  </div>`;
}
function fmBindTabs() {
  $$('[data-fm-tab-open]', $('#panelBody')).forEach(b => b.addEventListener('click', ev => {
    ev.stopPropagation();
    fmSwitchTab(Number(b.dataset.fmTabOpen));
  }));
  $$('[data-fm-tab-close]', $('#panelBody')).forEach(b => b.addEventListener('click', ev => {
    ev.stopPropagation();
    fmCloseTab(Number(b.dataset.fmTabClose));
  }));
  const nw = $('#fmTabNew'); if (nw) nw.addEventListener('click', () => fmNewTab());
  const dup = $('#fmTabDup'); if (dup) dup.addEventListener('click', () => fmDuplicateTab());
}
function fmNewTab(path) {
  fmEnsureTabs();
  fmSaveActiveTab();
  FM_TABS.push({ loc: path || '/home/nova', hist: [], fut: [], view: fmDefaultView() });
  FM_TAB_ACTIVE = FM_TABS.length - 1;
  fmLoadActiveTab();
  fmClearTabSelection();
  FM_PASTE_BUSY = false;
  const loc = FM_LAST_LOC;
  return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
}
function fmDuplicateTab() {
  fmEnsureTabs();
  fmSaveActiveTab();
  const cur = FM_TABS[FM_TAB_ACTIVE] || { loc: FM_LAST_LOC, view: FM_VIEW };
  FM_TABS.push({ loc: cur.loc || FM_LAST_LOC || '__volumes__', hist: [], fut: [], view: Object.assign(fmDefaultView(), cur.view || {}) });
  FM_TAB_ACTIVE = FM_TABS.length - 1;
  fmLoadActiveTab();
  fmClearTabSelection();
  const loc = FM_LAST_LOC;
  toast('已复制当前路径为新标签');
  return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
}
function fmSwitchTab(i) {
  fmEnsureTabs();
  if (i < 0 || i >= FM_TABS.length || i === FM_TAB_ACTIVE) return;
  fmSaveActiveTab();
  FM_TAB_ACTIVE = i;
  fmLoadActiveTab();
  fmClearTabSelection();
  FM_PASTE_BUSY = false;
  const loc = FM_LAST_LOC;
  return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
}
function fmCloseTab(i) {
  fmEnsureTabs();
  if (i < 0 || i >= FM_TABS.length) return;
  fmSaveActiveTab();
  if (FM_TABS.length <= 1) {
    const loc = FM_LAST_LOC;
    FM_TABS = [{ loc, hist: [], fut: [], view: fmDefaultView() }];
    FM_TAB_ACTIVE = 0;
    fmLoadActiveTab();
    FM_HIST = [];
    FM_FUT = [];
    fmClearTabSelection();
    toast('已重置当前标签页');
    return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
  }
  const closingActive = (i === FM_TAB_ACTIVE);
  FM_TABS.splice(i, 1);
  if (closingActive) {
    FM_TAB_ACTIVE = Math.min(i, FM_TABS.length - 1);
    fmLoadActiveTab();
    fmClearTabSelection();
    const loc = FM_LAST_LOC;
    return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
  }
  if (i < FM_TAB_ACTIVE) FM_TAB_ACTIVE -= 1;
  const loc = FM_LAST_LOC;
  return openFiles(loc === '__volumes__' ? '' : loc, { noPush: true, fromTab: true });
}
function fmCycleTab(delta) {
  fmEnsureTabs();
  if (FM_TABS.length < 2) return;
  const n = FM_TABS.length;
  const d = delta || 1;
  const next = ((FM_TAB_ACTIVE + d) % n + n) % n;
  fmSwitchTab(next);
}

async function fmFetchVolumes(force) {
  if (!force && FM_VOLUMES.length && Date.now() - FM_VOLUMES_AT < 8000) return FM_VOLUMES;
  try {
    const r = await api('/api/storage/volumes?auto=1');
    if (r && r.ok && Array.isArray(r.volumes) && r.volumes.length) {
      FM_VOLUMES = r.volumes;
      FM_VOL_STATS = r.stats || null;
      FM_VOLUMES_AT = Date.now();
      if (typeof _syncStorageCardFromVolumes === 'function') _syncStorageCardFromVolumes(r.volumes);
    }
  } catch (e) {}
  return FM_VOLUMES;
}

async function fmFetchTrash(force) {
  if (!force && FM_TRASH_LOADED && Date.now() - FM_TRASH_AT < 5000) return FM_TRASH;
  try {
    const r = await api('/api/fs/trash/list');
    if (r && r.ok) {
      FM_TRASH = { items: r.items || [], total: r.total || 0, total_size_h: r.total_size_h || '0 B' };
      FM_TRASH_AT = Date.now();
      FM_TRASH_LOADED = true;
    }
  } catch (e) {}
  return FM_TRASH;
}

async function fmPost(url, body) {
  try {
    const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body || {}) });
    let j = {};
    try { j = await r.json(); } catch (e) { j = {}; }
    if (!j || typeof j !== 'object') j = {};
    if (!r.ok && !j.error) j.error = '请求失败（' + r.status + '）';
    if (!r.ok) j.ok = false;
    return j;
  } catch (e) {
    return { ok: false, error: String((e && e.message) || e) };
  }
}

function fmVolKind(v) {
  return ({ system: '系统盘', data: '数据盘', removable: '可移动', live: 'Live 盘', unmounted: '未挂载' })[(v && v.kind) || ''] || '磁盘';
}

function fmActiveVolId(path, vols) {
  if (!path || path === '__volumes__' || path === '__trash__') return '';
  let best = null;
  (vols || []).forEach(v => {
    if (!v || !v.mounted || !v.path) return;
    const base = v.path === '/' ? '/' : v.path.replace(/\/+$/, '');
    const hit = base === '/' ? path.startsWith('/') : (path === base || path.startsWith(base + '/'));
    if (hit && (!best || base.length > best.base.length)) best = { id: v.id, base };
  });
  return best ? best.id : '';
}

function fmCrumbs(path, vols) {
  const out = [{ name: '此电脑', path: '__volumes__' }];
  if (path === '__trash__') { out.push({ name: '回收站', path: '__trash__' }); return out; }
  if (!path || path === '__volumes__') return out;
  const _volScore = p => (p === '/' ? 1 : p.length);
  const matches = (vols || []).filter(v => {
    if (!v || !v.path) return false;
    if (v.path === '/') return path.startsWith('/');
    const base = v.path.replace(/\/+$/, '');
    return path === base || path.startsWith(base + '/');
  }).sort((a, b) => _volScore(b.path) - _volScore(a.path));
  const vol = matches[0];
  let base = '';
  if (vol && vol.path && vol.path !== '/') {
    out.push({ name: vol.name || fmVolKind(vol), path: vol.path });
    base = vol.path.replace(/\/+$/, '');
  } else if (vol && vol.path === '/') {
    out.push({ name: vol.name || '系统盘', path: '/' });
  }
  let acc = base;
  const rel = base ? path.slice(base.length).split('/').filter(Boolean) : path.split('/').filter(Boolean);
  rel.forEach(seg => {
    acc = acc ? acc + '/' + seg : '/' + seg;
    out.push({ name: seg, path: acc });
  });
  if (out.length === 1) out.push({ name: path === '/' ? '根目录' : path, path });
  return out;
}

function fmToolbarHtml(loc, vols) {
  const crumbs = fmCrumbs(loc, vols);
  const crumbHtml = crumbs.map((c, i) => {
    const cur = i === crumbs.length - 1;
    const sep = i ? '<span class="fm-sep">›</span>' : '';
    return sep + `<button type="button" class="fm-crumb ${cur ? 'cur' : ''}" data-fm-path="${escapeHtml(c.path)}" ${cur ? 'disabled' : ''}>${escapeHtml(c.name)}</button>`;
  }).join('');
  const atRoot = loc === '__volumes__' || loc === '__trash__';
  return `<div class="fm-toolbar">
    <button type="button" class="fm-nav-btn" id="fmBack" title="后退" ${FM_HIST.length ? '' : 'disabled'}>${icon('back')}</button>
    <button type="button" class="fm-nav-btn fwd" id="fmForward" title="前进" ${FM_FUT.length ? '' : 'disabled'}>${icon('back')}</button>
    <button type="button" class="fm-nav-btn" id="fmUp" title="上一级" ${atRoot ? 'disabled' : ''}>${icon('up')}</button>
    <button type="button" class="fm-nav-btn" id="fmHome" title="此电脑（磁盘列表）">${icon('home')}</button>
    <div class="fm-addr" id="fmAddr" aria-label="当前位置">${crumbHtml}</div>
    <button type="button" class="fm-nav-btn" id="fmReload" title="刷新">${icon('restart')}</button>
  </div>`;
}

function fmSearchbarHtml() {
  const opt = (val, label) => `<option value="${val}" ${FM_VIEW.sort === val ? 'selected' : ''}>${label}</option>`;
  return `<div class="fm-searchbar" id="fmSearchBar">
    <span class="fm-searchwrap">${icon('search')}<input type="search" id="fmSearch" placeholder="搜索当前目录…" aria-label="搜索当前目录" autocomplete="off" spellcheck="false" value="${escapeHtml(FM_VIEW.q)}">${FM_VIEW.q ? `<button type="button" class="fm-search-clear" id="fmSearchClear" title="清空搜索">${icon('close')}</button>` : ''}</span>
    <label class="fm-check"><input type="checkbox" id="fmRecursive" aria-label="含子文件夹" ${FM_VIEW.recursive ? 'checked' : ''}><span>含子文件夹</span></label>
    <span class="fm-sortwrap"><select id="fmSort" class="fm-select" title="排序方式" aria-label="排序方式">${opt('name', '按名称')}${opt('size', '按大小')}${opt('mtime', '按修改时间')}${opt('type', '按类型')}</select>
    <button type="button" class="fm-sortdir" id="fmSortDir" title="切换升序/降序">${FM_VIEW.order === 'asc' ? '↑ 升序' : '↓ 降序'}</button></span>
    <label class="fm-check"><input type="checkbox" id="fmHidden" aria-label="显示隐藏文件" ${FM_VIEW.hidden ? 'checked' : ''}><span>显示隐藏文件</span></label>
  </div>`;
}

function fmSideHtml(loc, vols) {
  const activeVol = fmActiveVolId(loc, vols);
  const quickHtml = FM_QUICK.map(q => {
    const on = loc === q.path || (loc !== '__volumes__' && loc !== '__trash__' && loc.startsWith(q.path + '/'));
    return `<button type="button" class="fm-qitem ${on ? 'on' : ''}" data-fm-path="${escapeHtml(q.path)}" data-fm-drop-path="${escapeHtml(q.path)}">
      ${icon(q.icon)}<span>${escapeHtml(q.name)}</span></button>`;
  }).join('');
  const volHtml = (vols || []).map(v => {
    const on = activeVol === v.id;
    const pct = Math.max(0, Math.min(100, Number(v.pct) || 0));
    return `<button type="button" class="fm-vitem ${on ? 'on' : ''} ${v.mounted ? '' : 'off'}" data-fm-vol-id="${escapeHtml(v.id)}" ${v.mounted && v.path ? `data-fm-drop-path="${escapeHtml(v.path)}"` : ''} title="${escapeHtml(v.subtitle || v.device || '')}">
      <span class="fm-vico">${icon('disk')}</span>
      <span class="fm-vmain"><b>${escapeHtml(v.name || '磁盘')}</b>
        <em>${v.mounted ? escapeHtml(v.used_h || '') + ' / ' + escapeHtml(v.total_h || '') : '未挂载 · ' + escapeHtml(v.size_h || '')}</em>
        <i class="fm-vbar"><i style="width:${pct}%"></i></i></span>
    </button>`;
  }).join('') || '<div class="fm-side-empty">未发现磁盘卷</div>';
  return `<aside class="fm-side" aria-label="文件导航">
    <div class="fm-side-title">快速访问</div>
    <div class="fm-quick">${quickHtml}</div>
    <button type="button" class="fm-qitem fm-trash-entry ${loc === '__trash__' ? 'on' : ''}" data-fm-path="__trash__">
      ${icon('trash')}<span>回收站</span><em class="fm-count">${FM_TRASH.total || 0}</em></button>
    <div class="fm-side-title">此电脑</div>
    <button type="button" class="fm-computer ${loc === '__volumes__' ? 'on' : ''}" data-fm-path="__volumes__">
      ${icon('disk')}<span>此电脑</span><em>${(vols || []).length}</em></button>
    <div class="fm-vol-list">${volHtml}</div>
    <button type="button" class="fm-manage" id="fmManage">${icon('disk')}<span>磁盘管理</span></button>
  </aside>`;
}

function fmDriveCardHtml(v) {
  const pct = Math.max(0, Math.min(100, Number(v.pct) || 0));
  const mounted = !!v.mounted;
  const kindLabel = fmVolKind(v);
  const capHtml = mounted
    ? `<span class="fm-bar"><i style="width:${pct}%"></i></span>
       <span class="fm-drive-meta"><span>${escapeHtml(v.used_h || '0 B')} 已用 / ${escapeHtml(v.total_h || v.size_h || '')}</span><span>${pct}% · 剩 ${escapeHtml(v.free_h || '')}</span></span>`
    : `<span class="fm-drive-meta"><span>未挂载 · ${escapeHtml(v.size_h || '')}</span><span>点击挂载并打开</span></span>`;
  return `<button type="button" class="fm-drive ${escapeHtml(v.kind || '')} ${mounted ? '' : 'unmounted'}" data-fm-vol="${escapeHtml(v.id)}" data-kind="${escapeHtml(v.kind || '')}" data-mounted="${mounted ? '1' : '0'}">
    <span class="fm-drive-top">
      <span class="fm-drive-ico">${icon('disk')}</span>
      <span class="fm-drive-title"><b>${escapeHtml(v.name || '磁盘')}</b><em>${escapeHtml(v.subtitle || '')}</em></span>
      <span class="fm-drive-badge">${escapeHtml(kindLabel)}${v.readonly ? ' · 只读' : ''}</span>
    </span>
    <span class="fm-drive-cap">${capHtml}</span>
  </button>`;
}

function fmVolumesHtml(vols) {
  const mounted = (vols || []).filter(v => v.mounted).length;
  const quickTiles = FM_QUICK.map(q => `<button type="button" class="fm-folder" data-fm-path="${escapeHtml(q.path)}">
    <span class="fm-folder-ico">${icon(q.icon)}</span>
    <span class="fm-folder-main"><b>${escapeHtml(q.name)}</b><em>${escapeHtml(q.path)}</em></span></button>`).join('');
  return `<div class="fm-main" id="fmMain">
    ${fmTabsBarHtml()}
    ${fmToolbarHtml('__volumes__', vols)}
    <div class="fm-view-head">
      <div><h4>此电脑</h4><span>${(vols || []).length} 个卷 · ${mounted} 个已挂载 · 点击磁盘进入根目录，双击文件夹逐层深入</span></div>
    </div>
    <div class="fm-section-title">文件夹</div>
    <div class="fm-foldergrid">${quickTiles}</div>
    <div class="fm-section-title">设备和驱动器 <em>${(vols || []).length}</em></div>
    <div class="fm-drivegrid">${(vols || []).map(fmDriveCardHtml).join('') || '<div class="fm-empty">未发现可用磁盘卷</div>'}</div>
    <div class="fm-note">${icon('info')}<span>已挂载的卷显示真实容量与剩余空间；未挂载分区点击后会通过磁盘服务挂载并打开，系统盘与 Live 介质保持只读保护。</span></div>
  </div>`;
}

function fmFmtTime(ts) {
  try {
    const d = new Date((Number(ts) || 0) * 1000);
    const p = n => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  } catch (e) { return ''; }
}

function fmSummaryText(data) {
  const total = data && typeof data.total === 'number' ? data.total : ((data && data.entries ? data.entries.length : 0));
  let s = `${total} 个项目`;
  const q = data && data.q ? String(data.q) : '';
  if (q) s += ` · 搜索“${q}”`;
  s += ` · 排序 ${FM_SORT_LABELS[(data && data.sort) || 'name'] || '名称'}${(data && data.order) === 'desc' ? ' ↓' : ' ↑'}`;
  if (data && data.show_hidden) s += ' · 显示隐藏文件';
  if (data && data.recursive) s += ' · 含子文件夹';
  if (data && data.truncated) s += `（显示前 ${(data.entries || []).length} 项）`;
  if (data && data.path) s += ` · ${data.path}`;
  return s;
}

function fmRowsHtml(data) {
  const entries = (data && Array.isArray(data.entries)) ? data.entries : [];
  if (!entries.length) {
    if (data && data.q) return `<div class="fm-empty fm-noresult">没有匹配“${escapeHtml(data.q)}”的文件或文件夹</div>`;
    return `<div class="fm-empty">空目录</div>`;
  }
  return entries.map(e => {
    const isDir = e.type === 'dir';
    const relMeta = (data && data.q && e.rel && e.rel !== e.name) ? e.rel + ' · ' : '';
    const ico = isDir ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : (fileKind(e.name) === 'ppt' ? 'doc' : 'file'));
    return `
      <div class="frow ${isDir ? 'dir' : 'file'}${e.hidden ? ' hiddenfile' : ''} ${FM_SELECTION.has(e.path) ? 'sel' : ''}${FM_CLIPBOARD && FM_CLIPBOARD.mode === 'cut' && FM_CLIPBOARD.paths.includes(e.path) ? ' cut' : ''}" data-fm-drag="pointer" aria-selected="${FM_SELECTION.has(e.path) ? 'true' : 'false'}" data-path="${escapeHtml(e.path)}" data-type="${escapeHtml(e.type)}" data-name="${escapeHtml(e.name)}">
        ${icon(ico)}
        <span class="fname" title="${escapeHtml(e.path)}">${escapeHtml(e.name)}</span>
        <span class="fmeta">${escapeHtml(relMeta)}${isDir ? '文件夹' : human(e.size)} · ${fmFmtTime(e.mtime)}</span>
        ${isDir ? `<button type="button" class="fbtn fopen" data-folder-path="${escapeHtml(e.path)}" title="打开文件夹">${icon('chevron')}</button>` : ''}
        <button type="button" class="fbtn fmore" data-more-path="${escapeHtml(e.path)}" title="更多操作" aria-label="更多操作：${escapeHtml(e.name)}">${icon('more')}</button>
      </div>`;
  }).join('');
}
function fmBatchBarHtml() {
  return `<div class="fm-batchbar" id="fmBatchBar">
    <span class="fm-batch-main">${icon('check')}<b id="fmSelCount">已选择 0 项</b><em id="fmSelNames">Ctrl/Shift 多选 · 拖拽移动（Ctrl 拖拽复制）</em></span>
    <span class="fm-clip" id="fmClipInfo">剪贴板：空</span>
    <span class="fm-batch-actions">
      <button type="button" class="fm-mini" id="fmSelAll" title="全选当前列表（Ctrl+A）">全选</button>
      <button type="button" class="fm-mini" id="fmSelClear" title="清除选择（Esc）">清除选择</button>
    </span>
  </div>`;
}

function fmDirHtml(data, vols) {
  const path = (data && data.path) || state.cwd || '/home/nova';
  const entries = (data && Array.isArray(data.entries)) ? data.entries : [];
  const vol = (vols || []).find(v => v.mounted && v.path && (v.path === '/' ? path.startsWith('/') : (path === v.path || path.startsWith(v.path.replace(/\/+$/, '') + '/'))));
  const title = path === '/' ? '根目录' : ((data && data.name) || path.split('/').pop() || path);
  return `<div class="fm-main" id="fmMain">
    ${fmTabsBarHtml()}
    ${fmToolbarHtml(path, vols)}
    ${fmSearchbarHtml()}
    ${fmBatchBarHtml()}
    <div class="fm-view-head">
      <div><h4>${escapeHtml(title)}</h4><span id="fmCount">${escapeHtml(fmSummaryText(data || {}))}</span></div>
      <div class="fm-view-actions">
        <button type="button" class="fm-mini" id="fmMkdir">${icon('plus')}<span>新建文件夹</span></button>
        <button type="button" class="fm-mini" id="fmNewFile">${icon('file')}<span>新建文本</span></button>
        <button type="button" class="fm-mini" id="fmBatchRename" title="批量重命名所选（查找替换 / 前缀后缀 / 连续编号）" disabled>${icon('edit')}<span>批量重命名</span></button>
        <button type="button" class="fm-mini" id="fmCopySel" title="复制所选（Ctrl+C）" disabled>${icon('copy')}<span>复制</span></button>
        <button type="button" class="fm-mini" id="fmCutSel" title="剪切所选（Ctrl+X）" disabled>${icon('edit')}<span>剪切</span></button>
        <button type="button" class="fm-mini" id="fmPasteBtn" title="粘贴（Ctrl+V）">${icon('folder')}<span>粘贴</span></button>
        <button type="button" class="fm-mini" id="fmCopyPath" title="复制所选项目路径" disabled>${icon('copy')}<span>复制路径</span></button>
        <button type="button" class="fm-mini danger" id="fmTrashBtn" title="移入回收站（Delete）" disabled>${icon('trash')}<span>移入回收站</span></button>
        <button type="button" class="fm-mini" id="fmProps" title="查看所选项目属性" disabled>${icon('info')}<span>属性</span></button>
        <button type="button" class="fm-mini" id="fmDevices">${icon('disk')}<span>磁盘管理</span></button>
        <button type="button" class="fm-mini" id="fmOpenUp">${icon('up')}<span>上一级</span></button>
      </div>
    </div>
    ${vol && data && data.mount ? `<div class="fm-mountline">${icon('disk')}<span>${escapeHtml(vol.name)} · ${escapeHtml(data.mount)} · ${escapeHtml(data.fstype || vol.fstype || '')} · 剩余 ${escapeHtml(vol.free_h || '')}</span><button type="button" class="fm-link" data-fm-path="__volumes__">查看所有磁盘</button></div>` : ''}
    <div class="filelist" id="fmFileList" data-path="${escapeHtml(path)}">${fmRowsHtml(data || {})}</div>
    <div class="fm-note">${icon('info')}<span>双击打开；Ctrl/Shift 多选、Ctrl+A 全选、Esc 清除；Ctrl+C/X/V 复制/剪切/粘贴；拖拽到文件夹或侧栏移动（按住 Ctrl 拖拽复制）；F2 重命名、Delete 移入回收站、↑↓ 选择、Enter 打开、Backspace 上一级；Ctrl+T 新建标签、Ctrl+W 关闭标签、Ctrl+Tab 切换标签；多选后可用「批量重命名」。</span></div>
  </div>`;
}

function fmTrashHtml() {
  const items = FM_TRASH.items || [];
  const rows = items.map(it => `
    <div class="frow ${it.kind === 'dir' ? 'dir' : 'file'} trash" data-trash-id="${escapeHtml(it.id)}" data-type="${it.kind === 'dir' ? 'dir' : 'file'}" data-name="${escapeHtml(it.name)}">
      ${icon(it.kind === 'dir' ? 'folder' : 'file')}
      <span class="fname">${escapeHtml(it.name)}</span>
      <span class="fmeta">原位置：${escapeHtml(it.original)} · ${escapeHtml(it.deleted_at_text || '')} · ${escapeHtml(it.size_h || '')}</span>
      <button type="button" class="fbtn" data-trash-restore="${escapeHtml(it.id)}" title="恢复" aria-label="恢复 ${escapeHtml(it.name)}">${icon('restart')}</button>
      <button type="button" class="fbtn" data-trash-delete="${escapeHtml(it.id)}" title="永久删除" aria-label="永久删除 ${escapeHtml(it.name)}">${icon('trash')}</button>
    </div>`).join('') || '<div class="fm-empty">回收站是空的</div>';
  return `<div class="fm-main" id="fmMain">
    ${fmTabsBarHtml()}
    ${fmToolbarHtml('__trash__', FM_VOLUMES)}
    ${fmBatchBarHtml()}
    <div class="fm-view-head">
      <div><h4>回收站</h4><span>${FM_TRASH.total || 0} 个项目 · 删除的文件与文件夹保留在此，可恢复或永久删除</span></div>
      <div class="fm-view-actions">
        <button type="button" class="fm-mini" id="fmTrashRestoreSel" title="恢复所选项目" disabled>${icon('restart')}<span>恢复所选</span></button>
        <button type="button" class="fm-mini danger" id="fmTrashDeleteSel" title="永久删除所选项目" disabled>${icon('trash')}<span>永久删除所选</span></button>
        <button type="button" class="fm-mini danger" id="fmTrashEmpty" ${items.length ? '' : 'disabled'}>${icon('trash')}<span>清空回收站</span></button>
      </div>
    </div>
    <div class="filelist" id="fmTrashList">${rows}</div>
    <div class="fm-note">${icon('info')}<span>回收站位于 ~/.local/share/ploxOS/Trash；恢复时不会覆盖原位置已有文件，清空后不可恢复。</span></div>
  </div>`;
}

function fmListUrl(path) {
  let url = `/api/fs/list?path=${encodeURIComponent(path)}&sort=${encodeURIComponent(FM_VIEW.sort)}&order=${encodeURIComponent(FM_VIEW.order)}`;
  if (FM_VIEW.hidden) url += '&hidden=1';
  if (FM_VIEW.q) url += `&q=${encodeURIComponent(FM_VIEW.q)}`;
  if (FM_VIEW.recursive && FM_VIEW.q) url += '&recursive=1';
  return url;
}

async function fmMountAndOpen(device) {
  const dev = String(device || '').trim();
  if (!dev) return;
  toast('正在挂载 ' + dev + '…');
  const r = await fmPost('/api/disk/mount', { device: dev });
  FM_VOLUMES_AT = 0;
  if (r && r.ok && r.mountpoint) {
    toast('已挂载 ' + dev + ' → ' + r.mountpoint);
    await fmFetchVolumes(true);
    if (typeof refreshStorageCard === 'function') refreshStorageCard(true);
    openFiles(r.mountpoint, { forceVolumes: true });
  } else {
    toast('挂载失败：' + ((r && r.error) || '未知错误'));
    if (typeof refreshStorageCard === 'function') refreshStorageCard(true);
    openFiles('', { noPush: true, forceVolumes: true });
  }
}

async function fmGoBack() {
  if (!FM_HIST.length) return;
  const prev = FM_HIST.pop();
  FM_FUT.push(FM_LAST_LOC);
  if (prev === '__volumes__') openFiles('', { noPush: true });
  else openFiles(prev, { noPush: true });
}
function fmGoForward() {
  if (!FM_FUT.length) return;
  const next = FM_FUT.pop();
  FM_HIST.push(FM_LAST_LOC);
  if (next === '__volumes__') openFiles('', { noPush: true });
  else openFiles(next, { noPush: true });
}
function fmGoUp() {
  if (!FM_LAST_LOC || FM_LAST_LOC === '__volumes__' || FM_LAST_LOC === '__trash__') return;
  const p = FM_LAST_LOC.replace(/\/+$/, '');
  if (!p || p === '/') { openFiles(''); return; }
  const parent = p.split('/').slice(0, -1).join('/') || '/';
  openFiles(parent);
}

/* ---------- v4.60 自定义弹窗与文件操作 ---------- */
function fmDialog(opts) {
  opts = opts || {};
  return new Promise(resolve => {
    const old = document.getElementById('fmOverlay');
    if (old) old.remove();
    const ov = document.createElement('div');
    ov.id = 'fmOverlay';
    ov.className = 'fm-overlay';
    const hasInput = !!opts.input;
    const okLabel = String(opts.okText || '确定');
    const okAria = okLabel.indexOf('确认') === 0 ? okLabel : ('确认' + okLabel);
    ov.innerHTML = `<div class="fm-dialog" role="dialog" aria-modal="true" aria-label="${escapeHtml(opts.title || '')}">
      <h4>${escapeHtml(opts.title || '')}</h4>
      ${hasInput ? `<label class="fm-dialog-field"><span>${escapeHtml(opts.body || '名称')}</span><input id="fmDialogInput" type="text" aria-label="${escapeHtml(opts.body || '名称')}" placeholder="${escapeHtml(opts.placeholder || '请输入名称')}" value="${escapeHtml(opts.value || '')}" autocomplete="off" spellcheck="false"></label>` : `<p>${escapeHtml(opts.body || '')}</p>`}
      <div class="fm-dialog-actions">
        <button type="button" class="fm-mini" id="fmDialogCancel" aria-label="取消"><span>取消</span></button>
        <button type="button" class="fm-mini ${opts.danger ? 'danger' : 'primary'}" id="fmDialogOk" aria-label="${escapeHtml(okAria)}"><span>${escapeHtml(okLabel)}</span></button>
      </div>
    </div>`;
    document.body.appendChild(ov);
    const inp = document.getElementById('fmDialogInput');
    let done = false;
    const finish = val => {
      if (done) return;
      done = true;
      document.removeEventListener('keydown', onKey);
      ov.remove();
      resolve(val);
    };
    const onKey = e => {
      if (e.key === 'Escape') { e.preventDefault(); finish(null); }
      else if (hasInput && e.key === 'Enter') { e.preventDefault(); ok(); }
    };
    const ok = () => {
      if (hasInput) {
        const v = inp.value.trim();
        if (!v) { inp.focus(); return; }
        finish(v);
      } else finish(true);
    };
    document.getElementById('fmDialogCancel').addEventListener('click', () => finish(null));
    document.getElementById('fmDialogOk').addEventListener('click', ok);
    ov.addEventListener('mousedown', e => { if (e.target === ov) finish(null); });
    document.addEventListener('keydown', onKey);
    if (inp) { setTimeout(() => { try { inp.focus(); inp.select(); } catch (e) {} }, 30); }
  });
}

async function fmCopyText(text) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch (e) {}
  try {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '0';
    ta.style.left = '0';
    ta.style.width = '1px';
    ta.style.height = '1px';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    try { ta.focus(); ta.select(); ta.setSelectionRange(0, text.length); } catch (e) {}
    const ok = document.execCommand('copy');
    ta.remove();
    if (ok) return true;
  } catch (e) {}
  try {
    const range = document.createRange();
    const host = document.createElement('span');
    host.textContent = text;
    host.style.cssText = 'position:fixed;left:0;top:0;opacity:0;white-space:pre;';
    document.body.appendChild(host);
    range.selectNodeContents(host);
    const sel = window.getSelection();
    sel.removeAllRanges(); sel.addRange(range);
    const ok = document.execCommand('copy');
    sel.removeAllRanges(); host.remove();
    return !!ok;
  } catch (e) { return false; }
}

async function fmNewFolder(dir) {
  if (!dir || dir === '__volumes__' || dir === '__trash__') return;
  const name = await fmDialog({ title: '新建文件夹', body: '文件夹名称', input: true, value: '新建文件夹', placeholder: '输入文件夹名称', okText: '创建' });
  if (!name) return;
  const r = await fmPost('/api/fs/mkdir', { dir, name });
  if (!r.ok) { toast('新建文件夹失败：' + (r.error || '未知错误')); return; }
  toast('已创建文件夹：' + (r.name || name));
  FM_SELECTION.clear(); FM_SEL_ANCHOR = '';
  await openFiles(dir, { noPush: true });
}

async function fmNewText(dir) {
  if (!dir || dir === '__volumes__' || dir === '__trash__') return;
  const name = await fmDialog({ title: '新建文本文件', body: '文件名', input: true, value: '新建文本.txt', placeholder: '例如：笔记.txt', okText: '创建' });
  if (!name) return;
  const r = await fmPost('/api/fs/touch', { dir, name, content: '' });
  if (!r.ok) { toast('新建文本失败：' + (r.error || '未知错误')); return; }
  toast('已创建文本文件：' + (r.name || name));
  FM_SELECTION.clear(); FM_SEL_ANCHOR = '';
  await openFiles(dir, { noPush: true });
}

async function fmRename(path, name) {
  const nn = await fmDialog({ title: '重命名', body: '新名称', input: true, value: name || path.split('/').pop(), placeholder: '输入新名称', okText: '重命名' });
  if (!nn) return;
  const r = await fmPost('/api/fs/rename', { path, name: nn });
  if (!r.ok) { toast('重命名失败：' + (r.error || '未知错误')); return; }
  toast('已重命名为：' + (r.name || nn));
  FM_SELECTION.clear(); FM_SEL_ANCHOR = '';
  await openFiles(state.cwd || path.split('/').slice(0, -1).join('/') || '/', { noPush: true });
}

async function fmTrashItem(path, name) {
  const ok = await fmDialog({ title: '移入回收站', body: `确定将「${name || path.split('/').pop()}」移入回收站吗？删除后可在左侧「回收站」恢复。`, okText: '移入回收站', danger: true });
  if (!ok) return;
  const r = await fmPost('/api/fs/trash', { path });
  if (!r.ok) { toast('移入回收站失败：' + (r.error || '未知错误')); return; }
  toast('已移入回收站：' + (name || path.split('/').pop()));
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  FM_SELECTION.clear(); FM_SEL_ANCHOR = '';
  await fmFetchTrash(true);
  await openFiles(state.cwd || path.split('/').slice(0, -1).join('/') || '/', { noPush: true });
}

async function fmTrashRestore(id) {
  const r = await fmPost('/api/fs/trash/restore', { id });
  if (!r.ok) { toast('恢复失败：' + (r.error || '未知错误')); return; }
  toast('已恢复到：' + (r.path || ''));
  FM_TRASH_SELECTION.delete(id);
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmFetchTrash(true);
  await openFiles('__trash__', { noPush: true });
}

async function fmTrashDelete(id, name) {
  const ok = await fmDialog({ title: '永久删除', body: `彻底删除「${name || '该项目'}」？此操作不可恢复。`, okText: '永久删除', danger: true });
  if (!ok) return;
  const r = await fmPost('/api/fs/trash/delete', { id });
  if (!r.ok) { toast('永久删除失败：' + (r.error || '未知错误')); return; }
  toast('已永久删除');
  FM_TRASH_SELECTION.delete(id);
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmFetchTrash(true);
  await openFiles('__trash__', { noPush: true });
}

async function fmTrashEmpty() {
  if (!FM_TRASH.items || !FM_TRASH.items.length) { toast('回收站已经是空的'); return; }
  const ok = await fmDialog({ title: '清空回收站', body: `确定永久删除回收站中的 ${FM_TRASH.total || FM_TRASH.items.length} 个项目吗？此操作不可恢复。`, okText: '清空回收站', danger: true });
  if (!ok) return;
  const r = await fmPost('/api/fs/trash/empty', {});
  if (!r.ok) { toast('清空失败：' + (r.error || (r.errors && r.errors[0]) || '未知错误')); return; }
  toast('回收站已清空（' + (r.cleared || 0) + ' 个项目）');
  FM_TRASH_SELECTION.clear();
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmFetchTrash(true);
  await openFiles('__trash__', { noPush: true });
}

async function fmShowProps(path) {
  let r;
  try {
    const resp = await fetch(`/api/fs/properties?path=${encodeURIComponent(path)}`);
    r = await resp.json();
  } catch (e) { r = { ok: false, error: String((e && e.message) || e) }; }
  if (!r || !r.ok) { toast('读取属性失败：' + ((r && r.error) || '未知错误')); return; }
  const old = document.getElementById('fmOverlay');
  if (old) old.remove();
  const ov = document.createElement('div');
  ov.id = 'fmOverlay';
  ov.className = 'fm-overlay';
  const rows = [
    ['名称', r.name], ['类型', r.type_label || r.kind],
    ['大小', r.kind === 'dir' ? (r.children != null ? `${r.children} 项` : '—') : (r.size_h || human(r.size || 0))],
    ['修改时间', r.mtime_text || '—'],
    ['权限', `${r.permissions || ''}（${r.writable ? '可写' : '只读'}）`],
    ['所有者', `${r.owner || ''}:${r.group || ''}`],
    ['挂载卷', `${r.mount || '—'}${r.fstype ? ' · ' + r.fstype : ''}`],
    ['完整路径', r.path],
  ].map(([k, v]) => `<div class="fm-prop-row"><span>${escapeHtml(k)}</span><b>${escapeHtml(String(v == null ? '' : v))}</b></div>`).join('');
  ov.innerHTML = `<div class="fm-dialog fm-props" role="dialog" aria-modal="true" aria-label="属性">
    <h4>属性 · ${escapeHtml(r.name || '')}</h4>
    <div class="fm-prop-list">${rows}</div>
    <div class="fm-dialog-actions">
      <button type="button" class="fm-mini" id="fmPropsCopy"><span>复制路径</span></button>
      <button type="button" class="fm-mini primary" id="fmPropsClose"><span>关闭</span></button>
    </div>
  </div>`;
  document.body.appendChild(ov);
  const finish = () => { document.removeEventListener('keydown', onKey); ov.remove(); };
  const onKey = e => { if (e.key === 'Escape') { e.preventDefault(); finish(); } };
  document.addEventListener('keydown', onKey);
  ov.addEventListener('mousedown', e => { if (e.target === ov) finish(); });
  document.getElementById('fmPropsClose').addEventListener('click', finish);
  document.getElementById('fmPropsCopy').addEventListener('click', async () => {
    const ok = await fmCopyText(r.path);
    const btn = document.getElementById('fmPropsCopy');
    if (btn) btn.innerHTML = `<span>${ok ? '已复制' : '复制失败'}</span>`;
    toast(ok ? '已复制路径：' + r.path : '复制路径失败');
  });
}

function fmCloseCtx() {
  const m = document.getElementById('fmCtx');
  if (m) m.remove();
}

/* ---------- v4.62 Yuki：多选、批量操作、剪贴板、冲突选择与拖拽 ---------- */
function fmGetSelSet() {
  return FM_LAST_LOC === '__trash__' ? FM_TRASH_SELECTION : FM_SELECTION;
}
function fmSetSelSet(set) {
  if (FM_LAST_LOC === '__trash__') FM_TRASH_SELECTION = set;
  else FM_SELECTION = set;
}
function fmClearSelection() {
  FM_SELECTION.clear();
  FM_TRASH_SELECTION.clear();
  FM_SEL_ANCHOR = '';
  FM_TRASH_ANCHOR = '';
  fmSyncRowSelection();
}
function fmSyncRowSelection() {
  $$('#fmFileList .frow[data-path]').forEach(r => {
    const p = r.dataset.path;
    const sel = FM_SELECTION.has(p);
    r.classList.toggle('sel', sel);
    r.setAttribute('aria-selected', sel ? 'true' : 'false');
    r.classList.toggle('cut', !!(FM_CLIPBOARD && FM_CLIPBOARD.mode === 'cut' && FM_CLIPBOARD.paths.includes(p)));
  });
  $$('#fmTrashList .frow[data-trash-id]').forEach(r => r.classList.toggle('sel', FM_TRASH_SELECTION.has(r.dataset.trashId)));
  fmUpdateSelButtons();
}
function fmUpdateSelButtons() {
  const isTrash = FM_LAST_LOC === '__trash__';
  const count = isTrash ? FM_TRASH_SELECTION.size : FM_SELECTION.size;
  const setDis = (id, dis) => { const b = document.getElementById(id); if (b) b.disabled = !!dis; };
  setDis('fmBatchRename', count < 1 || isTrash);
  setDis('fmCopySel', count < 1);
  setDis('fmCutSel', count < 1);
  setDis('fmCopyPath', count < 1);
  setDis('fmTrashBtn', count < 1);
  setDis('fmProps', count !== 1);
  setDis('fmPasteBtn', !FM_CLIPBOARD || isTrash || FM_PASTE_BUSY || FM_LAST_LOC === '__volumes__');
  setDis('fmTrashRestoreSel', count < 1 || FM_PASTE_BUSY);
  setDis('fmTrashDeleteSel', count < 1 || FM_PASTE_BUSY);
  const rows = isTrash ? $$('#fmTrashList .frow[data-trash-id]') : $$('#fmFileList .frow[data-path]');
  const total = rows.length;
  const allBtn = document.getElementById('fmSelAll');
  if (allBtn) {
    allBtn.textContent = total && count === total ? '取消全选' : '全选';
    allBtn.disabled = !total;
  }
  const cnt = document.getElementById('fmSelCount');
  if (cnt) cnt.textContent = '已选择 ' + count + ' 项';
  const names = document.getElementById('fmSelNames');
  if (names) {
    if (count) {
      let items;
      if (isTrash) items = $$('#fmTrashList .frow[data-trash-id].sel').map(r => r.dataset.name || '');
      else items = [...FM_SELECTION].map(p => p.split('/').pop());
      names.textContent = items.slice(0, 4).join('、') + (items.length > 4 ? ' 等 ' + items.length + ' 项' : '');
    } else {
      names.textContent = 'Ctrl/Shift 多选 · 拖拽移动（Ctrl 拖拽复制）';
    }
  }
  const clip = document.getElementById('fmClipInfo');
  if (clip) clip.textContent = FM_CLIPBOARD ? ('剪贴板：' + (FM_CLIPBOARD.mode === 'cut' ? '剪切' : '复制') + ' ' + FM_CLIPBOARD.paths.length + ' 项') : '剪贴板：空';
  const paste = document.getElementById('fmPasteBtn');
  if (paste) paste.title = FM_CLIPBOARD ? ('粘贴 ' + FM_CLIPBOARD.paths.length + ' 项（Ctrl+V）') : '粘贴（Ctrl+V）';
}
function fmToggleSelectAll() {
  const isTrash = FM_LAST_LOC === '__trash__';
  const rows = isTrash ? $$('#fmTrashList .frow[data-trash-id]') : $$('#fmFileList .frow[data-path]');
  const keys = rows.map(r => isTrash ? r.dataset.trashId : r.dataset.path);
  const set = fmGetSelSet();
  if (keys.length && set.size === keys.length) {
    fmSetSelSet(new Set());
  } else {
    fmSetSelSet(new Set(keys));
    if (keys.length && !(isTrash ? FM_TRASH_ANCHOR : FM_SEL_ANCHOR)) {
      if (isTrash) FM_TRASH_ANCHOR = keys[0]; else FM_SEL_ANCHOR = keys[0];
    }
  }
  fmSyncRowSelection();
}
function fmHandleRowClick(row, ev, loc) {
  const isTrash = loc === '__trash__';
  const attr = isTrash ? 'trashId' : 'path';
  const key = row.dataset[attr];
  const rows = isTrash ? $$('#fmTrashList .frow[data-trash-id]') : $$('#fmFileList .frow[data-path]');
  const keys = rows.map(r => r.dataset[attr]);
  const idx = keys.indexOf(key);
  if (idx < 0) return;
  const anchorKey = isTrash ? FM_TRASH_ANCHOR : FM_SEL_ANCHOR;
  const setAnchor = k => { if (isTrash) FM_TRASH_ANCHOR = k; else FM_SEL_ANCHOR = k; };
  let set = new Set(fmGetSelSet());
  if (ev.shiftKey && anchorKey && keys.includes(anchorKey)) {
    const a = keys.indexOf(anchorKey);
    const lo = Math.min(a, idx), hi = Math.max(a, idx);
    if (!(ev.ctrlKey || ev.metaKey)) set = new Set();
    keys.slice(lo, hi + 1).forEach(k => set.add(k));
  } else if (ev.ctrlKey || ev.metaKey) {
    if (set.has(key)) set.delete(key); else set.add(key);
    setAnchor(key);
  } else {
    set = new Set([key]);
    setAnchor(key);
  }
  fmSetSelSet(set);
  fmSyncRowSelection();
}
function fmBindTrashRowEvents() {
  $$('#fmTrashList .frow[data-trash-id]', $('#panelBody')).forEach(row => {
    row.addEventListener('click', ev => {
      if (ev.target.closest('.fbtn')) return;
      fmHandleRowClick(row, ev, '__trash__');
    });
  });
}
function fmMoveCursor(delta, extend) {
  const isTrash = FM_LAST_LOC === '__trash__';
  const rows = isTrash ? $$('#fmTrashList .frow[data-trash-id]') : $$('#fmFileList .frow[data-path]');
  if (!rows.length) return;
  const attr = isTrash ? 'trashId' : 'path';
  const keys = rows.map(r => r.dataset[attr]);
  const set = fmGetSelSet();
  const anchor = isTrash ? FM_TRASH_ANCHOR : FM_SEL_ANCHOR;
  let cur = anchor && keys.includes(anchor) ? keys.indexOf(anchor) : keys.findIndex(k => set.has(k));
  if (cur < 0) cur = delta > 0 ? -1 : keys.length;
  const next = Math.max(0, Math.min(keys.length - 1, cur + delta));
  if (extend && anchor && keys.includes(anchor)) {
    const a = keys.indexOf(anchor);
    const lo = Math.min(a, next), hi = Math.max(a, next);
    fmSetSelSet(new Set(keys.slice(lo, hi + 1)));
  } else {
    fmSetSelSet(new Set([keys[next]]));
    if (isTrash) FM_TRASH_ANCHOR = keys[next]; else FM_SEL_ANCHOR = keys[next];
  }
  fmSyncRowSelection();
  try { rows[next].scrollIntoView({ block: 'nearest' }); } catch (e) {}
}
function fmOpenSelected() {
  if (FM_LAST_LOC === '__trash__') return;
  const sel = [...FM_SELECTION];
  if (sel.length !== 1) return;
  const row = $$('#fmFileList .frow[data-path]').find(r => r.dataset.path === sel[0]);
  if (!row) return;
  if (row.dataset.type === 'dir') openFiles(sel[0]);
  else openPath(sel[0]).catch(() => toast('打开失败'));
}
function fmSetClipboard(mode) {
  if (FM_LAST_LOC === '__trash__' || FM_LAST_LOC === '__volumes__') return;
  const paths = [...FM_SELECTION];
  if (!paths.length) { toast('请先选择要' + (mode === 'cut' ? '剪切' : '复制') + '的项目'); return; }
  FM_CLIPBOARD = { mode, paths };
  toast(mode === 'copy' ? ('已复制 ' + paths.length + ' 项，按 Ctrl+V 粘贴') : ('已剪切 ' + paths.length + ' 项，按 Ctrl+V 粘贴'));
  fmSyncRowSelection();
}
async function fmCopySelectionPaths() {
  const paths = [...FM_SELECTION];
  if (!paths.length) return;
  const ok = await fmCopyText(paths.join('\n'));
  if (paths.length === 1) toast(ok ? '已复制路径：' + paths[0] : '复制路径失败');
  else toast(ok ? ('已复制 ' + paths.length + ' 项路径') : '复制路径失败');
}
function fmChoiceDialog(opts) {
  opts = opts || {};
  return new Promise(resolve => {
    const old = document.getElementById('fmOverlay');
    if (old) old.remove();
    const ov = document.createElement('div');
    ov.id = 'fmOverlay';
    ov.className = 'fm-overlay';
    const choices = opts.choices || [];
    ov.innerHTML = `<div class="fm-dialog fm-choice-dialog" role="dialog" aria-modal="true" aria-label="${escapeHtml(opts.title || '请选择')}">
      <h4>${escapeHtml(opts.title || '')}</h4>
      <p>${escapeHtml(opts.body || '')}</p>
      <div class="fm-choice-list">${choices.map(c => `<button type="button" class="fm-choice ${c.danger ? 'danger' : ''} ${c.primary ? 'primary' : ''}" data-choice="${escapeHtml(c.value)}" aria-label="${escapeHtml(c.label)}"><b>${escapeHtml(c.label)}</b>${c.desc ? `<span>${escapeHtml(c.desc)}</span>` : ''}</button>`).join('')}</div>
      <div class="fm-dialog-actions"><button type="button" class="fm-mini" id="fmChoiceCancel" aria-label="取消">取消</button></div>
    </div>`;
    document.body.appendChild(ov);
    let done = false;
    const finish = v => {
      if (done) return;
      done = true;
      document.removeEventListener('keydown', onKey);
      ov.remove();
      resolve(v);
    };
    const onKey = e => { if (e.key === 'Escape') { e.preventDefault(); finish(null); } };
    document.addEventListener('keydown', onKey);
    ov.addEventListener('mousedown', e => { if (e.target === ov) finish(null); });
    document.getElementById('fmChoiceCancel').addEventListener('click', () => finish(null));
    $$('[data-choice]', ov).forEach(b => b.addEventListener('click', () => finish(b.dataset.choice)));
  });
}
async function fmChooseConflict(r) {
  const list = r.conflicts || [];
  const names = list.slice(0, 5).map(c => c.name).join('、');
  const extra = list.length > 5 ? (' 等 ' + list.length + ' 项') : '';
  return await fmChoiceDialog({
    title: '目标位置存在同名项目',
    body: '冲突项目：' + names + extra + '。请选择处理方式：',
    choices: [
      { value: 'rename', label: '保留两者（自动重命名）', desc: '例如重命名为“名称 (2)”，不覆盖原项目', primary: true },
      { value: 'skip', label: '跳过已存在项目', desc: '只处理不冲突的项目' },
      { value: 'overwrite', label: '覆盖目标项目', desc: '删除目标位置原有同名项目，不可恢复', danger: true },
    ],
  });
}
async function fmRefreshAfterChange() {
  FM_SELECTION.clear();
  FM_TRASH_SELECTION.clear();
  FM_SEL_ANCHOR = '';
  FM_TRASH_ANCHOR = '';
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmFetchTrash(true);
  const loc = FM_LAST_LOC;
  await openFiles(loc === '__volumes__' ? '' : loc, { noPush: true });
}
async function fmPastePaths(paths, dest, mode, conflict) {
  paths = Array.isArray(paths) ? paths.slice() : [];
  if (!paths.length) return { ok: false };
  if (!dest || dest === '__trash__' || dest === '__volumes__') return { ok: false };
  if (FM_PASTE_BUSY) { toast('正在处理上一个粘贴任务，请稍候'); return { ok: false, busy: true }; }
  FM_PASTE_BUSY = true;
  fmUpdateSelButtons();
  try {
    let r = await fmPost('/api/fs/batch', { action: mode, paths, dest, conflict: conflict || 'ask' });
    if (r && r.conflict) {
      const choice = await fmChooseConflict(r);
      if (!choice) { toast('已取消'); return { ok: false, cancelled: true }; }
      r = await fmPost('/api/fs/batch', { action: mode, paths, dest, conflict: choice });
    }
    if (r && r.ok) {
      const s = r.succeeded || 0, sk = r.skipped || 0;
      toast((mode === 'move' ? '移动' : '粘贴') + '完成：成功 ' + s + ' 项' + (sk ? '，跳过 ' + sk + ' 项' : ''));
      if (mode === 'move' && FM_CLIPBOARD && FM_CLIPBOARD.mode === 'cut'
          && FM_CLIPBOARD.paths.length === paths.length && sk === 0) {
        FM_CLIPBOARD = null;
      }
    } else {
      const msg = (r && (r.error || (r.errors && r.errors[0]))) || '未知错误';
      toast((mode === 'move' ? '移动' : '粘贴') + '未完成：' + msg);
    }
    await fmRefreshAfterChange();
    return r || { ok: false };
  } finally {
    FM_PASTE_BUSY = false;
    fmUpdateSelButtons();
  }
}
async function fmPasteClipboard(dest) {
  if (!FM_CLIPBOARD || !FM_CLIPBOARD.paths.length) {
    toast('剪贴板为空：先选择项目并按 Ctrl+C 或 Ctrl+X');
    return;
  }
  if (!dest || dest === '__trash__' || dest === '__volumes__') return;
  // v4.62：剪贴板保存 cut/copy（用于展示与拖拽样式），/api/fs/batch 需要 move/copy。
  const action = FM_CLIPBOARD.mode === 'cut' ? 'move' : 'copy';
  await fmPastePaths(FM_CLIPBOARD.paths, dest, action, 'ask');
}
async function fmTrashSelection() {
  const paths = [...FM_SELECTION];
  if (!paths.length) return;
  const single = paths.length === 1;
  const name = paths[0].split('/').pop();
  const ok = await fmDialog({
    title: single ? '移入回收站' : '批量移入回收站',
    body: single ? `确定将「${name}」移入回收站吗？删除后可在左侧「回收站」恢复。`
                 : `确定将选中的 ${paths.length} 个项目移入回收站吗？删除后可在左侧「回收站」恢复。`,
    okText: single ? '移入回收站' : '确认批量移入',
    danger: true,
  });
  if (!ok) return;
  const r = single ? await fmPost('/api/fs/trash', { path: paths[0] })
                   : await fmPost('/api/fs/batch', { action: 'trash', paths });
  if (r && r.ok) {
    if (single) toast('已移入回收站：' + name);
    else toast('已移入回收站 ' + (r.succeeded || 0) + ' 项' + (r.failed ? ('，失败 ' + r.failed + ' 项') : ''));
  } else {
    toast('移入回收站失败：' + ((r && (r.error || (r.errors && r.errors[0]))) || '未知错误'));
  }
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmRefreshAfterChange();
}
async function fmTrashRestoreSelection() {
  const ids = [...FM_TRASH_SELECTION];
  if (!ids.length) return;
  const r = await fmPost('/api/fs/trash/batch', { action: 'restore', ids });
  if (r && r.ok) toast('已恢复 ' + (r.succeeded || 0) + ' 项');
  else toast('批量恢复未完成：' + ((r && (r.error || (r.errors && r.errors[0]))) || '未知错误'));
  FM_TRASH_SELECTION.clear();
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmRefreshAfterChange();
}
async function fmTrashDeleteSelection() {
  const ids = [...FM_TRASH_SELECTION];
  if (!ids.length) return;
  const ok = await fmDialog({
    title: '永久删除所选项目',
    body: `彻底删除选中的 ${ids.length} 个回收站项目？此操作不可恢复。`,
    okText: '永久删除所选',
    danger: true,
  });
  if (!ok) return;
  const r = await fmPost('/api/fs/trash/batch', { action: 'delete', ids });
  if (r && r.ok) toast('已永久删除 ' + (r.succeeded || 0) + ' 项');
  else toast('批量删除未完成：' + ((r && (r.error || (r.errors && r.errors[0]))) || '未知错误'));
  FM_TRASH_SELECTION.clear();
  FM_TRASH_AT = 0;
  FM_TRASH_LOADED = false;
  await fmRefreshAfterChange();
}
/* ---------- v4.62 Yuki：批量重命名弹窗（查找替换 / 前缀后缀 / 连续编号 + 实时预览） ---------- */
function fmRenameExtOf(name, isDir) {
  if (isDir) return '';
  const n = String(name || '');
  const i = n.lastIndexOf('.');
  return i > 0 ? n.slice(i) : '';
}
function fmRenameSelectedEntries() {
  const rows = $$('#fmFileList .frow[data-path]');
  return rows.filter(r => FM_SELECTION.has(r.dataset.path)).map(r => ({
    path: r.dataset.path,
    name: r.dataset.name || String(r.dataset.path || '').split('/').pop() || '',
    isDir: r.dataset.type === 'dir',
  }));
}
function fmBatchRenamePlan() {
  if (!FM_RENAME || !Array.isArray(FM_RENAME.entries)) return [];
  const mode = FM_RENAME.mode || 'replace';
  const val = id => { const el = document.getElementById(id); return el ? String(el.value == null ? '' : el.value) : ''; };
  const checked = (id, dflt) => { const el = document.getElementById(id); return el ? !!el.checked : dflt; };
  const find = val('fmRenameFind'), repl = val('fmRenameReplace');
  const includeExt = checked('fmRenameIncludeExt', true);
  const prefix = val('fmRenamePrefix'), suffix = val('fmRenameSuffix');
  const keepExt = checked('fmRenameKeepExt', true);
  const numPrefix = val('fmRenameNumPrefix');
  const startRaw = parseInt(val('fmRenameStart'), 10);
  const digitsRaw = parseInt(val('fmRenameDigits'), 10);
  const numKeepExt = checked('fmRenameNumKeepExt', true);
  const existing = new Set($$('#fmFileList .frow[data-path]').map(r => r.dataset.name || String(r.dataset.path || '').split('/').pop()));
  const selectedOld = new Set(FM_RENAME.entries.map(e => e.name));
  const out = FM_RENAME.entries.map((e, idx) => {
    let nn = e.name;
    let localErr = '';
    const ext = fmRenameExtOf(e.name, e.isDir);
    const stem = ext ? e.name.slice(0, e.name.length - ext.length) : e.name;
    if (mode === 'replace') {
      if (!find) localErr = '请输入查找内容';
      else if (includeExt || e.isDir) nn = e.name.split(find).join(repl);
      else nn = stem.split(find).join(repl) + ext;
    } else if (mode === 'affix') {
      if (!prefix && !suffix) localErr = '前缀和后缀不能同时为空';
      else {
        const useExt = e.isDir ? '' : (keepExt ? ext : '');
        const base = useExt ? stem : e.name;
        nn = prefix + base + suffix + useExt;
      }
    } else if (mode === 'number') {
      if (!Number.isFinite(startRaw) || startRaw < 0 || startRaw > 99999999) localErr = '起始值无效';
      else if (!Number.isFinite(digitsRaw) || digitsRaw < 1 || digitsRaw > 8) localErr = '位数必须为 1–8';
      else {
        const num = String(startRaw + idx).padStart(digitsRaw, '0');
        const useExt = e.isDir ? '' : (numKeepExt ? ext : '');
        const base = useExt ? stem : e.name;
        nn = numPrefix + num + useExt;
      }
    }
    return { path: e.path, oldName: e.name, newName: nn, isDir: e.isDir, valid: true, reason: localErr };
  });
  const seen = {};
  out.forEach((o, i) => {
    if (o.reason) { o.valid = false; return; }
    if (!o.newName || !o.newName.trim()) { o.valid = false; o.reason = '名称为空'; return; }
    if (o.newName === '.' || o.newName === '..' || o.newName.includes('/') || o.newName.includes('\\')
        || /[\x00-\x1f]/.test(o.newName)) { o.valid = false; o.reason = '名称非法'; return; }
    if (o.newName.length > 120) { o.valid = false; o.reason = '名称过长'; return; }
    if (seen[o.newName] != null) {
      o.valid = false; o.reason = '重复名称';
      const j = seen[o.newName];
      if (out[j]) { out[j].valid = false; out[j].reason = '重复名称'; }
    } else seen[o.newName] = i;
    if (o.newName !== o.oldName && existing.has(o.newName) && !selectedOld.has(o.newName)) {
      o.valid = false; o.reason = '已存在同名项目';
    }
  });
  return out;
}
function fmBatchRenameUpdatePreview() {
  if (!FM_RENAME) return;
  const plan = fmBatchRenamePlan();
  const box = document.getElementById('fmRenamePreview');
  if (box) {
    box.innerHTML = plan.map(p => `<div class="fm-rename-row ${p.valid ? '' : 'bad'}" role="listitem" data-rename-old="${escapeHtml(p.oldName)}" data-rename-new="${escapeHtml(p.newName)}" aria-label="${escapeHtml(p.oldName + ' → ' + (p.newName || '（空）') + (p.valid ? '' : '（' + p.reason + '）'))}"><span class="fm-rename-old">${escapeHtml(p.oldName)}</span><span class="fm-rename-arrow">→</span><span class="fm-rename-new">${escapeHtml(p.newName || '（空）')}</span>${p.valid ? '' : `<em class="fm-rename-bad">${escapeHtml(p.reason)}</em>`}</div>`).join('');
  }
  const errEl = document.getElementById('fmRenameError');
  const sum = document.getElementById('fmRenameSummary');
  const btn = document.getElementById('fmRenameApply');
  const firstBad = plan.find(p => !p.valid);
  const changed = plan.filter(p => p.valid && p.newName !== p.oldName).length;
  let err = '';
  if (!plan.length) err = '没有可重命名的项目';
  else if (firstBad) err = firstBad.reason || '存在无效名称';
  else if (!plan.some(p => p.newName !== p.oldName)) err = '没有名称发生变化';
  if (errEl) errEl.textContent = err ? ('提示：' + err) : '';
  if (sum) sum.textContent = plan.length ? `将重命名 ${changed} 项 · 共 ${plan.length} 项` : '';
  if (btn) btn.disabled = !!err || !plan.length || FM_PASTE_BUSY;
}
function fmBatchRenameOpen() {
  if (FM_LAST_LOC === '__trash__' || FM_LAST_LOC === '__volumes__') { toast('请先在文件夹中选择要批量重命名的项目'); return; }
  const entries = fmRenameSelectedEntries();
  if (!entries.length) { toast('请先选择要重命名的项目'); return; }
  const old = document.getElementById('fmOverlay');
  if (old) old.remove();
  FM_RENAME = { entries, mode: 'replace', _close: null };
  const ov = document.createElement('div');
  ov.id = 'fmOverlay';
  ov.className = 'fm-overlay';
  ov.innerHTML = `<div class="fm-dialog fm-rename-dialog" role="dialog" aria-modal="true" aria-label="批量重命名">
    <h4>批量重命名 · ${entries.length} 项</h4>
    <div class="fm-rename-modes" role="group" aria-label="重命名方式">
      <button type="button" class="fm-rename-mode on" data-rename-mode="replace" aria-label="查找替换" aria-selected="true">查找替换</button>
      <button type="button" class="fm-rename-mode" data-rename-mode="affix" aria-label="前缀/后缀" aria-selected="false">前缀/后缀</button>
      <button type="button" class="fm-rename-mode" data-rename-mode="number" aria-label="连续编号" aria-selected="false">连续编号</button>
    </div>
    <div class="fm-rename-fields" id="fmRenameFields">
      <div class="fm-rename-pane" data-rename-pane="replace">
        <label class="fm-dialog-field"><span>查找内容</span><input id="fmRenameFind" type="text" aria-label="查找内容" placeholder="例如：旧名称" autocomplete="off"></label>
        <label class="fm-dialog-field"><span>替换为</span><input id="fmRenameReplace" type="text" aria-label="替换为" placeholder="留空表示删除匹配文字" autocomplete="off"></label>
        <label class="fm-check"><input type="checkbox" id="fmRenameIncludeExt" checked><span>包含扩展名</span></label>
      </div>
      <div class="fm-rename-pane" data-rename-pane="affix" hidden>
        <label class="fm-dialog-field"><span>前缀</span><input id="fmRenamePrefix" type="text" aria-label="前缀" placeholder="加在名称开头" autocomplete="off"></label>
        <label class="fm-dialog-field"><span>后缀</span><input id="fmRenameSuffix" type="text" aria-label="后缀" placeholder="加在名称末尾" autocomplete="off"></label>
        <label class="fm-check"><input type="checkbox" id="fmRenameKeepExt" checked><span>保留扩展名</span></label>
      </div>
      <div class="fm-rename-pane" data-rename-pane="number" hidden>
        <label class="fm-dialog-field"><span>编号前缀</span><input id="fmRenameNumPrefix" type="text" aria-label="编号前缀" value="文件_" autocomplete="off"></label>
        <div class="fm-rename-numrow">
          <label class="fm-dialog-field"><span>起始值</span><input id="fmRenameStart" type="number" min="0" max="99999999" value="1" aria-label="起始值"></label>
          <label class="fm-dialog-field"><span>位数</span><input id="fmRenameDigits" type="number" min="1" max="8" value="3" aria-label="位数"></label>
        </div>
        <label class="fm-check"><input type="checkbox" id="fmRenameNumKeepExt" checked><span>保留扩展名</span></label>
      </div>
    </div>
    <div class="fm-rename-preview-wrap">
      <div class="fm-rename-summary" id="fmRenameSummary">预览</div>
      <div class="fm-rename-preview" id="fmRenamePreview" aria-label="重命名预览"></div>
    </div>
    <div class="fm-rename-error" id="fmRenameError" role="alert"></div>
    <div class="fm-dialog-actions">
      <button type="button" class="fm-mini" id="fmRenameCancel" aria-label="取消"><span>取消</span></button>
      <button type="button" class="fm-mini primary" id="fmRenameApply" aria-label="确认批量重命名" disabled><span>应用重命名</span></button>
    </div>
  </div>`;
  document.body.appendChild(ov);
  const close = () => {
    document.removeEventListener('keydown', onKey);
    ov.remove();
    FM_RENAME = null;
  };
  FM_RENAME._close = close;
  const onKey = e => { if (e.key === 'Escape') { e.preventDefault(); close(); } };
  document.addEventListener('keydown', onKey);
  ov.addEventListener('mousedown', e => { if (e.target === ov) close(); });
  document.getElementById('fmRenameCancel').addEventListener('click', close);
  $$('.fm-rename-mode', ov).forEach(b => b.addEventListener('click', () => {
    if (!FM_RENAME) return;
    FM_RENAME.mode = b.dataset.renameMode;
    $$('.fm-rename-mode', ov).forEach(x => {
      const on = x === b;
      x.classList.toggle('on', on);
      x.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    $$('.fm-rename-pane', ov).forEach(p => { p.hidden = p.dataset.renamePane !== FM_RENAME.mode; });
    fmBatchRenameUpdatePreview();
    const first = ov.querySelector('.fm-rename-pane:not([hidden]) input');
    if (first) setTimeout(() => { try { first.focus(); } catch (e) {} }, 30);
  }));
  $$('.fm-rename-pane input', ov).forEach(inp => {
    inp.addEventListener('input', fmBatchRenameUpdatePreview);
    inp.addEventListener('change', fmBatchRenameUpdatePreview);
  });
  document.getElementById('fmRenameApply').addEventListener('click', fmBatchRenameApply);
  fmBatchRenameUpdatePreview();
  setTimeout(() => { const f = document.getElementById('fmRenameFind'); if (f) { try { f.focus(); } catch (e) {} } }, 30);
}
async function fmBatchRenameApply() {
  if (!FM_RENAME || FM_PASTE_BUSY) return;
  const plan = fmBatchRenamePlan();
  const errEl = document.getElementById('fmRenameError');
  if (!plan.length || plan.some(p => !p.valid)) {
    if (errEl) errEl.textContent = '提示：' + ((plan.find(p => !p.valid) || {}).reason || '存在无效名称');
    return;
  }
  if (!plan.some(p => p.newName !== p.oldName)) { toast('没有名称发生变化'); return; }
  const btn = document.getElementById('fmRenameApply');
  if (btn) btn.disabled = true;
  FM_PASTE_BUSY = true;
  try {
    const r = await fmPost('/api/fs/batch-rename', { items: plan.map(p => ({ path: p.path, name: p.newName })) });
    if (!r || !r.ok) {
      const msg = (r && (r.error || (r.errors && r.errors[0]))) || '未知错误';
      if (errEl) errEl.textContent = '重命名失败：' + msg;
      toast('批量重命名失败：' + msg);
      if (btn) btn.disabled = false;
      return;
    }
    const newSel = new Set((r.items || []).filter(it => it.ok && it.path).map(it => it.path));
    const newAnchor = (r.items || []).map(it => it.path).find(Boolean) || '';
    const cl = FM_RENAME && FM_RENAME._close;
    if (cl) cl(); else { const ov = document.getElementById('fmOverlay'); if (ov) ov.remove(); FM_RENAME = null; }
    FM_SELECTION = newSel;
    FM_SEL_ANCHOR = newAnchor;
    toast('已批量重命名 ' + (r.renamed || 0) + ' 项' + (r.unchanged ? ('，' + r.unchanged + ' 项未变化') : ''));
    const loc = FM_LAST_LOC;
    await openFiles(loc === '__volumes__' ? '' : loc, { noPush: true });
  } finally {
    FM_PASTE_BUSY = false;
    fmUpdateSelButtons();
  }
}
function fmKeydown(e) {
  if (!document.getElementById('fmFileList') && !document.getElementById('fmTrashList')) return;
  if (document.getElementById('fmOverlay')) return;
  const loc = FM_LAST_LOC;
  const key = e.key || '';
  const mod = e.ctrlKey || e.metaKey;
  if (mod && !e.altKey && (key === 't' || key === 'T')) { e.preventDefault(); fmNewTab(); return; }
  if (mod && !e.altKey && (key === 'w' || key === 'W')) { e.preventDefault(); fmCloseTab(FM_TAB_ACTIVE); return; }
  if (mod && !e.altKey && (key === 'Tab' || key === 'tab')) { e.preventDefault(); fmCycleTab(e.shiftKey ? -1 : 1); return; }
  if (e.target && e.target.closest && e.target.closest('input,textarea,select,[contenteditable="true"]')) return;
  if (key === 'Escape') {
    if (document.getElementById('fmCtx')) fmCloseCtx();
    else fmClearSelection();
    e.preventDefault();
    return;
  }
  if (document.getElementById('fmCtx')) return;
  if (mod && !e.altKey && (key === 'a' || key === 'A')) { e.preventDefault(); fmToggleSelectAll(); return; }
  if (mod && !e.altKey && (key === 'c' || key === 'C')) { e.preventDefault(); fmSetClipboard('copy'); return; }
  if (mod && !e.altKey && (key === 'x' || key === 'X')) { e.preventDefault(); fmSetClipboard('cut'); return; }
  if (mod && !e.altKey && (key === 'v' || key === 'V')) {
    e.preventDefault();
    if (loc && loc !== '__trash__' && loc !== '__volumes__') fmPasteClipboard(loc);
    return;
  }
  if (e.altKey) return;
  if (key === 'ArrowDown' || key === 'ArrowUp') { e.preventDefault(); fmMoveCursor(key === 'ArrowDown' ? 1 : -1, e.shiftKey); return; }
  if (key === 'Enter') { e.preventDefault(); fmOpenSelected(); return; }
  if (key === 'F2') {
    e.preventDefault();
    if (loc !== '__trash__' && loc !== '__volumes__') {
      const sel = [...FM_SELECTION];
      if (sel.length === 1) fmRename(sel[0], sel[0].split('/').pop());
      else if (sel.length > 1) toast('重命名一次只能选择一个项目');
    }
    return;
  }
  if (key === 'Delete') {
    e.preventDefault();
    if (loc === '__trash__') fmTrashDeleteSelection();
    else if (loc && loc !== '__volumes__') fmTrashSelection();
    return;
  }
  if (key === 'Backspace') { e.preventDefault(); fmGoUp(); return; }
}
if (!FM_KEY_BOUND) {
  FM_KEY_BOUND = true;
  document.addEventListener('keydown', fmKeydown);
}
function fmShowCtx(ev, row, anchor) {
  ev.preventDefault();
  ev.stopPropagation();
  fmCloseCtx();
  const path = row.dataset.path;
  const type = row.dataset.type;
  const name = row.dataset.name || path.split('/').pop();
  const selected = [...FM_SELECTION];
  const multi = selected.length > 1;
  const count = multi ? selected.length : 1;
  const hasClip = !!(FM_CLIPBOARD && FM_CLIPBOARD.paths.length);
  const trashLabel = multi ? ('移入回收站 ' + count + ' 项') : ('移入回收站 ' + name);
  const m = document.createElement('div');
  m.id = 'fmCtx';
  m.className = 'fm-ctx';
  m.innerHTML = `<button type="button" data-ctx="open" aria-label="打开 ${escapeHtml(name)}">打开</button>
    <button type="button" data-ctx="clipcopy" aria-label="复制 ${escapeHtml(multi ? count + ' 项' : name)}">复制${multi ? ' ' + count + ' 项' : ''}</button>
    <button type="button" data-ctx="clipcut" aria-label="剪切 ${escapeHtml(multi ? count + ' 项' : name)}">剪切${multi ? ' ' + count + ' 项' : ''}</button>
    ${type === 'dir' && hasClip ? `<button type="button" data-ctx="pastehere" aria-label="粘贴到此处 ${escapeHtml(name)}">粘贴到此处</button>` : ''}
    ${!multi ? `<button type="button" data-ctx="rename" data-rename-path="${escapeHtml(path)}" aria-label="重命名 ${escapeHtml(name)}">重命名</button>` : ''}
    ${multi ? `<button type="button" data-ctx="batchrename" aria-label="批量重命名 ${count} 项">批量重命名 ${count} 项…</button>` : ''}
    <button type="button" data-ctx="copy" aria-label="复制路径 ${escapeHtml(name)}">复制路径${multi ? ' ' + count + ' 项' : ''}</button>
    ${!multi ? `<button type="button" data-ctx="props" data-props-path="${escapeHtml(path)}" aria-label="属性 ${escapeHtml(name)}">属性</button>` : ''}
    ${!multi && type !== 'dir' ? `<button type="button" data-ctx="send" aria-label="文件互传 ${escapeHtml(name)}">文件互传</button>` : ''}
    ${!multi ? `<button type="button" data-ctx="vault" aria-label="移入保密箱 ${escapeHtml(name)}">移入保密箱</button>` : ''}
    <button type="button" data-ctx="trash" data-trash-path="${escapeHtml(path)}" aria-label="${escapeHtml(trashLabel)}" class="danger">${escapeHtml(trashLabel)}</button>`;
  document.body.appendChild(m);
  const sc = 1;
  const w = 176;
  const h = m.children.length * 34 + 14;
  let left, top;
  if (anchor && anchor.getBoundingClientRect) {
    const ar = anchor.getBoundingClientRect();
    left = Math.min(ar.left, (window.innerWidth / sc) - w - 6);
    top = Math.min(ar.bottom + 4, (window.innerHeight / sc) - h - 6);
  } else {
    left = Math.max(4, Math.min((ev.clientX || 0) / sc, (window.innerWidth / sc) - w - 4));
    top = Math.max(4, Math.min((ev.clientY || 0) / sc, (window.innerHeight / sc) - h - 4));
  }
  m.style.left = Math.max(4, left) + 'px';
  m.style.top = Math.max(4, top) + 'px';
  const off = e => {
    if (!m.contains(e.target)) { fmCloseCtx(); document.removeEventListener('mousedown', off); }
  };
  setTimeout(() => document.addEventListener('mousedown', off), 0);
  m.addEventListener('click', async e => {
    const b = e.target.closest('button[data-ctx]');
    if (!b) return;
    fmCloseCtx();
    const act = b.dataset.ctx;
    if (act === 'open') { if (type === 'dir') openFiles(path); else openPath(path).catch(() => toast('打开失败')); }
    else if (act === 'clipcopy') fmSetClipboard('copy');
    else if (act === 'clipcut') fmSetClipboard('cut');
    else if (act === 'pastehere') { if (FM_CLIPBOARD) fmPastePaths(FM_CLIPBOARD.paths, path, FM_CLIPBOARD.mode === 'cut' ? 'move' : 'copy', 'ask'); }
    else if (act === 'rename') fmRename(path, name);
    else if (act === 'batchrename') fmBatchRenameOpen();
    else if (act === 'copy') {
      const text = multi ? [...FM_SELECTION].join('\n') : path;
      const ok = await fmCopyText(text);
      toast(ok ? (multi ? ('已复制 ' + count + ' 项路径') : ('已复制路径：' + path)) : '复制路径失败');
    }
    else if (act === 'props') fmShowProps(path);
    else if (act === 'trash') { if (FM_SELECTION.size > 1) fmTrashSelection(); else fmTrashItem(path, name); }
    else if (act === 'vault') vaultMovePaths([path], () => openFiles(state.cwd || path.split('/').slice(0, -1).join('/') || '/', { noPush: true }));
    else if (act === 'send') openTransfer(path);
  });
}
function fmBindDropTargets(loc, vols) {
  $$('[data-fm-drop-path]', $('#panelBody')).forEach(el => {
    const dest = el.dataset.fmDropPath;
    if (!dest) return;
    el.addEventListener('dragover', ev => {
      if (!FM_DRAG_PATHS.length) return;
      ev.preventDefault();
      try { ev.dataTransfer.dropEffect = (ev.ctrlKey || ev.metaKey) ? 'copy' : 'move'; } catch (e) {}
      el.classList.add('fm-drop');
    });
    el.addEventListener('dragleave', () => el.classList.remove('fm-drop'));
    el.addEventListener('drop', async ev => {
      if (!FM_DRAG_PATHS.length) return;
      ev.preventDefault();
      ev.stopPropagation();
      el.classList.remove('fm-drop');
      const paths = FM_DRAG_PATHS.slice();
      const mode = (ev.ctrlKey || ev.metaKey) ? 'copy' : 'move';
      FM_DRAG_PATHS = [];
      if (paths.length) await fmPastePaths(paths, dest, mode, 'ask');
    });
  });
  if (!loc || loc === '__volumes__' || loc === '__trash__') return;
  $$('#fmFileList .frow.dir[data-path]', $('#panelBody')).forEach(row => {
    const dest = row.dataset.path;
    row.addEventListener('dragover', ev => {
      if (!FM_DRAG_PATHS.length) return;
      ev.preventDefault();
      ev.stopPropagation();
      try { ev.dataTransfer.dropEffect = (ev.ctrlKey || ev.metaKey) ? 'copy' : 'move'; } catch (e) {}
      row.classList.add('fm-drop');
    });
    row.addEventListener('dragleave', () => row.classList.remove('fm-drop'));
    row.addEventListener('drop', async ev => {
      if (!FM_DRAG_PATHS.length) return;
      ev.preventDefault();
      ev.stopPropagation();
      row.classList.remove('fm-drop');
      const paths = FM_DRAG_PATHS.slice();
      const mode = (ev.ctrlKey || ev.metaKey) ? 'copy' : 'move';
      FM_DRAG_PATHS = [];
      if (paths.length) await fmPastePaths(paths, dest, mode, 'ask');
    });
  });
  const list = document.getElementById('fmFileList');
  if (list) {
    list.addEventListener('dragover', ev => {
      if (!FM_DRAG_PATHS.length || ev.target.closest('.frow')) return;
      ev.preventDefault();
      list.classList.add('fm-drop');
    });
    list.addEventListener('dragleave', ev => {
      if (!list.contains(ev.relatedTarget)) list.classList.remove('fm-drop');
    });
    list.addEventListener('drop', async ev => {
      if (!FM_DRAG_PATHS.length || ev.target.closest('.frow')) return;
      ev.preventDefault();
      list.classList.remove('fm-drop');
      const paths = FM_DRAG_PATHS.slice();
      const mode = (ev.ctrlKey || ev.metaKey) ? 'copy' : 'move';
      FM_DRAG_PATHS = [];
      if (paths.length) await fmPastePaths(paths, loc, mode, 'ask');
    });
  }
}
/* v4.62 指针拖拽：WebKitGTK 原生 HTML5 DnD 在 QEMU 指针/触控板下不稳定，
   改为用 pointerdown/move/up 实现跨目录/跨卷拖拽，同时让 AI 语义 drag 动作可直接驱动。 */
let FM_PTR_DRAG = null;
let FM_PTR_BOUND = false;
let FM_SUPPRESS_CLICK_UNTIL = 0;
function fmPointerDropTargetAt(x, y) {
  let el = null;
  try { el = document.elementFromPoint(x, y); } catch (e) {}
  if (!el || !el.closest) return null;
  const dz = el.closest('[data-fm-drop-path]');
  if (dz && dz.dataset.fmDropPath) return { el: dz, dest: dz.dataset.fmDropPath };
  const list = el.closest('#fmFileList');
  if (!list) return null;
  const fr = el.closest('.frow[data-path]');
  if (fr) {
    if (fr.classList.contains('dir')) return { el: fr, dest: fr.dataset.path };
    return null;
  }
  if (FM_LAST_LOC && FM_LAST_LOC !== '__trash__' && FM_LAST_LOC !== '__volumes__') return { el: list, dest: FM_LAST_LOC };
  return null;
}
function fmEndPointerDrag(ev, cancelled) {
  const st = FM_PTR_DRAG;
  FM_PTR_DRAG = null;
  if (!st) return;
  try { if (st.row) st.row.classList.remove('dragging'); } catch (e) {}
  $$('.fm-drop', document).forEach(x => x.classList.remove('fm-drop'));
  const body = document.body;
  if (body) body.classList.remove('fm-dragging');
  if (!st.active) return;
  FM_SUPPRESS_CLICK_UNTIL = Date.now() + 450;
  if (cancelled || !st.dest || !st.paths || !st.paths.length) return;
  const mode = (ev && (ev.ctrlKey || ev.metaKey)) || st.copy ? 'copy' : 'move';
  fmPastePaths(st.paths.slice(), st.dest, mode, 'ask');
}
function fmBindPointerDrag() {
  if (FM_PTR_BOUND) return;
  FM_PTR_BOUND = true;
  document.addEventListener('pointermove', ev => {
    const st = FM_PTR_DRAG;
    if (!st) return;
    const dx = Number(ev.clientX || 0) - st.x, dy = Number(ev.clientY || 0) - st.y;
    if (!st.active) {
      if (dx * dx + dy * dy < 64) return;
      st.active = true;
      const p = st.path;
      if (!FM_SELECTION.has(p)) {
        FM_SELECTION = new Set([p]);
        FM_SEL_ANCHOR = p;
        fmSyncRowSelection();
      }
      st.paths = [...FM_SELECTION];
      st.copy = !!(ev.ctrlKey || ev.metaKey);
      if (st.row) st.row.classList.add('dragging');
      if (document.body) document.body.classList.add('fm-dragging');
    }
    if (ev.cancelable) { try { ev.preventDefault(); } catch (e) {} }
    st.copy = !!(ev.ctrlKey || ev.metaKey);
    const hit = fmPointerDropTargetAt(Number(ev.clientX || 0), Number(ev.clientY || 0));
    const nextEl = hit ? hit.el : null;
    st.dest = hit ? hit.dest : '';
    if (st.hoverEl !== nextEl) {
      if (st.hoverEl) st.hoverEl.classList.remove('fm-drop');
      if (nextEl) nextEl.classList.add('fm-drop');
      st.hoverEl = nextEl;
    }
  }, true);
  document.addEventListener('pointerup', ev => fmEndPointerDrag(ev, false), true);
  document.addEventListener('pointercancel', ev => fmEndPointerDrag(ev, true), true);
  window.addEventListener('blur', () => { if (FM_PTR_DRAG) fmEndPointerDrag(null, true); });
}
function fmBindRowEvents(loc) {
  fmBindPointerDrag();
  $$('.frow[data-path]', $('#panelBody')).forEach(row => {
    row.addEventListener('pointerdown', ev => {
      if (ev.button !== 0 || (ev.target && ev.target.closest('.fbtn,input,textarea,select,button,a'))) return;
      if (FM_PTR_DRAG) fmEndPointerDrag(null, true);
      FM_PTR_DRAG = { row, path: row.dataset.path, x: ev.clientX, y: ev.clientY, active: false };
    });
    row.addEventListener('click', ev => {
      if (Date.now() < FM_SUPPRESS_CLICK_UNTIL) { ev.preventDefault(); ev.stopPropagation(); return; }
      if (ev.target.closest('.fbtn')) return;
      fmHandleRowClick(row, ev, loc);
    });
    row.addEventListener('dblclick', ev => {
      if (Date.now() < FM_SUPPRESS_CLICK_UNTIL) { ev.preventDefault(); ev.stopPropagation(); return; }
      if (ev.target.closest('.fbtn')) return;
      if (row.dataset.type === 'dir') openFiles(row.dataset.path);
      else openPath(row.dataset.path).catch(() => toast('打开失败'));
    });
    row.addEventListener('contextmenu', ev => {
      ev.preventDefault();
      ev.stopPropagation();
      if (!FM_SELECTION.has(row.dataset.path)) {
        FM_SELECTION = new Set([row.dataset.path]);
        FM_SEL_ANCHOR = row.dataset.path;
        fmSyncRowSelection();
      }
      fmShowCtx(ev, row);
    });
  });
  $$('.fbtn[data-folder-path]', $('#panelBody')).forEach(b => {
    b.addEventListener('click', ev => { ev.stopPropagation(); openFiles(b.dataset.folderPath); });
    b.addEventListener('dblclick', ev => ev.stopPropagation());
  });
  $$('.fbtn[data-more-path]', $('#panelBody')).forEach(b => {
    const row = b.closest('.frow[data-path]');
    if (!row) return;
    b.addEventListener('click', ev => {
      ev.stopPropagation();
      if (!FM_SELECTION.has(row.dataset.path)) {
        FM_SELECTION = new Set([row.dataset.path]);
        FM_SEL_ANCHOR = row.dataset.path;
        fmSyncRowSelection();
      }
      fmShowCtx(ev, row, b);
    });
    b.addEventListener('dblclick', ev => ev.stopPropagation());
  });
}
async function fmRefreshDirList(loc) {
  if (!loc || loc === '__volumes__' || loc === '__trash__') return;
  fmSaveActiveTab();
  let data;
  try { data = await api(fmListUrl(loc)); }
  catch (e) { toast('读取目录失败：' + String((e && e.message) || e)); return; }
  if (!data || !data.ok) { toast('读取目录失败'); return; }
  const list = document.getElementById('fmFileList');
  if (!list) return;
  list.innerHTML = fmRowsHtml(data);
  const cnt = document.getElementById('fmCount');
  if (cnt) cnt.textContent = fmSummaryText(data);
  const sd = document.getElementById('fmSortDir');
  if (sd) sd.textContent = FM_VIEW.order === 'asc' ? '↑ 升序' : '↓ 降序';
  const sb = document.getElementById('fmSearchBar');
  if (sb) {
    const clr = document.getElementById('fmSearchClear');
    if (FM_VIEW.q && !clr) {
      const wrap = sb.querySelector('.fm-searchwrap');
      if (wrap) {
        const btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'fm-search-clear'; btn.id = 'fmSearchClear'; btn.title = '清空搜索';
        btn.innerHTML = icon('close');
        btn.addEventListener('click', () => fmSetSearch(''));
        wrap.appendChild(btn);
      }
    } else if (!FM_VIEW.q && clr) clr.remove();
  }
  FM_SELECTION.clear();
  FM_SEL_ANCHOR = '';
  fmSyncRowSelection();
  fmBindRowEvents(loc);
  fmBindDropTargets(loc, FM_VOLUMES);
}

async function fmSetSearch(val) {
  const inp = document.getElementById('fmSearch');
  if (inp && inp.value !== val) inp.value = val;
  FM_VIEW.q = String(val || '').trim();
  const loc = FM_LAST_LOC;
  if (loc && loc !== '__volumes__' && loc !== '__trash__') await fmRefreshDirList(loc);
}

function fmBindSearch(loc) {
  if (!loc || loc === '__volumes__' || loc === '__trash__') return;
  const inp = document.getElementById('fmSearch');
  if (inp) {
    inp.addEventListener('input', () => {
      clearTimeout(FM_SEARCH_TIMER);
      FM_SEARCH_TIMER = setTimeout(() => { FM_VIEW.q = inp.value.trim(); fmRefreshDirList(loc); }, 300);
    });
    inp.addEventListener('keydown', e => {
      if (e.key === 'Escape') { e.preventDefault(); clearTimeout(FM_SEARCH_TIMER); fmSetSearch(''); }
      else if (e.key === 'Enter') { e.preventDefault(); clearTimeout(FM_SEARCH_TIMER); FM_VIEW.q = inp.value.trim(); fmRefreshDirList(loc); }
    });
  }
  const clr = document.getElementById('fmSearchClear');
  if (clr) clr.addEventListener('click', () => fmSetSearch(''));
  const rec = document.getElementById('fmRecursive');
  if (rec) rec.addEventListener('change', () => { FM_VIEW.recursive = !!rec.checked; if (FM_VIEW.q) fmRefreshDirList(loc); });
  const hid = document.getElementById('fmHidden');
  if (hid) hid.addEventListener('change', () => { FM_VIEW.hidden = !!hid.checked; fmRefreshDirList(loc); });
  const sel = document.getElementById('fmSort');
  if (sel) sel.addEventListener('change', () => { FM_VIEW.sort = sel.value || 'name'; fmRefreshDirList(loc); });
  const sd = document.getElementById('fmSortDir');
  if (sd) sd.addEventListener('click', () => { FM_VIEW.order = FM_VIEW.order === 'asc' ? 'desc' : 'asc'; fmRefreshDirList(loc); });
}

async function openFiles(path, opts) {
  opts = opts || {};
  const raw0 = (!path || path === '__volumes__') ? '__volumes__' : (path === '__trash__' ? '__trash__' : String(path));
  if (embedRedirect('files', raw0 === '__volumes__' ? '' : raw0)) return;
  fmEnsureTabs();
  if (opts.newTab) {
    fmSaveActiveTab();
    FM_TABS.push({ loc: raw0, hist: [], fut: [], view: fmDefaultView() });
    FM_TAB_ACTIVE = FM_TABS.length - 1;
    fmLoadActiveTab();
    fmClearTabSelection();
    opts = Object.assign({}, opts, { noPush: true, fromTab: true, newTab: false });
  } else if (!opts.fromTab) {
    fmSaveActiveTab();
  }
  return await fmOpenFilesCore(path, opts);
}

async function fmOpenFilesCore(path, opts) {
  opts = opts || {};
  const rawTarget = (!path || path === '__volumes__') ? '__volumes__' : (path === '__trash__' ? '__trash__' : String(path));
  if (embedRedirect('files', rawTarget === '__volumes__' ? '' : rawTarget)) return;
  if (!opts.noPush && FM_LAST_LOC !== rawTarget) {
    FM_HIST.push(FM_LAST_LOC);
    if (FM_HIST.length > 50) FM_HIST.shift();
    FM_FUT = [];
  }
  if (FM_LAST_LOC !== rawTarget) {
    FM_SELECTION.clear();
    FM_SEL_ANCHOR = '';
    FM_TRASH_SELECTION.clear();
    FM_TRASH_ANCHOR = '';
    FM_DRAG_PATHS = [];
  }
  openPanel('文件', `<button class="pbtn" id="btnMkdir" title="新建文件夹">${icon('plus')}</button>
                     <button class="pbtn" id="btnTransfer" title="文件互传">${icon('transfer')}</button>
                     <button class="pbtn" id="btnVault" title="保密箱">${icon('lock')}</button>
                     <button class="pbtn" id="btnDefaults" title="默认应用">${icon('gear')}</button>
                     <button class="pbtn" id="btnRefresh" title="刷新">${icon('restart')}</button>
                     <button class="pbtn" id="btnDevices" title="磁盘管理">${icon('disk')}</button>`);
  $('#panelBody').classList.add('has-fm');
  const vols = await fmFetchVolumes(!!opts.forceVolumes);
  await fmFetchTrash(true);
  const isVol = rawTarget === '__volumes__';
  const isTrash = rawTarget === '__trash__';
  let data = null;
  if (!isVol && !isTrash) {
    try {
      data = await api(fmListUrl(rawTarget));
    } catch (e) {
      data = { ok: false, error: String(e && e.message || e), path: rawTarget, entries: [], total: 0 };
    }
    if (data && data.path) state.cwd = data.path;
    if (data && data.ok === false) toast('无法读取目录：' + (data.error || rawTarget));
  }
  const loc = isVol ? '__volumes__' : (isTrash ? '__trash__' : ((data && data.path) || rawTarget));
  FM_LAST_LOC = loc;
  fmSaveActiveTab();
  let mainHtml;
  if (isVol) mainHtml = fmVolumesHtml(vols);
  else if (isTrash) mainHtml = fmTrashHtml();
  else mainHtml = fmDirHtml(data || {}, vols);
  const body = `<div class="fm-shell">${fmSideHtml(loc, vols)}${mainHtml}</div>`;
  $('#panelBody').innerHTML = body;
  hydrate($('#panelBody'));
  hydrate($('#panelTools'));
  fmBindTabs();
  $('#btnMkdir').style.display = (isVol || isTrash) ? 'none' : '';
  $('#btnRefresh').addEventListener('click', () => openFiles(isVol ? '' : loc, { noPush: true, forceVolumes: true }));
  $('#btnDevices').addEventListener('click', openDevices);
  $('#btnTransfer').addEventListener('click', () => openTransfer());
  $('#btnVault').addEventListener('click', () => openVault());
  $('#btnDefaults').addEventListener('click', openDefaultApps);
  $('#btnMkdir').addEventListener('click', () => fmNewFolder(state.cwd));

  // 导航工具栏
  const back = $('#fmBack'); if (back) back.addEventListener('click', fmGoBack);
  const fwd = $('#fmForward'); if (fwd) fwd.addEventListener('click', fmGoForward);
  const up = $('#fmUp'); if (up) up.addEventListener('click', fmGoUp);
  const homeBtn = $('#fmHome'); if (homeBtn) homeBtn.addEventListener('click', () => openFiles(''));
  const reload = $('#fmReload'); if (reload) reload.addEventListener('click', () => openFiles(isVol ? '' : loc, { noPush: true, forceVolumes: true }));
  $$('.fm-crumb', $('#panelBody')).forEach(c => c.addEventListener('click', () => {
    if (c.disabled) return;
    openFiles(c.dataset.fmPath === '__volumes__' ? '' : c.dataset.fmPath);
  }));
  // 侧栏与快捷入口
  $$('[data-fm-path]', $('#panelBody')).forEach(el => {
    if (el.classList.contains('fm-crumb')) return;
    el.addEventListener('click', () => openFiles(el.dataset.fmPath === '__volumes__' ? '' : el.dataset.fmPath));
  });
  const openVolume = async (id) => {
    const v = (vols || []).find(x => x.id === id);
    if (!v) return;
    if (v.mounted && v.path) openFiles(v.path);
    else fmMountAndOpen(v.device);
  };
  $$('[data-fm-vol-id]', $('#panelBody')).forEach(el => el.addEventListener('click', () => openVolume(el.dataset.fmVolId)));
  $$('.fm-drive[data-fm-vol]', $('#panelBody')).forEach(el => el.addEventListener('click', () => openVolume(el.dataset.fmVol)));
  const manage = $('#fmManage'); if (manage) manage.addEventListener('click', openDevices);
  const fmDevices = $('#fmDevices'); if (fmDevices) fmDevices.addEventListener('click', openDevices);
  const openUp = $('#fmOpenUp'); if (openUp) openUp.addEventListener('click', fmGoUp);
  const fmMkdir = $('#fmMkdir'); if (fmMkdir) fmMkdir.addEventListener('click', () => fmNewFolder(loc));
  const fmNewFile = $('#fmNewFile'); if (fmNewFile) fmNewFile.addEventListener('click', () => fmNewText(loc));
  const fmBatchRenameBtn = $('#fmBatchRename'); if (fmBatchRenameBtn) fmBatchRenameBtn.addEventListener('click', fmBatchRenameOpen);
  const copySel = $('#fmCopySel'); if (copySel) copySel.addEventListener('click', () => fmSetClipboard('copy'));
  const cutSel = $('#fmCutSel'); if (cutSel) cutSel.addEventListener('click', () => fmSetClipboard('cut'));
  const pasteBtn = $('#fmPasteBtn'); if (pasteBtn) pasteBtn.addEventListener('click', () => fmPasteClipboard(loc));
  const copyPathBtn = $('#fmCopyPath'); if (copyPathBtn) copyPathBtn.addEventListener('click', fmCopySelectionPaths);
  const trashBtn = $('#fmTrashBtn'); if (trashBtn) trashBtn.addEventListener('click', fmTrashSelection);
  const selAll = $('#fmSelAll'); if (selAll) selAll.addEventListener('click', fmToggleSelectAll);
  const selClear = $('#fmSelClear'); if (selClear) selClear.addEventListener('click', fmClearSelection);
  const pr = $('#fmProps'); if (pr) pr.addEventListener('click', () => {
    const sel = [...FM_SELECTION];
    if (sel.length === 1) fmShowProps(sel[0]);
  });

  if (!isVol && !isTrash) {
    fmBindSearch(loc);
    fmBindRowEvents(loc);
    fmBindDropTargets(loc, vols);
  } else if (isTrash) {
    const empty = $('#fmTrashEmpty'); if (empty) empty.addEventListener('click', fmTrashEmpty);
    const rsel = $('#fmTrashRestoreSel'); if (rsel) rsel.addEventListener('click', fmTrashRestoreSelection);
    const dsel = $('#fmTrashDeleteSel'); if (dsel) dsel.addEventListener('click', fmTrashDeleteSelection);
    fmBindTrashRowEvents();
    $$('[data-trash-restore]', $('#panelBody')).forEach(b => b.addEventListener('click', ev => { ev.stopPropagation(); fmTrashRestore(b.dataset.trashRestore); }));
    $$('[data-trash-delete]', $('#panelBody')).forEach(b => {
      const row = b.closest('.frow');
      b.addEventListener('click', ev => { ev.stopPropagation(); fmTrashDelete(b.dataset.trashDelete, row ? row.dataset.name : ''); });
    });
  }
  fmSyncRowSelection();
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
  if (/\.(exe|com|bat|cmd)$/i.test(path || '')) {
    const r = await api('/api/compat', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action: 'run-win', path }) }).catch(() => null);
    if (r && r.ok) {
      toast('正在通过 Wine 启动' + (r.app ? '：' + r.app.name : '') + '（已登记到应用中心）');
      await loadExternal(true); renderHome(); hydrate();
    } else {
      toast('Wine 启动失败：' + ((r && (r.error || r.register_error)) || '未知错误'));
    }
    return;
  }
  const kind = fileKind(path);
  const app = defaultAppFor(path) || DEFAULT_APPS[kind] || 'system';
  if (app === 'image') return openImageViewer(path);
  if (app === 'video') return openMediaPlayer('video', path);
  if (app === 'music') return openMediaPlayer('music', path);
  if (app === 'editor') return openFileInEditor(path);
  if (app === 'ppt') return openPresentation(path);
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

/* ---------------- 演示文稿查看器（PPTX 内置） ---------------- */
let PPT_VIEW = { slides: [], idx: 0 };
function pptEscape(s) { return escapeHtml(String(s == null ? '' : s)); }

async function openPresentation(path = '') {
  if (embedRedirect('ppt', path)) return;
  openPanel('演示文稿', `<button class="pbtn" id="btnPptSystem" title="用系统应用打开">${icon('file')}</button>`);
  const sysBtn = $('#btnPptSystem');
  if (sysBtn) sysBtn.addEventListener('click', () => openWithSystem(path));
  if (!path) {
    $('#panelBody').innerHTML = '<div class="media-empty">在文件管理器或桌面双击 .pptx / .ppsx 演示文稿即可预览。</div>';
    return;
  }
  $('#panelBody').innerHTML = '<div class="ppt-viewer" id="pptViewer"><div class="ppt-stage"><div class="ppt-loading">正在解析演示文稿…</div></div></div>';
  const data = await api(`/api/ppt/read?path=${encodeURIComponent(path)}`).catch(e => ({ ok: false, error: String(e && e.message || e) }));
  if (!data || !data.ok) {
    const msg = String(data && data.error || '无法打开演示文稿');
    $('#panelBody').innerHTML = `<div class="ppt-error"><div class="ppt-error-ico">${data && data.legacy_ppt ? 'PPT' : '!'}</div><b>${data && data.legacy_ppt ? '旧版 .ppt 格式' : '无法打开演示文稿'}</b><p>${pptEscape(msg)}</p></div>`;
    return;
  }
  PPT_VIEW = { slides: data.slides || [], idx: 0, ratio: data.ratio || 16 / 9, path: path, name: data.name || String(path).split('/').pop() };
  const slides = PPT_VIEW.slides;
  $('#panelBody').innerHTML = `
    <div class="ppt-viewer" id="pptViewer">
      <div class="ppt-head"><span class="ppt-name">${pptEscape(data.name || path.split('/').pop())}</span><span class="ppt-badge">${slides.length} 页</span></div>
      <div class="ppt-stage"><div class="ppt-slide" id="pptSlide" style="aspect-ratio:${Number(PPT_VIEW.ratio) || 1.7778}"></div></div>
      <div class="ppt-bar">
        <button class="ppt-nav" id="pptPrev" title="上一页">‹</button>
        <span class="ppt-counter" id="pptCounter">1 / ${slides.length}</span>
        <button class="ppt-nav" id="pptNext" title="下一页">›</button>
      </div>
      <div class="ppt-thumbs" id="pptThumbs">${slides.map((s, i) => `<button class="ppt-thumb" data-i="${i}" title="${pptEscape(s.title || ('第 ' + (i + 1) + ' 页'))}">${i + 1}</button>`).join('')}</div>
      <div class="ppt-notes" id="pptNotes" hidden></div>
    </div>`;
  const drawSlide = (i) => {
    if (!slides.length) return;
    PPT_VIEW.idx = Math.max(0, Math.min(slides.length - 1, i));
    const s = slides[PPT_VIEW.idx];
    const parts = [];
    if (s.title) parts.push(`<div class="ppt-title">${pptEscape(s.title)}</div>`);
    for (const b of (s.blocks || [])) {
      if (b.type === 'table') {
        const rows = b.rows || [];
        if (rows.length) {
          parts.push(`<div class="ppt-table-wrap"><table class="ppt-table">${rows.map((r, ri) => `<tr>${(r || []).map(c => ri === 0 ? `<th>${pptEscape(c).replace(/\n/g, '<br>')}</th>` : `<td>${pptEscape(c).replace(/\n/g, '<br>')}</td>`).join('')}</tr>`).join('')}</table></div>`);
        }
      } else if (b.type === 'text') {
        const ps = (b.paragraphs || []).map(p => {
          const lvl = Math.max(0, Math.min(4, Number(p.lvl) || 0));
          const bullet = lvl > 0 ? '<span class="ppt-bullet">•</span>' : '';
          return `<p class="ppt-para lvl${lvl}">${bullet}${pptEscape(p.text).replace(/\n/g, '<br>')}</p>`;
        }).join('');
        if (ps) parts.push(`<div class="ppt-block">${ps}</div>`);
      }
    }
    if (s.images && s.images.length) {
      parts.push(`<div class="ppt-imgs">${s.images.map(u => `<img src="${pptEscape(u)}" alt="">`).join('')}</div>`);
    }
    if (!parts.length) parts.push('<div class="ppt-empty">（这一页没有可提取的文字或图片）</div>');
    const slideEl = $('#pptSlide');
    if (slideEl) slideEl.innerHTML = parts.join('');
    const cnt = $('#pptCounter');
    if (cnt) cnt.textContent = `${PPT_VIEW.idx + 1} / ${slides.length}`;
    const prev = $('#pptPrev'), next = $('#pptNext');
    if (prev) prev.disabled = PPT_VIEW.idx <= 0;
    if (next) next.disabled = PPT_VIEW.idx >= slides.length - 1;
    $$('.ppt-thumb').forEach(el => el.classList.toggle('sel', Number(el.dataset.i) === PPT_VIEW.idx));
    const notes = $('#pptNotes');
    if (notes) {
      if (s.notes) { notes.hidden = false; notes.innerHTML = '<b>演讲者备注</b>' + pptEscape(s.notes).replace(/\n/g, '<br>'); }
      else { notes.hidden = true; notes.innerHTML = ''; }
    }
    const active = $('.ppt-thumb.sel');
    if (active && active.scrollIntoView) { try { active.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) {} }
  };
  $('#pptPrev').addEventListener('click', () => drawSlide(PPT_VIEW.idx - 1));
  $('#pptNext').addEventListener('click', () => drawSlide(PPT_VIEW.idx + 1));
  $$('.ppt-thumb').forEach(el => el.addEventListener('click', () => drawSlide(Number(el.dataset.i))));
  document.addEventListener('keydown', function onPptKey(e) {
    if (!$('#pptViewer')) { document.removeEventListener('keydown', onPptKey); return; }
    if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); drawSlide(PPT_VIEW.idx - 1); }
    else if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); drawSlide(PPT_VIEW.idx + 1); }
  });
  drawSlide(0);
}

async function openFileInEditor(path) {
  let content = '';
  try {
    const data = await api(`/api/fs/read?path=${encodeURIComponent(path)}`);
    if (data && data.ok !== false) content = String(data.content == null ? '' : data.content);
  } catch (e) { content = ''; }
  openEditor(path, content);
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
    try {
      const r = await api('/api/fs/write', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ path: p, content: $('#editArea').value }) });
      if (r && r.ok === false) { toast('保存失败：' + (r.error || '未知错误')); return; }
      toast('已保存');
    } catch (e) { toast('保存失败：' + String((e && e.message) || e)); }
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
  dateFmt: 'cn', autoUpdate: false, notify: true, batteryPct: true,
  fontScale: 1, screenTimeout: '5', developer: false, language: 'zh', themeAuto: false,
  iconSize: 76, animWin: true, animIsland: true, animPanel: true,
  lockNotify: false, lockWallpaper: '', lockType: 'default', refreshRate: '',
  scheme: 'aurora', wallDim: 14,
};
const APP_ICON_KEY = 'nova.appIcons';
const APP_ICON_COLORS = [
  { bg: 'linear-gradient(150deg,#8b9cff,#5b5cff)', fg: '#fff' },
  { bg: 'linear-gradient(150deg,#5ad1c0,#12a594)', fg: '#fff' },
  { bg: 'linear-gradient(150deg,#ffb07a,#ef7a3c)', fg: '#fff' },
  { bg: 'linear-gradient(150deg,#f58bd0,#b44fd6)', fg: '#fff' },
  { bg: 'linear-gradient(150deg,#5c6b7c,#26303f)', fg: '#fff' },
  { bg: '#f2f6ff', fg: '#3b6bff' },
];
function appIconMap() {
  try { const m = JSON.parse(localStorage.getItem(APP_ICON_KEY) || '{}'); return m && typeof m === 'object' ? m : {}; }
  catch (e) { return {}; }
}
function customAppIcon(id) {
  if (!id) return null;
  const m = appIconMap();
  return m[id] && m[id].emoji ? m[id] : null;
}
const COLOR_SCHEMES = [
  { id: 'aurora',  name: '极光蓝', sub: '清透蓝紫', swatch: 'linear-gradient(135deg,#bcd4ff,#9ec2ff 46%,#e3d0ff)' },
  { id: 'ocean',   name: '海盐青', sub: '清爽天青', swatch: 'linear-gradient(135deg,#b3e4ff,#84d2ff 46%,#a7f3f0)' },
  { id: 'mint',    name: '森野绿', sub: '柔和薄荷', swatch: 'linear-gradient(135deg,#b8f2d8,#8fe8c2 46%,#d7f9cf)' },
  { id: 'sakura',  name: '樱花粉', sub: '甜润粉紫', swatch: 'linear-gradient(135deg,#ffc7de,#ff9fc4 46%,#e8ccff)' },
  { id: 'violet',  name: '暮光紫', sub: '深邃紫罗兰', swatch: 'linear-gradient(135deg,#d7c8ff,#baa4ff 46%,#f4c8ff)' },
  { id: 'sunset',  name: '琥珀暖阳', sub: '温暖橙黄', swatch: 'linear-gradient(135deg,#ffd2a8,#ffb870 46%,#ffe3b0)' },
  { id: 'rosegold',name: '玫瑰金', sub: '优雅绯红', swatch: 'linear-gradient(135deg,#ffd0c9,#ffb3a8 46%,#ffdcc9)' },
  { id: 'graphite',name: '曜石灰', sub: '冷静中性', swatch: 'linear-gradient(135deg,#cbd5e1,#aab7c9 46%,#d8dee9)' },
];
function applyColorScheme() {
  try {
    const id = COLOR_SCHEMES.some(x => x.id === SET_PREFS.scheme) ? SET_PREFS.scheme : 'aurora';
    document.documentElement.dataset.scheme = id;
  } catch (e) {}
}
let WALLPAPER = { has: false, url: '', name: '', ts: 0 };
function applyWallpaper() {
  const el = document.getElementById('wall');
  if (!el) return;
  const has = !!(WALLPAPER && WALLPAPER.has && WALLPAPER.url);
  try {
    const dimPct = Math.max(0, Math.min(65, Number(SET_PREFS.wallDim === undefined ? 14 : SET_PREFS.wallDim) || 0));
    const dim = (dimPct / 100).toFixed(2);
    try { document.documentElement.dataset.wall = has ? '1' : '0'; } catch (e) {}
    if (has) {
      const sep = WALLPAPER.url.includes('?') ? '&' : '?';
      el.classList.add('has-wallpaper');
      el.style.background = `linear-gradient(rgba(8,12,24,${dim}),rgba(8,12,24,${dim})), url("${WALLPAPER.url}${sep}t=${WALLPAPER.ts || 0}") center / cover no-repeat`;
    } else {
      el.classList.remove('has-wallpaper');
      el.style.background = '';
    }
  } catch (e) {}
  refreshIslandTone();
}
let ISLAND_TONE_KEY = '';
function parseCssColor(str) {
  str = String(str || '').trim();
  let m = str.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (m) {
    let h = m[1];
    if (h.length === 3) h = h.split('').map(c => c + c).join('');
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  m = str.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
  if (m) return [Number(m[1]), Number(m[2]), Number(m[3])];
  return null;
}
function mixRgb(a, b, t) {
  return [0, 1, 2].map(i => Math.round(a[i] * (1 - t) + b[i] * t));
}
function rgbCss(c) { return 'rgb(' + c.map(v => Math.max(0, Math.min(255, Math.round(v)))).join(',') + ')'; }
function rgbaCss(c, a) { return 'rgba(' + c.map(v => Math.max(0, Math.min(255, Math.round(v)))).join(',') + ',' + a + ')'; }
function clearIslandTint(root) {
  ['--isl-tint-a', '--isl-tint-b', '--isl-line', '--isl-shadow'].forEach(k => root.style.removeProperty(k));
  try { root.dataset.islandTint = '0'; } catch (e) {}
}
function applyIslandOrbFromAccent(root) {
  try {
    const cs = getComputedStyle(root);
    const a = parseCssColor(cs.getPropertyValue('--accent')) || [107, 155, 255];
    const b = parseCssColor(cs.getPropertyValue('--accent2')) || [177, 140, 255];
    root.style.setProperty('--isl-orb-a', rgbCss(a));
    root.style.setProperty('--isl-orb-b', rgbCss(b));
    root.style.setProperty('--isl-orb-glow', rgbaCss(a, 0.78));
  } catch (e) {}
}
function applyIslandTintFromAverage(avg) {
  try {
    const root = document.documentElement;
    const cs = getComputedStyle(root);
    const acc = parseCssColor(cs.getPropertyValue('--accent')) || [107, 155, 255];
    const acc2 = parseCssColor(cs.getPropertyValue('--accent2')) || [177, 140, 255];
    const dimPct = Math.max(0, Math.min(65, Number(SET_PREFS.wallDim === undefined ? 14 : SET_PREFS.wallDim) || 0));
    const f = 1 - Math.min(.5, dimPct / 100 * 0.8);
    const c = avg.map(v => v * f);
    const mx = Math.max(c[0], c[1], c[2]);
    const mn = Math.min(c[0], c[1], c[2]);
    let hue;
    if (mx - mn < 12) {
      // 近似灰白/纯黑壁纸：借助当前色系生成协调的彩度
      hue = mixRgb(c, acc, .65);
    } else {
      // 提取壁纸主色相并提高彩度，作为灵动岛玻璃底色
      hue = c.map(v => (v - mn) / Math.max(1, mx - mn) * 112);
    }
    const dark = [7, 11, 22];
    let a = mixRgb(hue, dark, .56);
    let b = mixRgb(hue, dark, .36);
    const cap = x => x.map(v => Math.min(v, 112));
    a = cap(a); b = cap(b);
    const line = mixRgb(hue, [255, 255, 255], .30);
    root.style.setProperty('--isl-tint-a', rgbCss(a));
    root.style.setProperty('--isl-tint-b', rgbCss(b));
    root.style.setProperty('--isl-line', rgbaCss(line, .58));
    root.style.setProperty('--isl-shadow', rgbaCss(hue, .58));
    const oa = mixRgb(acc, hue, .35);
    const ob = mixRgb(acc2, hue, .35);
    root.style.setProperty('--isl-orb-a', rgbCss(oa));
    root.style.setProperty('--isl-orb-b', rgbCss(ob));
    root.style.setProperty('--isl-orb-glow', rgbaCss(oa, 0.85));
    root.dataset.islandTint = '1';
  } catch (e) {}
}
function refreshIslandTone() {
  try {
    const root = document.documentElement;
    const has = !!(WALLPAPER && WALLPAPER.has && WALLPAPER.url);
    if (!has) {
      ISLAND_TONE_KEY = '';
      clearIslandTint(root);
      applyIslandOrbFromAccent(root);
      return;
    }
    applyIslandOrbFromAccent(root);
    const key = String(WALLPAPER.ts || 0) + '|' + String(SET_PREFS.scheme || 'aurora') + '|' + String(SET_PREFS.wallDim === undefined ? 14 : SET_PREFS.wallDim);
    if (ISLAND_TONE_KEY === key) return;
    ISLAND_TONE_KEY = key;
    const sep = WALLPAPER.url.includes('?') ? '&' : '?';
    const img = new Image();
    img.onload = () => {
      try {
        const c = document.createElement('canvas'); c.width = 36; c.height = 20;
        const ctx = c.getContext('2d');
        ctx.drawImage(img, 0, 0, c.width, c.height);
        const d = ctx.getImageData(0, 0, c.width, c.height).data;
        let r = 0, g = 0, b = 0, n = 0;
        for (let i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2]; n++; }
        if (n) applyIslandTintFromAverage([r / n, g / n, b / n]);
      } catch (e) {}
    };
    img.onerror = () => { clearIslandTint(root); applyIslandOrbFromAccent(root); };
    img.src = WALLPAPER.url + sep + 't=' + (WALLPAPER.ts || 0);
  } catch (e) {}
}
async function loadWallpaper() {
  const d = await api('/api/extras/wallpaper').catch(() => null);
  if (d && d.ok) {
    WALLPAPER = { has: !!d.has, url: d.url || '', name: d.name || '', ts: d.ts || 0 };
    applyWallpaper();
  }
}
function compressWallpaperFile(file) {
  return new Promise((resolve, reject) => {
    if (!file || !/^image\//.test(file.type || '')) return reject(new Error('请选择图片文件'));
    if (file.size > 30 * 1024 * 1024) return reject(new Error('图片过大（上限 30MB）'));
    const fr = new FileReader();
    fr.onerror = () => reject(new Error('读取图片失败'));
    fr.onload = () => {
      const img = new Image();
      img.onerror = () => reject(new Error('图片无法解码，请更换图片'));
      img.onload = () => {
        try {
          const scale = Math.min(1, 1920 / img.width, 1080 / img.height);
          const w = Math.max(1, Math.round(img.width * scale));
          const h = Math.max(1, Math.round(img.height * scale));
          const c = document.createElement('canvas');
          c.width = w; c.height = h;
          const ctx = c.getContext('2d');
          ctx.fillStyle = '#0b1020'; ctx.fillRect(0, 0, w, h);
          ctx.drawImage(img, 0, 0, w, h);
          resolve({ dataUrl: c.toDataURL('image/jpeg', 0.88), name: file.name || 'wallpaper.jpg' });
        } catch (e) { reject(new Error('图片处理失败')); }
      };
      img.src = fr.result;
    };
    fr.readAsDataURL(file);
  });
}
async function uploadWallpaperFile(file) {
  const { dataUrl, name } = await compressWallpaperFile(file);
  const r = await api('/api/extras/wallpaper', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ action: 'set', data_url: dataUrl, name })
  }).catch(() => null);
  if (!r || !r.ok) throw new Error((r && r.error) || '上传失败，请重试');
  WALLPAPER = { has: !!r.has, url: r.url || '', name: r.name || name, ts: r.ts || 0 };
  applyWallpaper();
  return r;
}
function syncDesktopPrefs() {
  if (!IS_EMBED) return;
  embedPost({ type: 'prefs', scheme: SET_PREFS.scheme, wallDim: Number(SET_PREFS.wallDim) || 0,
    wall: { has: !!(WALLPAPER && WALLPAPER.has), url: (WALLPAPER && WALLPAPER.url) || '',
            name: (WALLPAPER && WALLPAPER.name) || '', ts: (WALLPAPER && WALLPAPER.ts) || 0 } });
}
function applyUiPrefs() {
  try {
    document.documentElement.style.setProperty('--app-icon-size', (Number(SET_PREFS.iconSize) || 76) + 'px');
    document.documentElement.dataset.animWin = SET_PREFS.animWin === false ? '0' : '1';
    document.documentElement.dataset.animIsland = SET_PREFS.animIsland === false ? '0' : '1';
    document.documentElement.dataset.animPanel = SET_PREFS.animPanel === false ? '0' : '1';
    if (SET_PREFS.refreshRate) document.documentElement.style.setProperty('--refresh-rate', String(SET_PREFS.refreshRate));
    applyColorScheme();
    applyWallpaper();
  } catch (e) {}
}
let SET_PREFS = Object.assign({}, SET_PREF_DEFAULT);
try { SET_PREFS = Object.assign(SET_PREFS, JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}')); } catch (e) {}
function saveSetPrefs() { try { localStorage.setItem(SET_PREF_KEY, JSON.stringify(SET_PREFS)); } catch (e) {} }
// v4.62：仅合并写入单个偏好项，避免长期运行的桌面外壳用过期的内存 SET_PREFS 覆盖设置 iframe 刚保存的值。
function patchStoredPrefs(patch) {
  try {
    let cur = {};
    try { cur = JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}') || {}; } catch (e) {}
    Object.assign(cur, patch || {});
    localStorage.setItem(SET_PREF_KEY, JSON.stringify(cur));
    Object.assign(SET_PREFS, patch || {});
  } catch (e) {}
}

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
    { id: 'appearance', icon: 'image', cls: 'pink', title: '桌面与壁纸', sub: '上传背景图、选择多种色系' },
    { id: 'defaultdesktop', icon: 'apps', cls: 'purple', title: '默认桌面', sub: '选择开机进入主页或文件桌面' },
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
  if (typeof applyUiPrefs === 'function') applyUiPrefs();
  if (k === 'lockNotify' && typeof applyLockPreview === 'function') applyLockPreview();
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

/* ---------- 桌面与壁纸（v4.48） ---------- */
SET_PAGES.appearance = {
  title: '桌面与壁纸',
  render: () => {
    const cur = COLOR_SCHEMES.find(x => x.id === SET_PREFS.scheme) || COLOR_SCHEMES[0];
    const has = !!(WALLPAPER && WALLPAPER.has && WALLPAPER.url);
    const dimPct = Math.max(0, Math.min(55, Number(SET_PREFS.wallDim === undefined ? 14 : SET_PREFS.wallDim) || 0));
    const dim = (dimPct / 100).toFixed(2);
    const prevStyle = has
      ? `background-image:linear-gradient(rgba(8,12,24,${dim}),rgba(8,12,24,${dim})),url(&quot;${escapeHtml(WALLPAPER.url)}&t=${WALLPAPER.ts || 0}&quot;);background-size:cover;background-position:center;`
      : '';
    return `<div class="wall-preview" id="wallPreview" style="${prevStyle}">
        <span class="wall-preview-chip">${has ? '自定义壁纸' : '默认色系背景'}</span>
        <span class="wall-preview-name" id="wallPreviewName">${escapeHtml(has ? (WALLPAPER.name || '已上传壁纸') : (cur.name + ' · ' + cur.sub))}</span>
      </div>
      <div class="wall-actions">
        <button class="wall-btn primary" id="wallPick">${icon('image')} ${has ? '更换壁纸' : '上传壁纸'}</button>
        <button class="wall-btn" id="wallReset" ${has ? '' : 'disabled'}>${icon('restart')} 恢复默认背景</button>
        <input type="file" id="wallFile" accept="image/jpeg,image/png,image/webp" hidden>
      </div>
      <div class="hs-note" style="margin-top:10px">支持 JPG / PNG / WebP；上传时自动压缩到 1920×1080 以内，只保存在这台电脑。</div>
      ${sGroup('背景效果', [
        sRow({ icon: 'moon', cls: 'indigo', title: '壁纸压暗', sub: '让桌面卡片与文字更清晰', right: `<span style="display:flex;align-items:center;gap:10px"><input type="range" id="wallDimRange" min="0" max="55" step="1" value="${dimPct}" style="width:130px"><span class="wall-dim-val" id="wallDimVal">${dimPct}%</span></span>`, noArrow: true }),
      ])}
      ${sGroup('色系', [
        `<div class="scheme-grid" id="schemeGrid">${COLOR_SCHEMES.map(sc => `<button class="scheme-btn ${sc.id === cur.id ? 'on' : ''}" data-scheme="${sc.id}"><span class="scheme-swatch" style="background:${sc.swatch}"></span><span class="scheme-copy"><b>${sc.name}</b><em>${sc.sub}</em></span></button>`).join('')}</div>`,
      ], '色系同时影响背景渐变、强调色与高亮；可以和深色模式自由组合。')}`;
  },
  bind: () => {
    const pick = $('#wallPick'), fileIn = $('#wallFile');
    if (pick && fileIn) {
      pick.onclick = () => fileIn.click();
      fileIn.onchange = async () => {
        const f = fileIn.files && fileIn.files[0];
        if (!f) return;
        pick.disabled = true;
        const old = pick.innerHTML;
        pick.innerHTML = `${icon('image')} 正在上传…`;
        try {
          await uploadWallpaperFile(f);
          syncDesktopPrefs();
          toast('桌面壁纸已更新');
          settingsShow('appearance', false);
        } catch (e) {
          toast((e && e.message) || '上传失败');
          pick.disabled = false; pick.innerHTML = old;
        }
      };
    }
    const reset = $('#wallReset');
    if (reset) reset.onclick = async () => {
      const r = await api('/api/extras/wallpaper', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ action: 'clear' }) }).catch(() => null);
      if (r && r.ok) {
        WALLPAPER = { has: false, url: '', name: '', ts: 0 };
        applyWallpaper();
        syncDesktopPrefs();
        toast('已恢复默认背景');
        settingsShow('appearance', false);
      } else toast((r && r.error) || '恢复默认背景失败');
    };
    const rng = $('#wallDimRange');
    if (rng) {
      rng.oninput = () => {
        SET_PREFS.wallDim = Number(rng.value);
        const v = $('#wallDimVal'); if (v) v.textContent = rng.value + '%';
        saveSetPrefs(); applyWallpaper(); syncDesktopPrefs();
      };
      rng.onchange = () => { SET_PREFS.wallDim = Number(rng.value); saveSetPrefs(); applyWallpaper(); syncDesktopPrefs(); };
    }
    $$('#schemeGrid [data-scheme]').forEach(btn => {
      btn.onclick = () => {
        const id = btn.dataset.scheme;
        const sc = COLOR_SCHEMES.find(x => x.id === id);
        if (!sc) return;
        SET_PREFS.scheme = id; saveSetPrefs(); applyUiPrefs(); syncDesktopPrefs();
        toast('已切换色系：' + sc.name);
        settingsShow('appearance', false);
      };
    });
  },
};

/* ---------- 显示和亮度 ---------- */
SET_PAGES.display = {
  title: '显示和亮度',
  render: () => `<div class="hs-card" id="dispCard"><div class="hs-row">${sIcon('image', 'orange')}
      <span class="hs-main"><b>亮度</b><em id="dispNow">读取中…</em></span></div>
      <div class="hs-slider-row"><input type="range" min="35" max="100" value="100" id="dispRange"><span id="dispPct">100%</span></div></div>
    ${sGroup('桌面', [
      sRow({ go: 'defaultdesktop', icon: 'apps', cls: 'purple', title: '默认桌面', sub: '开机进入主页或文件桌面' }),
    ])}
    ${sGroup('外观', [
      sRow({ go: 'appearance', icon: 'image', cls: 'pink', title: '桌面与壁纸', sub: '上传背景图、选择色系与背景压暗' }),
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
  render: () => `${sGroup('', [
    sRow({ icon: 'note', cls: 'amber', title: '允许通知', sub: '应用完成安装、更新时弹出提示并收入系统通知', right: sSwitch('notify', !!SET_PREFS.notify), noArrow: true }),
    sRow({ icon: 'battery', cls: 'green', title: '显示电量百分比', right: sSwitch('batteryPct', !!SET_PREFS.batteryPct), noArrow: true }),
    sRow({ icon: 'calendar', cls: 'cyan', title: '时间格式', sub: '全系统固定使用 24 小时制', right: '<span class="hs-val">24 小时制</span>', noArrow: true }),
  ])}
    ${sGroup('系统通知', [
      sRow({ icon: 'note', cls: 'blue', title: '通知聚合', sub: '点击任务栏右下角时间查看时钟与全部通知', right: '<span class="hs-val" id="sysNotifCount">读取中…</span>', noArrow: true }),
      sRow({ icon: 'trash', cls: 'red', title: '清空系统通知', sub: '移除已聚合的全部应用通知', right: '<button class="mini ghost" id="sysNotifClear">清空</button>', noArrow: true }),
    ], '应用提示、安装结果与系统事件统一聚合到系统通知中心，不会打扰当前操作。')}`,
  bind: async () => {
    const d = await api('/api/extras/notifications?limit=1').catch(() => null);
    const cnt = $('#sysNotifCount');
    if (cnt) cnt.textContent = d && d.ok ? `${d.total || 0} 条 · ${d.unread || 0} 条未读` : '—';
    const clr = $('#sysNotifClear');
    if (clr) clr.onclick = async () => {
      const r = await api('/api/extras/notifications', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ action: 'clear' }) }).catch(() => null);
      if (r && r.ok) { toast('系统通知已清空'); settingsShow('notify', false); }
      else toast((r && r.error) || '清空失败');
    };
  },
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

/* ---------- 默认桌面（v4.32） ---------- */
SET_PAGES.defaultdesktop = {
  title: '默认桌面',
  render: () => `<div class="hs-note">选择每次开机进入的桌面，也可以随时用 Ctrl+Alt+←/→ 切换。</div>
    <div class="desk-pick-grid">
      <button class="desk-pick" data-desk-pick="0">
        <span class="dp-preview dp-home"><span class="dp-top"></span><span class="dp-card c1"></span><span class="dp-card c2"></span><span class="dp-card c3"></span><span class="dp-apps"></span></span>
        <b>主页</b><em>时钟、天气、性能等小组件</em>
      </button>
      <button class="desk-pick" data-desk-pick="1">
        <span class="dp-preview dp-desk"><span class="dp-top"></span><span class="dp-file f1"></span><span class="dp-file f2"></span><span class="dp-file f3"></span></span>
        <b>桌面</b><em>文件与文件夹图标</em>
      </button>
    </div>
    <div class="btnbar"><button class="btn primary" id="deskPickSave">设为默认桌面</button></div>
    <div class="dev-note" id="deskPickNote"></div>`,
  bind: async () => {
    const d = await api('/api/desk').catch(() => null);
    let selected = Number(d && d.default) === 1 ? 1 : 0;
    const paint = () => {
      $$('[data-desk-pick]').forEach(b => b.classList.toggle('on', Number(b.dataset.deskPick) === selected));
      const n = $('#deskPickNote');
      if (n) n.textContent = `当前默认：${selected ? '桌面（文件图标）' : '主页（小组件）'}`;
    };
    paint();
    $$('[data-desk-pick]').forEach(b => b.addEventListener('click', () => {
      selected = Number(b.dataset.deskPick) === 1 ? 1 : 0;
      paint();
    }));
    $('#deskPickSave')?.addEventListener('click', async () => {
      const r = await api('/api/desk/default', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ desktop: selected }) }).catch(() => null);
      if (r && r.ok) {
        if (typeof applyDesk === 'function') applyDesk(Number(r.current) || 0);
        toast(`默认桌面已设为「${selected ? '桌面' : '主页'}」`);
        const n = $('#deskPickNote');
        if (n) n.textContent = `已保存，下次开机直接进入「${selected ? '桌面' : '主页'}」`;
      } else {
        toast((r && r.error) || '设置失败');
      }
    });
  },
};

/* ---------- 日期和时间 ---------- */
function fmtDateByPref(d) {
  const pad = n => String(n).padStart(2, '0');
  if (SET_PREFS.dateFmt === 'iso') return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`;
}
function fmtClockByPref(d) {
  const pad = n => String(n).padStart(2, '0');
  // v4.49：固定 24 小时制，不再受旧 h24 偏好影响
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}
function fmtDateTime24(ts) {
  // v4.49：固定 24 小时制日期时间（避免 toLocaleString 在英文 locale 下输出 AM/PM）
  const d = (ts instanceof Date) ? ts : new Date(ts);
  if (isNaN(d.getTime())) return '—';
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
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
      sRow({ icon: 'calendar', cls: 'amber', title: '24 小时制', sub: '全系统统一：顶栏、锁屏、桌面时钟、灵动岛与任务栏', right: '<span class="hs-val">已开启</span>', noArrow: true }),
      sRow({ icon: 'note', cls: 'blue', title: '日期格式', right: '<span class="hs-seg" id="dtFmt"><button data-fmt="cn">2026年12月15日</button><button data-fmt="iso">2026-12-15</button></span>', noArrow: true }),
    ])}
    ${sGroup('硬件时钟', [
      sRow({ icon: 'cpu', cls: 'slate', title: '硬件时钟使用本地时间', sub: '与 Windows 双系统共存时开启，避免差 8 小时', right: sSwitch('rtcLocal', false, 'id="dtRtc"'), noArrow: true }),
    ], 'Linux 默认把 RTC 当作 UTC。若 BIOS 里是北京时间而系统按 UTC 解读，时间就会快 8 小时，这个开关用于兼容 Windows。')}
    ${sGroup('手动设置', [
      sRow({ icon: 'edit', cls: 'green', title: '修改日期和时间', sub: '24 小时制输入：日期 YYYY-MM-DD，时间 HH:MM:SS；关闭自动校准后生效', noArrow: true }),
      '<div class="hs-manual"><input type="text" id="dtManualDate" placeholder="YYYY-MM-DD" maxlength="10" inputmode="numeric" aria-label="日期 YYYY-MM-DD"><input type="text" id="dtManualTime" placeholder="HH:MM:SS" maxlength="8" inputmode="numeric" aria-label="时间 HH:MM:SS（24 小时制）"><button class="hs-primary" id="dtApply">应用</button></div>',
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
    const inpD = $('#dtManualDate');
    const inpT = $('#dtManualTime');
    const local = new Date(Date.now() + offset);
    const pad = n => String(n).padStart(2, '0');
    inpD.value = `${local.getFullYear()}-${pad(local.getMonth() + 1)}-${pad(local.getDate())}`;
    inpT.value = `${pad(local.getHours())}:${pad(local.getMinutes())}:${pad(local.getSeconds())}`;
    $('#dtApply').onclick = async () => {
      // v4.49：固定 24 小时制文本输入，避免原生 datetime-local 在部分 WebKit locale 下显示 AM/PM
      const md = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec((inpD.value || '').trim());
      const mt = /^(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?$/.exec((inpT.value || '').trim());
      if (!md || !mt) return toast('格式应为 YYYY-MM-DD 与 HH:MM:SS（24 小时制）');
      const y = +md[1], mo = +md[2], da = +md[3], hh = +mt[1], mi = +mt[2], ss = +(mt[3] || 0);
      if (mo < 1 || mo > 12 || da < 1 || da > 31 || hh > 23 || mi > 59 || ss > 59) return toast('日期或时间超出范围（小时 00–23）');
      const dt = new Date(y, mo - 1, da, hh, mi, ss);
      if (dt.getFullYear() !== y || dt.getMonth() !== mo - 1 || dt.getDate() !== da) return toast('日期不存在');
      const r = await api('/api/time', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ epoch: Math.floor(dt.getTime() / 1000) }) }).catch(() => null);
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
        + sRow({ icon: 'calendar', cls: 'blue', title: '上次检查', right: `<span class="hs-val">${s.last_check ? fmtDateTime24(s.last_check * 1000) : '从未'}</span>`, noArrow: true })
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
      ${sRow({ icon: 'moon', cls: 'purple', title: '休眠', sub: '锁定会话并挂起；无硬件挂起时自动深度息屏', id: 'sysHibernate' })}
      ${sRow({ icon: 'bolt', cls: 'cyan', title: '热启动', sub: '只重启桌面壳与后端，保留内核、X 会话和已打开窗口', id: 'sysHotstart' })}
      ${sRow({ icon: 'restart', cls: 'amber', title: '重启', id: 'sysReboot' })}
      ${sRow({ icon: 'power', cls: 'red', title: '关机', id: 'sysPower' })}
    </div>
    <div class="hs-note" id="sysPowerNote">主机名、内核、内存与运行时间会自动刷新。</div>`,
  bind: async () => {
    const s = await api('/api/stats').catch(() => null);
    if (!s) return;
    $('#sysCard').innerHTML = sRow({ icon: 'info', cls: 'blue', title: '主机名', right: `<span class="hs-val">${escapeHtml(s.host)}</span>`, noArrow: true })
      + sRow({ icon: 'cpu', cls: 'slate', title: '内核', right: `<span class="hs-val">${escapeHtml(s.kernel)}</span>`, noArrow: true })
      + sRow({ icon: 'bolt', cls: 'green', title: '内存', right: `<span class="hs-val">${human(s.mem.used)} / ${human(s.mem.total)}</span>`, noArrow: true })
      + sRow({ icon: 'restart', cls: 'cyan', title: '运行时间', right: `<span class="hs-val">${escapeHtml(s.uptime)}</span>`, noArrow: true });
    $('#sysInstall')?.addEventListener('click', openInstall);
    $('#sysHibernate')?.addEventListener('click', () => power('hibernate'));
    $('#sysHotstart')?.addEventListener('click', () => power('hotstart'));
    $('#sysReboot')?.addEventListener('click', () => power('reboot'));
    $('#sysPower')?.addEventListener('click', () => power('poweroff'));
    const pc = await api('/api/power/capabilities').catch(() => null);
    if (pc && pc.ok) {
      const cap = [];
      cap.push(pc.suspend ? 'ACPI 挂起可用' : 'ACPI 挂起不可用');
      cap.push(pc.hibernate ? '磁盘休眠可用' : '无磁盘交换区（休眠自动降级为内存挂起）');
      cap.push('热启动可用');
      const n = $('#sysPowerNote');
      if (n) n.textContent = '休眠能力：' + cap.join(' · ') + '。主机名、内核与内存信息会自动刷新。';
    }
  },
};

/* ---------- 关于设备 ---------- */
SET_PAGES.about = {
  title: '关于设备',
  render: () => `<div class="hs-about-hero"><div class="hs-device"><i data-icon="cpu"></i></div>
      <b>ploxOS</b><em id="aboutVer">v4.67 · Mira</em></div>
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
      + sRow({ icon: 'note', cls: 'amber', title: '版本', right: `<span class="hs-val">${(u && u.current.version) || '4.67'}</span>`, noArrow: true });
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
        <button class="mc-btn" id="musicPrev" title="上一首"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 3h2v10H2zM14 3v10L6 8z"/></svg></button>
        <button class="mc-btn mc-main" id="musicPlay" title="播放/暂停">▶</button>
        <button class="mc-btn" id="musicNext" title="下一首"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M12 3h2v10h-2zM2 3v10l8-5z"/></svg></button>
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
  if (on) { setVideoPip(false); video.play().catch(() => {}); }
  if (IS_EMBED) embedPost({ type: 'video-fs', on: !!on });
}

function toggleVideoFullscreen() {
  const panel = $('#panel');
  if (!panel) return;
  setVideoFullscreen(!panel.classList.contains('video-fs'));
}

const VIDEO_STATE = { current: null, playing: false, progress: 0, index: -1, items: [] };
const VIDEO_CTL = { toggle: null, next: null, el: null };
let VIDEO_SUB_URL = '';

function srtToVtt(text) {
  const body = String(text || '').replace(/^\uFEFF/, '').replace(/\r+/g, '');
  if (/^WEBVTT/i.test(body)) return body;
  const out = body
    .replace(/\d{2}:\d{2}:\d{2},\d{3}/g, m => m.replace(',', '.'))
    .replace(/\d{2}:\d{2},\d{3}/g, m => '00:' + m.replace(',', '.'));
  return 'WEBVTT\n\n' + out;
}

function setVideoPip(on) {
  const stage = document.getElementById('videoStage');
  if (!stage) return;
  stage.classList.toggle('pip-mode', !!on);
  document.body.classList.toggle('video-pip-active', !!on);
  const btn = document.getElementById('videoPipBtn');
  if (btn) btn.textContent = on ? '退出小窗' : '画中画';
}

async function loadVideoSubtitle() {
  const el = document.getElementById('mediaEl');
  const inp = document.getElementById('videoSubPath');
  if (!el || !inp) return;
  const path = (inp.value || '').trim();
  if (!path) { toast('请输入字幕文件路径（.srt / .vtt）'); return; }
  try {
    const res = await fetch('/api/fs/raw?path=' + encodeURIComponent(path));
    if (!res.ok) throw new Error('HTTP ' + res.status);
    let text = await res.text();
    const isVtt = /\.vtt$/i.test(path) && /^WEBVTT/i.test(text.replace(/^\uFEFF/, ''));
    const vtt = isVtt ? text.replace(/^\uFEFF/, '') : srtToVtt(text);
    if (VIDEO_SUB_URL) { try { URL.revokeObjectURL(VIDEO_SUB_URL); } catch (e) {} }
    VIDEO_SUB_URL = URL.createObjectURL(new Blob([vtt], { type: 'text/vtt' }));
    el.querySelectorAll('track[data-nova-sub]').forEach(t => t.remove());
    const tr = document.createElement('track');
    tr.kind = 'subtitles'; tr.label = '字幕'; tr.srclang = 'zh'; tr.default = true;
    tr.dataset.novaSub = '1';
    tr.src = VIDEO_SUB_URL;
    el.appendChild(tr);
    const enable = () => { try { tr.track.mode = 'showing'; } catch (e) {} };
    tr.addEventListener('load', enable);
    setTimeout(enable, 200);
    const subBtn = document.getElementById('videoSubOff');
    if (subBtn) subBtn.disabled = false;
    toast('字幕已加载：' + path.split('/').pop());
  } catch (e) {
    toast('字幕加载失败：' + String(e && e.message || e));
  }
}

function clearVideoSubtitle() {
  const el = document.getElementById('mediaEl');
  if (!el) return;
  el.querySelectorAll('track[data-nova-sub]').forEach(t => { try { t.track.mode = 'disabled'; } catch (e) {} t.remove(); });
  if (VIDEO_SUB_URL) { try { URL.revokeObjectURL(VIDEO_SUB_URL); } catch (e) {} VIDEO_SUB_URL = ''; }
  const b = document.getElementById('videoSubOff'); if (b) b.disabled = true;
  toast('字幕已关闭');
}

function syncVideoState(el, items, idx) {
  if (!el) return;
  const it = items[idx];
  VIDEO_STATE.current = it || null;
  VIDEO_STATE.playing = !el.paused && !el.ended;
  VIDEO_STATE.index = idx;
  VIDEO_STATE.items = items;
  VIDEO_STATE.progress = (isFinite(el.duration) && el.duration > 0) ? el.currentTime / el.duration : 0;
  updateIsland();
}

async function openVideoPlayer(initialPath = '') {
  openPanel('视频', '');
  $('#panelBody').innerHTML = `
    <div class="media-player is-video">
      <div class="video-stage" id="videoStage">
        <video id="mediaEl" controls controlslist="nofullscreen" playsinline webkit-playsinline preload="metadata"></video>
        <button class="video-fs-btn" id="videoFsBtn" title="全屏">全屏</button>
      </div>
      <div class="video-tools">
        <span class="vt-label">倍速</span>
        <select id="videoSpeed" title="播放倍速">
          <option value="0.5">0.5×</option><option value="0.75">0.75×</option><option value="1" selected>1.0×</option>
          <option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="2">2.0×</option>
        </select>
        <button class="mini" id="videoPipBtn" title="画中画小窗播放">画中画</button>
        <input id="videoSubPath" placeholder="字幕路径 .srt / .vtt">
        <button class="mini" id="videoSubLoad">加载字幕</button>
        <button class="mini" id="videoSubOff" disabled>关闭字幕</button>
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
  if (!document.getElementById('mediaEl')) return;
  const box = document.getElementById('playlist');
  const count = document.getElementById('mediaCount');
  if (count) count.textContent = items.length + ' 项';
  if (!items.length) {
    box.innerHTML = '<div class="media-empty">暂无视频。把文件放进 /home/nova/Videos 后重新打开。</div>';
    VIDEO_STATE.current = null; updateIsland();
    return;
  }
  box.innerHTML = items.map((it, i) => `
    <button class="track" data-i="${i}">
      <span class="track-ico">▶</span>
      <span class="track-meta"><b>${escapeHtml(it.name)}</b><em>${fmtSize(it.size)}</em></span>
    </button>`).join('');
  const el = document.getElementById('mediaEl');
  VIDEO_CTL.el = el;
  VIDEO_CTL.toggle = () => { if (!el) return; if (el.paused) el.play().catch(() => {}); else el.pause(); };
  VIDEO_CTL.next = (delta) => { if (VIDEO_STATE.items.length) play((VIDEO_STATE.index + delta + VIDEO_STATE.items.length) % VIDEO_STATE.items.length); };
  const play = (i) => {
    const it = items[i];
    if (!it || !el) return;
    el.src = '/api/fs/raw?path=' + encodeURIComponent(it.path);
    el.playbackRate = Number((document.getElementById('videoSpeed') || {}).value) || 1;
    el.play().catch(() => {});
    document.getElementById('nowName').textContent = it.name;
    document.getElementById('nowSub').textContent = it.path.replace(/\/[^/]+$/, '');
    $$('.track').forEach(x => x.classList.toggle('sel', Number(x.dataset.i) === i));
    setVideoFullscreen(false);
    syncVideoState(el, items, i);
  };
  const onState = () => syncVideoState(el, items, VIDEO_STATE.index);
  ['play', 'pause', 'timeupdate', 'loadedmetadata', 'ended', 'seeked'].forEach(ev => el.addEventListener(ev, onState));
  el.addEventListener('ended', () => {
    if (items.length > 1) play((VIDEO_STATE.index + 1) % items.length);
    else { VIDEO_STATE.playing = false; updateIsland(); }
  });
  box.querySelectorAll('.track').forEach(t => t.addEventListener('click', () => play(Number(t.dataset.i))));
  document.getElementById('videoFsBtn').addEventListener('click', toggleVideoFullscreen);
  document.getElementById('videoSpeed').addEventListener('change', e => { if (el) el.playbackRate = Number(e.target.value) || 1; toast('播放速度：' + e.target.value + '×'); });
  document.getElementById('videoPipBtn').addEventListener('click', () => {
    const stage = document.getElementById('videoStage');
    setVideoPip(!(stage && stage.classList.contains('pip-mode')));
  });
  document.getElementById('videoSubLoad').addEventListener('click', loadVideoSubtitle);
  document.getElementById('videoSubOff').addEventListener('click', clearVideoSubtitle);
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

/* ---------------- 灵动岛（v4.43：丝滑变形 · 快捷面板 · 通知 · 统一媒体控制） ---------------- */
const ISLAND_STATE = {
  mode: '', title: '', mediaKind: '', playing: false,
  notice: null, noticeTimer: 0, hubOpen: false, hubTimer: 0,
  seeking: false, seekPreview: null, popTimer: 0, swapTimer: 0,
};
const ISLAND_WEEK = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

function islandEaseMs() {
  return (typeof SET_PREFS !== 'undefined' && SET_PREFS.animIsland === false) ? 0 : 480;
}

function islandHubClockText() {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return { time: hh + ':' + mm, date: (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + ISLAND_WEEK[d.getDay()] };
}

function updateIslandHubInfo() {
  const timeEl = document.getElementById('islandHubTime');
  const metaEl = document.getElementById('islandHubMeta');
  if (!timeEl && !metaEl) return;
  const c = islandHubClockText();
  if (timeEl) timeEl.textContent = c.time;
  if (metaEl) {
    const battEl = document.getElementById('tbBatt');
    const batt = battEl && battEl.textContent ? battEl.textContent.trim() : '';
    const battOk = batt && /\d/.test(batt) && !/^[·.\-\s]+$/.test(batt);
    metaEl.textContent = c.date + (battOk ? ' · ' + batt : '');
    metaEl.title = metaEl.textContent;
  }
}

function closeIslandHub(silent) {
  if (!ISLAND_STATE.hubOpen) return;
  ISLAND_STATE.hubOpen = false;
  clearTimeout(ISLAND_STATE.hubTimer);
  ISLAND_STATE.hubTimer = 0;
  if (!silent) updateIsland();
}

function scheduleIslandHubClose(ms) {
  clearTimeout(ISLAND_STATE.hubTimer);
  if (!ISLAND_STATE.hubOpen) return;
  ISLAND_STATE.hubTimer = setTimeout(() => {
    if (ISLAND_STATE.hubOpen && !ISLAND_STATE.seeking) {
      ISLAND_STATE.hubOpen = false;
      updateIsland();
    }
  }, (typeof ms === 'number' && ms > 0) ? ms : 7000);
}

function openIslandHub() {
  ISLAND_STATE.notice = null;
  clearTimeout(ISLAND_STATE.noticeTimer);
  ISLAND_STATE.hubOpen = true;
  updateIslandHubInfo();
  scheduleIslandHubClose(7000);
  updateIsland();
}

function islandToneFor(text) {
  const t = String(text || '');
  if (/失败|错误|无法|不能|不可|请先|请填|请输入|请输入|警告|无响应|不支持|离线|未检测|不可用|异常/.test(t)) return 'warn';
  if (/已|完成|成功|就绪|保存|启动|加入|切换|调整|创建|生成|安装|打开/.test(t)) return 'ok';
  return 'info';
}

function inferNotifApp(text) {
  const t = String(text || '');
  if (/Wine|Windows|前缀|exe/i.test(t)) return 'Wine 兼容层';
  if (/应用市场|安装|卸载|应用中心|更新索引/.test(t)) return '应用中心';
  if (/互传|传输/.test(t)) return '文件互传';
  if (/保密箱|加密|提取/.test(t)) return '保密箱';
  if (/WLAN|Wi-Fi|WiFi|有线网络|网络连接|蓝牙|热点/.test(t)) return '网络';
  if (/壁纸|色系|深色|亮色|背景|桌面/.test(t)) return '桌面与壁纸';
  if (/锁屏|指纹|人脸|密码|账户|登录/.test(t)) return '账户与安全';
  if (/AI|模型|对话/.test(t)) return 'AI 助手';
  if (/文件|文件夹|路径/.test(t)) return '文件管理';
  if (/音量|静音|音频|亮度/.test(t)) return '声音与显示';
  if (/电源|休眠|热启动|重启|关机/.test(t)) return '电源';
  return '系统通知';
}
let _lastSysNotifKey = '', _lastSysNotifAt = 0;
function pushSystemNotify(app, title, sub, tone) {
  const text = String(sub == null ? '' : sub).trim();
  if (!text) return;
  if (typeof SET_PREFS !== 'undefined' && SET_PREFS.notify === false) return;
  const src = String(app || '系统通知').slice(0, 28);
  const now = Date.now();
  const key = src + '|' + text;
  if (key === _lastSysNotifKey && now - _lastSysNotifAt < 1100) return;
  _lastSysNotifKey = key; _lastSysNotifAt = now;
  try {
    fetch('/api/extras/notifications', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action: 'add', app: src, title: title || '系统通知', sub: text, tone: tone || 'info' })
    }).catch(() => {});
  } catch (e) {}
}

function islandNotify(msg, opts) {
  const text = String(msg == null ? '' : msg).trim();
  if (!text) return;
  const o = opts || {};
  const tone = o.tone || islandToneFor(text);
  const title = o.title || (tone === 'warn' ? '请注意' : tone === 'ok' ? '操作完成' : '系统通知');
  if (o.history !== false) pushSystemNotify(o.app || inferNotifApp(text), title, text, tone);
  if (IS_EMBED) return;
  if (!document.getElementById('dynamicIsland')) return;
  const glyph = tone === 'warn' ? '!' : tone === 'ok' ? '✓' : 'i';
  ISLAND_STATE.notice = { title, sub: text, tone, glyph };
  if (ISLAND_STATE.hubOpen) {
    ISLAND_STATE.hubOpen = false;
    clearTimeout(ISLAND_STATE.hubTimer);
  }
  clearTimeout(ISLAND_STATE.noticeTimer);
  const ms = (typeof o.duration === 'number' && o.duration > 0) ? o.duration
    : Math.max(2400, Math.min(4600, 1600 + text.length * 55));
  ISLAND_STATE.noticeTimer = setTimeout(() => {
    ISLAND_STATE.notice = null;
    updateIsland();
  }, ms);
  updateIsland();
}

function dismissIslandNotice() {
  if (!ISLAND_STATE.notice) return;
  clearTimeout(ISLAND_STATE.noticeTimer);
  ISLAND_STATE.noticeTimer = 0;
  ISLAND_STATE.notice = null;
  updateIsland();
}

function islandProgressOf(el) {
  if (!el || !isFinite(el.duration) || el.duration <= 0) return 0;
  return Math.max(0, Math.min(1, (Number(el.currentTime) || 0) / el.duration));
}

function islandVideoInfo(panelOpen, panelTitle) {
  const v = VIDEO_CTL && VIDEO_CTL.el;
  if (!panelOpen || panelTitle !== '视频') return null;
  if (!v || !VIDEO_STATE.current || !document.body.contains(v)) return null;
  if (document.body.classList.contains('video-fs-active')) return null;
  return v;
}

function collectIslandMedia(panelOpen, panelTitle) {
  const v = islandVideoInfo(panelOpen, panelTitle);
  if (v) {
    return {
      kind: 'video', el: v, name: VIDEO_STATE.current.name || '视频',
      playing: !v.paused && !v.ended, progress: islandProgressOf(v),
      index: Number(VIDEO_STATE.index) || 0, total: (VIDEO_STATE.items || []).length,
    };
  }
  const audio = MUSIC.audio;
  if (MUSIC.current && MUSIC.active && audio) {
    return {
      kind: 'music', el: audio, name: MUSIC.current.name || '音乐',
      playing: !audio.paused && !audio.ended, progress: islandProgressOf(audio),
      index: MUSIC.index, total: MUSIC.items ? MUSIC.items.length : 0,
    };
  }
  return null;
}

function updateIslandCopy(titleText, subText, animate) {
  const title = document.getElementById('islandTitle');
  const sub = document.getElementById('islandSub');
  const copy = title && title.parentElement;
  let changed = false;
  if (title && title.textContent !== titleText) { title.textContent = titleText; changed = true; }
  if (sub && sub.textContent !== subText) { sub.textContent = subText; changed = true; }
  if (animate && changed && copy) {
    copy.classList.remove('swap-in');
    void copy.offsetWidth;
    copy.classList.add('swap-in');
    clearTimeout(ISLAND_STATE.swapTimer);
    ISLAND_STATE.swapTimer = setTimeout(() => copy.classList.remove('swap-in'), 340);
  }
}

function updateIsland() {
  const el = document.getElementById('dynamicIsland');
  if (IS_EMBED) {
    const a = MUSIC.audio;
    const pEl = document.getElementById('panel');
    let media = null;
    if (MUSIC.current) {
      media = {
        kind: 'music',
        name: MUSIC.current.name,
        path: MUSIC.current.path,
        playing: !!(a && !a.paused && !a.ended),
        progress: (a && isFinite(a.duration) && a.duration > 0) ? (a.currentTime / a.duration) : 0,
        currentTime: (a && isFinite(a.currentTime)) ? a.currentTime : 0,
        duration: (a && isFinite(a.duration) && a.duration > 0) ? a.duration : 0,
        index: Number(MUSIC.index) || 0,
        total: (MUSIC.items || []).length,
      };
    } else if (VIDEO_STATE.current) {
      const v = VIDEO_CTL.el;
      media = {
        kind: 'video',
        name: VIDEO_STATE.current.name,
        path: VIDEO_STATE.current.path,
        playing: !!(v && !v.paused && !v.ended),
        progress: (v && isFinite(v.duration) && v.duration > 0) ? (v.currentTime / v.duration) : 0,
        currentTime: (v && isFinite(v.currentTime)) ? v.currentTime : 0,
        duration: (v && isFinite(v.duration) && v.duration > 0) ? v.duration : 0,
        index: Number(VIDEO_STATE.index) || 0,
        total: (VIDEO_STATE.items || []).length,
      };
    }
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
      music: media,
      video: EMBED_APP === 'video',
      panelOpen: !!(pEl && pEl.classList.contains('open')),
    });
    return;
  }
  if (!el) return;
  const panel = document.getElementById('panel');
  const panelOpen = !!(panel && panel.classList.contains('open'));
  const panelTitle = ((document.getElementById('panelTitle') || {}).textContent || '').trim();
  const bar = document.getElementById('islandProgress');
  const badge = document.getElementById('islandBadge');
  const aiPanelOpen = panelOpen && panelTitle === 'AI 助手';
  const aiLoading = !!(AI_LOAD.active && !aiModelReady);
  const aiEyes = !aiLoading && !!aiModelReady && !!(aiUsing || aiPanelOpen);
  const media = collectIslandMedia(panelOpen, panelTitle);
  let mode = 'collapsed';
  let cls = 'island collapsed';
  let titleText = 'ploxOS';
  let subText = '';
  let mediaKind = '';
  let playing = false;

  if (aiLoading) {
    mode = 'ai-loading';
    cls = 'island ai expanded loading';
    titleText = 'AI 助手';
    const pct = Math.max(0, Math.min(100, Number(AI_LOAD.progress) || 0));
    subText = (AI_LOAD.stage || '加载本地模型') + ' · ' + Math.round(pct) + '%';
    if (bar) bar.style.width = Math.max(2, pct) + '%';
  } else if (ISLAND_STATE.notice) {
    const n = ISLAND_STATE.notice;
    mode = 'notice';
    cls = 'island notice expanded tone-' + n.tone;
    titleText = n.title;
    subText = n.sub;
    if (badge) badge.textContent = n.glyph;
    if (bar) bar.style.width = '0%';
  } else if (aiEyes && aiUsing) {
    mode = 'ai-thinking';
    cls = 'island ai expanded using eyes thinking';
    titleText = 'AI 助手';
    subText = '思考中…';
    if (bar) bar.style.width = '0%';
  } else if (aiEyes) {
    mode = 'ai';
    cls = 'island ai expanded using eyes' + (aiPanelOpen ? ' appmode' : '');
    titleText = 'AI 助手';
    subText = aiPanelOpen ? '本地模型已就绪 · 点击收起' : '本地模型已就绪 · 点击打开';
    if (bar) bar.style.width = '0%';
  } else if (media) {
    mode = 'media';
    mediaKind = media.kind;
    playing = media.playing;
    cls = 'island media expanded ' + media.kind + (playing ? ' playing' : ' paused');
    titleText = media.name;
    if (media.kind === 'video') {
      subText = playing ? '视频播放中 · 拖动进度可跳转' : '视频已暂停 · 点击打开';
    } else {
      subText = playing
        ? ('正在播放' + (media.total > 1 ? ' · ' + (Math.max(0, Number(media.index) || 0) + 1) + '/' + media.total : ''))
        : '已暂停 · 点击恢复播放';
    }
    const play = document.getElementById('islandPlay');
    if (play) play.textContent = playing ? '❚❚' : '▶';
    if (bar && !ISLAND_STATE.seeking) bar.style.width = (media.progress * 100) + '%';
  } else if (ISLAND_STATE.hubOpen) {
    mode = 'hub';
    cls = 'island hub expanded';
    titleText = 'ploxOS';
    subText = '快捷控制 · 点击收起';
    updateIslandHubInfo();
    if (bar) bar.style.width = '0%';
  } else if (panelOpen) {
    mode = 'app';
    cls = 'island appmode expanded';
    titleText = panelTitle || 'ploxOS';
    subText = '正在使用 · 点击收起';
    if (bar) bar.style.width = '0%';
  }

  const changed = (mode !== ISLAND_STATE.mode) || (titleText !== ISLAND_STATE.title);
  if (el.className !== cls) el.className = cls;
  const hub = document.getElementById('islandHub');
  if (hub) hub.setAttribute('aria-hidden', ISLAND_STATE.hubOpen ? 'false' : 'true');
  updateIslandCopy(titleText, subText, changed);
  if (changed) {
    const popMs = islandEaseMs();
    if (popMs > 0) {
      el.classList.remove('island-pop');
      void el.offsetWidth;
      el.classList.add('island-pop');
      clearTimeout(ISLAND_STATE.popTimer);
      ISLAND_STATE.popTimer = setTimeout(() => el.classList.remove('island-pop'), popMs + 20);
    }
  }
  ISLAND_STATE.mode = mode;
  ISLAND_STATE.title = titleText;
  ISLAND_STATE.mediaKind = mediaKind;
  ISLAND_STATE.playing = playing;
}

function islandMediaTarget() {
  if (ISLAND_STATE.mediaKind === 'video') {
    return (VIDEO_CTL && VIDEO_CTL.el && document.body.contains(VIDEO_CTL.el)) ? VIDEO_CTL.el : null;
  }
  if (ISLAND_STATE.mediaKind === 'music') return MUSIC.audio || musicAudio();
  return null;
}

function islandMediaControl(kind) {
  const isVideo = ISLAND_STATE.mediaKind === 'video';
  if (kind === 'toggle') {
    if (isVideo) {
      if (VIDEO_CTL && typeof VIDEO_CTL.toggle === 'function') VIDEO_CTL.toggle();
      else islandMediaTarget() && (islandMediaTarget().paused ? islandMediaTarget().play() : islandMediaTarget().pause());
    } else {
      toggleMusic();
    }
  } else if (kind === 'prev' || kind === 'next') {
    const delta = kind === 'prev' ? -1 : 1;
    if (isVideo) {
      if (VIDEO_CTL && typeof VIDEO_CTL.next === 'function') VIDEO_CTL.next(delta);
    } else {
      musicNext(delta);
    }
  }
  setTimeout(updateIsland, 60);
}

function onIslandMainClick() {
  const mode = ISLAND_STATE.mode;
  const panelOpen = !!(document.getElementById('panel') && document.getElementById('panel').classList.contains('open'));
  const panelTitle = ((document.getElementById('panelTitle') || {}).textContent || '').trim();
  if (mode === 'notice') { dismissIslandNotice(); return; }
  if (mode === 'hub') { closeIslandHub(); return; }
  if (mode === 'ai-loading' || mode === 'ai-thinking' || mode === 'ai') {
    if (panelOpen && panelTitle === 'AI 助手') closePanel();
    else openApp('assistant');
    return;
  }
  if (mode === 'media') {
    if (ISLAND_STATE.mediaKind === 'video') {
      if (panelOpen && panelTitle === '视频') toggleVideoFullscreen();
      else openVideoPlayer(VIDEO_STATE.current ? VIDEO_STATE.current.path : '');
    } else {
      if (panelOpen && panelTitle === '音乐') closePanel();
      else openMusicPlayer(MUSIC.current ? MUSIC.current.path : '');
    }
    return;
  }
  if (mode === 'app' && panelOpen) { closePanel(); return; }
  openIslandHub();
}

(function initIsland() {
  const el = document.getElementById('dynamicIsland');
  const hub = document.getElementById('islandHub');
  if (hub) hydrate(hub);
  const main = document.getElementById('islandMain');
  if (main) main.addEventListener('click', e => { e.stopPropagation(); onIslandMainClick(); });
  const play = document.getElementById('islandPlay');
  if (play) play.addEventListener('click', e => { e.stopPropagation(); islandMediaControl('toggle'); });
  const prev = document.getElementById('islandPrev');
  if (prev) prev.addEventListener('click', e => { e.stopPropagation(); islandMediaControl('prev'); });
  const next = document.getElementById('islandNext');
  if (next) next.addEventListener('click', e => { e.stopPropagation(); islandMediaControl('next'); });
  if (hub) $$('.island-hub-act', hub).forEach(btn => btn.addEventListener('click', e => {
    e.stopPropagation();
    const act = btn.dataset.islandAct || '';
    closeIslandHub(true);
    if (act === 'ai') openApp('assistant');
    else if (act === 'music') openMusicPlayer(MUSIC.current ? MUSIC.current.path : '');
    else if (act === 'ctl') openControl(8000);
    else if (act === 'lock') lockScreen();
  }));
  const track = document.getElementById('islandProgressTrack');
  if (track) {
    let activePointer = null;
    const applySeek = clientX => {
      const a = islandMediaTarget();
      if (!a || !isFinite(a.duration) || a.duration <= 0 || ISLAND_STATE.mediaKind === 'video' && !document.body.contains(a)) return;
      const r = track.getBoundingClientRect();
      const p = Math.max(0, Math.min(1, (clientX - r.left) / Math.max(1, r.width)));
      ISLAND_STATE.seekPreview = p;
      const bar = document.getElementById('islandProgress');
      if (bar) bar.style.width = (p * 100) + '%';
    };
    track.addEventListener('pointerdown', e => {
      if (ISLAND_STATE.mode !== 'media') return;
      const a = islandMediaTarget();
      if (!a || !isFinite(a.duration) || a.duration <= 0) return;
      activePointer = e.pointerId;
      ISLAND_STATE.seeking = true;
      try { track.setPointerCapture(e.pointerId); } catch (err) {}
      applySeek(e.clientX);
      e.preventDefault();
      e.stopPropagation();
    });
    track.addEventListener('pointermove', e => {
      if (ISLAND_STATE.seeking && (activePointer == null || e.pointerId === activePointer)) applySeek(e.clientX);
    });
    const endSeek = e => {
      if (!ISLAND_STATE.seeking) return;
      if (activePointer != null && e && e.pointerId != null && e.pointerId !== activePointer) return;
      ISLAND_STATE.seeking = false;
      activePointer = null;
      const a = islandMediaTarget();
      const p = ISLAND_STATE.seekPreview;
      if (a && p != null && isFinite(a.duration) && a.duration > 0) {
        try { a.currentTime = p * a.duration; } catch (err) {}
      }
      ISLAND_STATE.seekPreview = null;
      updateIsland();
    };
    track.addEventListener('pointerup', endSeek);
    track.addEventListener('pointercancel', endSeek);
    track.addEventListener('click', e => e.stopPropagation());
  }
  if (el) {
    el.addEventListener('pointerenter', () => {
      if (ISLAND_STATE.hubOpen) scheduleIslandHubClose(7000);
    });
    el.addEventListener('pointermove', () => {
      if (ISLAND_STATE.hubOpen) scheduleIslandHubClose(7000);
    });
    el.addEventListener('pointerleave', () => {
      if (ISLAND_STATE.hubOpen) scheduleIslandHubClose(1000);
    });
    el.addEventListener('wheel', e => e.stopPropagation(), { passive: true });
  }
  document.addEventListener('pointerdown', e => {
    if (!ISLAND_STATE.hubOpen) return;
    if (e.target && e.target.closest && e.target.closest('#dynamicIsland')) return;
    closeIslandHub();
  }, true);
  setInterval(() => {
    if (ISLAND_STATE.hubOpen && !document.hidden) updateIslandHubInfo();
  }, 1000);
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
      <div><h3>ploxOS v4.67 · Mira</h3><p>基于 Debian GNU/Linux 12 · x86_64 · Live / 安装版</p></div>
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
  const cur = document.documentElement.dataset.theme || state.theme;
  state.theme = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = state.theme;
  const ts = $('#themeState'); if (ts) ts.textContent = state.theme === 'dark' ? '开启' : '关闭';
  const tt = $('#tileTheme'); if (tt) tt.classList.toggle('on', state.theme === 'dark');
  const sw = $('#swTheme'); if (sw) sw.classList.toggle('on', state.theme === 'dark');
  if (IS_EMBED) embedPost({ type: 'theme', theme: state.theme });
}

async function power(action) {
  const labels = { reboot: '重启', poweroff: '关机', hibernate: '休眠', suspend: '睡眠', hotstart: '热启动' };
  const label = labels[action] || action;
  if (action === 'reboot' || action === 'poweroff') {
    if (!confirm(`确认${label}？`)) return;
  }
  if (action === 'hibernate' || action === 'suspend') {
    closeControl();
    if (typeof lockScreen === 'function' && !AUTH.locked) {
      try { await lockScreen(false); } catch (e) {}
    }
    toast(`正在准备${label}…`);
    // 给锁屏界面一点时间完成绘制
    await new Promise(r => setTimeout(r, 420));
    const r = await api('/api/power', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action }) }).catch(() => null);
    if (r && r.ok) {
      toast(r.message || `已发送${label}命令（${r.via || 'systemd'}）`);
      const delay = r.mode === 'soft' ? 320 : 1500;
      setTimeout(() => { try { authScreenOff(true); } catch (e) {} }, delay);
    } else {
      const err = (r && r.error) || '命令未执行，请稍后重试';
      toast(`${label}失败：${err}`);
      console.warn('power failed', r);
    }
    return;
  }
  if (action === 'hotstart') {
    closeControl();
    toast('正在热启动桌面，已打开窗口会保留…');
    const r = await api('/api/power', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ action }) }).catch(() => null);
    if (r && r.ok) toast('热启动已开始，桌面稍后自动恢复…');
    else toast(`热启动失败：${(r && r.error) || '请稍后重试'}`);
    return;
  }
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
  try { islandNotify(msg); } catch (e) {}
}

/* ---------------- events ---------------- */
document.addEventListener('click', e => {
  const open = e.target.closest('[data-open]');
  if (open) { openApp(open.dataset.open); return; }
});

$('#btnBack').addEventListener('click', closeApp);
$('#btnAssistant').addEventListener('click', () => openApp('assistant'));
$('#btnPanic')?.addEventListener('click', panicAll);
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
let _ctlMediaTimer = null;
function updateControlMedia() {
  const el = document.getElementById('ctlMedia');
  if (!el) return;
  const m = typeof window.ploxMedia === 'function' ? window.ploxMedia() : null;
  const name = document.getElementById('ctlMediaName');
  const state = document.getElementById('ctlMediaState');
  const bar = document.getElementById('ctlMediaBar');
  const btn = document.getElementById('ctlToggle');
  const ico = el.querySelector('.ctl-media-ico');
  if (!m || !m.current) {
    el.classList.add('off');
    if (name) name.textContent = '暂无媒体播放';
    if (state) state.textContent = '后台播放的音乐或视频会显示在这里';
    if (bar) bar.style.width = '0%';
    if (btn) btn.textContent = '▶';
    if (ico) ico.textContent = '♪';
    return;
  }
  el.classList.remove('off');
  if (name) name.textContent = m.name || (m.kind === 'video' ? '视频播放' : '音乐播放');
  if (state) state.textContent = (m.kind === 'video' ? '视频 · ' : '音乐 · ') + (m.playing ? '正在播放' : '已暂停');
  if (bar) bar.style.width = Math.round(Math.max(0, Math.min(1, Number(m.progress) || 0)) * 100) + '%';
  if (btn) btn.textContent = m.playing ? '❚❚' : '▶';
  if (ico) ico.textContent = m.kind === 'video' ? '▶' : '♪';
}
const _ctlBtn = document.getElementById('btnControl');
let _ctlCloseTimer = null, _ctlOpenTimer = null, _ctlInteracting = false, _ctlPinned = false, _ctlLastMove = 0, _ctlSuppressUntil = 0, _ctlHoverBlocked = false, _ctlHoverForce = false, _ctlLastExternalHover = -1e9;
let CTL_BT = { available: false, powered: false };
const CTL_TTL = 10000;

function _ctlIsOpen() { return !!(_ctl && _ctl.classList.contains('open')); }
function _ctlArm(ms = CTL_TTL) {
  clearTimeout(_ctlTimer);
  _ctlTimer = setTimeout(() => {
    if (_ctlIsOpen() && !_ctlInteracting) { _ctlHoverBlocked = true; closeControl(); }
  }, ms);
}
function _ctlScheduleClose(ms = 520) {
  clearTimeout(_ctlCloseTimer);
  _ctlCloseTimer = setTimeout(() => {
    if (_ctlIsOpen() && !_ctlPinned && !_ctlInteracting) closeControl();
  }, ms);
}
async function refreshBtTile() {
  const tile = document.getElementById('tileBt');
  const st = document.getElementById('btState');
  if (!tile || !st) return;
  const d = await api('/api/extras/bluetooth').catch(() => null);
  if (!d || !d.ok) { st.textContent = '不可用'; return; }
  CTL_BT = { available: !!d.available, powered: !!d.powered };
  tile.classList.toggle('on', !!d.powered);
  st.textContent = d.available ? (d.powered ? '已开启' : '已关闭') : '未检测到适配器';
}
function closeControl() {
  if (_ctl) { _ctl.classList.remove('open'); _ctl.setAttribute('aria-hidden', 'true'); _ctl.style.cssText = ''; }
  if (_ctlBtn) { _ctlBtn.classList.remove('open'); _ctlBtn.setAttribute('aria-expanded', 'false'); }
  clearTimeout(_ctlTimer); _ctlTimer = null;
  clearTimeout(_ctlCloseTimer); _ctlCloseTimer = null;
  clearTimeout(_ctlOpenTimer); _ctlOpenTimer = null;
  if (_ctlMediaTimer) { clearInterval(_ctlMediaTimer); _ctlMediaTimer = null; }
  _ctlPinned = false; _ctlInteracting = false;
}
function openControl(autoHide = CTL_TTL, opts = {}) {
  if (!_ctl) return;
  const wasOpen = _ctlIsOpen();
  if (opts.pinned) _ctlPinned = true;
  if (!wasOpen) {
    // 显式按视口定位：规避 WebKitGTK 下 fixed+right 在 #stage 内定位偏移/出屏的问题
    const vw = Math.max(320, window.innerWidth || document.documentElement.clientWidth || 1920);
    const cw = Math.min(396, Math.max(280, vw - 28));
    const ctlTop = vw <= 0 ? 46 : 46;
    _ctl.style.cssText = 'position:fixed;right:auto;left:' + Math.round(vw - cw - 16) + 'px;top:' + ctlTop +
      'px;bottom:auto;width:' + Math.round(cw) + 'px;max-width:calc(100vw - 28px);max-height:calc(100vh - 62px);' +
      'z-index:9999;display:flex;flex-direction:column;visibility:visible;opacity:1;transform:none;pointer-events:auto;';
    _ctl.classList.add('open');
    _ctl.setAttribute('aria-hidden', 'false');
    if (_ctlBtn) { _ctlBtn.classList.add('open'); _ctlBtn.setAttribute('aria-expanded', 'true'); }
    loadAudio(false);
    refreshUsbBadge();
    refreshBtTile();
    updateControlMedia();
    if (_ctlMediaTimer) clearInterval(_ctlMediaTimer);
    _ctlMediaTimer = setInterval(updateControlMedia, 800);
  }
  _ctlArm((typeof autoHide === 'number' && autoHide > 0) ? autoHide : CTL_TTL);
}
if (_ctl) {
  _ctl.addEventListener('pointerenter', () => {
    clearTimeout(_ctlCloseTimer); _ctlCloseTimer = null;
    if (_ctlIsOpen()) _ctlArm(CTL_TTL);
  });
  _ctl.addEventListener('pointerleave', () => {
    if (!_ctlIsOpen()) return;
    if (!_ctlPinned) _ctlScheduleClose(520);
  });
  _ctl.addEventListener('pointermove', () => {
    if (!_ctlIsOpen() || _ctlInteracting) return;
    const now = Date.now();
    if (now - _ctlLastMove > 700) { _ctlLastMove = now; _ctlArm(CTL_TTL); }
  });
  _ctl.addEventListener('pointerdown', () => {
    if (_ctlIsOpen()) { _ctlInteracting = true; clearTimeout(_ctlTimer); _ctlTimer = null; }
  });
}
window.addEventListener('pointerup', () => {
  if (_ctlInteracting) {
    _ctlInteracting = false;
    if (_ctlIsOpen()) _ctlArm(CTL_TTL);
  }
}, true);
if (_ctlBtn) {
  _ctlBtn.setAttribute('title', '控制中心（鼠标悬停展开）');
  _ctlBtn.addEventListener('click', e => {
    e.preventDefault(); e.stopPropagation();
    clearTimeout(_ctlOpenTimer); _ctlOpenTimer = null;
    if (_ctlIsOpen() && _ctlPinned) { _ctlSuppressUntil = Date.now() + 800; closeControl(); return; }
    openControl(12000, { pinned: true });
  });
}
/* 悬停展开：WebKitGTK 下 mousemove 事件在 VNC/无焦点时不一定派发，
   改为每 120ms 轮询原生 :hover 命中状态，稳定可靠，同时不依赖 pointerenter/leave */
function _ctlHoverUpdate(overBtn, overCtl) {
  if (overBtn || overCtl) {
    if (overBtn && Date.now() < _ctlSuppressUntil) return;
    if (overBtn && _ctlHoverBlocked) return;
    clearTimeout(_ctlCloseTimer); _ctlCloseTimer = null;
    if (!_ctlIsOpen()) {
      if (!_ctlOpenTimer) {
        _ctlOpenTimer = setTimeout(() => {
          _ctlOpenTimer = null;
          if (_ctlIsOpen() || _ctlHoverBlocked || Date.now() < _ctlSuppressUntil) return;
          if (_ctlHoverForce || (function(){ try { return _ctlBtn.matches(':hover'); } catch (e) { return false; } })()) {
            openControl(CTL_TTL, { pinned: false });
          }
        }, 150);
      }
    } else if (!overCtl && !_ctlInteracting) {
      clearTimeout(_ctlCloseTimer); _ctlCloseTimer = null;
    }
  } else {
    _ctlHoverBlocked = false;
    _ctlHoverForce = false;
    if (_ctlOpenTimer) { clearTimeout(_ctlOpenTimer); _ctlOpenTimer = null; }
    if (_ctlIsOpen() && !_ctlPinned && !_ctlInteracting && !_ctlCloseTimer) _ctlScheduleClose(520);
  }
}
function _ctlHoverPoll() {
  if (!_ctlBtn || !_ctl || Date.now() - _ctlLastExternalHover < 500) return;
  let overBtn = false, overCtl = false;
  try { overBtn = _ctlBtn.matches(':hover'); } catch (e) {}
  try { overCtl = _ctlIsOpen() && _ctl.matches(':hover'); } catch (e) {}
  _ctlHoverUpdate(overBtn, overCtl);
}
setInterval(_ctlHoverPoll, 120);
/* 由 nova-shell.py 用 X11 全局指针坐标每 150ms 调用：不依赖 WebKit 的鼠标移动事件 */
function _ctlHit(el, x, y) {
  if (!el) return false;
  try {
    const r = el.getBoundingClientRect();
    if (!r || r.width <= 0 || r.height <= 0) return false;
    return x >= r.left - 6 && x <= r.right + 6 && y >= r.top - 6 && y <= r.bottom + 6;
  } catch (e) { return false; }
}
window.ploxHoverAt = function(x, y) {
  if (!_ctlBtn || !_ctl) return;
  _ctlLastExternalHover = Date.now();
  const vw = window.innerWidth || document.documentElement.clientWidth || 1920;
  const overBtn = _ctlHit(_ctlBtn, x, y) || (x >= vw - 72 && x <= vw && y >= 0 && y <= 48);
  const overCtl = _ctlIsOpen() && _ctlHit(_ctl, x, y);
  _ctlHoverForce = overBtn || overCtl;
  _ctlHoverUpdate(overBtn, overCtl);
};
if (_ctl) {
  _ctl.addEventListener('pointerenter', () => { clearTimeout(_ctlCloseTimer); _ctlCloseTimer = null; });
  _ctl.addEventListener('pointermove', () => {
    if (!_ctlIsOpen() || _ctlInteracting) return;
    const now = Date.now();
    if (now - _ctlLastMove > 700) { _ctlLastMove = now; _ctlArm(CTL_TTL); }
  });
}
const _ctlPrev = document.getElementById('ctlPrev');
const _ctlToggle = document.getElementById('ctlToggle');
const _ctlNext = document.getElementById('ctlNext');
if (_ctlPrev) _ctlPrev.addEventListener('click', () => { if (window.ploxMediaCmd) window.ploxMediaCmd('prev'); else if (typeof musicNext === 'function') musicNext(-1); });
if (_ctlToggle) _ctlToggle.addEventListener('click', () => { if (window.ploxMediaCmd) window.ploxMediaCmd('toggle'); else if (typeof toggleMusic === 'function') toggleMusic(); setTimeout(updateControlMedia, 160); });
if (_ctlNext) _ctlNext.addEventListener('click', () => { if (window.ploxMediaCmd) window.ploxMediaCmd('next'); else if (typeof musicNext === 'function') musicNext(1); });
$('#btnCloseCtl').addEventListener('click', closeControl);
/* 点空白处 / 点桌面 / 切窗口都收回控制中心 */
document.addEventListener('pointerdown', e => {
  if (_ctlIsOpen()) {
    if (_ctl.contains(e.target) || e.target.closest('#btnControl') || e.target.closest('#tbNet')) return;
    closeControl();
  }
}, true);
window.addEventListener('blur', closeControl);
document.addEventListener('visibilitychange', () => { if (document.hidden) closeControl(); });
$('#control').querySelectorAll('[data-open]').forEach(btn => btn.addEventListener('click', () => setTimeout(closeControl, 0)));
$('#tileTheme').addEventListener('click', toggleTheme);
$('#tileLock')?.addEventListener('click', () => { closeControl(); lockScreen(false); });
$('#tileBt')?.addEventListener('click', async () => {
  const tile = document.getElementById('tileBt');
  const st = document.getElementById('btState');
  if (!CTL_BT.available) { toast('未检测到蓝牙适配器'); return; }
  const r = await api('/api/bluetooth/power', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ on: !CTL_BT.powered }) }).catch(() => null);
  if (r && r.ok) {
    await refreshBtTile();
    toast(CTL_BT.powered ? '蓝牙已开启' : '蓝牙已关闭');
  } else {
    toast('蓝牙切换失败：' + ((r && r.error) || '请检查适配器'));
  }
  if (st && !CTL_BT.available) st.textContent = '未检测到适配器';
});
$('#btnReboot').addEventListener('click', () => power('reboot'));
$('#btnHibernate')?.addEventListener('click', () => power('hibernate'));
$('#btnHotstart')?.addEventListener('click', () => power('hotstart'));
$('#btnPower').addEventListener('click', () => power('poweroff'));
$('#brightness').addEventListener('input', e => {
  const v = e.target.value;
  const pct = document.getElementById('brightPct');
  if (pct) pct.textContent = v + '%';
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
  if (el && !el.dataset.open) {
    e.preventDefault();
    launchExternal(decodeURIComponent(el.dataset.exec || ''), el.dataset.extid || '');
  }
});

/* ---------------- boot (v4.24 首帧优先 + 分帧启动) ---------------- */
// 先画出画面（壁纸 → 桌面内容 → 顶栏/灵动岛），把网络/统计/天气等非关键任务推迟到首帧之后，
// 减少冷启动阻塞；全部应用在空闲帧里补齐。
const _bootIdle = (fn, delay = 0) => setTimeout(() => {
  if (window.requestIdleCallback) window.requestIdleCallback(fn, { timeout: 600 });
  else fn();
}, delay);
window.ploxRefreshAppearance = function(d) {
  if (IS_EMBED) return;
  try { SET_PREFS = Object.assign({}, SET_PREF_DEFAULT, JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}')); } catch (e) {}
  if (d && d.scheme) SET_PREFS.scheme = d.scheme;
  if (d && typeof d.wallDim === 'number') SET_PREFS.wallDim = d.wallDim;
  applyUiPrefs();
  try { if (typeof authStartIdle === 'function') authStartIdle(); } catch (e) {}
  if (d && d.wall && typeof d.wall === 'object') {
    WALLPAPER = { has: !!d.wall.has, url: d.wall.url || '', name: d.wall.name || '', ts: d.wall.ts || 0 };
    applyWallpaper();
  } else {
    loadWallpaper();
  }
};
// v4.62：设置 iframe 通过 prefs-patch 通知后，主壳只重载偏好并重新安排空闲锁定计时器。
window.ploxReloadPrefs = function() {
  if (IS_EMBED) return;
  try { SET_PREFS = Object.assign({}, SET_PREF_DEFAULT, JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}')); } catch (e) {}
  applyUiPrefs();
  try { if (typeof authStartIdle === 'function') authStartIdle(); } catch (e) {}
};
if (!IS_EMBED) {
applyUiPrefs();
loadWallpaper();
renderHome();
tickClock();
/* 深链：?app=files 直接打开应用（便于自动化测试与从浏览器书签启动） */
try {
  const _app = new URLSearchParams(location.search).get('app');
  const _arg = new URLSearchParams(location.search).get('arg') || '';
  if (_app) setTimeout(() => {
    if (_app === 'compat') openCompat();
    else if (_app === 'net') openNetworkSettings();
    else if (_app === 'ctl') openControl();
    else if (_app === 'disks') openDisks();
    else if (_app === 'market') openMarket();
    else openApp(_app, _arg ? { arg: _arg } : undefined);
  }, 500);
} catch (e) {}
hydrate();
setInterval(tickClock, 1000);
_bootIdle(() => loadExternal().then(() => { if (EXTERNAL.length) { renderHome(); hydrate(); } }), 1600);
_bootIdle(() => refreshStats(true), 1700);
_bootIdle(() => { try { initStorageCard(); } catch (e) {} }, 1850);
setInterval(() => refreshStats(false), 15000);
_bootIdle(() => { try { initGlobalExtras(); } catch (e) {} }, 900);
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
const CARD_KEY = 'nova.widgets.v2';
const CARD_DEFAULT_W = { clock: 2 };

function cardLayout() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(CARD_KEY) || 'null'); } catch (e) { saved = null; }
  const meta = new Map((saved || []).map(x => [x.id, x]));
  const order = (saved || []).map(x => x.id).filter(id => CARDS.some(c => c.id === id));
  CARDS.forEach(c => { if (!order.includes(c.id)) order.push(c.id); });
  return order.map(id => {
    const m = meta.get(id) || {};
    return { id, on: m.on !== undefined ? !!m.on : true, w: Math.max(1, Math.min(4, Number(m.w) || CARD_DEFAULT_W[id] || 1)) };
  });
}

function saveCardLayout(layout) {
  try { localStorage.setItem(CARD_KEY, JSON.stringify(layout)); } catch (e) {}
}

let CARD_DRAG_ARMED = null;
function bindCardHandles(box) {
  if (box.dataset.cardBound) return;
  box.dataset.cardBound = '1';
  // 自由拖拽摆放（通过右上角手柄）
  box.addEventListener('pointerdown', e => {
    const h = e.target.closest('.card-drag'); if (!h) return;
    e.preventDefault();
    CARD_DRAG_ARMED = h.closest('.card').dataset.card;
    h.closest('.card').setAttribute('draggable', 'true');
  });
  box.addEventListener('dragstart', e => {
    const card = e.target.closest('.card');
    if (!card || !CARD_DRAG_ARMED || card.dataset.card !== CARD_DRAG_ARMED) { e.preventDefault(); return; }
    card.classList.add('dragging');
    try { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', card.dataset.card); } catch (err) {}
  });
  box.addEventListener('dragover', e => {
    if (!CARD_DRAG_ARMED) return;
    e.preventDefault();
    const over = e.target.closest('.card:not(.hidden)');
    if (!over || over.dataset.card === CARD_DRAG_ARMED) return;
    const r = over.getBoundingClientRect();
    const after = (e.clientX - r.left) > r.width / 2;
    const rect = over.getBoundingClientRect();
    box.querySelectorAll('.card').forEach(c => c.classList.remove('drop-before', 'drop-after'));
    over.classList.add(after ? 'drop-after' : 'drop-before');
  });
  box.addEventListener('drop', e => {
    e.preventDefault();
    const target = e.target.closest('.card:not(.hidden)');
    if (!target || !CARD_DRAG_ARMED || target.dataset.card === CARD_DRAG_ARMED) return;
    const layout = cardLayout();
    const from = layout.findIndex(x => x.id === CARD_DRAG_ARMED);
    const toEl = layout.findIndex(x => x.id === target.dataset.card);
    if (from < 0 || toEl < 0) return;
    const r = target.getBoundingClientRect();
    const after = (e.clientX - r.left) > r.width / 2;
    const item = layout.splice(from, 1)[0];
    let to = layout.findIndex(x => x.id === target.dataset.card);
    if (after) to++;
    layout.splice(to, 0, item);
    saveCardLayout(layout);
    applyCardLayout();
  });
  box.addEventListener('dragend', () => {
    box.querySelectorAll('.card').forEach(c => { c.classList.remove('dragging', 'drop-before', 'drop-after'); c.removeAttribute('draggable'); });
    CARD_DRAG_ARMED = null;
  });
  // 右下角拖动调整大小（1–4 列）
  box.addEventListener('pointerdown', e => {
    const h = e.target.closest('.card-resize'); if (!h) return;
    e.preventDefault(); e.stopPropagation();
    const card = h.closest('.card');
    const layout = cardLayout();
    const item = layout.find(x => x.id === card.dataset.card);
    if (!item) return;
    const boxW = box.clientWidth || 1;
    const colW = (boxW - 12 * 3) / 4;
    const startX = e.clientX, startW = item.w;
    try { h.setPointerCapture(e.pointerId); } catch (err) {}
    const move = ev => {
      const delta = Math.round((ev.clientX - startX) / colW);
      item.w = Math.max(1, Math.min(4, startW + delta));
      card.style.gridColumn = 'span ' + item.w;
    };
    const up = () => {
      h.removeEventListener('pointermove', move);
      h.removeEventListener('pointerup', up);
      h.removeEventListener('pointercancel', up);
      saveCardLayout(cardLayout().map(x => x.id === item.id ? Object.assign({}, x, { w: item.w }) : x));
    };
    h.addEventListener('pointermove', move);
    h.addEventListener('pointerup', up);
    h.addEventListener('pointercancel', up);
  });
}

function applyCardLayout() {
  const box = $('#widgets');
  if (!box) return;
  bindCardHandles(box);
  cardLayout().forEach(item => {
    const el = box.querySelector(`[data-card="${item.id}"]`);
    if (!el) return;
    el.classList.toggle('hidden', !item.on);
    el.style.gridColumn = 'span ' + (item.w || 1);
    if (!el.querySelector('.card-drag')) {
      const d = document.createElement('span');
      d.className = 'card-drag'; d.title = '拖动摆放小组件';
      d.innerHTML = '<i></i><i></i><i></i><i></i><i></i><i></i>';
      el.appendChild(d);
      const rz = document.createElement('span');
      rz.className = 'card-resize'; rz.title = '拖动调整宽度（1–4 列）';
      el.appendChild(rz);
    }
    box.appendChild(el);
  });
}

function openCardManager() {
  let layout = cardLayout();
  const draw = () => {
    openPanel('卡片管理', `<button class="pbtn" id="cmReset" title="恢复默认">${icon('restart')}</button>`);
    $('#panelBody').innerHTML = `
      <div class="store-note" style="margin-bottom:14px">勾选要显示的卡片；在桌面可直接拖动卡片右上角手柄自由摆放，拖动右下角调整宽度（1–4 列）。这里也可用 ↑ ↓ 和 − + 调整。</div>
      ${layout.map((it, i) => {
        const meta = CARDS.find(c => c.id === it.id);
        return `<div class="cm-row" data-id="${it.id}">
          <div style="flex:1"><div class="cm-name">${meta.name}</div><div class="cm-hint">${meta.hint}</div></div>
          <button class="cm-btn" data-resize="-1" ${(it.w || 1) <= 1 ? 'disabled' : ''}>−</button>
          <span class="cm-w">${it.w || 1}列</span>
          <button class="cm-btn" data-resize="1" ${(it.w || 1) >= 4 ? 'disabled' : ''}>+</button>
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
    } else if (e.target.closest('[data-resize]')) {
      const d = Number(e.target.closest('[data-resize]').dataset.resize);
      layout[idx].w = Math.max(1, Math.min(4, (layout[idx].w || 1) + d));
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
    $('#wCity').textContent = d.city;
  } catch (e) {
    t.textContent = '--°';
    $('#wCond').textContent = '暂时取不到';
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
  if (n.endsWith('.pptx') || n.endsWith('.ppsx') || n.endsWith('.potx') || n.endsWith('.ppt')) return ['doc', 't-doc', 'PPT'];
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
  try { applyLockLook(); applyLockPreview(); } catch (e) {}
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
  let mins = Number(SET_PREFS.screenTimeout ?? '5');
  // Explicit “永不” in Security > 自动锁屏 must win over the power policy's screen-off minutes.
  if (Number.isFinite(mins) && mins === 0) return;
  try {
    const pm = activeScreenOffMin();
    if (pm !== null && pm > 0) mins = pm;
  } catch (e) {}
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
        saveSetPrefs();
        embedPost({ type: 'prefs-patch', patch: { screenTimeout: SET_PREFS.screenTimeout } });
        if (!IS_EMBED) authStartIdle();
        settingsShow('security', false);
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
        <button class="vault-btn sm" id="vaultAuditBtn">${icon('info')}审计日志</button>
        <label class="vault-chk" title="锁屏/登出或系统空闲时立即锁定保密箱"><input type="checkbox" id="vaultForceIdle" ${st.force_idle ? 'checked' : ''}> 空闲强制锁定</label>
        <span class="vault-note">${icon('shield')}文件已从原目录移除并加密存放</span>
      </div>
      ${items.length ? `<div class="vault-list">${rows}</div>` : rows}
      <div class="vault-audit" id="vaultAuditBox" hidden></div>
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
  const fi = document.getElementById('vaultForceIdle');
  if (fi) fi.addEventListener('change', async () => {
    const r = await vaultApi('/api/vault/force-idle', { enabled: !!fi.checked });
    if (r.ok) toast(fi.checked ? '已开启：锁屏与空闲时强制锁定保密箱' : '已关闭空闲强制锁定');
    else { fi.checked = !fi.checked; toast(r.error || '设置失败'); }
  });
  const ab = document.getElementById('vaultAuditBtn');
  if (ab) ab.addEventListener('click', async () => {
    const box = document.getElementById('vaultAuditBox');
    if (!box) return;
    if (!box.hidden) { box.hidden = true; return; }
    box.hidden = false;
    box.innerHTML = '<div class="vault-audit-empty">正在读取审计日志…</div>';
    const r = await vaultApi('/api/vault/audit?limit=120');
    const entries = (r && r.entries) || [];
    if (!entries.length) { box.innerHTML = '<div class="vault-audit-empty">暂无审计记录</div>'; return; }
    const actName = { setup: '创建', unlock: '解锁', fail: '口令错误', lockout: '防暴力锁定', lock: '锁定', add: '移入', extract: '取出', delete: '删除', rename: '重命名', password: '修改口令', autolock: '自动锁定设置', force_idle: '强制空闲锁定设置' };
    box.innerHTML = `<div class="vault-audit-head"><b>保密箱审计日志</b><span>${entries.length} 条 · 最新在前</span></div>` +
      entries.map(e => {
        const d = new Date(Number(e.ts || 0) * 1000);
        const p = n => String(n).padStart(2, '0');
        const ts = `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
        return `<div class="vault-audit-row ${e.ok === false ? 'bad' : ''}"><span>${ts}</span><b>${escapeHtml(actName[e.action] || e.action || '')}</b><em>${escapeHtml(e.detail || '')}</em></div>`;
      }).join('');
  });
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

function vaultJobOverlay(show, job) {
  let el = document.getElementById('vaultJobMask');
  if (!show) { if (el) el.remove(); return; }
  if (!el) {
    el = document.createElement('div');
    el.id = 'vaultJobMask';
    el.className = 'vault-job-mask';
    el.innerHTML = '<div class="vault-job-card"><b>正在流式加密并移入保密箱…</b><div class="vault-job-bar"><i></i></div><em id="vaultJobInfo"></em></div>';
    document.body.appendChild(el);
  }
  const j = job || {};
  const bar = el.querySelector('.vault-job-bar i');
  const info = el.querySelector('#vaultJobInfo');
  if (bar) bar.style.width = Math.max(0, Math.min(100, Number(j.pct) || 0)) + '%';
  const curDone = (j.live_done != null ? Number(j.live_done) : Number(j.done) || 0);
  if (info) info.textContent = `${j.file ? '正在处理：' + j.file + ' · ' : ''}${Number(j.pct) || 0}% · ${human(curDone)} / ${human(Number(j.total) || 0)}${(j.files_total ? ' · 文件 ' + (j.files_done || 0) + '/' + j.files_total : '')}`;
}

async function vaultPollJob(id, onProg) {
  for (let i = 0; i < 7200; i++) {
    await new Promise(r => setTimeout(r, 200));
    const j = await vaultApi('/api/vault/job?id=' + encodeURIComponent(id));
    if (!j || j.ok === false && !j.running) return { ok: false, error: (j && j.error) || '任务失败' };
    if (onProg) onProg(j);
    if (!j.running) {
      if (j.error) return { ok: false, error: j.error, job: j };
      const res = Object.assign({}, j.result || {}, { ok: true, job: j });
      return res;
    }
  }
  return { ok: false, error: '任务超时' };
}

async function vaultAddSmart(paths, move = true, onProg = null) {
  const r = await vaultApi('/api/vault/add', { paths, move, async: true });
  if (r && r.ok && r.job && r.job.id) return await vaultPollJob(r.job.id, onProg);
  return r;
}

async function vaultMovePaths(paths, onDone) {
  const st = await vaultApi('/api/vault/status');
  if (!st.ok) { toast('保密箱不可用'); return; }
  if (!st.initialized) { toast('请先在保密箱中创建口令'); openApp('vault'); return; }
  if (!st.unlocked) { toast('请先解锁保密箱'); openApp('vault'); return; }
  toast('正在加密并移入…');
  vaultJobOverlay(true, { pct: 0, done: 0, total: 0 });
  const r = await vaultAddSmart(paths, true, j => vaultJobOverlay(true, j));
  vaultJobOverlay(false);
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
      ${icon(e.type === 'dir' ? 'folder' : (fileKind(e.name) === 'image' ? 'image' : (fileKind(e.name) === 'ppt' ? 'doc' : 'file')))}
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
    vaultJobOverlay(true, { pct: 0, done: 0, total: 0 });
    const r = await vaultAddSmart(paths, true, j => vaultJobOverlay(true, j));
    vaultJobOverlay(false);
    g.disabled = false; g.innerHTML = `${icon('lock')}移入保密箱`;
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
      <details class="vault-card tr-settings" id="trSettings">
        <summary>互传网络设置（网卡 / 固定端口 / 跨网段）</summary>
        <div class="form-grid" style="margin-top:10px">
          <label>指定网卡<select id="trIface"><option value="">自动（全部网卡）</option></select></label>
          <label>传输端口<input id="trPort" type="number" min="1024" max="65535" placeholder="8799"></label>
          <label>发现广播端口<input id="trDiscPort" type="number" min="1024" max="65535" placeholder="8798"></label>
          <label>绑定本机 IP<input id="trBindIp" placeholder="留空自动，例如 192.168.1.20"></label>
        </div>
        <div class="btnbar"><button class="vault-btn primary sm" id="trSetSave">保存并应用设置</button></div>
        <div class="dev-note">跨网段或双网卡环境可手动指定网卡与绑定 IP；大文件传输中断后会自动从断点续传，文件夹自动打包为 zip 发送。</div>
      </details>
      <div class="vault-card">
        <div class="tr-sec-title">${icon('up2')}<span>发送文件 / 文件夹</span></div>
        <div class="tr-filepick">
          <button class="vault-btn" id="trPick">${icon('folder')}选择文件 / 文件夹</button>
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
  $('#trSetSave').addEventListener('click', async () => {
    const payload = {
      port: Number(($('#trPort').value || '').trim()) || undefined,
      disc_port: Number(($('#trDiscPort').value || '').trim()) || undefined,
      bind_ip: ($('#trBindIp').value || '').trim(),
      iface: $('#trIface').value || '',
    };
    const r = await transferApi('/api/transfer/settings', payload);
    if (!r.ok) { $('#trErr').textContent = r.error || '保存设置失败'; return; }
    $('#trErr').textContent = '';
    toast('互传设置已应用' + (r.port ? ' · 端口 ' + r.port : ''));
    transferPoll();
  });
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
    if (!path) { errEl.textContent = '请先选择要发送的文件或文件夹'; return; }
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
  const sel = document.getElementById('trIface');
  if (sel && document.activeElement !== sel) {
    const cur = st.iface || '';
    const ifs = st.interfaces || [];
    sel.innerHTML = '<option value="">自动（全部网卡）</option>' + ifs.map(i =>
      `<option value="${escapeHtml(i.name)}" ${i.name === cur ? 'selected' : ''}>${escapeHtml(i.name)} · ${escapeHtml(i.ip)}</option>`).join('');
  }
  const pf = document.getElementById('trPort');
  if (pf && document.activeElement !== pf) pf.value = st.port || '';
  const df = document.getElementById('trDiscPort');
  if (df && document.activeElement !== df) df.value = st.disc_port || '';
  const bf = document.getElementById('trBindIp');
  if (bf && document.activeElement !== bf) bf.value = st.bind_ip || '';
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
      const resuming = sending && ((Number(j.attempt) || 1) > 1 || Number(j.offset) > 0);
      const stateTxt = sending ? (resuming ? `断点续传中（第 ${Number(j.attempt) || 2} 次）… ${pct}%` : `正在发送… ${pct}%`) : (j.state === 'done' ? '已发送 ✓' : '失败：' + escapeHtml(j.error || '未知错误'));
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
        <b class="vault-prevname">选择要发送的文件或文件夹</b>
        <button class="vault-btn primary sm" id="trPickFolder">${icon('folder')}发送当前文件夹</button>
      </div>
      <div class="crumbs">${crumbHtml}</div>
      <div class="vault-note2">${icon('info')}点击文件夹进入；点击文件选中并返回发送页。</div>
      <div class="filelist">${entries}</div>
    </div>`;
  document.getElementById('trPickCancel').addEventListener('click', () => { TRANSFER_UI.view = 'main'; transferRender(); });
  document.getElementById('trPickFolder').addEventListener('click', () => {
    TRANSFER_UI.filePath = TRANSFER_UI.pickCwd || '/home/nova';
    TRANSFER_UI.view = 'main';
    transferRender();
  });
  $$('.crumb', document.getElementById('panelBody')).forEach(c => c.addEventListener('click', () => { TRANSFER_UI.pickCwd = c.dataset.trpath; transferRenderPicker(); }));
  $$('.frow[data-trpick]', document.getElementById('panelBody')).forEach(row => row.addEventListener('click', () => {
    if (row.dataset.trtype === 'dir') { TRANSFER_UI.pickCwd = row.dataset.trpick; transferRenderPicker(); }
    else { TRANSFER_UI.filePath = row.dataset.trpick; TRANSFER_UI.view = 'main'; transferRender(); }
  }));
}

/* =====================================================================
 * ploxOS v4.28 Nexus — 全局体验基础：高刷 rAF、锁屏壁纸/通知、节能、轻量内存回收
 * ===================================================================== */
let DISPLAY_HZ = 0;
let LOCK_LOOK_TIMER = null;

function detectRefreshRate() {
  return new Promise(resolve => {
    let n = 0, start = 0;
    const step = ts => {
      if (!start) start = ts;
      n++;
      if (ts - start >= 420) {
        const hz = Math.max(30, Math.round(n * 1000 / (ts - start)));
        DISPLAY_HZ = hz;
        document.documentElement.style.setProperty('--detected-hz', String(hz));
        resolve(hz);
        return;
      }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}

function activeScreenOffMin() {
  const pp = (typeof POWER_POLICY !== 'undefined') ? POWER_POLICY : null;
  if (!pp) return null;
  const pol = pp.policy || pp;
  const key = pp.active || 'plugged';
  const sec = pol && pol[key] ? Number(pol[key].screenOff) : NaN;
  return Number.isFinite(sec) ? sec : null;
}

function applyLockLook() {
  const has = LOCK_LOOK.type === 'image' && LOCK_LOOK.wallpaper;
  const url = has ? `url("/api/fs/raw?path=${encodeURIComponent(LOCK_LOOK.wallpaper)}")` : '';
  const bg = has
    ? `linear-gradient(180deg, rgba(8,11,24,.38) 0%, rgba(8,11,24,.72) 100%), ${url} center / cover no-repeat`
    : '';
  ['authGate', 'screenOff'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    if (has) { el.style.background = bg; el.classList.add('has-lock-wallpaper'); }
    else { el.style.background = ''; el.classList.remove('has-lock-wallpaper'); }
  });
}

function applyLockPreview() {
  const gate = document.getElementById('authGate');
  if (!gate) return;
  const old = document.getElementById('lockNotifyPreview');
  if (old) old.remove();
  if (gate.hidden || !AUTH.locked || !SET_PREFS.lockNotify) return;
  const el = document.createElement('div');
  el.id = 'lockNotifyPreview';
  el.className = 'lock-notify-preview';
  const t = new Date();
  const hh = String(t.getHours()).padStart(2, '0'), mm = String(t.getMinutes()).padStart(2, '0');
  el.innerHTML = `<div class="lnp-head">${icon('lock')}<b>锁屏通知预览</b><span>${hh}:${mm}</span></div>
    <div class="lnp-row"><b>ploxOS</b><span>屏幕已锁定 · 通知内容已隐藏，验证身份后查看</span></div>`;
  gate.appendChild(el);
}

function startRafMediaSync() {
  if (IS_EMBED) return;
  let lastBar = 0;
  const loop = ts => {
    if (!document.hidden && ts - lastBar > 32) {
      lastBar = ts;
      if (ISLAND_STATE.mode === 'media' && !ISLAND_STATE.seeking) {
        let a = null;
        if (ISLAND_STATE.mediaKind === 'video') {
          a = (VIDEO_CTL && VIDEO_CTL.el && document.body.contains(VIDEO_CTL.el)) ? VIDEO_CTL.el : null;
        } else if (ISLAND_STATE.mediaKind === 'music') {
          a = MUSIC.audio;
        }
        const bar = document.getElementById('islandProgress');
        if (a && !a.paused && isFinite(a.duration) && a.duration > 0 && bar) {
          bar.style.width = Math.min(100, (a.currentTime / a.duration) * 100) + '%';
        }
      }
    }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

async function lightweightReclaim() {
  try {
    if (!document.getElementById('monCanvas')) {
      DEV_HIST = { cpu: [], mem: [], rx: [], tx: [], disk: [] };
    }
    if (window.gc) { try { window.gc(); } catch (e) {} }
    await api('/api/extras/reclaim', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
  } catch (e) {}
}

async function refreshLockLook() {
  try {
    const lw = await api('/api/extras/lock-wallpaper').catch(() => null);
    if (lw && lw.ok) {
      const nw = lw.wallpaper || '', nt = lw.type || 'default';
      LOCK_LOOK = { wallpaper: nw, type: nt };
      // v4.62：只更新 lockWallpaper，不把桌面外壳启动时的旧 screenTimeout 等偏好整包写回 localStorage。
      if (String(SET_PREFS.lockWallpaper || '') !== String(nw)) patchStoredPrefs({ lockWallpaper: nw });
      applyLockLook();
    }
  } catch (e) {}
}

async function initGlobalExtras() {
  applyUiPrefs();
  detectRefreshRate();
  const pp = await api('/api/power/policy').catch(() => null);
  if (pp && pp.ok) POWER_POLICY = pp;
  await refreshLockLook();
  applyLockPreview();
  startRafMediaSync();
  if (!LOCK_LOOK_TIMER) LOCK_LOOK_TIMER = setInterval(() => { if (!document.hidden) refreshLockLook(); }, 60000);
  // 轻量回收：每 10 分钟清理前端缓存并让后端释放空闲堆内存（不关闭任何用户窗口）
  setInterval(() => { if (!document.hidden) lightweightReclaim(); }, 10 * 60 * 1000);
}

/* =====================================================================
 * ploxOS v4.28 Nexus — 新应用：打印、开发者面板、设置分页扩展
 * ===================================================================== */
let devTimer = null;
let DEV_TAB = 'monitor';
let DEV_HIST = { cpu: [], mem: [], rx: [], tx: [], disk: [] };
let POWER_POLICY = null;
let LOCK_LOOK = { wallpaper: SET_PREFS.lockWallpaper || '', type: SET_PREFS.lockWallpaper ? 'image' : 'default' };

function stopDevTimer() { if (devTimer) { clearInterval(devTimer); devTimer = null; } }

async function openPrinter() {
  if (embedRedirect('printer')) return;
  openPanel('打印', '');
  let poll = null;
  const body = () => $('#panelBody');
  const render = async () => {
    const d = await api('/api/extras/printer').catch(() => null);
    if (!body()) return;
    if (!d || !d.ok) { body().innerHTML = '<div class="pkgmsg">无法读取打印服务状态</div>'; return; }
    if (!d.available) {
      const job = d.job || {};
      body().innerHTML = `
        <div class="dev-hero"><div class="dev-orb">${icon('doc')}</div>
          <div><h3>CUPS 打印服务</h3><p>${escapeHtml(d.detail || 'CUPS 尚未安装')}</p></div></div>
        <div class="set-group">
          <div class="set-row"><span class="k">CUPS 打印系统</span><span class="v">${d.installed_pkg ? '已安装' : '未安装'}</span></div>
          <div class="set-row"><span class="k">推荐驱动</span><span class="v">HP LaserJet Pro M132a (HPLIP)</span></div>
        </div>
        <div class="btnbar"><button class="btn primary" id="printerInstall">${icon('plus')} 安装 CUPS + HPLIP</button>
          <button class="btn" id="printerRefresh">${icon('restart')} 刷新状态</button></div>
        <pre class="store-log" id="printerLog" ${job.log ? '' : 'hidden'}>${escapeHtml(job.log || '')}</pre>`;
      $('#printerInstall')?.addEventListener('click', async () => {
        const r = await api('/api/extras/printer/install', { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
        if (r && (r.running || r.ok)) startPoll(); else toast((r && r.error) || '安装启动失败');
      });
      $('#printerRefresh')?.addEventListener('click', render);
      if (job.running) startPoll();
      return;
    }
    const models = d.models || [];
    body().innerHTML = `
      <div class="set-group">
        <div class="set-row"><span class="k">CUPS 状态</span><span class="v">${escapeHtml(d.detail || '')}</span></div>
        <div class="set-row"><span class="k">默认打印机</span><span class="v">${escapeHtml(d.default || '未设置')}</span></div>
        <div class="set-row"><span class="k">打印机数量</span><span class="v">${(d.printers || []).length} 台</span></div>
      </div>
      <div class="dev-sec-title">我的打印机</div>
      <div class="dev-list">${(d.printers || []).length ? d.printers.map(p => `
        <div class="dev-item">
          <div class="dev-item-main"><b>${escapeHtml(p.name)}</b>
            <em>${escapeHtml(p.uri || '')} · ${escapeHtml(p.state || '')}</em></div>
          <div class="dev-item-acts">
            <button class="mini" data-pr-act="default" data-pr-name="${escapeHtml(p.name)}">设为默认</button>
            <button class="mini" data-pr-act="test" data-pr-name="${escapeHtml(p.name)}">测试页</button>
            <button class="mini" data-pr-act="${p.enabled ? 'disable' : 'enable'}" data-pr-name="${escapeHtml(p.name)}">${p.enabled ? '停用' : '启用'}</button>
            <button class="mini" data-pr-act="cancel" data-pr-name="${escapeHtml(p.name)}">取消队列</button>
            <button class="mini danger" data-pr-remove="${escapeHtml(p.name)}">移除</button>
          </div>
        </div>`).join('') : '<div class="media-empty">尚未添加打印机</div>'}</div>
      <div class="dev-sec-title">添加打印机</div>
      <div class="form-grid">
        <label>名称<input id="prName" placeholder="例如 hp-m132a" value="hp-m132a"></label>
        <label>连接地址<input id="prUri" placeholder="ipp://192.168.1.50/ipp/print 或 hp:/usb/..."></label>
        <label>驱动型号<select id="prModel">${models.map(m => `<option value="${escapeHtml(m.model)}">${escapeHtml(m.name)}</option>`).join('')}</select></label>
        <label class="chk-line"><input type="checkbox" id="prDefault" checked> 设为默认打印机</label>
      </div>
      <div class="btnbar"><button class="btn primary" id="prAdd">${icon('plus')} 添加打印机</button>
        <button class="btn" id="prRefresh">${icon('restart')} 刷新</button></div>
      <div class="dev-sec-title">打印队列</div>
      <div class="dev-list">${(d.jobs || []).length ? d.jobs.map(j => `<div class="dev-item"><div class="dev-item-main"><b>${escapeHtml(j.id || '')}</b><em>${escapeHtml(j.text || '')}</em></div></div>`).join('') : '<div class="media-empty">队列为空</div>'}</div>
      <pre class="store-log" id="printerLog" hidden></pre>`;
    const log = t => { const l = $('#printerLog'); if (l) { l.hidden = false; l.textContent = t; } };
    $('#prRefresh')?.addEventListener('click', render);
    $('#prAdd')?.addEventListener('click', async () => {
      const r = await api('/api/extras/printer/add', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name: $('#prName').value.trim(), uri: $('#prUri').value.trim(), model: $('#prModel').value, default: $('#prDefault').checked }) }).catch(() => null);
      if (r && r.ok) { toast('打印机已添加'); render(); } else toast((r && r.error) || '添加失败');
    });
    $$('[data-pr-act]', body()).forEach(b => b.addEventListener('click', async () => {
      const r = await api('/api/extras/printer/action', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ action: b.dataset.prAct, name: b.dataset.prName }) }).catch(() => null);
      if (r && r.log) log(r.log);
      toast(r && r.ok ? '操作完成' : ((r && r.error) || '操作失败'));
      render();
    }));
    $$('[data-pr-remove]', body()).forEach(b => b.addEventListener('click', async () => {
      const r = await api('/api/extras/printer/remove', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name: b.dataset.prRemove }) }).catch(() => null);
      toast(r && r.ok ? '已移除打印机' : ((r && r.error) || '移除失败'));
      render();
    }));
  };
  const startPoll = () => {
    if (poll) return;
    poll = setInterval(async () => {
      if (!document.getElementById('printerLog') && !document.getElementById('prAdd')) { clearInterval(poll); poll = null; return; }
      const d = await api('/api/extras/printer').catch(() => null);
      if (!d) return;
      const job = d.job || {};
      const l = $('#printerLog');
      if (l && job.log) { l.hidden = false; l.textContent = job.log; l.scrollTop = l.scrollHeight; }
      if (!job.running) { clearInterval(poll); poll = null; await render(); }
    }, 1500);
  };
  render();
}

function devSpark(canvas, series) {
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(140,160,200,.18)'; ctx.lineWidth = 1;
  for (let i = 1; i < 4; i++) { ctx.beginPath(); ctx.moveTo(0, H * i / 4); ctx.lineTo(W, H * i / 4); ctx.stroke(); }
  series.forEach((sr, si) => {
    const arr = sr.data.slice(-120); if (arr.length < 2) return;
    const max = sr.max || Math.max(1, ...arr);
    ctx.strokeStyle = sr.color; ctx.lineWidth = 1.6; ctx.beginPath();
    arr.forEach((v, i) => {
      const x = (i / 119) * W;
      const y = H - Math.min(1, v / max) * (H - 10) - 4;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  });
}

function openDevTools(initialTab) {
  if (embedRedirect('devtools')) return;
  DEV_TAB = initialTab || DEV_TAB || 'monitor';
  const draw = () => {
    stopDevTimer();
    openPanel('开发者', '');
    $$('.pbtn', $('#panel')).forEach(b => { if (b.dataset.devTab) b.remove(); });
    const tabs = [['monitor', '监视器'], ['logs', '日志'], ['sandbox', '沙箱'], ['session', '会话'], ['tablet', '手绘板']];
    const root = $('#panelBody');
    root.innerHTML = `
      <div class="dev-tabs">${tabs.map(([id, name]) => `<button class="dev-tab ${DEV_TAB === id ? 'on' : ''}" data-dev-tab="${id}">${name}</button>`).join('')}</div>
      <div id="devBody"></div>`;
    $$('[data-dev-tab]', root).forEach(b => b.addEventListener('click', () => { DEV_TAB = b.dataset.devTab; draw(); }));
    if (DEV_TAB === 'monitor') devRenderMonitor();
    else if (DEV_TAB === 'logs') devRenderLogs();
    else if (DEV_TAB === 'sandbox') devRenderSandbox();
    else if (DEV_TAB === 'session') devRenderSession();
    else if (DEV_TAB === 'tablet') devRenderTablet();
  };
  draw();
}

async function devRenderMonitor() {
  const box = $('#devBody'); if (!box) return;
  box.innerHTML = `
    <div class="mon-cards" id="monCards">
      <div class="mon-card"><span>CPU</span><b id="monCpu">--</b><em id="monLoad">load --</em></div>
      <div class="mon-card"><span>内存</span><b id="monMem">--</b><em id="monMemSub">--</em></div>
      <div class="mon-card"><span>网络 ↓/↑</span><b id="monNet">--</b><em id="monNetSub">--</em></div>
      <div class="mon-card"><span>磁盘 IO</span><b id="monDisk">--</b><em id="monDiskSub">--</em></div>
    </div>
    <div class="mon-chart-wrap"><canvas id="monCanvas" width="720" height="170"></canvas>
      <div class="mon-legend"><span style="color:#6ea8ff">CPU</span><span style="color:#56d5b2">内存</span><span style="color:#ffb056">网络</span></div></div>
    <div class="set-group">
      <div class="set-row"><span class="k">运行时间 / 进程数</span><span class="v" id="monMeta">--</span></div>
      <div class="set-row"><span class="k">共享内存快路径</span><span class="v" id="monShm">--</span></div>
    </div>
    <div class="dev-sec-title">占用内存最高的进程</div>
    <div class="dev-list" id="monProcs"><div class="media-empty">读取中…</div></div>`;
  DEV_HIST = { cpu: [], mem: [], rx: [], tx: [], disk: [] };
  const tick = async () => {
    if (!document.getElementById('monCanvas')) { stopDevTimer(); return; }
    // 优先使用共享内存快路径，减少后端 HTTP 轮询压力
    const r = await api('/api/state/fast').catch(() => null);
    const s = (r && r.monitor) || await api('/api/monitor/sample').catch(() => null);
    if (!s || !s.ok || !document.getElementById('monCanvas')) return;
    const cpu = Number(s.cpu) || 0, mem = Number((s.mem || {}).percent) || 0;
    const rx = Number((s.net || {}).rx_bps) || 0, tx = Number((s.net || {}).tx_bps) || 0;
    const dr = Number((s.disk_io || {}).read_bps) || 0, dw = Number((s.disk_io || {}).write_bps) || 0;
    DEV_HIST.cpu.push(cpu); DEV_HIST.mem.push(mem); DEV_HIST.rx.push(rx); DEV_HIST.tx.push(tx); DEV_HIST.disk.push(dr + dw);
    if (DEV_HIST.cpu.length > 240) ['cpu','mem','rx','tx','disk'].forEach(k => DEV_HIST[k].shift());
    $('#monCpu').textContent = cpu.toFixed(1) + '%';
    $('#monLoad').textContent = 'load ' + ((s.load || []).slice(0, 3).join(' ') || '--');
    $('#monMem').textContent = mem.toFixed(1) + '%';
    $('#monMemSub').textContent = fmtSize((s.mem || {}).used || 0) + ' / ' + fmtSize((s.mem || {}).total || 0);
    const fsz = v => fmtSize(v) || '0 KB';
    $('#monNet').textContent = fsz(rx) + '/s';
    $('#monNetSub').textContent = '↑ ' + fsz(tx) + '/s';
    $('#monDisk').textContent = fsz(dr + dw) + '/s';
    $('#monDiskSub').textContent = '读 ' + fsz(dr) + ' · 写 ' + fsz(dw);
    const up = Number(s.uptime) || 0;
    const hh = Math.floor(up / 3600), mm = Math.floor((up % 3600) / 60), ss = Math.floor(up % 60);
    $('#monMeta').textContent = `${hh}时${mm}分${ss}秒 · ${s.proc_count || 0} 进程${s.temp ? ' · ' + s.temp + '°C' : ''}`;
    $('#monShm').textContent = r ? (r.shm ? '已启用（/dev/shm/ploxos-fast.json）· 采样 ' + (r.interval || 1) + 's' : '回退级') : '未知';
    const maxNet = Math.max(4096, ...DEV_HIST.rx, ...DEV_HIST.tx);
    devSpark($('#monCanvas'), [
      { data: DEV_HIST.cpu, max: 100, color: '#6ea8ff' },
      { data: DEV_HIST.mem, max: 100, color: '#56d5b2' },
      { data: DEV_HIST.rx.map(v => v / maxNet * 100), max: 100, color: '#ffb056' },
    ]);
    const procs = s.proc || [];
    const pl = $('#monProcs');
    if (pl) pl.innerHTML = procs.map(p => `<div class="dev-item"><div class="dev-item-main"><b>${escapeHtml(p.name || '')}</b><em>PID ${p.pid || 0}</em></div><span class="dev-item-val">${fmtSize(p.rss || 0) || '0 KB'}</span></div>`).join('') || '<div class="media-empty">无数据</div>';
  };
  tick();
  devTimer = setInterval(() => { if (document.hidden) return; tick(); }, 1500);
}

async function devRenderLogs() {
  const box = $('#devBody'); if (!box) return;
  const srcs = [['server','桌面服务'],['xorg','Xorg 显示'],['syslog','系统日志'],['kern','内核日志'],['dmesg','dmesg'],['boot','启动日志'],['guard','守护日志'],['session','会话日志'],['journal','journal']];
  box.innerHTML = `
    <div class="dev-log-bar">
      <select id="logSource">${srcs.map(([v, n]) => `<option value="${v}">${n}</option>`).join('')}</select>
      <select id="logLines"><option value="80">80 行</option><option value="180" selected>180 行</option><option value="400">400 行</option></select>
      <button class="mini" id="logRefresh">刷新</button>
      <label class="chk-line"><input type="checkbox" id="logAuto"> 每 3 秒刷新</label>
    </div>
    <pre class="dev-log" id="logText">正在读取…</pre>`;
  const load = async () => {
    const ta = $('#logText'); if (!ta) return;
    const q = new URLSearchParams({ source: $('#logSource').value, lines: $('#logLines').value });
    const r = await api('/api/monitor/logs?' + q.toString()).catch(() => null);
    if (!r) { ta.textContent = '读取失败'; return; }
    ta.textContent = r.ok ? (r.text || '（空）') : (r.error || '读取失败');
    ta.scrollTop = ta.scrollHeight;
  };
  $('#logRefresh').onclick = load;
  $('#logSource').onchange = load;
  $('#logLines').onchange = load;
  $('#logAuto').onchange = e => {
    stopDevTimer();
    if (e.target.checked) devTimer = setInterval(() => { if (!document.getElementById('logText')) { stopDevTimer(); return; } if (!document.hidden) load(); }, 3000);
  };
  load();
}

async function devRenderSandbox() {
  const box = $('#devBody'); if (!box) return;
  const d = await api('/api/extras/sandbox').catch(() => null);
  if (!d || !d.ok) { box.innerHTML = '<div class="pkgmsg">无法读取沙箱权限</div>'; return; }
  const perms = d.permissions || {};
  const iso = d.isolation || {};
  const note = iso.note || '';
  box.innerHTML = `
    <div class="dev-sec-title">应用沙箱权限 <button class="mini" id="sbSave">保存全部</button></div>
    <div class="store-note">${icon('shield')}${escapeHtml(note)}</div>
    <div class="store-note" style="margin-top:6px">文件系统隔离：${iso.filesystem_isolation ? '已启用（bubblewrap 挂载命名空间）' : '未启用（仅应用层限制）'} · 网络隔离：${iso.net_namespace ? '可用（network namespace）' : '不可用'}</div>
    <div class="dev-note">权限在下一次启动外部程序时生效：禁止文件=临时空主目录（看不到 ~ 内文件）；仅主目录=仅 ~ 可写，/home 其他目录隐藏；全部文件=不做文件系统隔离。内置应用的文件访问由应用层面板把关。</div>
    <div class="sb-list">${APPS.filter(a => !['settings'].includes(a.id)).map(a => {
      const c = Object.assign({}, d.default || {}, perms[a.id] || {});
      return `<div class="sb-row" data-sb-app="${a.id}">
        <div class="sb-app"><b>${escapeHtml(a.name)}</b><em>${a.id}</em></div>
        <select data-sb-files><option value="none" ${c.files === 'none' ? 'selected' : ''}>禁止文件（空主目录）</option><option value="home" ${c.files === 'home' ? 'selected' : ''}>仅主目录（~ 可写）</option><option value="all" ${c.files === 'all' ? 'selected' : ''}>全部文件（不隔离）</option></select>
        <label class="chk-line"><input type="checkbox" data-sb-net ${c.network ? 'checked' : ''}> 网络</label>
        <label class="chk-line"><input type="checkbox" data-sb-bg ${c.background ? 'checked' : ''}> 后台</label>
      </div>`;
    }).join('')}</div>`;
  $('#sbSave').onclick = async () => {
    const payload = {};
    $$('.sb-row', box).forEach(row => {
      payload[row.dataset.sbApp] = {
        files: row.querySelector('[data-sb-files]').value,
        network: row.querySelector('[data-sb-net]').checked,
        background: row.querySelector('[data-sb-bg]').checked,
      };
    });
    const r = await api('/api/extras/sandbox', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ permissions: payload }) }).catch(() => null);
    toast(r && r.ok ? '沙箱权限已保存' : ((r && r.error) || '保存失败'));
  };
}

async function devRenderSession() {
  const box = $('#devBody'); if (!box) return;
  const d = await api('/api/extras/session').catch(() => null);
  if (!d) { box.innerHTML = '<div class="pkgmsg">无法读取会话配置</div>'; return; }
  const av = d.available || {};
  box.innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">当前配置</span><span class="v">${escapeHtml(String(d.protocol || 'x11').toUpperCase())}${d.protocol === 'wayland' ? ' · ' + escapeHtml(d.wayland_compositor || '') : ' · Openbox'}</span></div>
      <div class="set-row"><span class="k">Wayland 合成器</span><span class="v">weston ${av.weston ? '已安装' : '未安装'} · labwc ${av.labwc ? '已安装' : '未安装'}</span></div>
      <div class="set-row"><span class="k">Xwayland</span><span class="v">${av.Xwayland ? '已安装' : '未安装'}</span></div>
    </div>
    <div class="store-note">${icon('info')}X11 + Openbox 为默认稳定会话；Wayland 会话为可选备选，切换后需要重新启动图形会话。核心桌面组件（WebKit 桌面壳、任务栏、输入法）在 Xwayland 下继续工作。</div>
    <div class="form-grid">
      <label>显示协议<select id="sessProto">
        <option value="x11" ${d.protocol !== 'wayland' ? 'selected' : ''}>X11 + Openbox（默认）</option>
        <option value="wayland" ${d.protocol === 'wayland' ? 'selected' : ''}>Wayland（实验，经 Xwayland 运行）</option>
      </select></label>
      <label>Wayland 合成器<select id="sessComp">
        <option value="weston" ${d.wayland_compositor === 'weston' ? 'selected' : ''}>weston</option>
        <option value="labwc" ${d.wayland_compositor === 'labwc' ? 'selected' : ''}>labwc</option>
      </select></label>
    </div>
    <div class="btnbar"><button class="btn primary" id="sessSave">保存会话配置</button></div>
    <div class="dev-note" id="sessNote"></div>`;
  $('#sessSave').onclick = async () => {
    const r = await api('/api/extras/session', { method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ protocol: $('#sessProto').value, wayland_compositor: $('#sessComp').value }) }).catch(() => null);
    const n = $('#sessNote'); if (n) n.textContent = r && r.ok ? '已保存；重启系统后生效（如缺少 weston/labwc 会继续使用 X11）。' : ((r && r.error) || '保存失败');
  };
}

async function devRenderTablet() {
  const box = $('#devBody'); if (!box) return;
  const d = await api('/api/extras/tablet').catch(() => null);
  if (!body_ok(d)) { box.innerHTML = '<div class="pkgmsg">无法读取外设状态</div>'; return; }
  box.innerHTML = `
    <div class="set-group">
      <div class="set-row"><span class="k">手写/触控设备</span><span class="v">${d.count || 0} 个</span></div>
      <div class="set-row"><span class="k">笔压识别</span><span class="v">${d.pressure_supported ? '已启用（evdev 压感事件）' : '未检测到'}</span></div>
      <div class="set-row"><span class="k">xsetwacom</span><span class="v">${d.xsetwacom ? '已安装' : '未安装'}</span></div>
    </div>
    <div class="store-note">${icon('info')}${escapeHtml(d.detail || '')}。手绘板通过 USB HID 即插即用，X11 会以 evdev 提供压力敏感轴；缺少 xsetwacom 时可在终端 sudo apt install xinput。</div>
    <div class="dev-list">${(d.devices || []).map(x => `<div class="dev-item"><div class="dev-item-main"><b>${escapeHtml(x.name || '')}</b><em>${escapeHtml(x.handlers || '')}</em></div></div>`).join('') || '<div class="media-empty">没有检测到手绘板</div>'}</div>`;
  function body_ok(x) { return !!(x && x.ok); }
}

/* ---- 设置分页扩展 ---- */
function extendSetPage(id, extraHtml, extraBind) {
  const page = SET_PAGES[id];
  if (!page) return;
  const oldRender = page.render, oldBind = page.bind;
  page.render = () => oldRender() + extraHtml();
  page.bind = () => { if (oldBind) oldBind(); try { extraBind && extraBind(); } catch (e) {} };
}

function _pwrPolicyHTML(p, cur) {
  const opt = (v, cur) => `<option value="${v}" ${v === cur ? 'selected' : ''}>${v}</option>`;
  const perf = ['powersave', 'balanced', 'performance'];
  const block = (key, title) => `
    <div class="pp-block"><b>${title}</b>
      <div class="form-grid">
        <label>息屏时间（分钟）<input type="number" min="1" max="720" data-pp="${key}.screenOff" value="${p[key].screenOff}"></label>
        <label>自动休眠（分钟）<input type="number" min="0" max="720" data-pp="${key}.sleep" value="${p[key].sleep}"></label>
        <label>性能模式<select data-pp="${key}.performance">${perf.map(v => opt(v, p[key].performance)).join('')}</select></label>
      </div>
    </div>`;
  return `${sGroup('电源策略', [
      sRow({ icon: 'bolt', cls: 'green', title: '当前供电', sub: cur.active === 'battery' ? '正在使用电池' : '已接通电源', right: `<span class="hs-val">${cur.active === 'battery' ? '电池' : '插电'}</span>`, noArrow: true }),
      sRow({ icon: 'cpu', cls: 'blue', title: 'CPU 调频策略', sub: cur.governor || '未读取到 cpufreq', noArrow: true }),
    ], '插电和电池可分别设置息屏、休眠与性能模式。息屏后如已锁定会进入锁屏界面。')}
    <div style="padding:0 2px">${block('plugged', '接通电源时')}${block('battery', '使用电池时')}</div>
    <div class="btnbar"><button class="btn primary" id="ppSave">保存电源策略</button></div>`;
}

extendSetPage('battery', () => {
  const base = POWER_POLICY || {};
  const pol = base.policy || base;
  return _pwrPolicyHTML({
    active: base.active || 'plugged',
    plugged: pol.plugged || { screenOff: 10, sleep: 30, performance: 'balanced' },
    battery: pol.battery || { screenOff: 3, sleep: 15, performance: 'powersave' },
  }, base);
}, () => {
  $('#ppSave')?.addEventListener('click', async () => {
    const payload = { plugged: {}, battery: {} };
    $$('[data-pp]').forEach(el => {
      const [sec, key] = el.dataset.pp.split('.');
      payload[sec][key] = key === 'performance' ? el.value : Number(el.value);
    });
    const r = await api('/api/power/policy', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) }).catch(() => null);
    if (r && r.ok) {
      POWER_POLICY = { policy: r.policy, active: r.active || 'plugged', governor: r.governor, battery: r.battery };
      const act = POWER_POLICY.active || 'plugged';
      SET_PREFS.screenTimeout = String(payload[act].screenOff);
      saveSetPrefs();
      embedPost({ type: 'prefs-patch', patch: { screenTimeout: SET_PREFS.screenTimeout } });
      if (!IS_EMBED) authStartIdle();
      toast('电源策略已保存' + (r.governor_applied ? '，CPU 调频已应用' : '，CPU 调频需 root 权限（已尽量应用）'));
      settingsShow('battery', false);
    } else toast((r && r.error) || '保存失败');
  });
  if (!POWER_POLICY) api('/api/power/policy').then(r => { if (r && r.ok) POWER_POLICY = r; }).catch(() => {});
});

/* 显示：图标大小、刷新率检测、自定义动画开关 */
extendSetPage('display', () => sGroup('桌面与动画', [
  sRow({ icon: 'image', cls: 'orange', title: '应用图标大小', sub: '主屏与应用中心图标', right: `<input type="range" min="48" max="88" step="4" value="${Number(SET_PREFS.iconSize) || 76}" id="setIconSize" style="width:130px">`, noArrow: true }),
  sRow({ icon: 'restart', cls: 'blue', title: '屏幕刷新率', sub: '动画使用 requestAnimationFrame 自动同步', right: `<select id="setHz"><option value="">自动</option><option value="60">60 Hz</option><option value="90">90 Hz</option><option value="120">120 Hz</option><option value="144">144 Hz</option></select>`, noArrow: true }),
  sRow({ icon: 'bolt', cls: 'amber', title: '窗口动画', right: `<span class="hs-switch ${SET_PREFS.animWin !== false ? 'on' : ''}" data-pref="animWin"></span>`, noArrow: true }),
  sRow({ icon: 'bolt', cls: 'indigo', title: '灵动岛动画', right: `<span class="hs-switch ${SET_PREFS.animIsland !== false ? 'on' : ''}" data-pref="animIsland"></span>`, noArrow: true }),
  sRow({ icon: 'bolt', cls: 'teal', title: '面板动画', right: `<span class="hs-switch ${SET_PREFS.animPanel !== false ? 'on' : ''}" data-pref="animPanel"></span>`, noArrow: true }),
], '三档动效（完整/精简/关闭）仍可在「辅助功能」切换；这里可单独控制窗口、灵动岛、面板动画。') + `<div class="dev-note" id="hzDetected"></div>`, () => {
  const sz = $('#setIconSize');
  if (sz) sz.addEventListener('input', e => { SET_PREFS.iconSize = Number(e.target.value); saveSetPrefs(); applyUiPrefs(); });
  const hz = $('#setHz');
  if (hz) {
    hz.value = SET_PREFS.refreshRate || '';
    hz.onchange = () => { SET_PREFS.refreshRate = hz.value; saveSetPrefs(); applyUiPrefs(); };
  }
  const det = $('#hzDetected');
  if (det) detectRefreshRate().then(v => { if (det) det.textContent = v ? `当前显示器实测刷新率约 ${v} Hz；动画由浏览器合成器按屏幕刷新率驱动。` : ''; });
});

/* 更多连接：打印、手绘板、蓝牙入口 */
extendSetPage('more', () => sGroup('外设与打印', [
  sRow({ icon: 'doc', cls: 'teal', title: '打印（CUPS）', sub: 'HP LaserJet Pro M132a 等打印机、打印队列', id: 'setPrinter' }),
  sRow({ icon: 'cpu', cls: 'indigo', title: '手绘板 / 压感', sub: '检测笔压设备与 evdev 支持', id: 'setTablet' }),
], '打印服务与打印机管理在「打印」应用中完成；手绘板详情在「开发者 → 手绘板」。'), () => {
  $('#setPrinter')?.addEventListener('click', () => openApp('printer'));
  $('#setTablet')?.addEventListener('click', () => { openApp('devtools'); setTimeout(() => openDevTools('tablet'), 380); });
});

/* 隐私：沙箱入口 */
extendSetPage('privacy', () => sGroup('应用沙箱', [
  sRow({ icon: 'shield', cls: 'green', title: '每个应用的权限', sub: '文件访问、网络与后台运行权限', id: 'setSandbox' }),
], '沙箱为应用层门禁 + Linux network namespace 网络隔离；内置应用在打开文件前检查文件权限，外部程序限制工作目录与网络。'), () => {
  $('#setSandbox')?.addEventListener('click', () => { openApp('devtools'); setTimeout(() => openDevTools('sandbox'), 380); });
});

/* 安全：独立锁屏壁纸与锁屏通知预览 */
extendSetPage('security', () => sGroup('锁屏与隐私', [
  sRow({ icon: 'image', cls: 'purple', title: '锁屏通知预览', sub: '锁屏时显示通知数量与最后一条摘要', right: `<span class="hs-switch ${SET_PREFS.lockNotify ? 'on' : ''}" data-pref="lockNotify"></span>`, noArrow: true }),
], '锁屏壁纸独立于桌面壁纸，不会跟随桌面壁纸变化。') +
  `<div class="set-group" style="padding:12px">
    <div class="hs-row"><span class="hs-main"><b>独立锁屏壁纸</b><em id="lockWpState">${LOCK_LOOK.type === 'image' && LOCK_LOOK.wallpaper ? escapeHtml(LOCK_LOOK.wallpaper) : '默认锁屏渐变'}</em></span></div>
    <div class="search" style="margin:8px 0">${icon('image')}<input id="lockWpPath" placeholder="图片绝对路径，例如 /home/nova/Pictures/lock.jpg" value="${escapeHtml(LOCK_LOOK.wallpaper || '')}"></div>
    <div class="btnbar"><button class="btn primary" id="lockWpSet">设为锁屏壁纸</button><button class="btn" id="lockWpClear">恢复默认</button></div>
  </div>`, () => {
  const apply = async (path, type) => {
    const r = await api('/api/extras/lock-wallpaper', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ wallpaper: path || '', type: type }) }).catch(() => null);
    if (r && r.ok) { LOCK_LOOK = { wallpaper: r.wallpaper || '', type: r.type || 'default' }; SET_PREFS.lockWallpaper = r.wallpaper || ''; saveSetPrefs(); applyLockLook(); toast('锁屏壁纸已更新'); settingsShow('security', false); }
    else toast((r && r.error) || '设置失败');
  };
  $('#lockWpSet')?.addEventListener('click', () => {
    const p = ($('#lockWpPath').value || '').trim();
    if (!p) return toast('请输入图片绝对路径');
    apply(p, 'image');
  });
  $('#lockWpClear')?.addEventListener('click', () => apply('', 'default'));
});

/* 系统：配置备份与恢复 */
extendSetPage('system', () => sGroup('配置备份与迁移', [
  sRow({ icon: 'folder', cls: 'blue', title: '导出系统配置', sub: '设置、桌面布局、账户、保密箱口令配置打包为 zip', id: 'cfgExportBtn' }),
  sRow({ icon: 'restart', cls: 'green', title: '从备份导入', sub: '选择 ~/Downloads 下的 ploxOS-config-*.zip 恢复', id: 'cfgImportBtn' }),
], '重装系统后可一键导入配置与账户；保密箱文件本身不包含在配置备份中，仅备份口令与索引配置。') +
  `<div class="dev-list" id="cfgBackups"><div class="media-empty">正在读取备份…</div></div><pre class="store-log" id="cfgLog" hidden></pre>`, () => {
  const log = t => { const l = $('#cfgLog'); if (l) { l.hidden = false; l.textContent = t; } };
  const renderBackups = async () => {
    const el = $('#cfgBackups'); if (!el) return;
    const r = await api('/api/extras/backups').catch(() => null);
    const items = (r && r.backups) || [];
    el.innerHTML = items.length ? items.map(b => `<div class="dev-item"><div class="dev-item-main"><b>${escapeHtml(b.name)}</b><em>${fmtSize(b.size)} · ${fmtDateTime24(b.mtime * 1000)}</em></div><button class="mini" data-cfg-import="${escapeHtml(b.path)}">导入</button></div>`).join('') : '<div class="media-empty">Downloads 中还没有配置备份</div>';
    $$('[data-cfg-import]', el).forEach(b => b.addEventListener('click', () => doImport(b.dataset.cfgImport)));
  };
  const doImport = async path => {
    const r = await api('/api/extras/backup/import', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ path }) }).catch(() => null);
    if (r && r.ok) {
      if (r.ui) { try { Object.keys(r.ui).forEach(k => { if (k !== 'auth' && typeof r.ui[k] === 'string') localStorage.setItem(k, r.ui[k]); }); } catch (e) {} }
      log('已恢复：' + (r.restored || []).join('、'));
      toast('配置已导入，部分设置重启后生效');
    } else log((r && r.error) || '导入失败');
  };
  $('#cfgExportBtn')?.addEventListener('click', async () => {
    const ui = {};
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith('nova.')) ui[k] = localStorage.getItem(k); }
    log('正在打包配置…');
    const r = await api('/api/extras/backup/export', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ui }) }).catch(() => null);
    if (r && r.ok) { log('已导出：' + r.path); toast('配置备份已生成'); renderBackups(); }
    else log((r && r.error) || '导出失败');
  });
  $('#cfgImportBtn')?.addEventListener('click', () => {
    const first = $('#cfgBackups [data-cfg-import]');
    if (first) doImport(first.dataset.cfgImport); else toast('请先导出备份，或把 zip 放到 ~/Downloads');
  });
  renderBackups();
});

/* 系统更新：ploxOS 自身增量更新检测 + 应用内分卷下载/合并/SHA256 校验（v4.49） */
let selfUpdPoll = null;
function selfUpdBytes(n) {
  n = Number(n) || 0;
  if (n >= 1073741824) return (n / 1073741824).toFixed(2) + ' GB';
  if (n >= 1048576) return (n / 1048576).toFixed(1) + ' MB';
  if (n <= 0) return '—';
  return Math.round(n / 1024) + ' KB';
}
function selfUpdJobHtml(j) {
  const st = j.state || 'idle';
  const pct = Math.max(0, Math.min(100, Number(j.percent) || 0));
  const titles = { downloading: '正在下载升级包', merging: '正在合并分卷', verifying: '正在校验 SHA256', done: '升级包已就绪', error: '下载失败', cancelled: '已取消下载' };
  const title = titles[st] || '更新任务';
  const active = ['downloading', 'merging', 'verifying'].includes(st);
  const color = st === 'error' ? '#ff6b6b' : (st === 'done' ? '#4ade80' : '#7aa2ff');
  const speed = active && j.speed ? ` · ${selfUpdBytes(j.speed)}/s` : '';
  let body = '';
  if (st === 'done') {
    body = `<div class="store-note" style="color:#4ade80">${icon('check')}SHA256 校验通过：<code style="word-break:break-all">${escapeHtml(j.sha256 || '')}</code></div>
      <div class="dev-note">文件已保存到：<code>${escapeHtml(j.path || '')}</code>（${escapeHtml(selfUpdBytes(j.total))}）。<br>用它替换 Ventoy U 盘里的旧 ISO，或写入新 U 盘启动即可使用新版本；重启后会运行新镜像。</div>`;
  } else if (st === 'error') {
    body = `<div class="dev-note" style="color:#ff8a8a">${escapeHtml(j.error || '未知错误')}</div><div class="dev-note">可直接重新点击“应用内下载并校验”，已下载的分卷会断点续传。</div>`;
  } else if (st === 'cancelled') {
    body = `<div class="dev-note">${escapeHtml(j.message || '已取消下载')}。再次点击“应用内下载并校验”会从断点继续。</div>`;
  } else {
    body = `<div class="dev-note">${escapeHtml(j.label || '')} ${escapeHtml(j.message || '')}${speed}</div>`;
  }
  const cancelBtn = active ? `<div class="btnbar"><button class="btn" id="selfUpdCancel">${icon('close')} 取消下载</button></div>` : '';
  return `<div class="set-group" style="padding:14px 18px">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px"><b style="color:${color}">${escapeHtml(title)}</b><span>${pct}%</span></div>
    <div style="height:8px;border-radius:99px;background:rgba(255,255,255,.12);overflow:hidden"><div style="height:100%;width:${pct}%;border-radius:99px;background:linear-gradient(90deg,#5b7cfa,#8b5cf6);transition:width .25s ease"></div></div>
    <div class="dev-note" style="margin-top:8px">${selfUpdBytes(j.done)} / ${selfUpdBytes(j.total)} · ${pct}%</div>
    ${body}${cancelBtn}
  </div>`;
}
extendSetPage('update', () => sGroup('ploxOS 系统升级', [
  sRow({ icon: 'cloud', cls: 'blue', title: '检查 ploxOS 新版本', sub: '通过 GitHub 更新清单检查版本、更新日志与新版分卷下载地址', id: 'selfUpdBtn' }),
], '系统更新会先检测 ploxOS 自身版本，再配合 Debian 安全包升级。自 v4.49 起升级包在应用内分卷下载、合并并校验 SHA256，不再跳转失效的 ISO 直链。') +
  `<div id="selfUpdBox"></div><div id="selfUpdProg" style="margin-top:12px"></div>`, () => {
  const box = $('#selfUpdBox');
  let curInfo = null;
  function renderProg(j) { const el = $('#selfUpdProg'); if (!el) return; el.innerHTML = (!j || j.state === 'idle') ? '' : selfUpdJobHtml(j); }
  async function refreshJob(tick) {
    if (!document.getElementById('selfUpdProg')) { if (selfUpdPoll) { clearInterval(selfUpdPoll); selfUpdPoll = null; } return; }
    const s = await api('/api/extras/update/download').catch(() => null);
    if (!s || !s.ok) return;
    const j = s.job || {};
    renderProg(j);
    if (['downloading', 'merging', 'verifying'].includes(j.state)) {
      if (!selfUpdPoll && !tick) selfUpdPoll = setInterval(() => refreshJob(true), 700);
    } else if (selfUpdPoll) { clearInterval(selfUpdPoll); selfUpdPoll = null; }
  }
  const prog = $('#selfUpdProg');
  if (prog) prog.onclick = e => { if (e.target.closest('#selfUpdCancel')) api('/api/extras/update/cancel', { method: 'POST' }).catch(() => null); };
  refreshJob();
  $('#selfUpdBtn')?.addEventListener('click', async () => {
    if (box) box.innerHTML = '<div class="dev-note">正在检查更新…</div>';
    const r = await api('/api/extras/update/check').catch(() => null);
    if (!box) return;
    if (!r || !r.ok) { box.innerHTML = `<div class="dev-note">${escapeHtml((r && r.error) || '检查失败（可能离线）')}</div>`; return; }
    curInfo = r;
    const dl = r.downloads || {};
    const stateTxt = r.update_available ? '<span style="color:#7aa2ff">· 有更新</span>' : (r.ahead ? '· 当前为预览版' : '· 已是最新');
    box.innerHTML = `<div class="set-group">
      <div class="set-row"><span class="k">当前版本</span><span class="v">v${escapeHtml(r.current || '4.67')}</span></div>
      <div class="set-row"><span class="k">最新版本</span><span class="v">${escapeHtml(r.latest || '未知')} ${stateTxt}</span></div>
      ${r.date ? `<div class="set-row"><span class="k">发布日期</span><span class="v">${escapeHtml(r.date)}</span></div>` : ''}
      ${r.zip_bytes ? `<div class="set-row"><span class="k">升级包（分卷合计）</span><span class="v">${escapeHtml(selfUpdBytes(r.zip_bytes))} · 2 个分卷</span></div>` : ''}
    </div>
    ${r.notes ? `<div class="store-note">${icon('info')}${escapeHtml(r.notes)}</div>` : ''}
    ${r.update_available ? `<div class="dev-note">应用内下载会依次获取 .zip.001 / .zip.002 分卷并自动合并，再用 Release 的 SHA256 清单校验完整性；文件保存到 ~/.cache/ploxos-updates/v${escapeHtml(r.latest || '')}/，支持断点续传。</div>` : (r.ahead ? '<div class="dev-note">当前运行的版本比线上清单更新，无需下载。</div>' : '<div class="dev-note">当前已是最新版本。</div>')}
    <div class="btnbar">
      ${r.update_available ? `<button class="btn primary" id="selfUpdDownload">${icon('download')} 应用内下载并校验</button>` : ''}
      <button class="btn" id="selfUpdLink">打开发布页</button>
      ${dl.sha256 ? `<button class="btn" id="selfUpdSha">查看 SHA256 文件</button>` : ''}
    </div>`;
    $('#selfUpdLink')?.addEventListener('click', () => { const u = r.url || dl.page || 'https://github.com/sishangqu/ploxOS/releases'; if (window.open) window.open(u, '_blank'); else location.href = u; });
    $('#selfUpdSha')?.addEventListener('click', () => { if (dl.sha256) { if (window.open) window.open(dl.sha256, '_blank'); else location.href = dl.sha256; } });
    $('#selfUpdDownload')?.addEventListener('click', async () => {
      const btn = $('#selfUpdDownload'); if (btn) { btn.disabled = true; btn.textContent = '正在启动下载任务…'; }
      const res = await api('/api/extras/update/download', { method: 'POST' }).catch(() => null);
      if (!res || !res.ok) {
        toast((res && res.error) || '无法启动下载');
        if (btn) { btn.disabled = false; btn.textContent = '应用内下载并校验'; }
        if (res && res.job) renderProg(res.job);
        return;
      }
      renderProg(res.job || { state: 'downloading', percent: 0 });
      if (selfUpdPoll) clearInterval(selfUpdPoll);
      selfUpdPoll = setInterval(() => refreshJob(true), 700);
    });
  });
});

/* 蓝牙完整面板覆盖 */
SET_PAGES.bluetooth = {
  title: '蓝牙',
  render: () => `<div class="set-group">
      <div class="set-row"><span class="k">蓝牙</span><span class="v" id="btFullState">正在检测…</span>
        <button class="hs-switch" id="btFullPower" style="margin-left:8px"></button></div>
    </div>
    <div class="btnbar"><button class="btn primary" id="btScanBtn">${icon('search')} 扫描附近设备</button>
      <button class="btn" id="btRefreshBtn">${icon('restart')} 刷新</button></div>
    <div class="dev-note" id="btNote"></div>
    <div class="dev-sec-title">已配对设备</div>
    <div class="dev-list" id="btDevices"><div class="media-empty">读取中…</div></div>
    <div class="dev-sec-title">音频设备（耳机 / 音箱）</div>
    <div class="dev-list" id="btAudio"><div class="media-empty">读取中…</div></div>
    <div class="dev-sec-title">输入设备（键盘 / 鼠标）</div>
    <div class="dev-list" id="btInputs"><div class="media-empty">读取中…</div></div>
    <pre class="store-log" id="btLog" hidden></pre>`,
  bind: async () => {
    const refresh = async () => {
      const d = await api('/api/extras/bluetooth').catch(() => null);
      const st = $('#btFullState'); if (!st) return;
      const sw = $('#btFullPower'); const note = $('#btNote'); const log = $('#btLog');
      if (!d || !d.ok) { st.textContent = '读取失败'; return; }
      st.textContent = !d.available ? '不可用' : (d.powered ? '已开启 · ' + (d.controller || '') : '已关闭');
      if (sw) { sw.classList.toggle('on', !!d.powered); sw.disabled = !d.available; sw.onclick = async () => {
        const r = await api('/api/bluetooth/power', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ on: !d.powered }) }).catch(() => null);
        toast(r && r.ok ? '已切换蓝牙' : ((r && r.error) || '操作失败')); refresh();
      }; }
      if (note) note.textContent = d.available ? (d.discovering ? '正在扫描附近设备…' : '可配对音频设备与键鼠；点击设备右侧按钮操作。') : ((d.error || '未检测到蓝牙适配器') + '（可在终端执行 sudo apt install bluez 安装工具）');
      const list = (arr, boxId) => {
        const el = $(boxId); if (!el) return;
        el.innerHTML = (arr || []).length ? arr.map(x => `<div class="dev-item">
          <div class="dev-item-main"><b>${escapeHtml(x.name || x.mac || '')}</b>
            <em>${escapeHtml(x.mac || '')}${x.connected ? ' · 已连接' : ''}${x.paired ? ' · 已配对' : ''}${x.trusted ? ' · 已信任' : ''}${x.type && x.type !== 'unknown' ? ' · ' + escapeHtml(x.type) : ''}</em></div>
          <div class="dev-item-acts">
            ${!x.paired ? `<button class="mini" data-bt-act="pair" data-bt-mac="${escapeHtml(x.mac)}">配对</button>` : ''}
            ${!x.connected ? `<button class="mini" data-bt-act="connect" data-bt-mac="${escapeHtml(x.mac)}">连接</button>` : `<button class="mini" data-bt-act="disconnect" data-bt-mac="${escapeHtml(x.mac)}">断开</button>`}
            ${x.trusted ? '' : `<button class="mini" data-bt-act="trust" data-bt-mac="${escapeHtml(x.mac)}">信任</button>`}
            <button class="mini danger" data-bt-act="remove" data-bt-mac="${escapeHtml(x.mac)}">移除</button>
            <button class="mini danger" data-bt-act="block" data-bt-mac="${escapeHtml(x.mac)}">忽略</button>
          </div></div>`).join('') : '<div class="media-empty">暂无设备</div>';
        $$('[data-bt-act]', el).forEach(b => b.addEventListener('click', async () => {
          const r = await api('/api/extras/bluetooth/action', { method: 'POST', headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ action: b.dataset.btAct, mac: b.dataset.btMac }) }).catch(() => null);
          if (log) { log.hidden = false; log.textContent = (r && (r.log || r.error)) || '无输出'; }
          toast(r && r.ok ? '操作完成' : ((r && r.error) || '操作失败'));
          setTimeout(refresh, 600);
        }));
      };
      list(d.devices || [], '#btDevices');
      list(d.audio || [], '#btAudio');
      list(d.inputs || [], '#btInputs');
      const sr = $('#btRefreshBtn'); if (sr) sr.onclick = refresh;
      const sb = $('#btScanBtn'); if (sb) sb.onclick = async () => {
        sb.disabled = true;
        if (log) { log.hidden = false; log.textContent = '正在扫描附近蓝牙设备（5 秒）…'; }
        const r = await api('/api/extras/bluetooth/scan', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ seconds: 5 }) }).catch(() => null);
        if (sb && sb.isConnected) sb.disabled = false;
        if (log) { log.hidden = false; log.textContent = r && r.ok ? ('发现 ' + ((r.devices || []).length) + ' 个新设备') : ((r && r.error) || '扫描失败'); }
        if (r && r.ok && log) log.textContent += '\n' + (r.devices || []).map(x => x.name + '  ' + x.mac).join('\n');
        refresh();
      };
    };
    refresh();
  },
};

/* v4.28 页面卸载清理：释放定时器与临时字幕 URL，降低长时间运行内存增长 */
window.addEventListener('pagehide', () => {
  try { stopDevTimer(); } catch (e) {}
  try { if (typeof transferStopPoll === 'function') transferStopPoll(); } catch (e) {}
  try { if (VIDEO_SUB_URL) URL.revokeObjectURL(VIDEO_SUB_URL); } catch (e) {}
});

/* ---------------- v4.26：嵌入窗口（?embed=<app>）启动与消息桥 ---------------- */
if (IS_EMBED) {
  document.addEventListener('pointerdown', () => {
    // v4.49：iframe 文档在 pointerdown 捕获阶段同步聚焦，避免 WebKit 首次点击只用于激活框架
    try { window.focus(); } catch (e) {}
    embedPost({ type: 'focus' });
  }, true);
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
      if (d.anims) { const a = String(d.anims); document.documentElement.dataset.animWin = a[0] || '1'; document.documentElement.dataset.animIsland = a[1] || '1'; document.documentElement.dataset.animPanel = a[2] || '1'; }
      return;
    }
    if (d.ploxCmd === 'appearance-refresh') {
      try { SET_PREFS = Object.assign({}, SET_PREF_DEFAULT, JSON.parse(localStorage.getItem(SET_PREF_KEY) || '{}')); } catch (e) {}
      applyUiPrefs();
      return;
    }
    if (d.ploxCmd === 'media-seek') {
      const ratio = Math.max(0, Math.min(1, Number(d.ratio) || 0));
      if (EMBED_APP === 'music') {
        const a = musicAudio();
        if (a && isFinite(a.duration) && a.duration > 0) { try { a.currentTime = ratio * a.duration; } catch (e) {} }
      } else if (EMBED_APP === 'video') {
        const v = VIDEO_CTL.el;
        if (v && isFinite(v.duration) && v.duration > 0) { try { v.currentTime = ratio * v.duration; } catch (e) {} }
      }
      updateIsland();
      return;
    }
    if (d.ploxCmd !== 'music') return;
    if (EMBED_APP === 'music') {
      if (d.cmd === 'toggle') toggleMusic();
      else if (d.cmd === 'prev') musicNext(-1);
      else if (d.cmd === 'next') musicNext(1);
    } else if (EMBED_APP === 'video') {
      if (d.cmd === 'toggle' && VIDEO_CTL.toggle) VIDEO_CTL.toggle();
      else if (d.cmd === 'prev' && VIDEO_CTL.next) VIDEO_CTL.next(-1);
      else if (d.cmd === 'next' && VIDEO_CTL.next) VIDEO_CTL.next(1);
    }
  });
  setTimeout(bootEmbedApp, 0);
}

/* ---------------- v4.54：AI 工作台轻量浏览器（B 站搜索 / 本地 HTML 预览） ---------------- */
const AI_BROWSER_CSS = '<style>' +
  '.ai-browser{padding:14px;display:flex;flex-direction:column;gap:10px;height:100%;box-sizing:border-box;overflow:auto}' +
  '.ab-bar{display:flex;gap:8px;align-items:center}' +
  '.ab-bar input{flex:1;min-width:0;padding:10px 12px;border-radius:10px;border:1px solid rgba(128,128,150,.35);background:rgba(128,128,150,.12);color:inherit;font-size:14px;outline:none}' +
  '.ab-bar input:focus{border-color:#6b8cff;box-shadow:0 0 0 2px rgba(107,140,255,.2)}' +
  '.ab-bar button{padding:10px 16px;border-radius:10px;border:0;background:#5b6cff;color:#fff;font-weight:600;cursor:pointer}' +
  '.ab-hint{font-size:12px;opacity:.6}' +
  '.ab-results{display:flex;flex-direction:column;gap:10px}' +
  '.ab-card{padding:12px 14px;border-radius:14px;background:rgba(128,128,150,.1);border:1px solid rgba(128,128,150,.18)}' +
  '.ab-title{font-weight:700;font-size:14px;line-height:1.45;margin-bottom:4px}' +
  '.ab-meta{font-size:12px;opacity:.65;margin-bottom:6px}' +
  '.ab-desc{font-size:13px;line-height:1.55;opacity:.88;white-space:pre-wrap;word-break:break-word}' +
  '.ab-preview-wrap{display:flex;flex-direction:column;gap:8px;flex:1;min-height:0}' +
  '.ab-preview-bar{display:flex;align-items:center;gap:8px;font-size:12px;opacity:.9;flex-wrap:wrap}' +
  '.ab-preview-bar button{padding:4px 10px;border-radius:8px;border:1px solid rgba(128,128,150,.35);background:rgba(128,128,150,.12);color:inherit;cursor:pointer;font-size:12px}' +
  '.ab-preview-frame{width:100%;height:420px;min-height:300px;border:1px solid rgba(128,128,150,.25);border-radius:14px;background:#fff}' +
  '</style>';

function aiBrowserLoadTabs() {
  try {
    const arr = JSON.parse(localStorage.getItem('plox.ai.browser.tabs') || '[]');
    if (!Array.isArray(arr)) return [];
    return arr.filter(t => t && typeof t.url === 'string' && t.url).slice(-100).map((t, i) => ({
      id: String(t.id || ('tab_' + i)),
      url: String(t.url).slice(0, 500),
      title: String(t.title || t.url).slice(0, 120),
      kind: String(t.kind || 'web').slice(0, 20),
      lastUsed: Number(t.lastUsed) || Date.now(),
      uses: Math.max(1, parseInt(t.uses, 10) || 1),
    }));
  } catch (e) { return []; }
}
function aiBrowserPersistTabs(tabs) {
  try { localStorage.setItem('plox.ai.browser.tabs', JSON.stringify((tabs || []).slice(-100))); } catch (e) {}
}
function aiBrowserAddTab(tab) {
  if (!state.aiBrowser) state.aiBrowser = { results: [], q: '', tabs: aiBrowserLoadTabs() };
  const tabs = Array.isArray(state.aiBrowser.tabs) ? state.aiBrowser.tabs : (state.aiBrowser.tabs = aiBrowserLoadTabs());
  const url = String((tab && tab.url) || '').trim().slice(0, 500);
  if (!url) return null;
  const now = Date.now();
  let cur = tabs.find(t => t.url === url);
  if (cur) {
    cur.lastUsed = now; cur.uses = (cur.uses || 1) + 1;
    if (tab.title) cur.title = String(tab.title).slice(0, 120);
  } else {
    cur = { id: 'tab_' + now.toString(36) + '_' + Math.random().toString(36).slice(2, 6),
      url, title: String((tab && tab.title) || url).slice(0, 120),
      kind: String((tab && tab.kind) || 'web').slice(0, 20), lastUsed: now, uses: 1 };
    tabs.push(cur);
  }
  aiBrowserPersistTabs(tabs);
  return cur;
}
function aiBrowserTidyTabs(opts) {
  opts = opts || {};
  const tabs = aiBrowserLoadTabs();
  const dup = opts.duplicates !== false;
  const days = Number(opts.unused_days);
  const unusedMs = (isFinite(days) && days > 0 ? days : 7) * 86400000;
  const now = Date.now();
  const sorted = tabs.slice().sort((a, b) => (Number(b.lastUsed) || 0) - (Number(a.lastUsed) || 0));
  const seen = new Set();
  const keep = [], closed = [];
  for (const t of sorted) {
    const url = String(t.url || '');
    let reason = '';
    if (dup && seen.has(url)) reason = 'duplicate';
    else if (now - (Number(t.lastUsed) || 0) > unusedMs) reason = 'unused';
    if (reason) closed.push(Object.assign({}, t, { close_reason: reason }));
    else { if (dup) seen.add(url); keep.push(t); }
  }
  aiBrowserPersistTabs(keep);
  if (state.aiBrowser) state.aiBrowser.tabs = keep;
  return { before: tabs.length, after: keep.length, closed, remaining: keep };
}

function _aiBrowserHtmlTitle(html) {
  const m = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(String(html || ''));
  return m ? m[1].replace(/\s+/g, ' ').trim().slice(0, 80) : '';
}

function aiBrowserRender() {
  const res = document.getElementById('abResults');
  if (!res) return;
  const st = state.aiBrowser || { results: [], loading: false, error: '' };
  const wrap = document.getElementById('abPreviewWrap');
  const frame = document.getElementById('abPreviewFrame');
  const info = document.getElementById('abPreviewPath');
  if (st.preview && frame && wrap) {
    res.style.display = 'none';
    wrap.style.display = 'flex';
    if (info) info.textContent = '本地预览：' + st.preview.path + '（' + st.preview.bytes + ' 字符）';
    if (frame.dataset.srcdocHash !== String(st.preview.ts || st.preview.path)) {
      frame.dataset.srcdocHash = String(st.preview.ts || st.preview.path);
      if (st.preview.is_html) frame.srcdoc = st.preview.html;
      else frame.srcdoc = '<!DOCTYPE html><html><body style="margin:0;background:#111;color:#eee"><pre style="white-space:pre-wrap;padding:14px;font:13px/1.6 monospace">' +
        escapeHtml(st.preview.html || '') + '</pre></body></html>';
    }
    return;
  }
  if (wrap) wrap.style.display = 'none';
  res.style.display = '';
  if (st.loading) { res.innerHTML = '<div class="media-empty">正在搜索 B 站…</div>'; return; }
  if (st.error) { res.innerHTML = '<div class="media-empty">' + escapeHtml(st.error) + '</div>'; return; }
  const list = st.results || [];
  if (!list.length) { res.innerHTML = '<div class="media-empty">输入关键词搜索 B 站视频，或打开本地 HTML 文件预览</div>'; return; }
  res.innerHTML = list.map((r, i) =>
    '<div class="ab-card" data-bvid="' + escapeHtml(r.bvid || '') + '">' +
    '<div class="ab-title">' + (i + 1) + '. 《' + escapeHtml(r.title || '') + '》</div>' +
    '<div class="ab-meta">' + escapeHtml(r.author || '') + (r.duration ? ' · ' + escapeHtml(r.duration) : '') + '</div>' +
    '<div class="ab-desc">' + escapeHtml(r.description || '') + '</div></div>'
  ).join('');
}

async function aiBrowserSearch(q) {
  q = String(q || '').trim();
  if (!q) return { ok: false, error: '请输入搜索关键词' };
  if (!state.aiBrowser) state.aiBrowser = { results: [] };
  const st = state.aiBrowser;
  st.q = q; st.loading = true; st.error = ''; st.preview = null;
  const inp = document.getElementById('abQuery');
  if (inp) inp.value = q;
  aiBrowserRender();
  try {
    const r = await api('/api/browser/search?q=' + encodeURIComponent(q) + '&limit=5');
    if (!r || r.ok === false) throw new Error((r && r.error) || '搜索失败');
    const results = (r.results || []).map(x => ({
      title: x.title || '', description: x.description || '', author: x.author || '',
      duration: x.duration || '', bvid: x.bvid || '', url: x.url || '',
    }));
    st.results = results; st.query = q; st.ts = r.fetched_at || 0; st.loading = false;
    aiBrowserAddTab({ kind: 'search', title: 'B站搜索：' + q,
      url: 'https://www.bilibili.com/search?keyword=' + encodeURIComponent(q) });
    try { localStorage.setItem('plox.ai.browser.last', JSON.stringify({ query: q, results, ts: st.ts })); } catch (e) {}
    aiBrowserRender();
    return { ok: true, site: 'bilibili', query: q, count: results.length, results };
  } catch (e) {
    st.loading = false; st.error = String((e && e.message) || e || '搜索失败');
    aiBrowserRender();
    throw e;
  }
}
window.__ploxAIBrowserSearch = aiBrowserSearch;

async function aiBrowserOpenPath(path) {
  path = String(path || '').trim();
  if (!path) throw new Error('需要文件绝对路径');
  if (!path.startsWith('/')) throw new Error('路径必须是绝对路径');
  if (!state.aiBrowser) state.aiBrowser = { results: [], q: '' };
  const st = state.aiBrowser;
  const r = await api('/api/fs/read?path=' + encodeURIComponent(path));
  if (!r || r.ok === false) throw new Error((r && r.error) || '读取文件失败');
  const text = String(r.content == null ? '' : r.content);
  const isHtml = /\.html?$/i.test(path) || /^\s*(<!doctype html|<html|<style)/i.test(text);
  const title = isHtml ? _aiBrowserHtmlTitle(text) : '';
  st.preview = { path, html: text, bytes: text.length, is_html: isHtml, title, ts: Date.now() };
  st.loading = false; st.error = '';
  aiBrowserAddTab({ kind: 'preview', title: title || path.split('/').pop() || path, url: 'file://' + path, path });
  try {
    localStorage.setItem('plox.ai.browser.last_preview', JSON.stringify({
      path, bytes: text.length, is_html: isHtml, title, ts: st.preview.ts,
    }));
  } catch (e) {}
  aiBrowserRender();
  return { ok: true, path, bytes: text.length, is_html: isHtml, title, preview: true };
}
window.__ploxAIBrowserOpenPath = aiBrowserOpenPath;
window.__ploxAIBrowserState = function () {
  const st = state.aiBrowser || {};
  const p = st.preview || null;
  const tabs = Array.isArray(st.tabs) ? st.tabs : aiBrowserLoadTabs();
  return p ? { mode: 'preview', preview: { path: p.path, bytes: p.bytes, is_html: p.is_html, title: p.title || '' }, tab_count: tabs.length }
           : { mode: 'search', query: st.query || '', results: (st.results || []).slice(0, 8), tab_count: tabs.length };
};
window.__ploxAIBrowserTabs = function () { return aiBrowserLoadTabs(); };
window.__ploxAIBrowserTidy = aiBrowserTidyTabs;

function openAIBrowser(q) {
  state.aiBrowser = { q: String(q || ''), results: [], loading: false, error: '', ts: 0, preview: null,
    tabs: aiBrowserLoadTabs() };
  openPanel('浏览器', '');
  const body = $('#panelBody');
  if (!body) return;
  body.innerHTML = AI_BROWSER_CSS +
    '<div class="ai-browser"><div class="ab-bar">' +
    '<input id="abQuery" type="search" autocomplete="off" placeholder="搜索 B 站视频，或打开本地 HTML 预览" value="' + escapeHtml(String(q || '')) + '">' +
    '<button id="abGo" type="button">搜索</button></div>' +
    '<div class="ab-hint">ploxOS 轻量浏览器（AI 工作台）：搜索 B 站视频 / 预览本地 HTML 卡片页面</div>' +
    '<div id="abResults" class="ab-results"></div>' +
    '<div id="abPreviewWrap" class="ab-preview-wrap" style="display:none">' +
    '<div class="ab-preview-bar"><b>预览</b><span id="abPreviewPath"></span>' +
    '<button id="abBackSearch" type="button">返回搜索</button></div>' +
    '<iframe id="abPreviewFrame" class="ab-preview-frame" sandbox="allow-scripts"></iframe></div></div>';
  const go = () => {
    const inp = document.getElementById('abQuery');
    if (inp) aiBrowserSearch(inp.value).catch(() => {});
  };
  const btn = document.getElementById('abGo');
  if (btn) btn.addEventListener('click', go);
  const inp = document.getElementById('abQuery');
  if (inp) inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); go(); } });
  const back = document.getElementById('abBackSearch');
  if (back) back.addEventListener('click', () => {
    if (state.aiBrowser) state.aiBrowser.preview = null;
    aiBrowserRender();
  });
  aiBrowserRender();
  if (String(q || '').trim()) aiBrowserSearch(q).catch(() => {});
}

/* ---------------- v4.54：AI 工作台截图工具 ---------------- */
const AI_SHOT_CSS = '<style>' +
  '.shot-app{padding:16px;display:flex;flex-direction:column;gap:12px;height:100%;box-sizing:border-box;overflow:auto}' +
  '.shot-bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}' +
  '.shot-btn{padding:10px 18px;border-radius:12px;border:0;background:#5b6cff;color:#fff;font-weight:700;cursor:pointer}' +
  '.shot-btn:disabled{opacity:.6;cursor:default}' +
  '.shot-info{font-size:12px;opacity:.75;word-break:break-all}' +
  '.shot-preview{max-width:100%;border-radius:12px;border:1px solid rgba(128,128,150,.28);display:none}' +
  '</style>';

function _renderShotInfo(data) {
  const info = document.getElementById('shotInfo');
  const img = document.getElementById('shotPreview');
  if (!data) return;
  if (info) info.textContent = '已保存：' + data.path + '（' + data.bytes + ' 字节，' + (data.captured_at || '') + '）';
  if (img) {
    img.src = (data.url || '/api/ai/screenshot') + '?ts=' + Date.now();
    img.style.display = 'block';
  }
}
async function screenshotCapture(arg) {
  const opts = (arg && typeof arg === 'object') ? arg : {};
  const dir = opts.dir || state.shotDir || '/home/user/Desktop/screenshot';
  const body = { dir };
  if (opts.prefix) body.prefix = opts.prefix;
  if (opts.filename) body.filename = opts.filename;
  const r = await api('/api/screenshot/capture', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  });
  if (!r || r.ok === false) throw new Error((r && r.error) || '截图失败');
  state.shot = r;
  try { localStorage.setItem('plox.ai.screenshot.last', JSON.stringify(r)); } catch (e) {}
  _renderShotInfo(r);
  return r;
}
window.__ploxAIScreenshotCapture = screenshotCapture;

function openScreenshotTool(arg) {
  state.shotDir = String(arg || '').trim() || '/home/user/Desktop/screenshot';
  openPanel('截图工具', '');
  const body = $('#panelBody');
  if (!body) return;
  body.innerHTML = AI_SHOT_CSS +
    '<div class="shot-app"><div class="shot-bar">' +
    '<button id="shotBtn" class="shot-btn" type="button">截取当前屏幕</button>' +
    '<span class="shot-info">保存到：' + escapeHtml(state.shotDir) + '（文件名带当前时间）</span></div>' +
    '<div id="shotInfo" class="shot-info">点击按钮截取当前屏幕</div>' +
    '<img id="shotPreview" class="shot-preview" alt="屏幕截图预览"></div>';
  const btn = document.getElementById('shotBtn');
  if (btn) btn.addEventListener('click', () => {
    btn.disabled = true;
    screenshotCapture().catch(e => { const i = document.getElementById('shotInfo'); if (i) i.textContent = '截图失败：' + String((e && e.message) || e); })
      .finally(() => { btn.disabled = false; });
  });
  try {
    const last = JSON.parse(localStorage.getItem('plox.ai.screenshot.last') || 'null');
    if (last && last.path) _renderShotInfo(last);
  } catch (e) {}
}

function bootEmbedApp() {
  const app = EMBED_APP;
  const arg = EMBED_ARG;
  applyUiPrefs();
  loadWallpaper();
  embedPost({ type: 'ready' });
  try {
    if (app === 'guard') { openGuard().catch(() => {}); return; }
    if (app === 'defaults') { openDefaultApps(); return; }
    if (app === 'net') { openNetworkSettings(); return; }
    if (app === 'image') { openImageViewer(arg || ''); return; }
    if (app === 'ppt') { openPresentation(arg || ''); return; }
    if (app === 'video') { openMediaPlayer('video', arg || ''); return; }
    if (app === 'music') { openMediaPlayer('music', arg || ''); return; }
    if (app === 'editor') {
      if (arg) openFileInEditor(arg).catch(() => openEditor());
      else openEditor();
      return;
    }
    if (app === 'files') { openFiles(arg || ''); return; }
    if (app === 'browser') { openAIBrowser(arg || ''); return; }
    if (app === 'screenshot') { openScreenshotTool(arg || ''); return; }
    if (app === 'transfer') { openTransfer(arg || ''); return; }
    if (app === 'compat') { openCompat(); return; }
    openAppLocal(app, arg ? { arg } : undefined);
  } catch (e) {
    openPanel('应用', '');
    const body = $('#panelBody');
    if (body) body.innerHTML = '<div class="media-empty">应用启动失败：' + escapeHtml(String(e && e.message || e)) + '</div>';
  }
}
