/* ploxOS v4.67 — 多窗口管理器（Windows 风格窗口按钮，分屏/铺屏内置在最大化按钮） */
(function () {
  if (typeof IS_EMBED !== 'undefined' && IS_EMBED) return;
  if (!document.getElementById('wm')) return;

  const WIC = {
    left: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="14" rx="2.6"/><path d="M12 5v14"/><path d="M6 8.6h3.2v6.8H6z" fill="currentColor" stroke="none" opacity=".5"/></svg>',
    right: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="14" rx="2.6"/><path d="M12 5v14"/><path d="M14.8 8.6H18v6.8h-3.2z" fill="currentColor" stroke="none" opacity=".5"/></svg>',
    top: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="14" rx="2.6"/><path d="M3.5 12h17"/><path d="M6.2 7.4h11.6v3.4H6.2z" fill="currentColor" stroke="none" opacity=".5"/></svg>',
    bottom: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="14" rx="2.6"/><path d="M3.5 12h17"/><path d="M6.2 13.2h11.6v3.4H6.2z" fill="currentColor" stroke="none" opacity=".5"/></svg>',
    quad: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="14" rx="2.6"/><path d="M12 5v14M3.5 12h17"/><path d="M6 7.4h4.6v3.2H6z" fill="currentColor" stroke="none" opacity=".7"/></svg>',
    max: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 4H4v4.5M15.5 4H20v4.5M8.5 20H4v-4.5M15.5 20H20v-4.5"/></svg>',
    restore: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>',
    min: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M6 12h12"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/></svg>',
    pinTop: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16"/><path d="M12 19V9"/><path d="M7.5 13.5 12 9l4.5 4.5"/></svg>',
    pinBottom: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19h16"/><path d="M12 5v10"/><path d="M7.5 10.5 12 15l4.5-4.5"/></svg>',
    tile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3.5" y="5" width="7.2" height="14" rx="2"/><rect x="13.3" y="5" width="7.2" height="6.3" rx="2"/><rect x="13.3" y="12.7" width="7.2" height="6.3" rx="2"/></svg>',
    chev: '<svg viewBox="0 0 10 6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M1.5 1.5 5 4.5l3.5-3"/></svg>',
  };

  const EXTRA_APPS = {
    guard:    { id: 'guard',    name: '系统保护',   icon: 'shield', cls: 'g-settings', desc: '卡死自动恢复' },
    defaults: { id: 'defaults', name: '默认应用',   icon: 'apps',   cls: 'g-apps',     desc: '文件默认打开方式' },
    net:      { id: 'net',      name: '网络设置',   icon: 'wifi',   cls: 'g-net',      desc: 'WLAN 与有线网络' },
    compat:   { id: 'compat',   name: '兼容层',     icon: 'grid',   cls: 'g-settings', desc: 'Wine / AppImage' },
  };

  const wmEl = document.getElementById('wm');
  const wins = new Map();
  let focusedId = null;
  let zSeq = 10;
  let menuOpen = false;
  let layoutTimer = 0;
  let LAYOUT_LOCK = false;
  let LAYOUT_AGAIN = false;
  let LAST_LAYOUT_AT = 0;
  let lastActionAt = 0;
  let dragActive = false;
  let snapPreviewEl = null;
  let SNAP_ZONE = '';
  const RECENT_HISTORY = [];
  let WS_TOTAL = 2;
  let WS_NAMES = ['桌面 1', 'AI 工作台'];
  let WS_KINDS = ['normal', 'ai'];
  let AI_WS_INDEX = 1;
  let LAST_USER_WS = 0;
  let CURRENT_WS = 0;
  let WS_INITED = false;
  let WS_HUD_TIMER = 0;
  let AI_TASK = null;
  let AI_TASK_ACTIVE = false;
  const AI_ALLOWED = new Set(['assistant', 'files', 'vault', 'transfer', 'apps', 'market', 'terminal', 'settings',
    'calc', 'editor', 'image', 'ppt', 'devices', 'music', 'video', 'install', 'about', 'printer',
    'devtools', 'guard', 'defaults', 'net', 'compat', 'browser', 'screenshot']);
  const AI_TASK_LABELS = { idle: '空闲', active: '执行中', done: '已完成', cancelled: '已取消', error: '失败' };

  const AI_SRC = {
    win: { ready: null, loading: false, progress: 0, stage: '', using: false, open: false },
  };
  const QUAD_ORDER = ['tl', 'tr', 'bl', 'br'];
  const QUAD_LABEL = { tl: '左上', tr: '右上', bl: '左下', br: '右下' };
  const HALF_MODES = ['left', 'right', 'top', 'bottom'];
  let UI_MUSIC = { current: null, name: '', playing: false, progress: 0, app: '', kind: '', currentTime: 0, duration: 0, index: 0, total: 0 };

  function findApp(id) {
    if (!id) return null;
    return APPS.find(a => a.id === id) ||
      (Array.isArray(EXTERNAL) ? EXTERNAL.find(a => a.id === id) : null) ||
      EXTRA_APPS[id] || null;
  }

  function buildSrc(id, arg) {
    const theme = document.documentElement.dataset.theme || 'light';
    const motion = document.documentElement.dataset.motion || 'lite';
    let src = '/static/index.html?embed=' + encodeURIComponent(id) +
      '&theme=' + encodeURIComponent(theme) + '&motion=' + encodeURIComponent(motion);
    try {
      const p = JSON.parse(localStorage.getItem('nova.prefs') || '{}');
      const anims = [p.animWin !== false, p.animIsland !== false, p.animPanel !== false].map(v => v ? 1 : 0).join('');
      src += '&anims=' + anims;
    } catch (e) {}
    if (arg) src += '&arg=' + encodeURIComponent(arg);
    return src;
  }

  /* ---------------- v4.44：多工作桌面 ---------------- */
  function wsWins() {
    return [...wins.values()].filter(w => w.ws === CURRENT_WS);
  }

  function showWorkspaceHud() {
    if (!WS_INITED) return;
    const el = document.getElementById('wsHud');
    const txt = document.getElementById('wsHudText');
    if (!el) return;
    if (txt) txt.textContent = WS_NAMES[CURRENT_WS] || ('桌面 ' + (CURRENT_WS + 1));
    el.classList.remove('show');
    void el.offsetWidth;
    el.classList.add('show');
    clearTimeout(WS_HUD_TIMER);
    WS_HUD_TIMER = setTimeout(() => el.classList.remove('show'), 1400);
  }

  function clearVideoFsForHidden(ws) {
    let any = false;
    wins.forEach(w => {
      if (w.ws !== ws && w.videoFs) {
        w.videoFs = false;
        w.el.classList.remove('video-fs');
        const saved = w.videoPrev || { mode: 'auto', prevMode: 'auto' };
        w.mode = saved.mode || 'auto';
        w.prevMode = saved.prevMode || 'auto';
        w.videoPrev = null;
        rebuildControls(w);
        any = true;
      }
    });
    if (any && ![...wins.values()].some(x => x.videoFs)) document.body.classList.remove('video-fs-active');
  }

  function syncWinWsClasses(w) {
    const active = w.ws === CURRENT_WS;
    w.el.classList.toggle('ws-hidden', !active);
    // AI 工作台在后台运行时，AI 窗口离屏保活（可被语义层操作但不显示、不抢用户焦点）；
    // 任务结束后窗口被销毁，空闲时没有任何 AI 应用/iframe 资源。
    w.el.classList.toggle('ai-live', !active && !!w.ai && AI_TASK_ACTIVE);
    if (!active) w.el.classList.remove('focused');
  }

  function applyWSMetadata(info) {
    if (!info || info.ok === false) return;
    if (Array.isArray(info.names) && info.names.length) WS_NAMES = info.names.slice();
    if (Array.isArray(info.kinds) && info.kinds.length === WS_NAMES.length) WS_KINDS = info.kinds.slice();
    else WS_KINDS = WS_NAMES.map((n, i) => (i === WS_NAMES.length - 1 ? 'ai' : 'normal'));
    WS_TOTAL = Math.max(1, WS_NAMES.length);
    AI_WS_INDEX = (info.ai_index !== undefined && info.ai_index !== null) ? Number(info.ai_index) : WS_KINDS.indexOf('ai');
    if (!Number.isFinite(AI_WS_INDEX) || AI_WS_INDEX < 0) AI_WS_INDEX = WS_TOTAL - 1;
  }

  function applyWorkspaceLocal(n, opts) {
    if (!Number.isFinite(WS_TOTAL) || WS_TOTAL < 1) WS_TOTAL = 1;
    let to = Number(n);
    if (!Number.isFinite(to)) to = 0;
    to = ((Math.round(to) % WS_TOTAL) + WS_TOTAL) % WS_TOTAL;
    const o = opts || {};
    if (WS_INITED && to === CURRENT_WS && !o.force) return;
    closeLayoutPop(true);
    if (WS_INITED) clearVideoFsForHidden(to);
    CURRENT_WS = to;
    WS_INITED = true;
    if (to !== AI_WS_INDEX) LAST_USER_WS = to;
    document.body.classList.toggle('ai-desk-view', to === AI_WS_INDEX);
    let best = null;
    wins.forEach(w => {
      const active = w.ws === CURRENT_WS;
      const wasHidden = w.el.classList.contains('ws-hidden');
      syncWinWsClasses(w);
      if (!active) {
        w.el.classList.remove('ws-enter');
      } else {
        if (wasHidden && !o.init) {
          w.el.classList.remove('ws-enter');
          void w.el.offsetWidth;
          w.el.classList.add('ws-enter');
          setTimeout(() => w.el.classList.remove('ws-enter'), 280);
        }
        if (!w.min && (!best || w.z > best.z)) best = w;
      }
    });
    focusedId = best ? best.id : null;
    if (best) best.z = ++zSeq;
    wins.forEach(w => {
      w.el.classList.toggle('focused', w.id === focusedId && w.ws === CURRENT_WS);
      applyZ(w);
    });
    layout();
    updateChrome();
    syncIsland();
    syncAIDesk();
    if (menuOpen) renderWinMenu();
    if (!o.init) showWorkspaceHud();
  }

  /* v4.57：AI 提问窗口默认打开在主桌面；AI 工作台只承载隔离任务窗口与任务进程面板。 */
  function openAssistantOnDesktop(opts) {
    const target = (LAST_USER_WS >= 0 && LAST_USER_WS !== AI_WS_INDEX) ? LAST_USER_WS : 0;
    if (CURRENT_WS !== target) switchWorkspace(target);
    return openWin('assistant', opts || undefined);
  }

  function switchWorkspace(n, opts) {
    const o = opts || {};
    applyWorkspaceLocal(n, o);
    if (o.notifyServer !== false) {
      try {
        fetch('/api/workspaces/switch', { method: 'POST', headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ to: CURRENT_WS }) }).catch(() => {});
      } catch (e) {}
    }
  }

  function loadWorkspaceState() {
    try {
      fetch('/api/workspaces').then(r => r.json()).then(info => {
        if (!info || info.ok === false) return;
        applyWSMetadata(info);
        applyWorkspaceLocal(Number(info.current) || 0, { init: true, notifyServer: false });
        // v4.57：启动后在主桌面默认打开 AI 窗口（不切到 AI 工作台）
        if (!wins.has('assistant') && CURRENT_WS !== AI_WS_INDEX) {
          setTimeout(() => { try { openAssistantOnDesktop(); } catch (err) {} }, 40);
        }
      }).catch(() => {});
    } catch (e) {}
  }

  function syncWorkspaceMeta(c) {
    const oldCur = CURRENT_WS;
    const cur = Number(c.current);
    let remapped = false;
    if (Array.isArray(c.map) && c.map.length) {
      wins.forEach(w => {
        const nw = c.map[w.ws];
        if (nw !== undefined && nw !== null && nw !== w.ws) { w.ws = nw; remapped = true; }
      });
    }
    applyWSMetadata(c);
    if (!Number.isFinite(WS_TOTAL) || WS_TOTAL < 1) WS_TOTAL = 1;
    wins.forEach(w => { if (w.ws < 0 || w.ws >= WS_TOTAL) { w.ws = Number.isFinite(cur) ? cur : 0; remapped = true; } });
    const to = Number.isFinite(cur) ? ((cur % WS_TOTAL) + WS_TOTAL) % WS_TOTAL : oldCur;
    if (remapped || to !== CURRENT_WS || !WS_INITED) {
      applyWorkspaceLocal(to, { force: true });
    } else {
      syncAIDesk();
      if (menuOpen) renderWinMenu();
      updateChrome();
      showWorkspaceHud();
    }
  }

  /* v4.46：把窗口移动到指定工作桌面（Win11 任务视图 / 窗口菜单） */
  function moveWinToWorkspace(id, ws, opts) {
    const w = wins.get(String(id));
    if (!w) return false;
    const o = opts || {};
    const total = Math.max(1, WS_TOTAL);
    let target = Number(ws);
    if (!Number.isFinite(target)) return false;
    target = ((Math.round(target) % total) + total) % total;
    if (target === w.ws) return false;
    const targetName = WS_NAMES[target] || ('桌面 ' + (target + 1));
    try { if (w.videoFs) exitVideoFs(w); } catch (e) {}
    w.ws = target;
    if (target !== CURRENT_WS) {
      // 移出当前桌面：立即隐藏并重新整理当前桌面的窗口
      applyWorkspaceLocal(CURRENT_WS, { force: true, init: true, notifyServer: false });
    } else {
      w.min = false;
      w.el.classList.remove('min');
      applyWorkspaceLocal(target, { force: true, notifyServer: false });
    }
    toast('已将「' + (w.title || w.app.name) + '」移动到「' + targetName + '」');
    if (!o.fromServer) {
      try {
        fetch('/api/workspaces/move_window', { method: 'POST', headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ id: w.id, ws: target }) }).catch(() => {});
      } catch (e) {}
    }
    return true;
  }

  function layoutSoon() {
    clearTimeout(layoutTimer);
    layoutTimer = setTimeout(() => {
      if (LAYOUT_LOCK) { layoutSoon(); return; }
      layout();
    }, 50);
  }

  function gridRects(x, y, width, height, n) {
    if (n <= 0) return [];
    if (n === 1) return [{ x, y, w: width, h: height }];
    const gap = 12;
    let cols;
    if (n === 2) cols = 2;
    else if (n === 3) cols = 3;
    else if (n === 4) cols = 2;
    else cols = 3;
    const rows = Math.ceil(n / cols);
    const rowH = (height - gap * (rows - 1)) / rows;
    const out = [];
    let idx = 0;
    for (let r = 0; r < rows; r++) {
      const left = n - idx;
      const inRow = Math.min(cols, left);
      const cellW = (width - gap * (inRow - 1)) / inRow;
      for (let c = 0; c < inRow; c++) {
        out.push({ x: x + c * (cellW + gap), y: y + r * (rowH + gap), w: cellW, h: rowH });
      }
      idx += inRow;
    }
    return out;
  }

  function place(w, r) {
    w.el.style.left = Math.round(r.x) + 'px';
    w.el.style.top = Math.round(r.y) + 'px';
    w.el.style.width = Math.max(220, Math.round(r.w)) + 'px';
    w.el.style.height = Math.max(150, Math.round(r.h)) + 'px';
  }

  function layoutRegion(list, rect, opts) {
    if (!list.length) return;
    const o = opts || { allowLR: true, allowTB: true, allowQuad: true, suppress: {} };
    const suppress = o.suppress || {};
    const effMode = w => (suppress[w.mode] ? 'auto' : w.mode);
    const gap = 12;
    const byZ = list.slice().sort((a, b) => b.z - a.z);
    // 单个窗口：尊重显式分屏/四分模式，但不再做二次对半切分
    if (byZ.length === 1) {
      const w = byZ[0];
      const m = effMode(w);
      if (m === 'left') { place(w, { x: rect.x, y: rect.y, w: (rect.w - gap) / 2, h: rect.h }); return; }
      if (m === 'right') { const half = (rect.w - gap) / 2; place(w, { x: rect.x + half + gap, y: rect.y, w: half, h: rect.h }); return; }
      if (m === 'top') { place(w, { x: rect.x, y: rect.y, w: rect.w, h: (rect.h - gap) / 2 }); return; }
      if (m === 'bottom') { const half = (rect.h - gap) / 2; place(w, { x: rect.x, y: rect.y + half + gap, w: rect.w, h: half }); return; }
      if (m === 'quad') {
        const cw = (rect.w - gap) / 2, ch = (rect.h - gap) / 2;
        const c = QUAD_ORDER.includes(w.corner) ? w.corner : 'tl';
        const cell = {
          tl: { x: rect.x, y: rect.y, w: cw, h: ch },
          tr: { x: rect.x + cw + gap, y: rect.y, w: cw, h: ch },
          bl: { x: rect.x, y: rect.y + ch + gap, w: cw, h: ch },
          br: { x: rect.x + cw + gap, y: rect.y + ch + gap, w: cw, h: ch },
        }[c];
        place(w, cell); return;
      }
      place(w, rect);
      return;
    }
    if (o.allowLR) {
      const leftWin = byZ.find(w => effMode(w) === 'left') || null;
      const rightWin = byZ.find(w => effMode(w) === 'right') || null;
      const pick = leftWin || rightWin;
      if (pick) {
        const half = (rect.w - gap) / 2;
        const isLeft = !!leftWin;
        const pickRect = isLeft
          ? { x: rect.x, y: rect.y, w: half, h: rect.h }
          : { x: rect.x + half + gap, y: rect.y, w: half, h: rect.h };
        place(pick, pickRect);
        const restRect = isLeft
          ? { x: rect.x + half + gap, y: rect.y, w: half, h: rect.h }
          : { x: rect.x, y: rect.y, w: half, h: rect.h };
        const rest = byZ.filter(w => w !== pick);
        // 左右这一轴已经分配完毕：递归时不再按 left/right 二次切半，剩余窗口直接填满对侧半区或在该半区继续上下/四分
        layoutRegion(rest, restRect, {
          allowLR: false, allowTB: o.allowTB, allowQuad: o.allowQuad,
          suppress: Object.assign({}, suppress, { left: true, right: true }),
        });
        return;
      }
    }
    if (o.allowTB) {
      const topWin = byZ.find(w => effMode(w) === 'top') || null;
      const bottomWin = byZ.find(w => effMode(w) === 'bottom') || null;
      const pick = topWin || bottomWin;
      if (pick) {
        const half = (rect.h - gap) / 2;
        const isTop = !!topWin;
        const pickRect = isTop
          ? { x: rect.x, y: rect.y, w: rect.w, h: half }
          : { x: rect.x, y: rect.y + half + gap, w: rect.w, h: half };
        place(pick, pickRect);
        const restRect = isTop
          ? { x: rect.x, y: rect.y + half + gap, w: rect.w, h: half }
          : { x: rect.x, y: rect.y, w: rect.w, h: half };
        const rest = byZ.filter(w => w !== pick);
        layoutRegion(rest, restRect, {
          allowLR: false, allowTB: false, allowQuad: o.allowQuad,
          suppress: Object.assign({}, suppress, { top: true, bottom: true, left: true, right: true }),
        });
        return;
      }
    }
    const quads = o.allowQuad ? byZ.filter(w => effMode(w) === 'quad') : [];
    if (quads.length && list.length <= 4) {
      const cw = (rect.w - gap) / 2, ch = (rect.h - gap) / 2;
      const cells = {
        tl: { x: rect.x, y: rect.y, w: cw, h: ch },
        tr: { x: rect.x + cw + gap, y: rect.y, w: cw, h: ch },
        bl: { x: rect.x, y: rect.y + ch + gap, w: cw, h: ch },
        br: { x: rect.x + cw + gap, y: rect.y + ch + gap, w: cw, h: ch },
      };
      const used = {};
      quads.forEach(w => {
        let c = QUAD_ORDER.includes(w.corner) ? w.corner : 'tl';
        if (used[c]) c = QUAD_ORDER.find(k => !used[k]) || c;
        used[c] = w;
        place(w, cells[c]);
      });
      const rest = byZ.filter(w => effMode(w) !== 'quad');
      const free = QUAD_ORDER.filter(c => !used[c]);
      free.forEach((c, i) => {
        if (!rest.length) return;
        if (i === free.length - 1 && rest.length > 1) layoutRegion(rest.splice(0), cells[c], {
          allowLR: false, allowTB: false, allowQuad: false, suppress: {},
        });
        else place(rest.shift(), cells[c]);
      });
      return;
    }
    const rs = gridRects(rect.x, rect.y, rect.w, rect.h, list.length);
    byZ.forEach((w, i) => place(w, rs[i]));
  }

  function withLayoutLock(fn) {
    if (LAYOUT_LOCK) { LAYOUT_AGAIN = true; return; }
    LAYOUT_LOCK = true;
    try { fn(); } finally {
      setTimeout(() => {
        LAYOUT_LOCK = false;
        if (LAYOUT_AGAIN) { LAYOUT_AGAIN = false; layout(); }
      }, 110);
    }
  }

  function applyZ(w) {
    if (!w) return;
    let z = 100 + w.z;
    if (w.topmost) z = 9000 + w.z;
    else if (focusedId === w.id) z = 100 + w.z;
    else if (w.bottommost) z = 12 + (w.z % 40);
    w.el.style.zIndex = String(z);
  }

  function clampFree(w) {
    if (!w.free || !wmEl) return;
    const W = wmEl.clientWidth, H = wmEl.clientHeight;
    const minW = 240, minH = 160;
    w.free.w = Math.max(minW, Math.min(W - 8, w.free.w));
    w.free.h = Math.max(minH, Math.min(H - 8, w.free.h));
    w.free.x = Math.max(0, Math.min(W - w.free.w, w.free.x));
    w.free.y = Math.max(0, Math.min(H - w.free.h, w.free.y));
  }

  function layout() {
    if (!wmEl) return;
    const W = wmEl.clientWidth;
    const H = wmEl.clientHeight;
    if (W < 50 || H < 50) return;
    wins.forEach(w => {
      const active = w.ws === CURRENT_WS;
      const hidden = w.el.classList.contains('ws-hidden');
      if (active === hidden) syncWinWsClasses(w);
      if (!active) w.el.classList.remove('focused');
    });
    const visible = [...wins.values()].filter(w => w.ws === CURRENT_WS && !w.min);
    const tiledVisible = visible.filter(w => w.mode !== 'free');
    const freeWins = visible.filter(w => w.mode === 'free');
    visible.forEach(w => {
      w.el.classList.toggle('min', !!w.min);
      w.el.classList.toggle('maximized', w.mode === 'max');
      w.el.classList.toggle('free', w.mode === 'free');
    });
    freeWins.forEach(w => {
      if (w.free) { clampFree(w); place(w, w.free); }
      applyZ(w);
    });
    if (!tiledVisible.length) { reportWM(); return; }
    const maxWin = tiledVisible.slice().sort((a, b) => b.z - a.z).find(w => w.mode === 'max');
    if (maxWin) {
      place(maxWin, { x: 0, y: 0, w: W, h: H });
      const others = tiledVisible.filter(w => w !== maxWin);
      const rs = gridRects(0, 0, W, H, others.length);
      others.forEach((w, i) => place(w, rs[i]));
      tiledVisible.forEach(applyZ);
      reportWM();
      return;
    }
    layoutRegion(tiledVisible, { x: 0, y: 0, w: W, h: H });
    tiledVisible.forEach(applyZ);
    reportWM();
  }

  let reportTimer = 0;
  function wmWinMeta(w, virtualRect) {
    const r = w.el.getBoundingClientRect();
    const rect = virtualRect
      ? { x: 0, y: 0, w: Math.round(wmEl.clientWidth || window.innerWidth), h: Math.round(wmEl.clientHeight || window.innerHeight) }
      : { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) };
    return {
      id: w.id, app_id: w.app.id || '', name: w.app.name, title: w.title || w.app.name,
      ws: w.ws, ai: !!w.ai, host: !!w.host,
      icon: w.app.icon || 'apps', cls: w.app.cls || 'g-apps',
      min: !!w.min, focused: w.id === focusedId, mode: w.mode,
      topmost: !!w.topmost, bottommost: !!w.bottommost, rect,
    };
  }

  function reportWM() {
    clearTimeout(reportTimer);
    reportTimer = setTimeout(() => {
      try {
        const wr = wmEl.getBoundingClientRect();
        const list = [...wins.values()].filter(w => w.ws === CURRENT_WS).map(w => wmWinMeta(w, false));
        const aiList = [...wins.values()].filter(w => w.ai && !w.host).map(w => {
          const hiddenLive = w.ws !== CURRENT_WS && w.el.classList.contains('ai-live');
          return wmWinMeta(w, hiddenLive);
        });
        fetch('/api/wm/report', { method: 'POST', headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ wins: list, ai_wins: aiList, workspace: CURRENT_WS,
            viewport: { w: window.innerWidth, h: window.innerHeight },
            wm: { x: Math.round(wr.left), y: Math.round(wr.top), w: Math.round(wr.width), h: Math.round(wr.height) } }) }).catch(() => {});
      } catch (e) {}
    }, 160);
  }

  function snapPreview(zone) {
    if (!snapPreviewEl) {
      snapPreviewEl = document.createElement('div');
      snapPreviewEl.id = 'snapPreview';
      snapPreviewEl.className = 'snap-preview';
      wmEl.appendChild(snapPreviewEl);
    }
    SNAP_ZONE = zone || '';
    if (!zone) { snapPreviewEl.style.display = 'none'; return; }
    const W = wmEl.clientWidth, H = wmEl.clientHeight, g = 12;
    const rects = {
      left: { x: 0, y: 0, w: W / 2 - g / 2, h: H },
      right: { x: W / 2 + g / 2, y: 0, w: W / 2 - g / 2, h: H },
      top: { x: 0, y: 0, w: W, h: H / 2 - g / 2 },
      bottom: { x: 0, y: H / 2 + g / 2, w: W, h: H / 2 - g / 2 },
      tl: { x: 0, y: 0, w: W / 2 - g / 2, h: H / 2 - g / 2 },
      tr: { x: W / 2 + g / 2, y: 0, w: W / 2 - g / 2, h: H / 2 - g / 2 },
      bl: { x: 0, y: H / 2 + g / 2, w: W / 2 - g / 2, h: H / 2 - g / 2 },
      br: { x: W / 2 + g / 2, y: H / 2 + g / 2, w: W / 2 - g / 2, h: H / 2 - g / 2 },
    };
    const r = rects[zone]; if (!r) return;
    snapPreviewEl.style.display = 'block';
    snapPreviewEl.style.left = r.x + 'px';
    snapPreviewEl.style.top = r.y + 'px';
    snapPreviewEl.style.width = r.w + 'px';
    snapPreviewEl.style.height = r.h + 'px';
    snapPreviewEl.dataset.zone = zone;
  }

  function zoneForPoint(x, y, W, H) {
    const edge = 30, corner = 95;
    const nearL = x <= edge, nearR = x >= W - edge, nearT = y <= edge, nearB = y >= H - edge;
    if (x <= corner && y <= corner) return 'tl';
    if (x >= W - corner && y <= corner) return 'tr';
    if (x <= corner && y >= H - corner) return 'bl';
    if (x >= W - corner && y >= H - corner) return 'br';
    if (nearL) return 'left';
    if (nearR) return 'right';
    if (nearT) return 'top';
    if (nearB) return 'bottom';
    return '';
  }

  function bindWinDrag(w) {
    const grip = w.el.querySelector('.win-grip');
    if (!grip) return;
    grip.addEventListener('pointerdown', e => {
      if (e.button !== 0) return;
      e.preventDefault(); e.stopPropagation();
      focusWin(w.id);
      const wr = wmEl.getBoundingClientRect();
      const r = w.el.getBoundingClientRect();
      const start = { px: e.clientX, py: e.clientY, x: r.left - wr.left, y: r.top - wr.top, w: r.width, h: r.height };
      if (w.mode !== 'free') {
        if (w.videoFs) exitVideoFs(w);
        w.prevMode = w.mode;
        w.mode = 'free';
        w.free = { x: start.x, y: start.y, w: start.w, h: start.h };
        rebuildControls(w);
      }
      dragActive = true;
      w.el.classList.add('dragging');
      try { grip.setPointerCapture(e.pointerId); } catch (err) {}
      let raf = 0, lastEv = null;
      const onMove = ev => {
        lastEv = ev;
        if (raf) return;
        raf = requestAnimationFrame(() => {
          raf = 0;
          if (!lastEv) return;
          const W = wmEl.clientWidth, H = wmEl.clientHeight;
          const nx = Math.max(-w.free.w + 160, Math.min(W - 80, start.x + (lastEv.clientX - start.px)));
          const ny = Math.max(0, Math.min(H - 60, start.y + (lastEv.clientY - start.py)));
          w.free.x = nx; w.free.y = ny;
          w.el.style.left = Math.round(nx) + 'px';
          w.el.style.top = Math.round(ny) + 'px';
          const zone = zoneForPoint(lastEv.clientX - wr.left, lastEv.clientY - wr.top, W, H);
          snapPreview(zone);
        });
      };
      const finish = ev => {
        dragActive = false;
        w.el.classList.remove('dragging');
        try { grip.releasePointerCapture(e.pointerId); } catch (err) {}
        grip.removeEventListener('pointermove', onMove);
        grip.removeEventListener('pointerup', finish);
        grip.removeEventListener('pointercancel', finish);
        const zone = SNAP_ZONE;
        snapPreview('');
        lastActionAt = Date.now();
        withLayoutLock(() => {
          if (zone === 'left' || zone === 'right' || zone === 'top' || zone === 'bottom') {
            w.mode = zone;
            w.free = null;
            wsWins().forEach(o => { if (o !== w && o.mode === zone) { o.mode = 'auto'; rebuildControls(o); } });
          } else if (zone === 'tl' || zone === 'tr' || zone === 'bl' || zone === 'br') {
            w.mode = 'quad'; w.corner = zone; w.free = null;
            wsWins().forEach(o => { if (o !== w && o.mode === 'quad' && o.corner === zone) { o.mode = 'auto'; rebuildControls(o); } });
          } else {
            clampFree(w);
          }
          rebuildControls(w);
          layout();
          focusWin(w.id);
          updateChrome();
        });
      };
      grip.addEventListener('pointermove', onMove);
      grip.addEventListener('pointerup', finish);
      grip.addEventListener('pointercancel', finish);
    });
  }

  function rebuildControls(w) {
    const ctl = w.el.querySelector('.win-ctl');
    if (!ctl) return;
    const maxOn = w.mode === 'max';
    const btn = (act, iconSvg, title, on) =>
      '<button class="wbtn' + (on ? ' on' : '') + '" data-wact="' + act + '" title="' + title + '" aria-label="' + title + '">' + iconSvg + '</button>';
    // v4.39：像 Windows 一样只保留 最小化 / 最大化 / 关闭 三个窗口按钮；
    // 分屏、四分屏与自动铺屏收进最大化按钮的悬停/点击布局面板。
    ctl.innerHTML =
      btn('min', WIC.min, '最小化', false) +
      '<button class="wbtn wmax' + (maxOn ? ' on' : '') + '" data-wact="max" aria-label="' + (maxOn ? '还原或调整分屏布局（悬停展开布局面板）' : '最大化或选择分屏布局（悬停展开布局面板）') + '" aria-haspopup="true">' +
        (maxOn ? WIC.restore : WIC.max) + '<span class="wchev" aria-hidden="true">' + WIC.chev + '</span></button>' +
      '<button class="wbtn wclose" data-wact="close" title="关闭应用" aria-label="关闭应用">' + WIC.close + '</button>';
    if (layoutPopWin === w.id && layoutPop && !layoutPop.hidden) {
      renderLayoutPop(w);
      requestAnimationFrame(() => placeLayoutPop(w));
    }
  }

  /* ---------------- v4.39：最大化按钮内置的分屏/铺屏布局面板 ---------------- */
  let layoutPop = null;
  let layoutPopWin = null;
  let layoutPopOpenTimer = 0;
  let layoutPopCloseTimer = 0;
  let layoutPopSuppressUntil = 0;

  function ensureLayoutPop() {
    if (layoutPop) return layoutPop;
    layoutPop = document.createElement('div');
    layoutPop.className = 'win-layout-pop';
    layoutPop.hidden = true;
    layoutPop.setAttribute('role', 'menu');
    layoutPop.setAttribute('aria-label', '分屏与铺屏布局');
    layoutPop.addEventListener('mouseenter', () => { clearTimeout(layoutPopCloseTimer); });
    layoutPop.addEventListener('mouseleave', () => scheduleLayoutPopClose());
    layoutPop.addEventListener('click', e => {
      const b = e.target.closest('[data-wact]');
      if (!b) return;
      e.stopPropagation();
      const act = b.dataset.wact;
      const id = layoutPopWin;
      if (act === 'movews') {
        const tws = Number(b.dataset.ws);
        closeLayoutPop(true);
        if (id) moveWinToWorkspace(id, tws);
        return;
      }
      closeLayoutPop(true);
      if (!id) return;
      if (act === 'tile') autoTileAll();
      else action(id, act);
    });
    wmEl.appendChild(layoutPop);
    return layoutPop;
  }

  function renderLayoutPop(w) {
    const pop = ensureLayoutPop();
    const maxOn = w.mode === 'max';
    const quadTitle = w.mode === 'quad'
      ? '四分屏 · ' + (QUAD_LABEL[w.corner] || '左上') + '（再次点击切换四角）'
      : '四分屏（点击切换左上/右上/左下/右下）';
    const item = (act, ic, label, on, title) =>
      '<button class="wlp-item' + (on ? ' on' : '') + '" data-wact="' + act + '" title="' + title + '" role="menuitem">' +
        '<span class="wlp-ico">' + ic + '</span><b>' + label + '</b></button>';
    pop.innerHTML =
      '<div class="wlp-head"><b>分屏与铺屏</b><em>' + escapeHtml(modeLabel(w)) + '</em></div>' +
      '<div class="wlp-grid">' +
        item('left', WIC.left, '左半屏', w.mode === 'left', '左分屏（再次点击取消）') +
        item('right', WIC.right, '右半屏', w.mode === 'right', '右分屏（再次点击取消）') +
        item('top', WIC.top, '上半屏', w.mode === 'top', '上半屏（再次点击取消）') +
        item('bottom', WIC.bottom, '下半屏', w.mode === 'bottom', '下半屏（再次点击取消）') +
        item('quad', WIC.quad, '四分屏', w.mode === 'quad', quadTitle) +
      '</div>' +
      '<button class="wlp-tile" data-wact="tile" role="menuitem"><span class="wlp-ico">' + WIC.tile + '</span>' +
        '<span class="wlp-tile-txt"><b>自动铺屏</b><em>整理所有可见窗口；最小化窗口不参与</em></span></button>' +
      '<div class="wlp-move"><div class="wlp-move-h"><b>移动到工作桌面</b><span>点击放置</span></div>' +
        '<div class="wlp-move-grid">' +
          WS_NAMES.map(function (nm, i) {
            const on = i === CURRENT_WS;
            return '<button class="wlp-mini wlp-desk' + (on ? ' on' : '') + '" data-wact="movews" data-ws="' + i + '"' +
              (on ? ' disabled' : '') + ' title="' + (on ? '窗口已在当前桌面' : '移动到 ' + escapeHtml(nm)) + '" role="menuitem">' +
              escapeHtml(nm) + '</button>';
          }).join('') +
        '</div></div>' +
      '<div class="wlp-foot">' +
        '<button class="wlp-mini' + (w.topmost ? ' on' : '') + '" data-wact="pinTop" role="menuitem">' + (w.topmost ? '取消置顶' : '窗口置顶') + '</button>' +
        '<button class="wlp-mini' + (w.bottommost ? ' on' : '') + '" data-wact="pinBottom" role="menuitem">' + (w.bottommost ? '取消置底' : '窗口置底') + '</button>' +
        '<button class="wlp-mini" data-wact="max" role="menuitem">' + (maxOn ? '还原窗口' : '最大化') + '</button>' +
      '</div>';
  }

  function placeLayoutPop(w) {
    if (!layoutPop || layoutPop.hidden) return;
    const ctl = w.el.querySelector('.win-ctl');
    const btn = w.el.querySelector('.wmax');
    if (!ctl || !btn) return;
    const wr = wmEl.getBoundingClientRect();
    const cr = ctl.getBoundingClientRect();
    const br = btn.getBoundingClientRect();
    const pw = layoutPop.offsetWidth || 340, ph = layoutPop.offsetHeight || 240;
    let left = cr.right - pw;
    left = Math.max(wr.left + 8, Math.min(wr.right - pw - 8, left));
    let top = cr.bottom + 8;
    if (top + ph > wr.bottom - 8) top = Math.max(wr.top + 8, br.top - ph - 8);
    layoutPop.style.left = Math.round(left - wr.left) + 'px';
    layoutPop.style.top = Math.round(top - wr.top) + 'px';
    layoutPop.style.visibility = 'visible';
  }

  function openLayoutPop(id) {
    const w = wins.get(id);
    if (!w || w.min) return;
    clearTimeout(layoutPopCloseTimer);
    clearTimeout(layoutPopOpenTimer);
    if (layoutPopWin && layoutPopWin !== id) {
      const old = wins.get(layoutPopWin);
      if (old) old.el.classList.remove('layout-open');
    }
    layoutPopWin = id;
    const pop = ensureLayoutPop();
    renderLayoutPop(w);
    pop.hidden = false;
    pop.style.visibility = 'hidden';
    w.el.classList.add('layout-open');
    requestAnimationFrame(() => placeLayoutPop(w));
  }

  function closeLayoutPop(suppress) {
    clearTimeout(layoutPopOpenTimer);
    clearTimeout(layoutPopCloseTimer);
    if (suppress) layoutPopSuppressUntil = Date.now() + 420;
    if (layoutPop) {
      layoutPop.hidden = true;
      layoutPop.style.visibility = 'hidden';
    }
    if (layoutPopWin) {
      const w = wins.get(layoutPopWin);
      if (w) w.el.classList.remove('layout-open');
    }
    layoutPopWin = null;
  }

  function scheduleLayoutPopClose(ms) {
    clearTimeout(layoutPopCloseTimer);
    layoutPopCloseTimer = setTimeout(() => { closeLayoutPop(); }, ms || 180);
  }
  function scheduleLayoutPopOpen(id) {
    if (Date.now() < layoutPopSuppressUntil) return;
    clearTimeout(layoutPopCloseTimer);
    clearTimeout(layoutPopOpenTimer);
    layoutPopOpenTimer = setTimeout(() => openLayoutPop(id), 130);
  }

  function createWin(app, opts) {
    const o = opts || {};
    const aiMode = !!(o.ai || o.ws === 'ai');
    const targetWs = aiMode ? (AI_WS_INDEX >= 0 ? AI_WS_INDEX : CURRENT_WS)
      : (Number.isInteger(o.ws) ? o.ws : CURRENT_WS);
    const winId = o.windowId || (aiMode ? 'ai:' + app.id : app.id);
    const el = document.createElement('section');
    el.className = 'win loading' + (aiMode ? ' ai-win' : '');
    el.dataset.app = app.id;
    el.dataset.winId = winId;
    el.dataset.ws = String(targetWs);
    if (aiMode) el.dataset.ai = '1';
    el.setAttribute('aria-label', (aiMode ? 'AI · ' : '') + app.name);
    el.innerHTML = '<div class="win-grip" title="拖动窗口：靠近边缘可磁吸分屏"><span></span><span></span><span></span></div>' +
      '<div class="win-ctl"></div><iframe title="' + escapeHtml(app.name) + '" allow="autoplay"></iframe>';
    const iframe = el.querySelector('iframe');
    iframe.src = buildSrc(app.id, o.arg);
    const w = {
      id: winId, app, el, iframe, mode: 'auto', prevMode: 'auto', corner: 'tl',
      ws: targetWs, ai: aiMode, host: !!o.host, background: !!o.background, min: false, z: ++zSeq,
      title: app.name, videoFs: false, videoPrev: null,
      free: null, topmost: false, bottommost: false, openedAt: Date.now(),
    };
    rebuildControls(w);
    bindWinDrag(w);
    if (!aiMode) {
      try { RECENT_HISTORY.unshift({ id: app.id, name: app.name, at: Date.now() }); if (RECENT_HISTORY.length > 20) RECENT_HISTORY.length = 20; } catch (err) {}
    }
    el.addEventListener('pointerdown', () => focusWin(w.id), true);
    el.addEventListener('click', e => {
      const btn = e.target.closest('[data-wact]');
      if (!btn) return;
      e.stopPropagation();
      const act = btn.dataset.wact;
      if (act === 'max' && e.target.closest('.wchev')) {
        if (layoutPopWin === w.id && layoutPop && !layoutPop.hidden) closeLayoutPop();
        else openLayoutPop(w.id);
        return;
      }
      closeLayoutPop(true);
      if (act === 'close') closeWin(w.id);
      else action(w.id, act);
    });
    // 鼠标悬停最大化按钮展开布局面板（类似 Windows 11 贴靠布局）；移入面板保持展开。
    el.addEventListener('mouseover', e => {
      if (!e.target.closest || !e.target.closest('.wmax')) return;
      if (e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest('.wmax')) return;
      scheduleLayoutPopOpen(w.id);
    });
    el.addEventListener('mouseout', e => {
      if (!e.target.closest || !e.target.closest('.wmax')) return;
      if (e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest('.wmax')) return;
      scheduleLayoutPopClose();
    });
    el.addEventListener('focusin', e => {
      if (e.target.closest && e.target.closest('.wmax')) scheduleLayoutPopOpen(w.id);
    });
    iframe.addEventListener('load', () => {
      el.classList.remove('loading');
      if (focusedId === w.id && w.ws === CURRENT_WS) { try { iframe.focus({ preventScroll: true }); if (iframe.contentWindow) iframe.contentWindow.focus(); } catch (err) {} }
    });
    setTimeout(() => el.classList.remove('loading'), 4000);
    wmEl.appendChild(el);
    wins.set(w.id, w);
    // 非当前工作桌面的 AI 窗口不 display:none：任务进行中离屏保活，让 AI 语义层可读可点，
    // 又不会显示给用户或切换用户桌面；空闲/无任务时根本不会创建这些窗口。
    if (w.ws !== CURRENT_WS) {
      el.classList.add('ws-hidden');
      if (w.ai && AI_TASK_ACTIVE) el.classList.add('ai-live');
    }
    iframe.addEventListener('error', () => { el.classList.remove('loading'); toast('窗口加载失败：' + app.name); });
    return w;
  }

  function focusWin(id, fromInside) {
    const w = wins.get(id);
    if (!w) return;
    // AI 窗口在后台运行时只提升自己的层级，绝不切换用户正在使用的工作桌面。
    if (w.ai && w.ws !== CURRENT_WS) {
      w.z = ++zSeq;
      applyZ(w);
      return;
    }
    if (w.ws !== CURRENT_WS) switchWorkspace(w.ws);
    const changedMin = w.min;
    if (w.min) {
      w.min = false;
      w.el.classList.remove('min');
      if (w.mode === 'auto' && w.prevMode && w.prevMode !== 'max') w.mode = w.prevMode;
    }
    focusedId = id;
    w.z = ++zSeq;
    // v4.49：窗口被外部激活（打开 / 任务栏 / 桌面）时聚焦 iframe 文档；来自 iframe 内部的 focus 消息不重复抢焦，避免影响输入框与点击
    if (!fromInside) { try { if (w.iframe) { w.iframe.focus({ preventScroll: true }); if (w.iframe.contentWindow) w.iframe.contentWindow.focus(); } } catch (err) {} }
    wins.forEach(o => { o.el.classList.toggle('focused', o === w); applyZ(o); });
    if (changedMin) layout();
    updateChrome();
    syncIsland();
  }

  function nextFocusable() {
    const list = wsWins().filter(w => !w.min).sort((a, b) => b.z - a.z);
    return list.length ? list[0].id : null;
  }

  function resetWinStateForClosed(w) {
    if (w.videoFs) {
      w.videoFs = false;
      if (![...wins.values()].some(x => x !== w && x.videoFs)) document.body.classList.remove('video-fs-active');
    }
    if (w.id === 'assistant') {
      AI_SRC.win = { ready: AI_SRC.win.ready, loading: false, progress: 0, stage: '', using: false, open: false };
    }
    if ((w.id === 'music' || w.id === 'video') && (!UI_MUSIC.app || UI_MUSIC.app === w.id || UI_MUSIC.kind === w.id)) {
      UI_MUSIC = { current: null, name: '', playing: false, progress: 0, app: '', kind: '', currentTime: 0, duration: 0, index: 0, total: 0 };
    }
  }

  function closeWin(id) {
    const w = wins.get(id);
    if (!w) return;
    if (layoutPopWin === id) closeLayoutPop();
    resetWinStateForClosed(w);
    try { w.el.remove(); } catch (e) {}
    wins.delete(id);
    if (focusedId === id) focusedId = nextFocusable();
    if (focusedId) {
      const nw = wins.get(focusedId);
      if (nw) {
        nw.z = ++zSeq;
        wins.forEach(o => o.el.classList.toggle('focused', o === nw));
        applyZ(nw);
      }
    }
    layout();
    updateChrome();
    syncIsland();
    renderWinMenu();
  }

  function exitVideoFs(w) {
    if (!w || !w.videoFs) return;
    w.videoFs = false;
    w.el.classList.remove('video-fs');
    const saved = w.videoPrev || { mode: 'auto', prevMode: 'auto' };
    w.mode = saved.mode || 'auto';
    w.prevMode = saved.prevMode || 'auto';
    w.videoPrev = null;
    if (![...wins.values()].some(x => x.videoFs)) document.body.classList.remove('video-fs-active');
    rebuildControls(w);
    layout();
    setTimeout(() => { if (!w.videoFs) layout(); }, 280);
    updateChrome();
    syncIsland();
  }

  function enterVideoFs(w) {
    if (!w || w.videoFs) return;
    w.videoFs = true;
    w.videoPrev = { mode: w.mode, prevMode: w.prevMode };
    w.mode = 'max';
    w.el.classList.add('video-fs');
    document.body.classList.add('video-fs-active');
    focusWin(w.id);
    layout();
    setTimeout(() => { if (w.videoFs) layout(); }, 60);
  }

  function action(id, act) {
    const now = Date.now();
    if (act === 'pinTop' || act === 'pinBottom') return actionInner(id, act);
    if (act === 'close') return actionInner(id, act);
    // v4.38：布局调整锁期间直接忽略重复的分屏/铺屏触发；拖拽中也不触发。
    if (LAYOUT_LOCK || dragActive) return;
    if (now - lastActionAt < 60) return;
    lastActionAt = now;
    return withLayoutLock(() => actionInner(id, act));
  }

  function actionInner(id, act) {
    const w = wins.get(id);
    if (!w) return;
    if (act === 'pinTop') {
      w.topmost = !w.topmost; if (w.topmost) w.bottommost = false;
      rebuildControls(w); applyZ(w); focusWin(id); return;
    }
    if (act === 'pinBottom') {
      w.bottommost = !w.bottommost; if (w.bottommost) w.topmost = false;
      rebuildControls(w); applyZ(w); updateChrome(); return;
    }
    if (w.min && act !== 'close') { w.min = false; w.el.classList.remove('min'); }
    if (act === 'quad') {
      if (w.videoFs) exitVideoFs(w);
      if (w.mode === 'quad') {
        const idx = QUAD_ORDER.indexOf(w.corner || 'tl');
        if (idx >= QUAD_ORDER.length - 1) { w.mode = 'auto'; w.corner = 'tl'; }
        else w.corner = QUAD_ORDER[idx + 1];
      } else {
        w.corner = QUAD_ORDER.find(c => !wsWins().some(o => o !== w && o.mode === 'quad' && o.corner === c)) || 'tl';
        w.mode = 'quad'; w.free = null;
      }
      if (w.mode === 'quad') {
        wsWins().forEach(o => {
          if (o !== w && o.mode === 'quad' && o.corner === w.corner) { o.mode = 'auto'; rebuildControls(o); }
        });
      }
      rebuildControls(w);
      focusWin(id);
      layout();
      return;
    }
    if (HALF_MODES.includes(act)) {
      if (w.videoFs) exitVideoFs(w);
      if (w.mode === act) {
        w.mode = 'auto';
      } else {
        wsWins().forEach(o => { if (o !== w && o.mode === act) { o.mode = 'auto'; rebuildControls(o); } });
        w.mode = act; w.free = null;
      }
      rebuildControls(w);
      focusWin(id);
      layout();
      return;
    }
    if (act === 'max') {
      if (w.videoFs) exitVideoFs(w);
      if (w.mode === 'max') {
        w.mode = (w.prevMode && w.prevMode !== 'max') ? w.prevMode : 'auto';
      } else {
        w.prevMode = w.mode === 'max' ? 'auto' : w.mode;
        if (w.prevMode === 'free') w.prevMode = 'auto';
        w.mode = 'max'; w.free = null;
      }
      rebuildControls(w);
      focusWin(id);
      layout();
      return;
    }
    if (act === 'min') {
      if (w.videoFs) exitVideoFs(w);
      w.min = true;
      w.el.classList.add('min');
      if (focusedId === id) {
        focusedId = nextFocusable();
        if (focusedId) {
          const nw = wins.get(focusedId);
          nw.z = ++zSeq;
          nw.el.style.zIndex = String(100 + nw.z);
          wins.forEach(o => o.el.classList.toggle('focused', o === nw));
        }
      }
      layout();
      updateChrome();
      syncIsland();
      renderWinMenu();
      return;
    }
  }

  function autoTileAll() {
    closeLayoutPop();
    if (LAYOUT_LOCK) return;
    withLayoutLock(() => {
      const vis = wsWins().filter(w => !w.min);
      if (!vis.length) { toast('当前工作桌面没有可见窗口（最小化的窗口不会参与铺屏）'); return; }
      vis.forEach(w => {
        if (w.videoFs) exitVideoFs(w);
        w.mode = 'auto';
        w.prevMode = 'auto';
        w.corner = 'tl';
        w.free = null;
        rebuildControls(w);
      });
      focusedId = nextFocusable() || focusedId;
      layout();
      updateChrome();
      syncIsland();
      renderWinMenu();
      const hiddenCount = wsWins().length - vis.length;
      toast(vis.length > 1 ? '已自动铺屏：' + vis.length + ' 个窗口' + (hiddenCount ? '（' + hiddenCount + ' 个最小化未计入）' : '') : '已还原窗口铺满');
    });
  }

  function quadTileAll() {
    if (LAYOUT_LOCK) return;
    withLayoutLock(() => _quadTileAllInner());
  }

  function _quadTileAllInner() {
    const vis = wsWins().filter(w => !w.min).sort((a, b) => b.z - a.z);
    if (!vis.length) { toast('还没有打开的应用窗口'); return; }
    if (vis.length > 4) { autoTileAll(); toast('超过 4 个窗口，已自动网格铺屏'); return; }
    vis.forEach(w => {
      if (w.videoFs) exitVideoFs(w);
      w.prevMode = 'auto'; w.corner = 'tl'; w.free = null;
    });
    if (vis.length === 1) {
      vis[0].mode = 'max';
    } else if (vis.length === 2) {
      vis[0].mode = 'left'; vis[1].mode = 'right';
    } else if (vis.length === 3) {
      vis[0].mode = 'left'; vis[1].mode = 'top'; vis[2].mode = 'bottom';
    } else {
      vis.forEach((w, i) => { w.mode = 'quad'; w.corner = QUAD_ORDER[i]; });
    }
    wsWins().forEach(rebuildControls);
    layout();
    updateChrome();
    syncIsland();
    renderWinMenu();
    toast(vis.length >= 4 ? '已四分铺屏：4 个窗口' : '已分屏铺放：' + vis.length + ' 个窗口');
  }

  function openWin(id, opts) {
    const o = opts || {};
    const app = findApp(id);
    if (!app) return null;
    const aiMode = !!(o.ai || o.ws === 'ai');
    if (!aiMode && id === 'assistant' && AI_WS_INDEX >= 0 && CURRENT_WS === AI_WS_INDEX) {
      const mainWs = (LAST_USER_WS >= 0 && LAST_USER_WS !== AI_WS_INDEX) ? LAST_USER_WS : 0;
      switchWorkspace(mainWs);
    }
    if (aiMode) {
      if (!AI_TASK_ACTIVE) throw new Error('AI 工作台未启动：当前没有进行中的 AI 桌面任务');
      if (!AI_ALLOWED.has(id) || app.exec) {
        throw new Error('AI 工作台精简桌面不允许打开：' + id + '；允许：' + [...AI_ALLOWED].join(', '));
      }
      if (AI_WS_INDEX < 0) throw new Error('AI 工作台尚未初始化');
      const winId = 'ai:' + id;
      const existing = wins.get(winId);
      if (existing) {
        if (o.arg) {
          existing.iframe.src = buildSrc(id, o.arg);
          existing.el.classList.add('loading');
          existing.mode = 'auto';
          rebuildControls(existing);
        }
        if (CURRENT_WS === existing.ws) { focusWin(existing.id); layout(); }
        else { existing.z = ++zSeq; applyZ(existing); reportWM(); }
        return existing;
      }
      const w = createWin(app, Object.assign({}, o, { ai: true, ws: 'ai', windowId: winId, background: true }));
      if (CURRENT_WS === AI_WS_INDEX) {
        focusWin(w.id);
        layout();
      } else {
        // 后台打开：不调用 focusWin，不切换用户桌面，只提升 AI 窗口自身层级并上报窗口/UI 状态。
        w.z = ++zSeq;
        applyZ(w);
        reportWM();
      }
      syncAIDesk();
      return w;
    }
    if (app.exec || id === 'browser') {
      rememberApp(id);
      if (id === 'browser') {
        api('/api/launch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ app: 'browser' }) });
        toast('已启动 ploxOS 浏览器');
      } else {
        launchExternal(app.exec, app.id);
      }
      return null;
    }
    const existing = wins.get(id);
    if (existing) {
      if (existing.ws !== CURRENT_WS) switchWorkspace(existing.ws);
      if (o.arg) {
        existing.iframe.src = buildSrc(id, o.arg);
        existing.el.classList.add('loading');
        existing.mode = 'auto';
        rebuildControls(existing);
        layout();
      }
      focusWin(id);
      return existing;
    }
    rememberApp(id);
    const w = createWin(app, o);
    focusWin(id);
    layout();
    return w;
  }

  function openPathForWM(path, opts) {
    if (!path) return;
    const o = opts || {};
    const base = o.ai ? { ai: true, background: true } : {};
    const kind = fileKind(path);
    const handler = defaultAppFor(path) || DEFAULT_APPS[kind] || 'system';
    const open = (id) => openWin(id, Object.assign({ arg: path }, base));
    if (handler === 'image') { open('image'); return; }
    if (handler === 'video') { open('video'); return; }
    if (handler === 'music') { open('music'); return; }
    if (handler === 'editor') { open('editor'); return; }
    if (handler === 'ppt') { open('ppt'); return; }
    if (o.ai) { toast('AI 工作台不支持调用原生程序打开该文件，已拦截：' + path); return; }
    openWithSystem(path);
  }

  /* ---------------- 顶栏 / 窗口菜单 ---------------- */
  function modeLabel(w) {
    if (w.min) return '已最小化';
    if (w.videoFs) return '视频全屏';
    if (w.mode === 'max') return '已最大化';
    if (w.mode === 'left') return '左半屏分屏';
    if (w.mode === 'right') return '右半屏分屏';
    if (w.mode === 'top') return '上半屏分屏';
    if (w.mode === 'bottom') return '下半屏分屏';
    if (w.mode === 'quad') return '四分屏 · ' + (QUAD_LABEL[w.corner] || '左上');
    const n = wsWins().filter(x => !x.min).length;
    return n > 1 ? '自动铺屏' : '窗口';
  }

  function updateChrome() {
    const list = wsWins();
    const count = list.length;
    const visibleCount = list.filter(x => !x.min).length;
    document.body.classList.toggle('has-visible-wins', visibleCount > 0);
    const badge = document.getElementById('winCount');
    if (badge) {
      badge.textContent = String(count);
      badge.classList.toggle('zero', count === 0);
    }
    const w = focusedId ? wins.get(focusedId) : null;
    if (w && !w.min && w.ws === CURRENT_WS) setPage(w.title || w.app.name);
    else if (!count) setPage(WS_NAMES[CURRENT_WS] || '桌面');
    if (menuOpen) renderWinMenu();
  }

  function renderWinMenu() {
    const menu = document.getElementById('winMenu');
    if (!menu || !menuOpen) return;
    const list = wsWins().sort((a, b) => b.z - a.z);
    menu.innerHTML =
      '<div class="wm-head"><b>窗口管理 · ' + escapeHtml(WS_NAMES[CURRENT_WS] || ('桌面 ' + (CURRENT_WS + 1))) + '</b><span>' + list.length + ' 个窗口 · 自动铺屏</span></div>' +
      '<div class="wm-actions">' +
        '<button class="pri" data-wmact="tile">自动铺屏</button>' +
        '<button data-wmact="quadall">四分铺屏</button>' +
        '<button data-wmact="minall">最小化全部</button>' +
        '<button data-wmact="closeall">关闭全部</button>' +
      '</div>' +
      '<div class="wm-list">' + (list.length ? list.map(w =>
        '<div class="wm-item' + (w.id === focusedId ? ' sel' : '') + '" data-wapp="' + escapeHtml(w.id) + '">' +
          '<span class="wm-ico ' + (w.app.cls || 'g-apps') + '">' + icon(w.app.icon || 'apps') + '</span>' +
          '<span class="wm-meta"><b>' + escapeHtml(w.title || w.app.name) + '</b><span>' + escapeHtml(modeLabel(w)) + '</span></span>' +
          '<button class="wm-ib" data-wmin="' + escapeHtml(w.id) + '" title="' + (w.min ? '还原' : '最小化') + '">' + (w.min ? '▢' : '—') + '</button>' +
          '<button class="wm-ib x" data-wclose="' + escapeHtml(w.id) + '" title="关闭">✕</button>' +
        '</div>').join('') : '<div class="wm-empty">还没有打开的应用窗口。<br>打开两个以上应用会自动铺满整个桌面。</div>') + '</div>' +
      '<div class="wm-hint">窗口右上角为 Windows 风格的最小化 / 最大化 / 关闭三键；悬停或点击最大化按钮右侧箭头可展开左半屏、右半屏、上半屏、下半屏、四分屏、自动铺屏与置顶置底。打开多个应用会自动铺屏；快捷键 Alt+Shift+方向键 左右上下分屏，Q 四分屏，M 最大化，N 最小化。</div>';
  }

  function setWinMenu(open) {
    menuOpen = !!open;
    const menu = document.getElementById('winMenu');
    if (!menu) return;
    menu.classList.toggle('open', menuOpen);
    const mask = document.getElementById('winMenuMask');
    if (mask) mask.classList.toggle('open', menuOpen);
    menu.setAttribute('aria-hidden', menuOpen ? 'false' : 'true');
    if (menuOpen) renderWinMenu();
  }

  function bindWinMenu() {
    const menu = document.getElementById('winMenu');
    if (!menu) return;
    menu.addEventListener('click', e => {
      const act = e.target.closest('[data-wmact]');
      if (act) {
        const a = act.dataset.wmact;
        if (a === 'tile') autoTileAll();
        else if (a === 'quadall') { quadTileAll(); setWinMenu(false); }
        else if (a === 'minall') {
          wsWins().forEach(w => { if (!w.min) action(w.id, 'min'); });
          setWinMenu(false);
        } else if (a === 'closeall') {
          wsWins().map(w => w.id).forEach(id => closeWin(id));
          setWinMenu(false);
        }
        return;
      }
      const minBtn = e.target.closest('[data-wmin]');
      if (minBtn) {
        e.stopPropagation();
        const id = minBtn.dataset.wmin;
        const w = wins.get(id);
        if (w) { if (w.min) focusWin(id); else action(id, 'min'); }
        return;
      }
      const closeBtn = e.target.closest('[data-wclose]');
      if (closeBtn) {
        e.stopPropagation();
        closeWin(closeBtn.dataset.wclose);
        return;
      }
      const item = e.target.closest('[data-wapp]');
      if (item) {
        focusWin(item.dataset.wapp);
        setWinMenu(false);
      }
    });
    const mask = document.getElementById('winMenuMask');
    if (mask) mask.addEventListener('click', () => setWinMenu(false));
    document.addEventListener('pointerdown', e => {
      if (!menuOpen) return;
      if (menu.contains(e.target) || e.target.closest('#btnWin') || e.target.closest('#winMenuMask')) return;
      setWinMenu(false);
    }, true);
    window.addEventListener('keydown', e => {
      if (e.key === 'Escape' && menuOpen) setWinMenu(false);
    });
  }

  /* ---------------- 灵动岛 v4.43（父桌面侧：AI 窗口 / 音乐视频 / 快捷面板 / 通知） ---------------- */
  function islandState() {
    return (typeof ISLAND_STATE !== 'undefined') ? ISLAND_STATE : null;
  }

  function syncIsland() {
    const el = document.getElementById('dynamicIsland');
    if (!el) return;
    const st = islandState();
    const title = document.getElementById('islandTitle');
    const sub = document.getElementById('islandSub');
    const bar = document.getElementById('islandProgress');
    const badge = document.getElementById('islandBadge');
    const play = document.getElementById('islandPlay');
    const hub = document.getElementById('islandHub');
    const assist = wins.get('assistant');
    const assistOpen = !!(assist && !assist.min && assist.ws === CURRENT_WS);
    const ready = AI_SRC.win.ready === true;
    const using = !!AI_SRC.win.using;
    const loading = !ready && !!AI_SRC.win.loading;
    const progress = Math.max(0, Math.min(100, Number(AI_SRC.win.progress) || 0));
    const stage = AI_SRC.win.stage || '加载模型';

    let mode = 'collapsed';
    let cls = 'island collapsed';
    let titleText = 'ploxOS';
    let subText = '';
    let mediaKind = '';
    let playing = false;
    const taskActive = !!(AI_TASK && AI_TASK.status === 'active');
    let taskPct = 0;
    let taskPhase = 0;
    let taskPhaseTotal = 5;
    let taskStep = '';
    let barW = null;
    if (taskActive) {
      taskPct = Number(AI_TASK.progress);
      taskPhase = Number(AI_TASK.phase) || 0;
      taskPhaseTotal = Number(AI_TASK.phase_total) || 5;
      if (!Number.isFinite(taskPct)) taskPct = taskPhase ? Math.min(95, taskPhase * 18) : 5;
      taskPct = Math.max(0, Math.min(100, taskPct));
      taskStep = String(AI_TASK.current_step || '').trim();
      if (!taskStep && Array.isArray(AI_TASK.steps) && AI_TASK.steps.length) {
        const lastStep = AI_TASK.steps[AI_TASK.steps.length - 1];
        taskStep = String((lastStep && (lastStep.text || lastStep.detail)) || '').trim();
      }
      if (!taskStep) taskStep = '正在执行任务…';
    }

    if (loading) {
      mode = 'ai-loading';
      cls = 'island ai expanded loading';
      titleText = 'AI 助手';
      subText = stage + ' · ' + Math.round(progress) + '%';
      barW = Math.max(2, progress) + '%';
    } else if (st && st.notice) {
      const n = st.notice;
      mode = 'notice';
      cls = 'island notice expanded tone-' + n.tone;
      titleText = n.title;
      subText = n.sub;
      if (badge) badge.textContent = n.glyph;
      barW = '0%';
    } else if (taskActive) {
      mode = 'ai-task';
      cls = 'island ai expanded task';
      titleText = 'AI 任务' + (taskPhase ? ' · ' + taskPhase + '/' + taskPhaseTotal : '') + ' · ' + Math.round(taskPct) + '%';
      subText = taskStep;
      barW = Math.max(3, taskPct) + '%';
    } else if (ready && using) {
      mode = 'ai-thinking';
      cls = 'island ai expanded using eyes thinking';
      titleText = 'AI 助手';
      subText = '思考中…';
      barW = '0%';
    } else if (UI_MUSIC.current) {
      const kind = UI_MUSIC.kind === 'video' ? 'video' : 'music';
      const cur = UI_MUSIC.current || {};
      mode = 'media';
      mediaKind = kind;
      playing = !!UI_MUSIC.playing;
      cls = 'island media expanded ' + kind + (playing ? ' playing' : ' paused');
      titleText = UI_MUSIC.name || cur.name || (kind === 'video' ? '视频' : '音乐');
      if (kind === 'video') {
        subText = playing ? '视频播放中 · 拖动进度可跳转' : '视频已暂停 · 点击打开';
      } else {
        const total = Number(UI_MUSIC.total || cur.total || 0);
        const idx = Number(UI_MUSIC.index != null ? UI_MUSIC.index : cur.index || 0);
        subText = playing
          ? ('正在播放' + (total > 1 ? ' · ' + (Math.max(0, idx) + 1) + '/' + total : ''))
          : '已暂停 · 点击恢复播放';
      }
      if (play) play.textContent = playing ? '❚❚' : '▶';
      if (bar && !(st && st.seeking)) {
        const p = Math.max(0, Math.min(1, Number(UI_MUSIC.progress) || 0));
        bar.style.width = (p * 100) + '%';
      }
    } else if (ready && assistOpen) {
      mode = 'ai';
      cls = 'island ai expanded using eyes appmode';
      titleText = 'AI 助手';
      subText = '本地模型已就绪 · 点击收起';
      barW = '0%';
    } else if (st && st.hubOpen) {
      mode = 'hub';
      cls = 'island hub expanded';
      titleText = 'ploxOS';
      subText = '快捷控制 · 点击收起';
      barW = '0%';
      if (typeof updateIslandHubInfo === 'function') updateIslandHubInfo();
    } else {
      const fw = focusedId ? wins.get(focusedId) : null;
      if (fw && !fw.min && fw.ws === CURRENT_WS) {
        mode = 'app';
        cls = 'island appmode expanded';
        titleText = fw.title || fw.app.name;
        const visible = wsWins().filter(w => !w.min).length;
        subText = visible > 1 ? visible + ' 个窗口 · 正在使用' : '正在使用';
        barW = '0%';
      } else {
        barW = '0%';
      }
    }

    if (bar && barW !== null && bar.style.width !== barW) bar.style.width = barW;
    if (el.className !== cls) el.className = cls;
    if (hub) hub.setAttribute('aria-hidden', (st && st.hubOpen) ? 'false' : 'true');
    const changed = !st || mode !== st.mode || titleText !== st.title;
    const copy = title && title.parentElement;
    if (title && title.textContent !== titleText) title.textContent = titleText;
    if (sub && sub.textContent !== subText) sub.textContent = subText;
    const animOn = !!(st && typeof islandEaseMs === 'function' && islandEaseMs() > 0);
    if (changed && animOn && copy) {
      copy.classList.remove('swap-in');
      void copy.offsetWidth;
      copy.classList.add('swap-in');
      clearTimeout(st.swapTimer);
      st.swapTimer = setTimeout(() => copy.classList.remove('swap-in'), 340);
    }
    if (changed && animOn) {
      el.classList.remove('island-pop');
      void el.offsetWidth;
      el.classList.add('island-pop');
      clearTimeout(st.popTimer);
      const ms = (typeof islandEaseMs === 'function' ? islandEaseMs() : 480) + 20;
      st.popTimer = setTimeout(() => el.classList.remove('island-pop'), ms);
    }
    if (st) {
      st.mode = mode;
      st.title = titleText;
      st.mediaKind = mediaKind;
      st.playing = playing;
    }
  }

  function sendMusicCmd(cmd) {
    const id = (UI_MUSIC && (UI_MUSIC.app || UI_MUSIC.kind)) || 'music';
    const w = wins.get(id) || wins.get('music') || wins.get('video');
    if (!w || !w.iframe) return;
    try { w.iframe.contentWindow.postMessage({ ploxCmd: 'music', cmd, target: w.id }, '*'); } catch (e) {}
  }

  function sendMusicSeek(ratio) {
    const r = Math.max(0, Math.min(1, Number(ratio) || 0));
    if (UI_MUSIC.current) UI_MUSIC.progress = r;
    const kind = (UI_MUSIC && (UI_MUSIC.kind || UI_MUSIC.app)) || 'music';
    const w = wins.get((UI_MUSIC && UI_MUSIC.app) || kind) || wins.get(kind) || wins.get('music');
    if (!w || !w.iframe) return;
    try { w.iframe.contentWindow.postMessage({ ploxCmd: 'media-seek', ratio: r, target: w.id }, '*'); } catch (e) {}
  }

  function handleIslandMainClick() {
    const st = islandState();
    const mode = st ? st.mode : 'collapsed';
    if (mode === 'notice') {
      if (typeof dismissIslandNotice === 'function') dismissIslandNotice(); else if (st) { st.notice = null; syncIsland(); }
      return;
    }
    if (mode === 'hub') {
      if (typeof closeIslandHub === 'function') closeIslandHub(); else if (st) { st.hubOpen = false; syncIsland(); }
      return;
    }
    if (mode === 'ai-loading' || mode === 'ai-thinking' || mode === 'ai') {
      openWin('assistant');
      return;
    }
    if (mode === 'media') {
      const kind = (UI_MUSIC && (UI_MUSIC.kind || UI_MUSIC.app)) || 'music';
      openWin(wins.has(kind) ? kind : (kind === 'video' ? 'video' : 'music'));
      return;
    }
    if (mode === 'app') {
      if (focusedId && wins.has(focusedId)) focusWin(focusedId);
      return;
    }
    if (typeof openIslandHub === 'function') openIslandHub();
    else if (st) { st.hubOpen = true; syncIsland(); }
  }

  function runIslandHubAct(act) {
    if (typeof closeIslandHub === 'function') closeIslandHub(true);
    else { const st = islandState(); if (st) { st.hubOpen = false; clearTimeout(st.hubTimer); } }
    if (act === 'ai') openWin('assistant');
    else if (act === 'music') openWin('music');
    else if (act === 'ctl') { if (typeof openControl === 'function') openControl(8000); }
    else if (act === 'lock') { if (typeof lockScreen === 'function') lockScreen(); }
    syncIsland();
  }

  function mediaSnapshot() {
    return { current: UI_MUSIC.current || null, name: UI_MUSIC.name || '', playing: !!UI_MUSIC.playing,
      progress: Number(UI_MUSIC.progress) || 0, kind: UI_MUSIC.kind || (UI_MUSIC.app || 'music'),
      currentTime: Number(UI_MUSIC.currentTime) || 0, duration: Number(UI_MUSIC.duration) || 0 };
  }
  function mediaCommand(cmd) {
    if (cmd === 'prev' || cmd === 'next' || cmd === 'toggle') { sendMusicCmd(cmd); return; }
  }

  function rebindIsland() {
    const el = document.getElementById('dynamicIsland');
    if (!el) return;
    const fresh = el.cloneNode(true);
    el.replaceWith(fresh);
    if (typeof hydrate === 'function') { try { hydrate(fresh); } catch (err) {} }
    fresh.addEventListener('click', e => {
      const hubBtn = e.target.closest ? e.target.closest('.island-hub-act') : null;
      if (hubBtn) {
        e.stopPropagation();
        runIslandHubAct(hubBtn.dataset.islandAct || '');
        return;
      }
      if (e.target.closest('#islandPlay')) {
        e.stopPropagation();
        if (UI_MUSIC.current) {
          UI_MUSIC.playing = !UI_MUSIC.playing;
          sendMusicCmd('toggle');
          syncIsland();
        }
        return;
      }
      if (e.target.closest('#islandPrev')) { e.stopPropagation(); sendMusicCmd('prev'); return; }
      if (e.target.closest('#islandNext')) { e.stopPropagation(); sendMusicCmd('next'); return; }
      if (e.target.closest('#islandMain')) { e.stopPropagation(); handleIslandMainClick(); return; }
    });
    const track = fresh.querySelector('#islandProgressTrack');
    if (track) {
      let activePointer = null;
      const applySeek = clientX => {
        const r = track.getBoundingClientRect();
        const p = Math.max(0, Math.min(1, (clientX - r.left) / Math.max(1, r.width)));
        const st = islandState();
        if (st) st.seekPreview = p;
        const bar = fresh.querySelector('#islandProgress');
        if (bar) bar.style.width = (p * 100) + '%';
      };
      track.addEventListener('pointerdown', e => {
        const st = islandState();
        if (!st || st.mode !== 'media' || !UI_MUSIC.current) return;
        activePointer = e.pointerId;
        st.seeking = true;
        try { track.setPointerCapture(e.pointerId); } catch (err) {}
        applySeek(e.clientX);
        e.preventDefault();
        e.stopPropagation();
      });
      track.addEventListener('pointermove', e => {
        const st = islandState();
        if (st && st.seeking && (activePointer == null || e.pointerId === activePointer)) applySeek(e.clientX);
      });
      const endSeek = e => {
        const st = islandState();
        if (!st || !st.seeking) return;
        if (activePointer != null && e && e.pointerId != null && e.pointerId !== activePointer) return;
        st.seeking = false;
        activePointer = null;
        const p = st.seekPreview;
        st.seekPreview = null;
        if (p != null) sendMusicSeek(p);
        syncIsland();
      };
      track.addEventListener('pointerup', endSeek);
      track.addEventListener('pointercancel', endSeek);
      track.addEventListener('click', e => e.stopPropagation());
    }
    fresh.addEventListener('pointerenter', () => {
      const st = islandState();
      if (st && st.hubOpen && typeof scheduleIslandHubClose === 'function') scheduleIslandHubClose(7000);
    });
    fresh.addEventListener('pointermove', () => {
      const st = islandState();
      if (st && st.hubOpen && typeof scheduleIslandHubClose === 'function') scheduleIslandHubClose(7000);
    });
    fresh.addEventListener('pointerleave', () => {
      const st = islandState();
      if (st && st.hubOpen && typeof scheduleIslandHubClose === 'function') scheduleIslandHubClose(1000);
    });
    fresh.addEventListener('wheel', e => e.stopPropagation(), { passive: true });
  }

  /* ---------------- 嵌入窗口消息 ---------------- */
  function handleMessage(e) {
    const d = e.data;
    if (!d || d.plox !== 1) return;
    const appId = d.app;
    let srcWin = null;
    try {
      for (const w of wins.values()) {
        if (w.iframe && w.iframe.contentWindow === e.source) { srcWin = w; break; }
      }
    } catch (err) {}
    const srcId = srcWin ? srcWin.id : appId;
    if (d.type === 'focus' && srcWin) {
      if (focusedId !== srcWin.id && !(srcWin.ai && srcWin.ws !== CURRENT_WS)) focusWin(srcWin.id, true);
      return;
    }
    if (d.type === 'ready' && srcWin) {
      srcWin.el.classList.remove('loading');
      return;
    }
    if (d.type === 'panel' && srcWin) {
      if (d.title) srcWin.title = d.title;
      if (focusedId === srcWin.id) updateChrome();
      else renderWinMenu();
      return;
    }
    if (d.type === 'theme' && d.theme) {
      if (typeof state !== 'undefined') state.theme = d.theme;
      document.documentElement.dataset.theme = d.theme;
      return;
    }
    if (d.type === 'motion' && d.motion) {
      if (typeof state !== 'undefined') state.motion = d.motion;
      document.documentElement.dataset.motion = d.motion;
      try { localStorage.setItem('nova.motion', d.motion); } catch (err) {}
      return;
    }
    if (d.type === 'prefs-patch' && d.patch && typeof d.patch === 'object') {
      // v4.62：设置 iframe 只提交变更的偏好键；主壳合并写入 localStorage 并重载 SET_PREFS、重置自动锁屏计时器。
      try {
        const cur = JSON.parse(localStorage.getItem('nova.prefs') || '{}') || {};
        Object.assign(cur, d.patch);
        localStorage.setItem('nova.prefs', JSON.stringify(cur));
      } catch (err) {}
      try { if (typeof window.ploxReloadPrefs === 'function') window.ploxReloadPrefs(); } catch (err) {}
      try {
        for (const w of wins.values()) {
          if (w.iframe && w.iframe.contentWindow && w.iframe.contentWindow !== e.source) {
            w.iframe.contentWindow.postMessage({ ploxCmd: 'appearance-refresh' }, '*');
          }
        }
      } catch (err) {}
      return;
    }
    if (d.type === 'prefs') {
      // v4.47：设置 iframe 修改色系/壁纸压暗/自定义壁纸后，同步到主桌面与全部已打开窗口
      try { if (typeof window.ploxRefreshAppearance === 'function') window.ploxRefreshAppearance(d); } catch (err) {}
      try {
        for (const w of wins.values()) {
          if (w.iframe && w.iframe.contentWindow) {
            w.iframe.contentWindow.postMessage({ ploxCmd: 'appearance-refresh', scheme: d.scheme, wallDim: d.wallDim }, '*');
          }
        }
      } catch (err) {}
      return;
    }
    if (d.type === 'embed-state') {
      const srcWin = [...wins.values()].find(w => w.iframe && w.iframe.contentWindow === e.source);
      if (!srcWin) return;
      const fromId = srcWin.app ? srcWin.app.id : srcWin.id;
      if (fromId === 'assistant' && d.ai) {
        if (d.panelOpen || d.ai.ready || d.ai.loading || d.ai.using) {
          AI_SRC.win = {
            ready: !!d.ai.ready,
            loading: !!(d.ai.loading && !d.ai.ready),
            progress: Number(d.ai.progress) || 0,
            stage: d.ai.stage || '',
            using: !!d.ai.using,
            open: !!d.panelOpen,
          };
          syncIsland();
        }
        return;
      }
      if (fromId === 'music' || fromId === 'video') {
        if (d.music) {
          UI_MUSIC = {
            current: Object.assign({ kind: fromId }, d.music),
            kind: fromId,
            name: d.music.name || '',
            playing: !!d.music.playing,
            progress: Number(d.music.progress) || 0,
            currentTime: Number(d.music.currentTime) || 0,
            duration: Number(d.music.duration) || 0,
            index: Number(d.music.index) || 0,
            total: Number(d.music.total) || 0,
            app: fromId,
          };
        } else {
          const other = fromId === 'music' ? 'video' : 'music';
          const ow = wins.get(other);
          if (ow && UI_MUSIC.app === other && UI_MUSIC.playing) return;
          UI_MUSIC = { current: null, name: '', playing: false, progress: 0, app: '', kind: '', currentTime: 0, duration: 0, index: 0, total: 0 };
        }
        syncIsland();
        return;
      }
      return;
    }
    if (d.type === 'open-app' && d.id) {
      const aiFrom = !!(srcWin && srcWin.ai && AI_TASK_ACTIVE);
      try {
        openWin(d.id, aiFrom ? { ai: true, background: true, arg: d.arg || undefined } : (d.arg ? { arg: d.arg } : undefined));
      } catch (err) {
        toast(String((err && err.message) || err));
      }
      return;
    }
    if (d.type === 'goto-ai-desk') {
      if (AI_WS_INDEX >= 0) switchWorkspace(AI_WS_INDEX);
      return;
    }
    if (d.type === 'open-path' && d.path) {
      openPathForWM(d.path, { ai: !!(srcWin && srcWin.ai && AI_TASK_ACTIVE) });
      return;
    }
    if (d.type === 'notify') {
      // AI 工作台 /iframe 通知：走灵动岛与系统通知中心
      try {
        if (typeof window.islandNotify === 'function') {
          window.islandNotify(d.text || d.title || '通知', { title: d.title || '系统通知', tone: d.tone || 'ok', app: d.app || srcId });
        } else {
          fetch('/api/extras/notifications', { method: 'POST', headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ action: 'add', app: d.app || srcId || '系统通知', title: d.title || '系统通知', sub: d.text || '', tone: d.tone || 'ok' }) }).catch(() => {});
        }
      } catch (err) {}
      return;
    }
    if (d.type === 'close-win' && srcWin) {
      closeWin(srcWin.id);
      return;
    }
    if (d.type === 'video-fs' && srcWin) {
      if (srcWin.ai && srcWin.ws !== CURRENT_WS) return;
      if (d.on) enterVideoFs(srcWin); else exitVideoFs(srcWin);
      return;
    }
    if (d.type === 'win-key' && focusedId && wins.has(focusedId)) {
      if (d.key === 'ArrowLeft') action(focusedId, 'left');
      else if (d.key === 'ArrowRight') action(focusedId, 'right');
      else if (d.key === 'ArrowUp') action(focusedId, 'top');
      else if (d.key === 'ArrowDown') action(focusedId, 'bottom');
      else if (d.key === 'q' || d.key === 'Q') action(focusedId, 'quad');
      else if (d.key === 'm' || d.key === 'M') action(focusedId, 'max');
      else if (d.key === 'n' || d.key === 'N') action(focusedId, 'min');
    }
  }

  /* ---------------- v4.50：AI 精简工作台（按需启停，空闲零应用资源） ---------------- */
  function closeAIWins() {
    const ids = [...wins.values()].filter(w => w.ai && !w.host).map(w => w.id);
    if (!ids.length) return;
    ids.forEach(id => { try { closeWin(id); } catch (err) {} });
    layout();
    updateChrome();
    reportWM();
  }

  let AI_DESK_STEPS_SIG = '';
  let AI_HISTORY = [];
  let AI_HISTORY_SIG = '';
  let AI_HISTORY_OPEN = true;
  let AI_HISTORY_FETCH_AT = 0;
  let AI_HISTORY_STATS = { total: 0, done: 0, failed: 0, cancelled: 0, success_rate: 0, avg_elapsed: 0 };
  let AI_HISTORY_FILTER = { q: '', status: '' };
  let AI_HISTORY_EXPANDED = '';
  let AI_HISTORY_REQ = 0;
  let AI_HISTORY_SEARCH_TIMER = 0;

  function aiHistoryStateLabel(status) {
    return status === 'done' ? '已完成' : (status === 'cancelled' ? '已取消' : '未完成');
  }
  function aiHistorySourceLabel(item) {
    const src = String((item && item.source) || '').trim();
    if (src === 'history') return '历史重跑';
    if (src === 'ai_chat') return 'AI 对话';
    if (src === 'plox_agent') return 'AI 操作';
    return src || 'AI 任务';
  }
  function aiHistoryTimeText(item) {
    const ts = Number(item && (item.finished_at || item.recorded_at || item.started_at)) || 0;
    if (!ts) return '';
    try {
      const d = new Date(ts * 1000);
      const pad = n => String(n).padStart(2, '0');
      const now = new Date();
      const sameDay = d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate();
      return (sameDay ? '' : pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ') + pad(d.getHours()) + ':' + pad(d.getMinutes());
    } catch (e) { return ''; }
  }
  function aiHistoryStatsText(items) {
    const st = AI_HISTORY_STATS || {};
    const total = Number(st.total) || 0;
    const rate = Number(st.success_rate) || 0;
    const avg = Number(st.avg_elapsed) || 0;
    let txt = `共 ${total} 条 · 完成率 ${Math.round(rate)}% · 平均 ${avg.toFixed(1)}s`;
    if ((AI_HISTORY_FILTER.q || AI_HISTORY_FILTER.status) && total) txt += ` · 筛选出 ${items.length} 条`;
    return txt;
  }
  function renderAIHistory() {
    const box = document.getElementById('aiDeskHistory');
    if (!box) return;
    const items = Array.isArray(AI_HISTORY) ? AI_HISTORY : [];
    const show = AI_HISTORY_OPEN;
    const filterOn = !!(AI_HISTORY_FILTER.q || AI_HISTORY_FILTER.status);
    const sig = JSON.stringify([items.map(it => [it && it.id || '', it && it.status || '', it && it.goal || '',
      it && (it.summary || it.error) || '', it && it.source || '', it && (it.finished_at || it.recorded_at) || '',
      it && it.progress || '']), items.length, AI_TASK_ACTIVE ? 1 : 0, show ? 1 : 0,
      AI_HISTORY_STATS, AI_HISTORY_FILTER, AI_HISTORY_EXPANDED]);
    if (sig === AI_HISTORY_SIG) return;
    AI_HISTORY_SIG = sig;
    const toggle = document.getElementById('aiDeskHistToggle');
    if (toggle) {
      toggle.textContent = show ? '收起' : '展开';
      toggle.setAttribute('aria-expanded', show ? 'true' : 'false');
    }
    const tools = document.getElementById('aiDeskHistTools');
    const statsEl = document.getElementById('aiDeskHistStats');
    if (tools) tools.hidden = !show;
    if (statsEl) {
      statsEl.hidden = !show;
      const nextStats = aiHistoryStatsText(items);
      if (statsEl.textContent !== nextStats) statsEl.textContent = nextStats;
    }
    const searchClear = document.getElementById('aiDeskHistSearchClear');
    if (searchClear) searchClear.hidden = !AI_HISTORY_FILTER.q;
    box.hidden = !show;
    box.textContent = '';
    if (!items.length) {
      const empty = document.createElement('div');
      empty.className = 'ai-hist-empty';
      empty.textContent = filterOn ? '没有符合筛选条件的任务' : '暂无任务历史';
      box.appendChild(empty);
      return;
    }
    items.slice(0, 30).forEach(it => {
      if (!it || !it.goal) return;
      const status = ['done', 'cancelled', 'error'].indexOf(it.status) >= 0 ? it.status : 'done';
      const itemId = String(it.history_id || it.id || '');
      const expanded = !!itemId && AI_HISTORY_EXPANDED === itemId;
      const row = document.createElement('div');
      row.className = 'ai-hist-item ' + status + (expanded ? ' open' : '');
      row.dataset.histId = itemId;
      const main = document.createElement('div');
      main.className = 'ai-hist-main';
      const top = document.createElement('div');
      top.className = 'ai-hist-top';
      const badge = document.createElement('span');
      badge.className = 'ai-hist-status ' + status;
      badge.textContent = aiHistoryStateLabel(status);
      const src = document.createElement('span');
      src.className = 'ai-hist-src' + (String(it.source || '') === 'history' ? ' rerun' : '');
      src.textContent = aiHistorySourceLabel(it);
      top.appendChild(badge);
      top.appendChild(src);
      const time = document.createElement('span');
      time.className = 'ai-hist-time';
      time.textContent = aiHistoryTimeText(it);
      if (time.textContent) top.appendChild(time);
      const goal = document.createElement('div');
      goal.className = 'ai-hist-goal';
      goal.textContent = it.goal;
      goal.title = it.goal;
      const sum = document.createElement('div');
      sum.className = 'ai-hist-sum';
      sum.textContent = String(it.summary || it.error || '').trim();
      if (!sum.textContent) sum.style.display = 'none';
      main.appendChild(top);
      main.appendChild(goal);
      main.appendChild(sum);
      const side = document.createElement('div');
      side.className = 'ai-hist-side';
      const detailBtn = document.createElement('button');
      detailBtn.type = 'button';
      detailBtn.className = 'ai-hist-mini ai-hist-detail-btn';
      detailBtn.dataset.histId = itemId;
      detailBtn.textContent = expanded ? '收起' : '详情';
      detailBtn.title = '查看任务步骤与结果';
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ai-hist-rerun';
      btn.dataset.histId = itemId;
      btn.textContent = '重跑';
      btn.disabled = !!AI_TASK_ACTIVE || !it.goal;
      btn.title = AI_TASK_ACTIVE ? '当前有任务运行中，结束后可重跑' : '使用相同目标重新运行';
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'ai-hist-mini ai-hist-del';
      del.dataset.histId = itemId;
      del.textContent = '删除';
      del.title = '删除这条历史记录';
      side.appendChild(detailBtn);
      side.appendChild(btn);
      side.appendChild(del);
      row.appendChild(main);
      row.appendChild(side);
      if (expanded) {
        const detail = document.createElement('div');
        detail.className = 'ai-hist-detail';
        const meta = document.createElement('div');
        meta.className = 'ai-hist-detail-meta';
        meta.textContent = `编号 ${itemId || '—'} · 用时 ${Number(it.elapsed || 0).toFixed(1)}s · 步骤 ${Array.isArray(it.steps) ? it.steps.length : 0}${it.error ? ' · 错误：' + String(it.error) : ''}`;
        detail.appendChild(meta);
        const steps = Array.isArray(it.steps) ? it.steps : [];
        if (!steps.length) {
          const none = document.createElement('div');
          none.className = 'ai-hist-detail-empty';
          none.textContent = '无步骤记录';
          detail.appendChild(none);
        } else {
          steps.forEach((st, i) => {
            const s = st && typeof st === 'object' ? st : { text: String(st || '') };
            const line = document.createElement('div');
            line.className = 'ai-hist-step' + (s.ok === false ? ' fail' : (s.kind === 'result' ? ' result' : ''));
            const num = document.createElement('i');
            num.textContent = String(i + 1);
            const txt = document.createElement('span');
            txt.textContent = String(s.text || s.action || s.detail || '').trim() || '步骤 ' + (i + 1);
            const tag = document.createElement('em');
            tag.textContent = s.ok === false ? '失败' : (s.kind === 'result' ? '结果' : '');
            line.appendChild(num);
            line.appendChild(txt);
            line.appendChild(tag);
            detail.appendChild(line);
          });
        }
        row.appendChild(detail);
      }
      box.appendChild(row);
    });
  }
  async function fetchAIHistory(force) {
    if (!force && Date.now() - AI_HISTORY_FETCH_AT < 2500) return;
    AI_HISTORY_FETCH_AT = Date.now();
    const req = ++AI_HISTORY_REQ;
    try {
      const params = new URLSearchParams({ limit: '30' });
      if (AI_HISTORY_FILTER.q) params.set('q', AI_HISTORY_FILTER.q);
      if (AI_HISTORY_FILTER.status) params.set('status', AI_HISTORY_FILTER.status);
      const r = await fetch('/api/ai/history?' + params.toString()).then(x => x.json());
      if (req !== AI_HISTORY_REQ) return;
      if (r && r.ok && Array.isArray(r.items)) {
        AI_HISTORY = r.items;
        if (r.stats && typeof r.stats === 'object') {
          AI_HISTORY_STATS = {
            total: Number(r.stats.total) || 0, done: Number(r.stats.done) || 0,
            failed: Number(r.stats.failed) || 0, cancelled: Number(r.stats.cancelled) || 0,
            success_rate: Number(r.stats.success_rate) || 0,
            avg_elapsed: Number(r.stats.avg_elapsed) || 0,
          };
        } else {
          const total = Array.isArray(r.items) ? r.items.length : 0;
          const done = (r.items || []).filter(x => x && x.status === 'done').length;
          AI_HISTORY_STATS = { total, done, failed: 0, cancelled: 0,
            success_rate: total ? Math.round(done * 1000 / total) / 10 : 0, avg_elapsed: 0 };
        }
        if (AI_HISTORY_EXPANDED && !AI_HISTORY.some(x => x && String(x.history_id || x.id || '') === AI_HISTORY_EXPANDED)) AI_HISTORY_EXPANDED = '';
        renderAIHistory();
      }
    } catch (e) {}
  }
  async function deleteAIHistoryItem(itemId) {
    const id = String(itemId || '').trim();
    if (!id) return false;
    try {
      const r = await fetch('/api/ai/history/delete', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ id })
      }).then(x => x.json());
      if (r && r.ok) {
        if (AI_HISTORY_EXPANDED === id) AI_HISTORY_EXPANDED = '';
        AI_HISTORY_SIG = '';
        if (typeof toast === 'function') toast('已删除该条任务历史');
        await fetchAIHistory(true);
        return true;
      }
      if (typeof toast === 'function') toast('删除失败：' + ((r && r.error) || '未知错误'));
    } catch (e) {
      if (typeof toast === 'function') toast('删除任务历史失败');
    }
    return false;
  }
  async function rerunAIHistory(goal) {
    const g = String(goal || '').trim();
    if (!g || AI_TASK_ACTIVE) return false;
    try {
      const r = await fetch('/api/ai/operate', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ goal: g, source: 'history' })
      }).then(x => x.json());
      if (r && r.ok) {
        if (r.task) applyAITaskSnapshot(r.task);
        fetchAITaskState();
        setTimeout(() => fetchAIHistory(true), 1500);
        if (typeof toast === 'function') toast('已重跑历史任务：' + g);
        return true;
      }
      if (typeof toast === 'function') toast('重跑失败：' + ((r && r.error) || '未知错误'));
    } catch (e) {
      if (typeof toast === 'function') toast('无法连接 AI 操作层服务');
    }
    return false;
  }

  function syncAIDesk() {
    document.body.classList.toggle('ai-desk-view', CURRENT_WS === AI_WS_INDEX && AI_WS_INDEX >= 0);
    document.body.classList.toggle('ai-task-active', !!AI_TASK_ACTIVE);
    const desk = document.getElementById('aiDesk');
    if (!desk) return;
    desk.setAttribute('aria-hidden', CURRENT_WS === AI_WS_INDEX ? 'false' : 'true');
    const t = AI_TASK || {};
    const subs = document.getElementById('aiDeskSub');
    const goal = document.getElementById('aiDeskGoal');
    const status = document.getElementById('aiDeskStatus');
    const stepsEl = document.getElementById('aiDeskSteps');
    const endBtn = document.getElementById('aiDeskEnd');
    const backBtn = document.getElementById('aiDeskBack');
    renderAIHistory();
    if (CURRENT_WS === AI_WS_INDEX && Date.now() - AI_HISTORY_FETCH_AT > 4000) fetchAIHistory();
    const state = t.status || 'idle';
    let subText = '空闲 · 不占用资源';
    if (state === 'active') subText = '任务运行中 · 仅使用 AI 工作台';
    else if (state === 'done') subText = '任务已完成 · 窗口已释放';
    else if (state === 'cancelled') subText = '任务已取消 · 窗口已释放';
    else if (state === 'error') subText = '任务失败 · 窗口已释放';
    else if (CURRENT_WS === AI_WS_INDEX) subText = '空闲 · 可提问，不影响用户桌面';
    if (subs && subs.textContent !== subText) subs.textContent = subText;
    const goalText = t.goal || (state === 'idle' || !t.id ? '暂无任务' : '—');
    if (goal && goal.textContent !== goalText) goal.textContent = goalText;
    if (status) {
      if (state === 'active') {
        const sec = Number(t.elapsed || 0).toFixed(0);
        const pctTxt = Number.isFinite(Number(t.progress)) ? ' · 进度 ' + Math.round(Number(t.progress)) + '%' : '';
        status.textContent = (CURRENT_WS === AI_WS_INDEX
          ? 'AI 正在此精简桌面操作；已运行 ' + sec + ' 秒' + pctTxt + '。你可以观察任务进程，也可随时切回其他桌面，AI 会继续在后台运行。'
          : 'AI 正在后台操作精简桌面；已运行 ' + sec + ' 秒' + pctTxt + '。你的工作桌面不会被切换，AI 也不会读写用户窗口。');
      } else if (state === 'done' || state === 'cancelled' || state === 'error') {
        status.textContent = (t.summary || t.error || t.goal || '任务已结束') +
          '。AI 工作台窗口和 iframe 已全部销毁，空闲时不占用应用资源。';
      } else {
        status.textContent = '在主桌面的 AI 窗口可直接对话或切换操作模式；AI 工作台仅承载隔离任务窗口，按需创建、任务结束即释放，空闲时不占用应用资源。';
      }
    }
    if (stepsEl) {
      const steps = Array.isArray(t.steps) ? t.steps.slice(-24) : [];
      const stepsSig = steps.map(st => [st.kind || '', st.ok === false ? '0' : '1', st.text || st.action || ''].join('\u0001')).join('\u0002') + '|' + steps.length;
      if (stepsSig === AI_DESK_STEPS_SIG) return;
      AI_DESK_STEPS_SIG = stepsSig;
      stepsEl.textContent = '';
      if (!steps.length) {
        const empty = document.createElement('div');
        empty.className = 'ai-step-empty';
        empty.textContent = '等待任务开始…';
        stepsEl.appendChild(empty);
      } else {
        steps.forEach(st => {
          const row = document.createElement('div');
          row.className = 'ai-step ' + (st.ok === false ? 'fail' : '') + (st.kind === 'result' ? ' result' : '');
          const dot = document.createElement('span');
          dot.className = 'ai-step-dot';
          const txt = document.createElement('span');
          txt.className = 'ai-step-text';
          txt.textContent = st.text || st.action || '';
          row.appendChild(dot);
          row.appendChild(txt);
          stepsEl.appendChild(row);
        });
        stepsEl.scrollTop = stepsEl.scrollHeight;
      }
    }
    if (endBtn) {
      endBtn.disabled = !AI_TASK_ACTIVE;
      endBtn.hidden = !AI_TASK_ACTIVE;
    }
    if (backBtn) {
      const target = (LAST_USER_WS >= 0 && LAST_USER_WS !== AI_WS_INDEX) ? LAST_USER_WS : 0;
      backBtn.textContent = '返回「' + (WS_NAMES[target] || '我的桌面') + '」';
    }
  }

  let AI_TASK_SIG = '';
  function aiTaskSnapshotSig(task) {
    const steps = Array.isArray(task && task.steps) ? task.steps : [];
    const last = steps.length ? steps[steps.length - 1] : null;
    return [task && task.id || '', task && task.status || '', task && task.phase || 0,
      Math.round(Number(task && task.progress) || 0), task && task.step_current || '',
      task && task.step_total || '', task && task.current_step || '', steps.length,
      last ? (last.text || last.action || '') : '', task && task.summary || '', task && task.error || ''].join('\u0001');
  }

  function applyAITaskSnapshot(task) {
    if (!task || typeof task !== 'object') return;
    const sig = aiTaskSnapshotSig(task);
    const wasActive = AI_TASK_ACTIVE;
    AI_TASK = task;
    AI_TASK_ACTIVE = task.status === 'active' && task.active !== false;
    if (sig === AI_TASK_SIG) return;
    AI_TASK_SIG = sig;
    if (wasActive && !AI_TASK_ACTIVE) {
      closeAIWins();
    } else if (AI_TASK_ACTIVE) {
      wins.forEach(w => { if (w.ai) syncWinWsClasses(w); });
      if (CURRENT_WS === AI_WS_INDEX) layout();
    }
    syncAIDesk();
    syncIsland();
  }

  async function fetchAITaskState() {
    try {
      const prev = AI_TASK && AI_TASK.status ? AI_TASK.status : 'idle';
      const t = await fetch('/api/ai/task').then(r => r.json());
      if (!t || t.ok === false) return;
      applyAITaskSnapshot(t);
      if (prev === 'active' && t.status !== 'active') setTimeout(() => fetchAIHistory(true), 250);
    } catch (err) {}
  }

  async function endAITaskFromHost() {
    if (!AI_TASK_ACTIVE) return;
    let res = null;
    try {
      res = await fetch('/api/ai/operate/cancel', {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}'
      }).then(r => r.json());
    } catch (err) {}
    if (!res || !res.ok) {
      try {
        res = await fetch('/api/ai/task/end', {
          method: 'POST', headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ status: 'cancelled', summary: '宿主手动取消任务' })
        }).then(r => r.json());
      } catch (err) {}
    }
    if (res && res.task) applyAITaskSnapshot(res.task);
    else if (res && res.status) applyAITaskSnapshot(res);
    setTimeout(fetchAITaskState, 300);
  }

  /* ---------------- 覆盖主桌面入口 ---------------- */
  function hookParentEntries() {
    window.ploxOpenWindows = function () {
      return wsWins().map(w => ({ id: w.id, name: w.app.name, title: w.title || w.app.name,
        min: !!w.min, focused: w.id === focusedId, mode: w.mode, topmost: !!w.topmost, ws: w.ws }));
    };
    window.ploxWorkspaceState = function () { return { current: CURRENT_WS, total: WS_TOTAL, names: WS_NAMES.slice(), kinds: WS_KINDS.slice(), ai_index: AI_WS_INDEX }; };
    window.ploxWorkspaceSwitch = function (n) { switchWorkspace(n); };
    window.ploxAITaskActive = function () { return !!AI_TASK_ACTIVE; };
    window.ploxAIWorkspaceIndex = function () { return AI_WS_INDEX; };
    window.ploxAITaskSnapshot = function () { return AI_TASK; };
    window.ploxAIEndTask = endAITaskFromHost;
    window.ploxAISyncTask = fetchAITaskState;
    window.ploxAIAllowedApps = function () { return Array.from(AI_ALLOWED); };
    window.ploxHistory = function () { return RECENT_HISTORY.slice(0, 12); };
    window.ploxMedia = mediaSnapshot;
    window.ploxMediaCmd = mediaCommand;
    window.ploxWMFocus = function (id) { if (wins.has(id)) focusWin(id); };
    window.ploxWMClose = function (id) { closeWin(id); };
    window.ploxWMMin = function (id) { action(id, 'min'); };
    window.openApp = function (id, opts) { if (id === 'assistant') return openAssistantOnDesktop(opts || {}); return openWin(id, opts); };
    window.openFiles = function (path) { return openWin('files', path ? { arg: path } : undefined); };
    window.openTransfer = function (p) { return openWin('transfer', p ? { arg: p } : undefined); };
    window.openVault = function () { return openWin('vault'); };
    window.openMarket = function () { return openWin('market'); };
    window.openDisks = function () { return openWin('devices'); };
    window.openDevices = function () { return openWin('devices'); };
    window.openGuard = function () { return openWin('guard'); };
    window.openDefaultApps = function () { return openWin('defaults'); };
    window.openNetworkSettings = function () { return openWin('net'); };
    window.openCompat = function () { return openWin('compat'); };
    window.openPath = function (path) { return openPathForWM(path); };
    window.updateIsland = syncIsland;
  }

  function init() {
    // 顶栏：替换原 AI 按钮监听，新增窗口管理按钮
    const oldAssistant = document.getElementById('btnAssistant');
    if (oldAssistant) {
      const b = oldAssistant.cloneNode(true);
      oldAssistant.replaceWith(b);
      b.addEventListener('click', () => openAssistantOnDesktop());
    }
    const btnWin = document.getElementById('btnWin');
    if (btnWin) btnWin.addEventListener('click', e => {
      e.stopPropagation();
      setWinMenu(!menuOpen);
    });
    bindWinMenu();
    rebindIsland();
    hookParentEntries();
    loadWorkspaceState();
    // AI 工作台侧栏按钮：宿主查看任务进程；空闲时不轮询任务接口。
    const aiAskBtn = document.getElementById('aiDeskAsk');
    if (aiAskBtn) aiAskBtn.addEventListener('click', () => openAssistantOnDesktop({ focus: true }));
    const aiBackBtn = document.getElementById('aiDeskBack');
    if (aiBackBtn) aiBackBtn.addEventListener('click', () => {
      const target = (LAST_USER_WS >= 0 && LAST_USER_WS !== AI_WS_INDEX) ? LAST_USER_WS : 0;
      switchWorkspace(target);
    });
    const aiEndBtn = document.getElementById('aiDeskEnd');
    if (aiEndBtn) aiEndBtn.addEventListener('click', endAITaskFromHost);
    const aiHistBox = document.getElementById('aiDeskHistory');
    if (aiHistBox) aiHistBox.addEventListener('click', async e => {
      const rerun = e.target.closest('.ai-hist-rerun');
      if (rerun) {
        if (rerun.disabled || AI_TASK_ACTIVE) return;
        const item = AI_HISTORY.find(x => x && String(x.history_id || x.id || '') === rerun.dataset.histId);
        if (!item || !item.goal) return;
        rerun.disabled = true;
        await rerunAIHistory(item.goal);
        return;
      }
      const detailBtn = e.target.closest('.ai-hist-detail-btn');
      if (detailBtn) {
        const id = String(detailBtn.dataset.histId || '');
        AI_HISTORY_EXPANDED = (id && AI_HISTORY_EXPANDED === id) ? '' : id;
        AI_HISTORY_SIG = '';
        renderAIHistory();
        return;
      }
      const del = e.target.closest('.ai-hist-del');
      if (del) {
        if (del.disabled) return;
        del.disabled = true;
        await deleteAIHistoryItem(del.dataset.histId);
        del.disabled = false;
      }
    });
    const aiHistSearch = document.getElementById('aiDeskHistSearch');
    if (aiHistSearch) {
      const applySearch = () => {
        const val = String(aiHistSearch.value || '').trim().slice(0, 120);
        if (val === AI_HISTORY_FILTER.q) return;
        AI_HISTORY_FILTER.q = val;
        AI_HISTORY_SIG = '';
        AI_HISTORY_FETCH_AT = 0;
        fetchAIHistory(true);
      };
      aiHistSearch.addEventListener('input', () => {
        const clearBtn = document.getElementById('aiDeskHistSearchClear');
        if (clearBtn) clearBtn.hidden = !String(aiHistSearch.value || '').trim();
        clearTimeout(AI_HISTORY_SEARCH_TIMER);
        AI_HISTORY_SEARCH_TIMER = setTimeout(applySearch, 240);
      });
      aiHistSearch.addEventListener('keydown', e => {
        if (e.key === 'Enter') { e.preventDefault(); clearTimeout(AI_HISTORY_SEARCH_TIMER); applySearch(); }
        if (e.key === 'Escape') { aiHistSearch.value = ''; clearTimeout(AI_HISTORY_SEARCH_TIMER); applySearch(); }
      });
    }
    const aiHistSearchClear = document.getElementById('aiDeskHistSearchClear');
    if (aiHistSearchClear) aiHistSearchClear.addEventListener('click', () => {
      if (aiHistSearch) aiHistSearch.value = '';
      aiHistSearchClear.hidden = true;
      clearTimeout(AI_HISTORY_SEARCH_TIMER);
      if (AI_HISTORY_FILTER.q) {
        AI_HISTORY_FILTER.q = '';
        AI_HISTORY_SIG = '';
        AI_HISTORY_FETCH_AT = 0;
        fetchAIHistory(true);
      }
      if (aiHistSearch) aiHistSearch.focus();
    });
    const aiHistFilter = document.getElementById('aiDeskHistFilter');
    if (aiHistFilter) aiHistFilter.addEventListener('change', () => {
      AI_HISTORY_FILTER.status = String(aiHistFilter.value || '');
      AI_HISTORY_SIG = '';
      AI_HISTORY_FETCH_AT = 0;
      fetchAIHistory(true);
    });
    const aiHistToggle = document.getElementById('aiDeskHistToggle');
    if (aiHistToggle) aiHistToggle.addEventListener('click', () => {
      AI_HISTORY_OPEN = !AI_HISTORY_OPEN;
      AI_HISTORY_SIG = '';
      renderAIHistory();
      if (AI_HISTORY_OPEN) fetchAIHistory(true);
    });
    const aiHistClear = document.getElementById('aiDeskHistClear');
    if (aiHistClear) aiHistClear.addEventListener('click', async () => {
      if (!AI_HISTORY.length) { if (typeof toast === 'function') toast('暂无任务历史'); return; }
      aiHistClear.disabled = true;
      try {
        const r = await fetch('/api/ai/history/clear', {
          method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}'
        }).then(x => x.json());
        if (r && r.ok) {
          AI_HISTORY = [];
          AI_HISTORY_STATS = { total: 0, done: 0, failed: 0, cancelled: 0, success_rate: 0, avg_elapsed: 0 };
          AI_HISTORY_EXPANDED = '';
          AI_HISTORY_SIG = '';
          renderAIHistory();
          if (typeof toast === 'function') toast('任务历史已清空');
        } else if (typeof toast === 'function') toast('清空失败：' + ((r && r.error) || '未知错误'));
      } catch (e) {
        if (typeof toast === 'function') toast('清空任务历史失败');
      }
      aiHistClear.disabled = false;
    });
    fetchAITaskState().then(syncAIDesk);
    fetchAIHistory(true);
    setInterval(() => { fetchAITaskState(); }, 800);
    window.addEventListener('message', handleMessage);
    window.addEventListener('resize', () => { closeLayoutPop(); layoutSoon(); });
    document.addEventListener('pointerdown', e => {
      if (!layoutPop || layoutPop.hidden) return;
      if (e.target.closest && (e.target.closest('.win-layout-pop') || e.target.closest('.wmax'))) return;
      closeLayoutPop();
    }, true);
    window.addEventListener('keydown', e => {
      if (e.key === 'Escape' && layoutPop && !layoutPop.hidden) { closeLayoutPop(); return; }
      if (e.altKey && e.shiftKey && (e.key === 'PageUp' || e.key === 'PageDown')) {
        e.preventDefault();
        switchWorkspace((CURRENT_WS + (e.key === 'PageDown' ? 1 : -1) + WS_TOTAL) % WS_TOTAL);
        return;
      }
      if (!focusedId || dragActive) return;
      if (e.altKey && e.shiftKey) {
        const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
        if (k === 'ArrowLeft') { e.preventDefault(); action(focusedId, 'left'); }
        else if (k === 'ArrowRight') { e.preventDefault(); action(focusedId, 'right'); }
        else if (k === 'ArrowUp') { e.preventDefault(); action(focusedId, 'top'); }
        else if (k === 'ArrowDown') { e.preventDefault(); action(focusedId, 'bottom'); }
        else if (k === 'q') { e.preventDefault(); action(focusedId, 'quad'); }
        else if (k === 'm') { e.preventDefault(); action(focusedId, 'max'); }
        else if (k === 'n') { e.preventDefault(); action(focusedId, 'min'); }
      }
    });
    // 桌面快捷「整理窗口」同时整理 Web 窗口与原生窗口
    document.addEventListener('click', e => {
      const b = e.target.closest('[data-act="tile"]');
      if (b && wins.size) autoTileAll();
    }, true);
    updateChrome();
    syncIsland();
    // 原生任务栏命令队列：点击分组/预览可聚焦、最小化或关闭对应 DOM 窗口
    let wmCmdSince = 0;
    setInterval(async () => {
      if (document.hidden) return;
      try {
        const r = await fetch('/api/wm/cmd?since=' + wmCmdSince).then(x => x.json());
        if (!r || !Array.isArray(r.cmds)) return;
        r.cmds.forEach(c => {
          wmCmdSince = Math.max(wmCmdSince, Number(c.seq) || wmCmdSince);
          if (c.cmd === 'focus' && wins.has(c.id)) { if (wins.get(c.id).min) focusWin(c.id); else focusWin(c.id); }
          else if (c.cmd === 'toggle' && wins.has(c.id)) {
            const w = wins.get(c.id);
            if (w.min) focusWin(c.id);
            else if (focusedId === c.id) action(c.id, 'min');
            else focusWin(c.id);
          }
          else if (c.cmd === 'min') action(c.id, 'min');
          else if (c.cmd === 'close') closeWin(c.id);
          else if (c.cmd === 'tile') autoTileAll();
          else if (c.cmd === 'notify') {
            try {
              if (typeof window.islandNotify === 'function') {
                window.islandNotify(c.text || c.title || '通知', { title: c.title || '系统通知', tone: c.tone || 'ok', app: c.app || 'AI 助手', history: false });
              }
            } catch (err) {}
          }
          else if (c.cmd === 'workspace') applyWorkspaceLocal(Number(c.ws) || 0, { fromServer: true });
          else if (c.cmd === 'workspace_sync') syncWorkspaceMeta(c);
          else if (c.cmd === 'window_move') moveWinToWorkspace(c.id, Number(c.ws), { fromServer: true });
          else if (c.cmd === 'ai_task_start') {
            if (c.task) {
              closeAIWins();
              AI_TASK = c.task;
              AI_TASK_ACTIVE = true;
              syncAIDesk();
              syncIsland();
            }
          }
          else if (c.cmd === 'ai_task_end') {
            if (c.task) applyAITaskSnapshot(c.task);
            else { AI_TASK_ACTIVE = false; AI_TASK = null; closeAIWins(); syncAIDesk(); syncIsland(); }
          }
        });
      } catch (e) {}
    }, 400);
    // 主题 / 动效切换时同步到所有已打开的嵌入窗口
    try {
      new MutationObserver(() => {
        const theme = document.documentElement.dataset.theme || 'light';
        const motion = document.documentElement.dataset.motion || 'lite';
        wins.forEach(w => {
          try {
            const p = JSON.parse(localStorage.getItem('nova.prefs') || '{}');
            const anims = [p.animWin !== false, p.animIsland !== false, p.animPanel !== false].map(v => v ? 1 : 0).join('');
            w.iframe.contentWindow.postMessage({ ploxCmd: 'appearance', theme, motion, anims }, '*');
          } catch (err) {}
        });
      }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-motion'] });
    } catch (err) {}
  }

  init();
})();
