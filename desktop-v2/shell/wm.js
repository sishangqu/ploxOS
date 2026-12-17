/* ploxOS v4.26 — 多窗口管理器（左右/上下分屏、四角四分屏、放大缩小、自动铺屏） */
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

  const AI_SRC = {
    win: { ready: null, loading: false, progress: 0, stage: '', using: false, open: false },
  };
  const QUAD_ORDER = ['tl', 'tr', 'bl', 'br'];
  const QUAD_LABEL = { tl: '左上', tr: '右上', bl: '左下', br: '右下' };
  const HALF_MODES = ['left', 'right', 'top', 'bottom'];
  let UI_MUSIC = { current: null, name: '', playing: false, progress: 0 };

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
    if (arg) src += '&arg=' + encodeURIComponent(arg);
    return src;
  }

  function layoutSoon() {
    clearTimeout(layoutTimer);
    layoutTimer = setTimeout(layout, 50);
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

  function layoutRegion(list, rect) {
    if (!list.length) return;
    const gap = 12;
    const byZ = list.slice().sort((a, b) => b.z - a.z);
    const leftWin = byZ.find(w => w.mode === 'left') || null;
    const rightWin = byZ.find(w => w.mode === 'right') || null;
    if (leftWin || rightWin) {
      const half = (rect.w - gap) / 2;
      if (leftWin) {
        place(leftWin, { x: rect.x, y: rect.y, w: half, h: rect.h });
        layoutRegion(list.filter(w => w !== leftWin), { x: rect.x + half + gap, y: rect.y, w: half, h: rect.h });
      } else {
        place(rightWin, { x: rect.x + half + gap, y: rect.y, w: half, h: rect.h });
        layoutRegion(list.filter(w => w !== rightWin), { x: rect.x, y: rect.y, w: half, h: rect.h });
      }
      return;
    }
    const topWin = byZ.find(w => w.mode === 'top') || null;
    const bottomWin = byZ.find(w => w.mode === 'bottom') || null;
    if (topWin || bottomWin) {
      const half = (rect.h - gap) / 2;
      if (topWin) {
        place(topWin, { x: rect.x, y: rect.y, w: rect.w, h: half });
        layoutRegion(list.filter(w => w !== topWin), { x: rect.x, y: rect.y + half + gap, w: rect.w, h: half });
      } else {
        place(bottomWin, { x: rect.x, y: rect.y + half + gap, w: rect.w, h: half });
        layoutRegion(list.filter(w => w !== bottomWin), { x: rect.x, y: rect.y, w: rect.w, h: half });
      }
      return;
    }
    const quads = byZ.filter(w => w.mode === 'quad');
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
      const rest = byZ.filter(w => w.mode !== 'quad');
      const free = QUAD_ORDER.filter(c => !used[c]);
      free.forEach((c, i) => {
        if (!rest.length) return;
        if (i === free.length - 1 && rest.length > 1) layoutRegion(rest.splice(0), cells[c]);
        else place(rest.shift(), cells[c]);
      });
      return;
    }
    const rs = gridRects(rect.x, rect.y, rect.w, rect.h, list.length);
    byZ.forEach((w, i) => place(w, rs[i]));
  }

  function layout() {
    if (!wmEl) return;
    const W = wmEl.clientWidth;
    const H = wmEl.clientHeight;
    if (W < 50 || H < 50) return;
    const visible = [...wins.values()].filter(w => !w.min);
    if (!visible.length) return;
    visible.forEach(w => {
      w.el.classList.toggle('min', !!w.min);
      w.el.classList.toggle('maximized', w.mode === 'max');
    });
    const maxWin = visible.slice().sort((a, b) => b.z - a.z).find(w => w.mode === 'max');
    if (maxWin) {
      place(maxWin, { x: 0, y: 0, w: W, h: H });
      const others = visible.filter(w => w !== maxWin);
      const rs = gridRects(0, 0, W, H, others.length);
      others.forEach((w, i) => place(w, rs[i]));
      return;
    }
    layoutRegion(visible, { x: 0, y: 0, w: W, h: H });
  }

  function rebuildControls(w) {
    const ctl = w.el.querySelector('.win-ctl');
    if (!ctl) return;
    const maxOn = w.mode === 'max';
    const quadTitle = w.mode === 'quad'
      ? '四分屏 · ' + (QUAD_LABEL[w.corner] || '左上') + '（点击切换四角，循环后取消）'
      : '四分屏（点击依次切换左上/右上/左下/右下）';
    const btn = (act, iconSvg, title, on) =>
      '<button class="wbtn' + (on ? ' on' : '') + '" data-wact="' + act + '" title="' + title + '" aria-label="' + title + '">' + iconSvg + '</button>';
    ctl.innerHTML =
      btn('left', WIC.left, '左分屏（再次点击取消）', w.mode === 'left') +
      btn('right', WIC.right, '右分屏（再次点击取消）', w.mode === 'right') +
      btn('top', WIC.top, '上半屏（再次点击取消）', w.mode === 'top') +
      btn('bottom', WIC.bottom, '下半屏（再次点击取消）', w.mode === 'bottom') +
      btn('quad', WIC.quad, quadTitle, w.mode === 'quad') +
      btn('max', maxOn ? WIC.restore : WIC.max, maxOn ? '还原窗口' : '最大化', maxOn) +
      btn('min', WIC.min, '最小化', false) +
      '<button class="wbtn wclose" data-wact="close" title="关闭应用" aria-label="关闭应用">' + WIC.close + '</button>';
  }

  function createWin(app, opts) {
    const el = document.createElement('section');
    el.className = 'win loading';
    el.dataset.app = app.id;
    el.setAttribute('aria-label', app.name);
    el.innerHTML = '<div class="win-ctl"></div><iframe title="' + escapeHtml(app.name) + '" allow="autoplay"></iframe>';
    const iframe = el.querySelector('iframe');
    iframe.src = buildSrc(app.id, opts && opts.arg);
    const w = {
      id: app.id, app, el, iframe, mode: 'auto', prevMode: 'auto', corner: 'tl',
      min: false, z: ++zSeq, title: app.name, videoFs: false, videoPrev: null,
    };
    rebuildControls(w);
    el.addEventListener('pointerdown', () => focusWin(w.id), true);
    el.addEventListener('click', e => {
      const btn = e.target.closest('[data-wact]');
      if (!btn) return;
      e.stopPropagation();
      const act = btn.dataset.wact;
      if (act === 'close') closeWin(w.id);
      else action(w.id, act);
    });
    iframe.addEventListener('load', () => el.classList.remove('loading'));
    setTimeout(() => el.classList.remove('loading'), 4000);
    wmEl.appendChild(el);
    wins.set(w.id, w);
    iframe.addEventListener('error', () => { el.classList.remove('loading'); toast('窗口加载失败：' + app.name); });
    return w;
  }

  function focusWin(id) {
    const w = wins.get(id);
    if (!w) return;
    const changedMin = w.min;
    if (w.min) {
      w.min = false;
      w.el.classList.remove('min');
      if (w.mode === 'auto' && w.prevMode && w.prevMode !== 'max') w.mode = w.prevMode;
    }
    focusedId = id;
    w.z = ++zSeq;
    w.el.style.zIndex = String(100 + w.z);
    wins.forEach(o => o.el.classList.toggle('focused', o === w));
    if (changedMin) layout();
    updateChrome();
    syncIsland();
  }

  function nextFocusable() {
    const list = [...wins.values()].filter(w => !w.min).sort((a, b) => b.z - a.z);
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
    if (w.id === 'music') {
      UI_MUSIC = { current: null, name: '', playing: false, progress: 0 };
    }
  }

  function closeWin(id) {
    const w = wins.get(id);
    if (!w) return;
    resetWinStateForClosed(w);
    try { w.el.remove(); } catch (e) {}
    wins.delete(id);
    if (focusedId === id) focusedId = nextFocusable();
    if (focusedId) {
      const nw = wins.get(focusedId);
      if (nw) {
        nw.z = ++zSeq;
        nw.el.style.zIndex = String(100 + nw.z);
        wins.forEach(o => o.el.classList.toggle('focused', o === nw));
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
    const w = wins.get(id);
    if (!w) return;
    if (w.min && act !== 'close') { w.min = false; w.el.classList.remove('min'); }
    if (act === 'quad') {
      if (w.videoFs) exitVideoFs(w);
      if (w.mode === 'quad') {
        const idx = QUAD_ORDER.indexOf(w.corner || 'tl');
        if (idx >= QUAD_ORDER.length - 1) { w.mode = 'auto'; w.corner = 'tl'; }
        else w.corner = QUAD_ORDER[idx + 1];
      } else {
        w.corner = QUAD_ORDER.find(c => ![...wins.values()].some(o => o !== w && o.mode === 'quad' && o.corner === c)) || 'tl';
        w.mode = 'quad';
      }
      if (w.mode === 'quad') {
        wins.forEach(o => {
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
        wins.forEach(o => { if (o !== w && o.mode === act) { o.mode = 'auto'; rebuildControls(o); } });
        w.mode = act;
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
        w.mode = 'max';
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
    wins.forEach(w => {
      if (w.videoFs) exitVideoFs(w);
      w.min = false;
      w.mode = 'auto';
      w.prevMode = 'auto';
      w.corner = 'tl';
      w.el.classList.remove('min', 'maximized');
      rebuildControls(w);
    });
    focusedId = nextFocusable() || focusedId;
    layout();
    updateChrome();
    syncIsland();
    renderWinMenu();
    if (wins.size) toast(wins.size > 1 ? '已自动铺屏：' + wins.size + ' 个窗口' : '已还原窗口铺满');
  }

  function quadTileAll() {
    const vis = [...wins.values()].filter(w => !w.min).sort((a, b) => b.z - a.z);
    if (!vis.length) { toast('还没有打开的应用窗口'); return; }
    if (vis.length > 4) { autoTileAll(); toast('超过 4 个窗口，已自动网格铺屏'); return; }
    vis.forEach(w => {
      if (w.videoFs) exitVideoFs(w);
      w.min = false; w.prevMode = 'auto'; w.corner = 'tl';
      w.el.classList.remove('min', 'maximized');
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
    wins.forEach(rebuildControls);
    layout();
    updateChrome();
    syncIsland();
    renderWinMenu();
    toast(vis.length >= 4 ? '已四分铺屏：4 个窗口' : '已分屏铺放：' + vis.length + ' 个窗口');
  }

  function openWin(id, opts) {
    const app = findApp(id);
    if (!app) return null;
    if (app.exec || id === 'browser') {
      rememberApp(id);
      if (id === 'browser') {
        api('/api/launch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ app: 'browser' }) });
        toast('已启动 Firefox');
      } else {
        launchExternal(app.exec, app.id);
      }
      return null;
    }
    const existing = wins.get(id);
    if (existing) {
      if (opts && opts.arg) {
        existing.iframe.src = buildSrc(id, opts.arg);
        existing.el.classList.add('loading');
        existing.mode = 'auto';
        rebuildControls(existing);
        layout();
      }
      focusWin(id);
      return existing;
    }
    rememberApp(id);
    const w = createWin(app, opts || {});
    focusWin(id);
    layout();
    return w;
  }

  function openPathForWM(path) {
    if (!path) return;
    const kind = fileKind(path);
    const handler = defaultAppFor(path) || DEFAULT_APPS[kind] || 'system';
    if (handler === 'image') { openWin('image', { arg: path }); return; }
    if (handler === 'video') { openWin('video', { arg: path }); return; }
    if (handler === 'music') { openWin('music', { arg: path }); return; }
    if (handler === 'editor') { openWin('editor', { arg: path }); return; }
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
    const n = [...wins.values()].filter(x => !x.min).length;
    return n > 1 ? '自动铺屏' : '窗口';
  }

  function updateChrome() {
    const count = [...wins.values()].length;
    const visibleCount = [...wins.values()].filter(x => !x.min).length;
    document.body.classList.toggle('has-visible-wins', visibleCount > 0);
    const badge = document.getElementById('winCount');
    if (badge) {
      badge.textContent = String(count);
      badge.classList.toggle('zero', count === 0);
    }
    const w = focusedId ? wins.get(focusedId) : null;
    if (w && !w.min) setPage(w.title || w.app.name);
    else if (!count) setPage('桌面');
    renderWinMenu();
  }

  function renderWinMenu() {
    const menu = document.getElementById('winMenu');
    if (!menu || !menuOpen) return;
    const list = [...wins.values()].sort((a, b) => b.z - a.z);
    menu.innerHTML =
      '<div class="wm-head"><b>窗口管理</b><span>' + list.length + ' 个窗口 · 自动铺屏</span></div>' +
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
      '<div class="wm-hint">每个窗口右上角：左分屏 / 右分屏 / 上半屏 / 下半屏 / 四分屏（点击在左上·右上·左下·右下间轮换，循环后取消）/ 最大化 / 最小化 / 关闭。打开多个应用会自动铺屏；快捷键 Alt+Shift+方向键 左右上下分屏，Q 四分屏，M 最大化，N 最小化。</div>';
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
          wins.forEach(w => { if (!w.min) action(w.id, 'min'); });
          setWinMenu(false);
        } else if (a === 'closeall') {
          [...wins.keys()].forEach(id => closeWin(id));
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

  /* ---------------- 灵动岛（父桌面侧，整合 AI 窗口 / 后台音乐） ---------------- */
  function syncIsland() {
    const el = document.getElementById('dynamicIsland');
    if (!el) return;
    const title = document.getElementById('islandTitle');
    const sub = document.getElementById('islandSub');
    const bar = document.getElementById('islandProgress');
    const play = document.getElementById('islandPlay');
    const assist = wins.get('assistant');
    const assistOpen = !!(assist && !assist.min);
    const ready = AI_SRC.win.ready === true;
    const using = !!AI_SRC.win.using;
    const loading = !ready && !!AI_SRC.win.loading;
    const progress = Number(AI_SRC.win.progress) || 0;
    const stage = AI_SRC.win.stage || '加载模型';

    if (loading) {
      el.className = 'island ai expanded loading';
      if (title) title.textContent = 'AI 助手';
      if (sub) sub.textContent = stage + ' · ' + Math.round(progress) + '%';
      if (bar) bar.style.width = Math.max(2, Math.min(100, progress)) + '%';
      return;
    }
    if (ready && using) {
      el.className = 'island ai expanded using eyes';
      if (title) title.textContent = 'AI 助手';
      if (sub) sub.textContent = '思考中…';
      if (bar) bar.style.width = '0%';
      return;
    }
    if (UI_MUSIC.current) {
      el.className = 'island music expanded';
      if (title) title.textContent = UI_MUSIC.name || (UI_MUSIC.current && UI_MUSIC.current.name) || '音乐';
      if (sub) sub.textContent = UI_MUSIC.playing ? '正在后台播放' : '已暂停';
      if (play) play.textContent = UI_MUSIC.playing ? '❚❚' : '▶';
      if (bar) bar.style.width = Math.max(0, Math.min(100, (Number(UI_MUSIC.progress) || 0) * 100)) + '%';
      return;
    }
    if (ready && assistOpen) {
      el.className = 'island ai expanded using eyes appmode';
      if (title) title.textContent = 'AI 助手';
      if (sub) sub.textContent = '正在使用';
      if (bar) bar.style.width = '0%';
      return;
    }
    const fw = focusedId ? wins.get(focusedId) : null;
    if (fw && !fw.min) {
      el.className = 'island appmode expanded';
      if (title) title.textContent = fw.title || fw.app.name;
      const visible = [...wins.values()].filter(w => !w.min).length;
      if (sub) sub.textContent = visible > 1 ? visible + ' 个窗口 · 正在使用' : '正在使用';
      if (bar) bar.style.width = '0%';
      return;
    }
    el.className = 'island collapsed';
    if (bar) bar.style.width = '0%';
  }

  function sendMusicCmd(cmd) {
    const w = wins.get('music');
    if (!w || !w.iframe) return;
    try { w.iframe.contentWindow.postMessage({ ploxCmd: 'music', cmd }, '*'); } catch (e) {}
  }

  function rebindIsland() {
    const el = document.getElementById('dynamicIsland');
    if (!el) return;
    const fresh = el.cloneNode(true);
    el.replaceWith(fresh);
    fresh.addEventListener('click', e => {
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
      if (e.target.closest('#islandMain')) {
        if (UI_MUSIC.current) {
          if (wins.has('music')) focusWin('music'); else openWin('music');
        } else {
          if (wins.has('assistant')) focusWin('assistant'); else openWin('assistant');
        }
      }
    });
  }

  /* ---------------- 嵌入窗口消息 ---------------- */
  function handleMessage(e) {
    const d = e.data;
    if (!d || d.plox !== 1) return;
    const appId = d.app;
    if (d.type === 'focus' && appId && wins.has(appId)) {
      focusWin(appId);
      return;
    }
    if (d.type === 'ready' && appId && wins.has(appId)) {
      const w = wins.get(appId);
      w.el.classList.remove('loading');
      return;
    }
    if (d.type === 'panel' && appId && wins.has(appId)) {
      const w = wins.get(appId);
      if (d.title) w.title = d.title;
      if (focusedId === appId) updateChrome();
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
    if (d.type === 'embed-state') {
      if (appId === 'assistant' && d.ai) {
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
      if (appId === 'music') {
        if (d.music) {
          UI_MUSIC = {
            current: d.music,
            name: d.music.name || '',
            playing: !!d.music.playing,
            progress: Number(d.music.progress) || 0,
          };
        } else if (!wins.has('music')) {
          UI_MUSIC = { current: null, name: '', playing: false, progress: 0 };
        }
        syncIsland();
        return;
      }
      return;
    }
    if (d.type === 'open-app' && d.id) {
      openWin(d.id, d.arg ? { arg: d.arg } : undefined);
      return;
    }
    if (d.type === 'open-path' && d.path) {
      openPathForWM(d.path);
      return;
    }
    if (d.type === 'close-win' && appId) {
      closeWin(appId);
      return;
    }
    if (d.type === 'video-fs' && appId && wins.has(appId)) {
      const w = wins.get(appId);
      if (d.on) enterVideoFs(w); else exitVideoFs(w);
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

  /* ---------------- 覆盖主桌面入口 ---------------- */
  function hookParentEntries() {
    window.openApp = function (id, opts) { return openWin(id, opts); };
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
      b.addEventListener('click', () => openWin('assistant'));
    }
    const btnWin = document.getElementById('btnWin');
    if (btnWin) btnWin.addEventListener('click', e => {
      e.stopPropagation();
      setWinMenu(!menuOpen);
    });
    bindWinMenu();
    rebindIsland();
    hookParentEntries();
    window.addEventListener('message', handleMessage);
    window.addEventListener('resize', layoutSoon);
    window.addEventListener('keydown', e => {
      if (!focusedId) return;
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
    // 主题 / 动效切换时同步到所有已打开的嵌入窗口
    try {
      new MutationObserver(() => {
        const theme = document.documentElement.dataset.theme || 'light';
        const motion = document.documentElement.dataset.motion || 'lite';
        wins.forEach(w => {
          try { w.iframe.contentWindow.postMessage({ ploxCmd: 'appearance', theme, motion }, '*'); } catch (err) {}
        });
      }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-motion'] });
    } catch (err) {}
  }

  init();
})();
