/* ploxOS AI 操作层：全部内置 Web 应用语义适配器（v4.63）
 * 仅在嵌入 iframe（?embed=<app>）内生效。任何动作都直接操作用户当前看到的真实界面状态，
 * 并在执行后返回结构化结果；语义动作覆盖主要流程，其余每个按钮/开关/下拉/输入框
 * 均可通过 ai_bridge.js 的通用 click / hover / drag / wheel / key / set_value 精细操作。
 */
(function () {
  'use strict';
  if (typeof IS_EMBED === 'undefined' || !IS_EMBED) return;
  const APP = (typeof EMBED_APP !== 'undefined' && EMBED_APP) ? EMBED_APP : '';
  const wait = (ms) => new Promise(r => setTimeout(r, ms));

  function ok(o) { return Object.assign({ ok: true }, o || {}); }
  function fail(e) { return { ok: false, error: String((e && e.message) || e || '操作失败') }; }
  function S(v, n) { return String(v == null ? '' : v).replace(/\s+/g, ' ').trim().slice(0, n || 200); }
  function abs(p, name) {
    const s = S(p, 500);
    if (!s || s[0] !== '/') throw new Error((name || 'path') + ' 必须是绝对路径（以 / 开头）');
    if (s.indexOf('\0') >= 0) throw new Error('路径非法');
    return s;
  }
  async function get(url) {
    try { return await api(url); } catch (e) { return { ok: false, error: 'HTTP ' + (e.message || e) }; }
  }
  async function post(url, body) {
    try {
      return await api(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body || {}) });
    } catch (e) { return { ok: false, error: 'HTTP ' + (e.message || e) }; }
  }
  function bodyText(n) {
    const b = document.getElementById('panelBody');
    return S(b ? b.innerText : '', n || 320);
  }
  function titleText() {
    const t = document.getElementById('panelTitle');
    return S(t ? t.textContent : '', 80);
  }
  function snap(extra) {
    return Object.assign({ app: APP, title: titleText(), text: bodyText(260) }, extra || {});
  }
  function boolArg(v, d) { return v === undefined || v === null ? !!d : !!v; }
  function intArg(v, d, lo, hi) {
    const n = parseInt(v, 10);
    if (!isFinite(n)) return d;
    return Math.max(lo, Math.min(hi, n));
  }
  function numArg(v, d, lo, hi) {
    const n = Number(v);
    if (!isFinite(n)) return d;
    return Math.max(lo, Math.min(hi, n));
  }
  function clone(o) { try { return JSON.parse(JSON.stringify(o)); } catch (e) { return {}; } }
  function embedOpen(id, arg) {
    if (typeof embedPost === 'function') {
      embedPost(arg === undefined ? { type: 'open-app', id } : { type: 'open-app', id, arg });
      return true;
    }
    return false;
  }

  /* ============================ 设置 ============================ */
  const PREF_BOOL = new Set(['autoUpdate', 'notify', 'batteryPct', 'developer', 'themeAuto', 'animWin', 'animIsland', 'animPanel', 'lockNotify']);
  const PREF_ENUM = {
    dateFmt: ['cn', 'iso', 'ymd', 'mdy'],
    language: ['zh', 'en'],
    lockType: ['default', 'image'],
    refreshRate: ['', '60', '90', '120', '144'],
    screenTimeout: ['1', '2', '3', '5', '10', '15', '30', '60', 'never', '0'],
  };
  const PREF_NUM = { fontScale: [0.75, 1.5], iconSize: [48, 88], wallDim: [0, 60] };
  function coercePref(key, value) {
    if (!(key in SET_PREF_DEFAULT)) throw new Error('未知设置项: ' + key + '（可用：' + Object.keys(SET_PREF_DEFAULT).join(', ') + '）');
    if (PREF_BOOL.has(key)) {
      if (typeof value === 'string') return value === 'true' || value === '1' || value === 'on';
      return !!value;
    }
    if (PREF_ENUM[key]) {
      const v = String(value);
      if (!PREF_ENUM[key].includes(v)) throw new Error(key + ' 仅支持: ' + PREF_ENUM[key].join(', '));
      return v;
    }
    if (PREF_NUM[key]) {
      const n = Number(value);
      if (!isFinite(n)) throw new Error(key + ' 需要数字');
      return Math.max(PREF_NUM[key][0], Math.min(PREF_NUM[key][1], n));
    }
    if (key === 'scheme') {
      const sc = (typeof COLOR_SCHEMES !== 'undefined' ? COLOR_SCHEMES : []).find(x => x.id === value || x.name === value);
      if (!sc) throw new Error('未知色系: ' + value + '（可用：' + (typeof COLOR_SCHEMES !== 'undefined' ? COLOR_SCHEMES.map(x => x.id).join(', ') : '') + '）');
      return sc.id;
    }
    if (key === 'lockWallpaper') {
      const v = String(value || '');
      if (v && v[0] !== '/' && !/^https?:\/\//.test(v)) throw new Error('lockWallpaper 需要绝对路径或 URL');
      return v;
    }
    return value;
  }
  function refreshSettingsPage() {
    try {
      const cur = SET_STACK[SET_STACK.length - 1] || 'home';
      if (cur === 'home' || !SET_PAGES[cur]) settingsHome();
      else settingsShow(cur, false);
      if (typeof syncDesktopPrefs === 'function') syncDesktopPrefs();
    } catch (e) {}
  }
  const settingsAdapter = {
    async open_page(a) {
      const page = S(a.page, 40);
      if (page === 'home') { settingsHome(); return { page: 'home' }; }
      if (!SET_PAGES[page]) throw new Error('设置页不存在: ' + page + '（可用：' + Object.keys(SET_PAGES).join(', ') + '）');
      settingsShow(page, false);
      return { page, title: SET_PAGES[page].title || page };
    },
    async back() {
      if (SET_STACK.length > 1) settingsBack(); else settingsHome();
      return { page: SET_STACK[SET_STACK.length - 1] || 'home' };
    },
    async home() { settingsHome(); return { page: 'home' }; },
    async list_pages() {
      return { pages: Object.keys(SET_PAGES).map(id => ({ id, title: SET_PAGES[id].title || id })) };
    },
    async set_theme(a) {
      const want = S(a.theme || a.value || '', 20).toLowerCase();
      if (!['light', 'dark', 'system', 'toggle'].includes(want)) throw new Error('theme 仅支持 light/dark/system/toggle');
      const actual = () => (document.documentElement.dataset.theme || state.theme || 'light');
      const before = actual();
      if (want === 'toggle') {
        if (typeof toggleTheme === 'function') toggleTheme();
      } else if (want === 'system') {
        if (SET_PREFS.themeAuto !== true) { SET_PREFS.themeAuto = true; saveSetPrefs(); }
        if (actual() === 'dark' && typeof toggleTheme === 'function') toggleTheme();
        if (typeof syncDesktopPrefs === 'function') syncDesktopPrefs();
        applyUiPrefs();
      } else {
        if (actual() !== want) {
          if (typeof toggleTheme === 'function') toggleTheme();
          else { state.theme = want; document.documentElement.dataset.theme = want; if (IS_EMBED) embedPost({ type: 'theme', theme: want }); }
        }
        if (SET_PREFS.themeAuto !== false) {
          SET_PREFS.themeAuto = false; saveSetPrefs();
          if (typeof syncDesktopPrefs === 'function') syncDesktopPrefs();
        }
      }
      const after = actual();
      return { theme: after, themeAuto: SET_PREFS.themeAuto, changed: after !== before };
    },
    async set_pref(a) {
      const key = S(a.key, 40);
      if (!key) throw new Error('需要 key');
      const val = coercePref(key, a.value);
      SET_PREFS[key] = val;
      saveSetPrefs();
      applyUiPrefs();
      if (key === 'lockWallpaper' && typeof applyLockWallpaperPreview === 'function') { try { applyLockWallpaperPreview(); } catch (e) {} }
      refreshSettingsPage();
      return { key, value: val, prefs: clone(SET_PREFS) };
    },
    async set_prefs(a) {
      const map = a.prefs && typeof a.prefs === 'object' ? a.prefs : a;
      const keys = Object.keys(map || {}).filter(k => k !== 'ok');
      if (!keys.length) throw new Error('需要 prefs 对象，例如 {"prefs":{"animWin":false,"wallDim":20}}');
      const applied = {};
      keys.forEach(k => {
        const v = coercePref(k, map[k]);
        SET_PREFS[k] = v; applied[k] = v;
      });
      saveSetPrefs(); applyUiPrefs();
      refreshSettingsPage();
      return { applied, prefs: clone(SET_PREFS) };
    },
    async get_pref(a) {
      const key = S(a.key, 40);
      if (key) {
        if (!(key in SET_PREF_DEFAULT)) throw new Error('未知设置项: ' + key);
        return { key, value: SET_PREFS[key] };
      }
      return { prefs: clone(SET_PREFS), pages: Object.keys(SET_PAGES) };
    },
  };

  /* ============================ 文件管理器 ============================ */
  function fileRowsFromDom(limit) {
    return Array.from(document.querySelectorAll('#panelBody .frow[data-path]')).slice(0, limit || 60).map(el => ({
      name: S(el.querySelector('.fname')?.textContent || '', 80),
      type: el.dataset.type || '', path: el.dataset.path || '',
    }));
  }
  async function listDir(path) {
    const d = await get('/api/fs/list?path=' + encodeURIComponent(path));
    if (!d || d.ok === false) throw new Error((d && d.error) || '读取目录失败');
    return {
      path: d.path || path,
      entries: (d.entries || []).slice(0, 100).map(e => ({
        name: e.name, type: e.type, path: e.path, size: e.size || 0,
        mtime: e.mtime || 0,
        size_h: typeof human === 'function' ? human(e.size || 0) : undefined,
      })),
      count: (d.entries || []).length,
    };
  }
  function joinPath(dir, name) {
    const n = S(name, 200);
    if (!n) throw new Error('需要名称');
    if (n[0] === '/') return n;
    return String(dir || state.cwd || '/home/nova').replace(/\/+$/, '') + '/' + n;
  }
  const filesAdapter = {
    async navigate(a) {
      const p = abs(a.path, 'path');
      await openFiles(p);
      const d = await listDir(p);
      return d;
    },
    async open_path(a) {
      const p = abs(a.path, 'path');
      openPath(p);
      return { path: p, opened: true };
    },
    async up() {
      const p = state.cwd || '/home/nova';
      const parent = p.split('/').slice(0, -1).join('/') || '/';
      await openFiles(parent);
      return { path: parent };
    },
    async refresh() {
      await openFiles(state.cwd || '/home/nova');
      return { path: state.cwd || '/home/nova' };
    },
    async mkdir(a) {
      const p = a.path ? abs(a.path, 'path') : joinPath(state.cwd, a.name);
      const r = await post('/api/fs/mkdir', { path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '创建目录失败');
      await openFiles(state.cwd || '/home/nova');
      return { path: p };
    },
    async write_file(a) {
      const p = a.path ? abs(a.path, 'path') : joinPath(state.cwd, a.name);
      const r = await post('/api/fs/write', { path: p, content: String(a.content == null ? '' : a.content) });
      if (!r || r.ok === false) throw new Error((r && r.error) || '写入失败');
      const dir = p.split('/').slice(0, -1).join('/') || '/';
      if (dir === (state.cwd || '')) await openFiles(state.cwd || '/home/nova');
      return { path: p, bytes: String(a.content || '').length };
    },
    async open_selected(a) {
      const p = abs(a.path, 'path');
      openPath(p);
      return { path: p };
    },
    async rename(a) {
      const p = abs(a.path, 'path');
      const name = S(a.name || a.to || a.new_name, 200);
      if (!name) throw new Error('需要新文件名 name');
      const r = await post('/api/fs/rename', { path: p, name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '重命名失败');
      const dir = p.split('/').slice(0, -1).join('/') || '/';
      if (dir === (state.cwd || '')) await openFiles(state.cwd || '/home/nova');
      return { old_path: p, path: r.path || (dir + '/' + name) };
    },
    async rename_sequence(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/fs/rename_sequence', {
        path: p,
        ext: a.ext != null ? a.ext : '.png',
        prefix: a.prefix != null ? a.prefix : 'img_',
        start: a.start != null ? a.start : 1,
        digits: a.digits != null ? a.digits : 3,
        order: a.order != null ? a.order : 'mtime_asc',
      });
      if (!r || r.ok === false) throw new Error((r && r.error) || '批量重命名失败');
      if ((state.cwd || '') === p) await openFiles(p);
      return { path: r.path || p, count: r.count || 0, order: r.order || 'mtime_asc',
        mapping: (r.mapping || []).slice(0, 20) };
    },
    async delete(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/fs/delete', { path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '删除失败');
      const dir = p.split('/').slice(0, -1).join('/') || '/';
      if (dir === (state.cwd || '')) await openFiles(state.cwd || '/home/nova');
      return { path: p, deleted: true, kind: r.kind || '', removed: r.removed || (r.ok ? 1 : 0) };
    },
    async organize(a) {
      const root = a.root ? abs(a.root, 'root') : '/home/user/Desktop';
      const reportPath = a.report_path ? abs(a.report_path, 'report_path') : root.replace(/\/+$/, '') + '/整理结果.txt';
      const body = { root, report_path: reportPath, cleanup_temp: boolArg(a.cleanup_temp, true) };
      const r = await post('/api/fs/organize', body);
      if (!r || r.ok === false) throw new Error((r && r.error) || '整理失败');
      try { if ((state.cwd || '') === root) await openFiles(root); } catch (e) {}
      return { detail: r.detail || ('已整理 ' + (r.count || 0) + ' 个文件，清理 ' + ((r.removed || []).length) + ' 个临时文件'),
        root: r.root || root, report_path: r.report_path || reportPath,
        removed: r.removed || [], moved: r.moved || [], categories: r.categories || {},
        count: r.count || 0, report_preview: S(r.report_preview || '', 400) };
    },
    async find_large(a) {
      const body = {};
      if (a.path) body.path = abs(a.path, 'path');
      else if (Array.isArray(a.paths) && a.paths.length) body.paths = a.paths.map(x => abs(x, 'paths'));
      if (a.min_mb != null) body.min_mb = Number(a.min_mb);
      body.out = a.out ? abs(a.out, 'out') : '/home/user/Desktop/large-files.txt';
      const r = await post('/api/fs/find_large', body);
      if (!r || r.ok === false) throw new Error((r && r.error) || '查找大文件失败');
      return {
        paths: r.paths || [], min_mb: r.min_mb, count: r.count || 0, out: r.out || body.out,
        items: (r.items || []).slice(0, 20),
        text: S(r.text || '', 1400),
      };
    },
    async send_to_transfer(a) {
      const p = abs(a.path, 'path');
      openTransfer(p);
      return { path: p, opened: 'transfer' };
    },
    async vault_add(a) {
      const p = abs(a.path, 'path');
      const st = await get('/api/vault/status');
      if (!st || !st.ok) throw new Error('保密箱不可用');
      if (!st.initialized) throw new Error('保密箱尚未初始化，请先打开保密箱创建口令');
      if (!st.unlocked) throw new Error('保密箱已锁定，请先执行 vault.unlock');
      const r = await vaultAddSmart([p], a.move !== false, null);
      if (!r || r.ok === false) throw new Error((r && r.error) || '移入保密箱失败');
      return { path: p, moved: a.move !== false, count: r.count || 1 };
    },
    async get_state() {
      const cwd = state.cwd || '/home/nova';
      let data = null;
      try { data = await listDir(cwd); } catch (e) {}
      return snap({ cwd, entries: (data && data.entries) || fileRowsFromDom(30), count: data ? data.count : undefined });
    },
  };

  /* ============================ 编辑器 ============================ */
  function editorState() {
    const area = document.getElementById('editArea');
    const path = document.getElementById('editPath');
    return {
      path: path ? path.value : '',
      text: area ? area.value : '',
      chars: area ? area.value.length : 0,
      lines: area ? area.value.split('\n').length : 0,
    };
  }
  const editorAdapter = {
    async open_path(a) {
      const p = abs(a.path, 'path');
      await openFileInEditor(p);
      const st = editorState();
      return { path: st.path || p, chars: st.chars, lines: st.lines };
    },
    async set_text(a) {
      const p = a.path ? abs(a.path, 'path') : '';
      if (p) await openFileInEditor(p);
      const area = document.getElementById('editArea');
      if (!area) throw new Error('编辑器尚未打开');
      if (area.readOnly) throw new Error('当前文件为只读');
      area.value = String(a.text == null ? '' : a.text);
      area.dispatchEvent(new Event('input', { bubbles: true }));
      return Object.assign(editorState(), { text: undefined });
    },
    async append_text(a) {
      const area = document.getElementById('editArea');
      if (!area) throw new Error('编辑器尚未打开');
      area.value = String(area.value || '') + String(a.text == null ? '' : a.text);
      area.dispatchEvent(new Event('input', { bubbles: true }));
      return Object.assign(editorState(), { text: undefined });
    },
    async clear() {
      const area = document.getElementById('editArea');
      if (!area) throw new Error('编辑器尚未打开');
      area.value = '';
      area.dispatchEvent(new Event('input', { bubbles: true }));
      return { chars: 0 };
    },
    async get_text() {
      const st = editorState();
      return { path: st.path, text: st.text, chars: st.chars };
    },
    async save() {
      const st = editorState();
      if (!st.path) throw new Error('编辑器尚未设置保存路径');
      const r = await post('/api/fs/write', { path: st.path, content: st.text });
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      try { const pe = document.getElementById('editPath'); if (pe) pe.value = st.path; } catch (e) {}
      return { path: st.path, bytes: r.bytes || st.chars, saved: true };
    },
    async save_as(a) {
      const p = abs(a.path, 'path');
      const content = a.text != null ? String(a.text) : (document.getElementById('editArea')?.value ?? '');
      const r = await post('/api/fs/write', { path: p, content });
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      const pathEl = document.getElementById('editPath');
      const area = document.getElementById('editArea');
      if (pathEl) pathEl.value = p;
      if (area && a.text != null) area.value = content;
      return { path: p, bytes: content.length };
    },
    async create_card_html(a) {
      const p = a.path ? abs(a.path, 'path') : '/home/user/Desktop/card.html';
      const r = await post('/api/fs/card_html', { path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '生成卡片 HTML 失败');
      try {
        if (document.getElementById('editArea')) await openFileInEditor(p);
      } catch (e) {}
      return { path: r.path || p, bytes: r.bytes || 0, title: r.title || 'ploxOS 卡片' };
    },
    async get_state() {
      const st = editorState();
      return snap({ path: st.path, chars: st.chars, lines: st.lines, preview: st.text.slice(0, 160) });
    },
  };

  /* ============================ 终端 ============================ */
  const terminalAdapter = {
    async run(a) {
      const cmd = S(a.command || a.cmd, 1000);
      if (!cmd) throw new Error('需要 command');
      const input = document.getElementById('termInput');
      const out = document.getElementById('termOut');
      const outEl = out || document.createElement('div');
      if (input) { input.value = cmd; input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); }
      else {
        const r = await post('/api/term', { cmd, cwd: state.termCwd });
        if (r && r.cwd) state.termCwd = r.cwd;
        return { cmd, output: S(r && r.output, 1800), cwd: state.termCwd };
      }
      const before = outEl.textContent || '';
      for (let i = 0; i < 40; i++) {
        await wait(100);
        const after = outEl.textContent || '';
        if (after.length > before.length && !/^[\s\S]*\$ $/.test(after)) {
          if (i > 0 || after.length > before.length + cmd.length) break;
        }
      }
      const full = outEl.textContent || '';
      const lines = full.split('\n');
      const outText = lines.slice(-8).join('\n');
      return { cmd, output: S(outText.replace(cmd, ''), 1800), cwd: state.termCwd };
    },
    async system_report(a) {
      const p = a.path ? abs(a.path, 'path') : '/home/user/Desktop/system-report.txt';
      const r = await post('/api/system/report', { path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '生成系统状态报告失败');
      try {
        const out = document.getElementById('termOut');
        if (out) {
          const pre = document.createElement('pre');
          pre.className = 'term-line';
          pre.textContent = '\n[系统状态报告已保存到 ' + (r.path || p) + ']\n' + String(r.text || '').slice(0, 1200);
          out.appendChild(pre);
          out.scrollTop = out.scrollHeight;
        }
      } catch (e) {}
      return {
        path: r.path || p, bytes: r.bytes || 0, generated_at: r.generated_at || '',
        cpu_pct: r.cpu_pct, mem_pct: r.mem_pct, text: S(r.text || '', 1500),
      };
    },
    async clear() {
      const b = document.getElementById('btnClear'); if (b) b.click(); else { const o = document.getElementById('termOut'); if (o) o.innerHTML = ''; }
      return { cleared: true };
    },
    async get_state() {
      const out = document.getElementById('termOut');
      const text = out ? (out.innerText || '') : '';
      const tail = text.split('\n').slice(-14).join('\n');
      return snap({ cwd: state.termCwd, output_tail: S(tail, 1200) });
    },
  };

  /* ============================ 计算器 ============================ */
  const calcAdapter = {
    async set_expression(a) {
      const inp = document.getElementById('calcIn');
      const out = document.getElementById('calcOut');
      if (!inp) throw new Error('计算器尚未打开');
      inp.value = String(a.expression == null ? '' : a.expression);
      inp.dispatchEvent(new Event('input', { bubbles: true }));
      inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
      await wait(80);
      return { expression: inp.value, result: out ? S(out.textContent, 120) : '' };
    },
    async clear() {
      const inp = document.getElementById('calcIn'); if (inp) { inp.value = ''; inp.dispatchEvent(new Event('input', { bubbles: true })); }
      const out = document.getElementById('calcOut'); if (out) out.textContent = '';
      return { cleared: true };
    },
    async get_state() {
      return snap({
        expression: document.getElementById('calcIn')?.value || '',
        result: S(document.getElementById('calcOut')?.textContent || '', 120),
      });
    },
  };

  /* ============================ 关于 ============================ */
  const aboutAdapter = {
    async get_state() {
      const st = await get('/api/stats');
      const info = {};
      if (st && st.ok !== false) {
        ['hostname', 'platform', 'kernel', 'os', 'version', 'uptime', 'cores', 'cpu', 'memory', 'disk', 'user'].forEach(k => {
          if (st[k] !== undefined) info[k] = st[k];
        });
      }
      return snap({ stats: Object.keys(info).length ? info : undefined, text: bodyText(400) });
    },
  };

  /* ============================ 应用市场 ============================ */
  async function marketListData(cat, q) {
    const d = await get('/api/market/list?cat=' + encodeURIComponent(cat || '全部') + '&q=' + encodeURIComponent(q || ''));
    if (!d || d.ok === false) throw new Error((d && d.error) || '应用市场目录不可用');
    return d;
  }
  function marketSummary(d) {
    return {
      cat: d.cat || '全部', q: d.q || '', cats: d.cats || [],
      installed: d.installed, total: d.total, free: d.free,
      items: (d.items || []).slice(0, 60).map(x => ({
        pkg: x.pkg, name: x.name, summary: S(x.summary || x.desc || '', 100),
        cat: x.cat || '', size: x.size, installed: !!x.installed, version: x.version || '',
      })),
      job: d.job ? { running: !!d.job.running, action: d.job.action, pkg: d.job.pkg, pct: d.job.pct, stage: S(d.job.stage, 80), ok: d.job.ok, error: S(d.job.error, 200) } : null,
    };
  }
  const marketAdapter = {
    async list(a) {
      const cat = S(a.cat || MKT.cat || '全部', 40) || '全部';
      const q = a.q !== undefined ? S(a.q, 80) : S(MKT.q || '', 80);
      return marketSummary(await marketListData(cat, q));
    },
    async search(a) {
      const q = S(a.q != null ? a.q : a.query, 80);
      MKT.cat = '全部'; MKT.q = q;
      await openMarket('全部', q);
      return marketSummary(await marketListData('全部', q));
    },
    async set_category(a) {
      const cat = S(a.cat, 40) || '全部';
      await openMarket(cat, MKT.q || '');
      return marketSummary(await marketListData(cat, MKT.q || ''));
    },
    async refresh() {
      await openMarket(MKT.cat || '全部', MKT.q || '');
      return marketSummary(await marketListData(MKT.cat || '全部', MKT.q || ''));
    },
    async install(a) {
      const pkg = S(a.pkg || a.name, 80);
      if (!/^[a-z0-9][a-z0-9+.\-]{0,79}$/.test(pkg)) throw new Error('无效包名: ' + pkg);
      const r = await post('/api/market/install', { pkg });
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法开始安装');
      const job = document.getElementById('mktJob');
      if (job) job.hidden = false;
      if (typeof mktPollJob === 'function') { try { mktPollJob(() => { if (document.getElementById('mktGrid')) openMarket(MKT.cat || '全部', MKT.q || ''); }); } catch (e) {} }
      return { started: true, action: 'install', pkg, note: '安装异步进行，用 job_status 或 get_state 查看进度' };
    },
    async remove(a) {
      const pkg = S(a.pkg || a.name, 80);
      if (!/^[a-z0-9][a-z0-9+.\-]{0,79}$/.test(pkg)) throw new Error('无效包名: ' + pkg);
      if (a.confirm !== true && a.confirm !== 'REMOVE') throw new Error('卸载需要 confirm:true 明确确认');
      const r = await post('/api/market/remove', { pkg });
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法卸载');
      if (typeof mktPollJob === 'function') { try { mktPollJob(() => { if (document.getElementById('mktGrid')) openMarket(MKT.cat || '全部', MKT.q || ''); }); } catch (e) {} }
      return { started: true, action: 'remove', pkg };
    },
    async update_index() {
      const r = await post('/api/market/index', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法更新索引');
      return { started: true, action: 'index' };
    },
    async job_status() {
      const j = await get('/api/market/job');
      if (!j || j.ok === false) throw new Error((j && j.error) || '任务状态不可用');
      const job = j.job || j;
      return { job: { running: !!job.running, action: job.action, pkg: job.pkg, pct: job.pct, stage: S(job.stage, 80), ok: job.ok, error: S(job.error, 240), log_tail: S(job.log, 800) } };
    },
    async get_state() {
      const d = await marketListData(MKT.cat || '全部', MKT.q || '');
      const sum = marketSummary(d);
      return snap({ cat: sum.cat, q: sum.q, cats: sum.cats, installed: sum.installed, total: sum.total,
        items_on_page: Array.from(document.querySelectorAll('#mktGrid .market-card')).length,
        job: sum.job, text: bodyText(200) });
    },
  };

  /* ============================ 应用中心 ============================ */
  const appsAdapter = {
    async list(a) {
      await loadExternal(false);
      const q = S(a.q || '', 60).toLowerCase();
      const match = (x) => !q || (x.name + ' ' + (x.desc || '') + ' ' + (x.id || '')).toLowerCase().includes(q);
      const builtin = APPS.map(x => ({ id: x.id, name: x.name, desc: x.desc || '', kind: x.exec ? 'native' : 'web', source: 'builtin' })).filter(match);
      const external = (EXTERNAL || []).map(x => ({ id: x.id, name: x.name, desc: x.desc || '', kind: 'external', source: x.source, wine: !!x.wine, native: true })).filter(match);
      return { builtin, external, total: builtin.length + external.length,
        note: 'external 为原生/用户安装应用，不在 AI 工作台隔离范围内，AI 模式下不可启动' };
    },
    async search(a) { return appsAdapter.list({ q: a.q != null ? a.q : a.query }); },
    async open(a) {
      const id = S(a.id || a.app_id, 60);
      if (!id) throw new Error('需要应用 id');
      if (id === APP) return { id, already_open: true };
      const built = APPS.some(x => x.id === id);
      const extra = ['guard', 'defaults', 'net', 'compat'].includes(id) || (typeof EXTRA_APPS !== 'undefined' && Object.prototype.hasOwnProperty.call(EXTRA_APPS || {}, id));
      if (built || extra) {
        const app = built ? APPS.find(x => x.id === id) : null;
        if (app && app.exec) throw new Error('该应用为原生程序，不在 AI 工作台隔离范围内: ' + id);
        embedOpen(id);
        return { id, opened: true };
      }
      const ex = (EXTERNAL || []).find(x => x.id === id || x.name === id || x.rawId === id);
      if (ex) throw new Error('外部/原生应用不在 AI 工作台隔离范围内: ' + (ex.name || id));
      throw new Error('应用不存在: ' + id);
    },
    async refresh() {
      await loadExternal(true);
      if (document.getElementById('appCards')) renderAppCenter(false);
      return { refreshed: true, external: (EXTERNAL || []).length };
    },
    async open_store() { embedOpen('market'); return { opened: 'market' }; },
    async open_compat() { embedOpen('compat'); return { opened: 'compat' }; },
    async get_state() {
      const cards = Array.from(document.querySelectorAll('#appCards .appcard')).slice(0, 40).map(x => S(x.dataset.name || x.textContent, 60));
      return snap({ visible: cards, external_count: (EXTERNAL || []).length, text: bodyText(200) });
    },
  };

  /* ============================ 保密箱 ============================ */
  const vaultAdapter = {
    async status() {
      const st = await vaultApi('/api/vault/status');
      if (!st || st.ok === false) throw new Error((st && st.error) || '保密箱不可用');
      return { initialized: !!st.initialized, unlocked: !!st.unlocked, locked_out: !!st.locked_out,
        autolock_min: st.autolock_min, force_idle: !!st.force_idle, count: st.count || 0,
        items: st.unlocked && Array.isArray(st.items) ? st.items.map(i => ({ id: i.id, name: i.name, size: i.size })) : undefined };
    },
    async setup(a) {
      const pw = String(a.password || '');
      if (pw.length < 4) throw new Error('口令至少 4 位');
      const r = await vaultApi('/api/vault/setup', { password: pw });
      if (!r || r.ok === false) throw new Error((r && r.error) || '创建失败');
      await vaultRender();
      return { initialized: true, unlocked: true };
    },
    async unlock(a) {
      const pw = String(a.password || '');
      if (!pw) throw new Error('需要 password');
      const r = await vaultApi('/api/vault/unlock', { password: pw });
      if (!r || r.ok === false) throw new Error((r && r.error) || '解锁失败');
      await vaultRender();
      return { unlocked: true };
    },
    async lock() {
      const r = await vaultApi('/api/vault/lock', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '锁定失败');
      await vaultRender();
      return { unlocked: false };
    },
    async list() {
      const r = await vaultApi('/api/vault/list');
      if (!r || r.ok === false) throw new Error((r && r.error) || '读取失败（请先解锁）');
      return { items: (r.items || r.entries || []).map(i => ({ id: i.id, name: i.name, size: i.size, mtime: i.mtime })) };
    },
    async _resolve(a) {
      let id = S(a.id, 80);
      let name = S(a.name, 120);
      if (!id && name) {
        const r = await vaultApi('/api/vault/list');
        if (!r || r.ok === false) throw new Error((r && r.error) || '请先解锁保密箱');
        const items = r.items || r.entries || [];
        const hit = items.find(i => i.name === name) || items.find(i => i.id === name) || items.find(i => i.name && i.name.includes(name));
        if (!hit) throw new Error('保密箱内找不到: ' + name);
        id = hit.id;
      }
      if (!id) throw new Error('需要 id 或 name');
      return { id, name };
    },
    async add(a) {
      const paths = (Array.isArray(a.paths) ? a.paths : (a.path ? [a.path] : [])).map(p => abs(p, 'path'));
      if (!paths.length) throw new Error('需要 path 或 paths');
      const move = a.move !== false;
      const r = await vaultAddSmart(paths, move, null);
      if (!r || r.ok === false) throw new Error((r && r.error) || '移入失败');
      if (VAULT_UI && VAULT_UI.view === 'main') { try { await vaultRender(); } catch (e) {} }
      return { added: r.count || paths.length, moved: move, errors: (r.errors || []).slice(0, 3) };
    },
    async extract(a) {
      const it = await vaultAdapter._resolve(a);
      const dest = a.dest ? abs(a.dest, 'dest') : '/home/nova/Downloads';
      const r = await vaultApi('/api/vault/extract', { id: it.id, dest });
      if (!r || r.ok === false) throw new Error((r && r.error) || '提取失败');
      return { id: it.id, path: r.path || dest };
    },
    async delete(a) {
      const it = await vaultAdapter._resolve(a);
      if (a.confirm !== true && a.confirm !== it.name) throw new Error('删除保密箱条目需要 confirm:true 或 confirm:条目名');
      const r = await vaultApi('/api/vault/delete', { id: it.id });
      if (!r || r.ok === false) throw new Error((r && r.error) || '删除失败');
      try { if (VAULT_UI && VAULT_UI.view === 'preview') { VAULT_UI.view = 'main'; VAULT_UI.preview = null; } } catch (e) {}
      try { await vaultRender(); } catch (e) {}
      return { deleted: it.id, name: it.name };
    },
    async preview(a) {
      const it = await vaultAdapter._resolve(a);
      const r = await vaultApi('/api/vault/preview?id=' + encodeURIComponent(it.id));
      if (!r || r.ok === false) throw new Error((r && r.error) || '预览失败');
      VAULT_UI.view = 'preview'; VAULT_UI.preview = r; vaultRender();
      return { id: it.id, name: r.name || it.name, mode: r.mode || '', content: r.mode === 'text' ? S(r.content, 1200) : undefined, url: r.url };
    },
    async rename(a) {
      const it = await vaultAdapter._resolve(a);
      const name = S(a.to || a.new_name || a.name_new, 120);
      if (!name) throw new Error('需要新名称 to');
      const r = await vaultApi('/api/vault/rename', { id: it.id, name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '重命名失败');
      try { await vaultRender(); } catch (e) {}
      return { id: it.id, name };
    },
    async set_autolock(a) {
      const m = intArg(a.minutes != null ? a.minutes : a.value, 5, 0, 240);
      const r = await vaultApi('/api/vault/autolock', { minutes: m });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置失败');
      try { await vaultRender(); } catch (e) {}
      return { minutes: m };
    },
    async set_force_idle(a) {
      const on = boolArg(a.on, true);
      const r = await vaultApi('/api/vault/force-idle', { on });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置失败');
      try { await vaultRender(); } catch (e) {}
      return { force_idle: on };
    },
    async change_password(a) {
      const oldPw = String(a.old || '');
      const newPw = String(a.new || '');
      if (!oldPw || newPw.length < 4) throw new Error('需要 old 和 new（新口令至少 4 位）');
      const r = await vaultApi('/api/vault/password', { old: oldPw, new: newPw });
      if (!r || r.ok === false) throw new Error((r && r.error) || '修改失败');
      return { changed: true };
    },
    async audit(a) {
      const r = await vaultApi('/api/vault/audit?limit=' + intArg(a.limit, 30, 1, 120));
      if (!r || r.ok === false) throw new Error((r && r.error) || '审计日志不可用');
      const entries = (r.entries || []).slice(-30).map(e => ({ ts: e.ts, action: e.action, ok: e.ok, detail: S(e.detail, 100) }));
      const box = document.getElementById('vaultAudit');
      if (box) { const b = document.getElementById('vaultAuditBtn'); if (b && box.hidden) b.click(); }
      return { entries };
    },
    async get_state() {
      const st = await vaultAdapter.status();
      const view = VAULT_UI ? VAULT_UI.view : '';
      return snap({ view, initialized: st.initialized, unlocked: st.unlocked, count: st.count, items: st.items || [], text: bodyText(200) });
    },
  };

  /* ============================ 文件互传 ============================ */
  async function transferStatus() {
    const [st, peers, jobs, received] = await Promise.all([
      get('/api/transfer/status'), get('/api/transfer/peers'), get('/api/transfer/jobs'), get('/api/transfer/received')
    ]);
    if (!st || st.ok === false) throw new Error((st && st.error) || '互传服务不可用');
    const peerList = (peers && peers.peers) || [];
    return {
      name: st.name || '', port: st.port, disc_port: st.disc_port, bind_ip: st.bind_ip || '',
      iface: st.iface || st.iface_name || '', urls: st.urls || st.addresses || [],
      code_set: !!st.code, selected_peer: TRANSFER_UI ? TRANSFER_UI.peerId : '',
      selected_path: TRANSFER_UI ? TRANSFER_UI.filePath : '',
      peers: peerList.slice(0, 30).map(p => ({ id: p.id, name: p.name || '', addr: p.addr || p.ip || '', host: p.host || '', port: p.port, online: p.online !== false, code_ok: p.code_ok })),
      jobs: ((jobs && jobs.jobs) || []).slice(-12).map(j => ({ id: j.id, name: j.name || j.file || '', status: j.status, pct: j.pct, error: S(j.error, 120) })),
      received: ((received && received.files) || received.files || received.entries || []).slice(0, 30).map(f => ({ name: f.name, size: f.size })),
    };
  }
  async function rerenderTransfer() { try { if (document.getElementById('panelBody')?.querySelector('.tr-wrap, .transfer-wrap, #trName')) await transferPoll(); } catch (e) {} }
  const transferAdapter = {
    async status() { const s = await transferStatus(); return { status: s }; },
    async refresh() {
      const r = await post('/api/transfer/refresh', {});
      if (typeof transferPoll === 'function') { try { await transferPoll(); } catch (e) {} }
      return { refreshed: true, ok2: r && r.ok };
    },
    async rename(a) {
      const name = S(a.name, 40);
      if (!name) throw new Error('需要 name');
      const r = await post('/api/transfer/name', { name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '改名失败');
      await rerenderTransfer();
      return { name: r.name || name };
    },
    async reset_code() {
      const r = await post('/api/transfer/code/reset', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '重置失败');
      await rerenderTransfer();
      return { reset: true, code_set: true };
    },
    async add_peer(a) {
      const addr = S(a.addr || a.address, 120);
      if (!addr) throw new Error('需要 addr（例如 192.168.1.20 或 192.168.1.20:8765）');
      const r = await post('/api/transfer/peer/add', { addr });
      if (!r || r.ok === false) throw new Error((r && r.error) || '添加失败');
      await rerenderTransfer();
      return { added: true, peer: r.peer || undefined };
    },
    async remove_peer(a) {
      const id = S(a.id, 80);
      if (!id) throw new Error('需要 id');
      const r = await post('/api/transfer/peer/remove', { id });
      if (!r || r.ok === false) throw new Error((r && r.error) || '移除失败');
      if (TRANSFER_UI.peerId === id) TRANSFER_UI.peerId = '';
      await rerenderTransfer();
      return { removed: id };
    },
    async select_peer(a) {
      const id = S(a.id, 80);
      const peers = (await get('/api/transfer/peers')).peers || [];
      if (!peers.some(p => p.id === id)) throw new Error('对端不存在: ' + id + '（可用：' + peers.map(p => p.id).join(', ') + '）');
      TRANSFER_UI.peerId = id;
      await rerenderTransfer();
      return { selected_peer: id };
    },
    async select_path(a) {
      const p = abs(a.path, 'path');
      TRANSFER_UI.filePath = p;
      await rerenderTransfer();
      return { selected_path: p };
    },
    async send(a) {
      const path = a.path ? abs(a.path, 'path') : (TRANSFER_UI.filePath || '');
      if (!path) throw new Error('需要 path 或先 select_path');
      let peer = S(a.peer || a.peer_id, 80) || TRANSFER_UI.peerId || '';
      if (!peer) {
        const peers = (await get('/api/transfer/peers')).peers || [];
        const online = peers.filter(p => p.online !== false);
        if (online.length === 1) peer = online[0].id;
        else throw new Error('需要 peer（在线对端：' + online.map(p => p.id + ' ' + (p.name || '')).join('；') + '）');
      }
      const code = S(a.code, 12);
      if (!/^\d{6}$/.test(code)) throw new Error('需要接收方 6 位传输码 code');
      const r = await post('/api/transfer/send', { peer, path, code });
      if (!r || r.ok === false) throw new Error((r && r.error) || '发送失败');
      await rerenderTransfer();
      return { sent: true, path, peer, job: r.job || undefined };
    },
    async save_settings(a) {
      const body = {};
      if (a.name != null) body.name = S(a.name, 40);
      if (a.port != null) body.port = intArg(a.port, 8765, 1024, 65535);
      if (a.disc_port != null) body.disc_port = intArg(a.disc_port, 8766, 1024, 65535);
      if (a.bind_ip != null) body.bind_ip = S(a.bind_ip, 60);
      if (a.iface != null) body.iface = S(a.iface, 40);
      if (!Object.keys(body).length) throw new Error('需要 name/port/disc_port/bind_ip/iface 之一');
      const r = await post('/api/transfer/settings', body);
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      await rerenderTransfer();
      return { saved: true };
    },
    async open_inbox() {
      const st = await transferStatus();
      const inbox = st.inbox || st.save_dir || st.inbox_dir || '';
      if (inbox) { embedOpen('files', inbox); return { opened: 'files', path: inbox }; }
      const r = await get('/api/transfer/status');
      const dir = r.inbox || r.save_dir || r.inbox_dir || '/home/nova/Downloads';
      embedOpen('files', dir);
      return { opened: 'files', path: dir };
    },
    async jobs() {
      const r = await get('/api/transfer/jobs');
      return { jobs: ((r && r.jobs) || []).slice(-20) };
    },
    async delete_received(a) {
      const name = S(a.name, 200);
      if (!name) throw new Error('需要 name');
      const r = await post('/api/transfer/received/delete', { name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '删除失败');
      return { deleted: name };
    },
    async get_state() {
      const s = await transferStatus();
      return snap({ name: s.name, port: s.port, urls: s.urls, selected_peer: s.selected_peer,
        selected_path: s.selected_path, peers: s.peers, jobs: s.jobs, text: bodyText(200) });
    },
  };

  /* ============================ 图片查看器 ============================ */
  const imageAdapter = {
    async open_path(a) {
      const p = abs(a.path, 'path');
      openImageViewer(p);
      await wait(180);
      return { path: p, loaded: !!document.querySelector('#viewerImg') };
    },
    async create_wallpapers(a) {
      const dir = a.dir ? abs(a.dir, 'dir') : '/home/user/Desktop/壁纸';
      const r = await post('/api/wallpaper/set', { dir,
        count: a.count != null ? a.count : 3, query: S(a.query || '柔和代码背景', 80) });
      if (!r || r.ok === false) throw new Error((r && r.error) || '生成壁纸失败');
      const files = r.files || [];
      return { detail: r.detail || ('已生成 ' + (r.count || files.length) + ' 张柔和代码背景图到 ' + dir + '，预览图 ' + (r.preview || '')),
        dir: r.dir || dir, files, preview: r.preview || '', count: r.count || files.length, themes: r.themes || [] };
    },
    async system_open() {
      const b = document.getElementById('btnImgSystem');
      if (!b) throw new Error('图片查看器尚未打开');
      b.click();
      return { opened: true };
    },
    async get_state() {
      const img = document.getElementById('viewerImg');
      let path = '';
      try { if (img && img.src) { const u = new URL(img.src, location.origin); path = u.searchParams.get('path') || ''; } } catch (e) {}
      return snap({ path, loaded: !!(img && img.complete && img.naturalWidth > 0),
        width: img ? img.naturalWidth : 0, height: img ? img.naturalHeight : 0 });
    },
  };

  /* ============================ 演示文稿 ============================ */
  const pptAdapter = {
    async open_path(a) {
      const p = abs(a.path, 'path');
      await openPresentation(p);
      await wait(120);
      return { path: p, total: PPT_VIEW.slides.length, idx: PPT_VIEW.idx };
    },
    async next() {
      const b = document.getElementById('pptNext'); if (!b || b.disabled) return { idx: PPT_VIEW.idx, total: PPT_VIEW.slides.length, at_end: true };
      b.click(); return { idx: PPT_VIEW.idx, page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length };
    },
    async prev() {
      const b = document.getElementById('pptPrev'); if (!b || b.disabled) return { idx: PPT_VIEW.idx, page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length, at_start: true };
      b.click(); return { idx: PPT_VIEW.idx, page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length };
    },
    async go_to(a) {
      const page = intArg(a.page != null ? a.page : a.index, 1, 1, Math.max(1, PPT_VIEW.slides.length || 1));
      const th = document.querySelector('.ppt-thumb[data-i="' + (page - 1) + '"]');
      if (!th) throw new Error('页码超出范围: ' + page + '（共 ' + PPT_VIEW.slides.length + ' 页）');
      th.click();
      return { idx: PPT_VIEW.idx, page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length };
    },
    async slide_text() {
      const el = document.getElementById('pptSlide');
      return { page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length, text: S(el ? el.innerText : '', 1500) };
    },
    async system_open() {
      const b = document.getElementById('btnPptSystem'); if (!b) throw new Error('演示文稿尚未打开');
      b.click(); return { opened: true };
    },
    async get_state() {
      return snap({
        path: PPT_VIEW.path || '', name: PPT_VIEW.name || '', idx: PPT_VIEW.idx,
        page: PPT_VIEW.idx + 1, total: PPT_VIEW.slides.length,
        slide_text: S(document.getElementById('pptSlide')?.innerText || '', 600),
        notes: S(document.getElementById('pptNotes')?.innerText || '', 300),
      });
    },
  };

  /* ============================ 音乐播放器 ============================ */
  function musicState() {
    const a = MUSIC.audio;
    return {
      current: MUSIC.current ? { name: MUSIC.current.name, path: MUSIC.current.path } : null,
      index: MUSIC.index, total: MUSIC.items.length,
      playing: !!(a && !a.paused && !a.ended), has_track: !!MUSIC.hasTrack,
      position: a ? Math.round(a.currentTime || 0) : 0,
      duration: a && isFinite(a.duration) ? Math.round(a.duration) : 0,
      volume: a ? Math.round((a.volume == null ? 1 : a.volume) * 100) : 100,
      playlist: (MUSIC.items || []).slice(0, 60).map((it, i) => ({ index: i, name: it.name, path: it.path })),
    };
  }
  function saveMusicProbe(extra) {
    try {
      let prev = {};
      try { prev = JSON.parse(localStorage.getItem('plox.ai.music.last') || '{}') || {}; } catch (e) {}
      const st = Object.assign({}, prev, extra || {}, { updated_at: Date.now() });
      localStorage.setItem('plox.ai.music.last', JSON.stringify(st));
    } catch (e) {}
  }
  function findMediaIndex(items, a) {
    const n = (items || []).length;
    if (!n) throw new Error('播放列表为空（先在列表里放入媒体文件）');
    if (a.path) {
      const p = abs(a.path, 'path');
      const i = items.findIndex(it => it.path === p);
      if (i < 0) throw new Error('列表中找不到: ' + p);
      return i;
    }
    if (a.index !== undefined && a.index !== null) {
      const i = intArg(a.index, 0, 0, n - 1);
      if (String(a.index) !== String(i)) throw new Error('index 超出范围（0~' + (n - 1) + '）');
      return i;
    }
    if (a.name) {
      const nm = S(a.name, 120);
      const i = items.findIndex(it => it.name === nm) >= 0 ? items.findIndex(it => it.name === nm) : items.findIndex(it => it.name.includes(nm));
      if (i < 0) throw new Error('列表中找不到: ' + nm);
      return i;
    }
    return Math.max(0, MUSIC.index || 0);
  }
  const musicAdapter = {
    async list() {
      return { items: (MUSIC.items || []).map((it, i) => ({ index: i, name: it.name, path: it.path })) };
    },
    async play(a) {
      const i = findMediaIndex(MUSIC.items, a);
      const tr = document.querySelector('.track[data-i="' + i + '"]');
      if (tr) tr.click(); else setMusicTrack(i, true);
      await wait(220);
      return Object.assign(musicState(), { playlist: undefined, note: '浏览器可能拦截无手势自动播放；若 playing=false 可调用 toggle 或由界面点击播放' });
    },
    async shuffle() {
      const items = MUSIC.items || [];
      if (!items.length) throw new Error('播放列表为空（先在列表里放入媒体文件）');
      let idx = Math.floor(Math.random() * items.length);
      if (items.length > 1 && idx === (MUSIC.index || 0)) idx = (idx + 1) % items.length;
      const tr = document.querySelector('.track[data-i="' + idx + '"]');
      if (tr) tr.click(); else setMusicTrack(idx, true);
      await wait(420);
      const a = MUSIC.audio;
      if (a && a.paused && typeof a.play === 'function') {
        try { await a.play(); await wait(180); } catch (e) {}
      }
      const st = musicState();
      const r = { shuffle: true, picked: idx, total: items.length, current: st.current,
        playing: st.playing, volume: st.volume, has_track: st.has_track };
      saveMusicProbe(r);
      return r;
    },
    async pause() { if (MUSIC.audio) MUSIC.audio.pause(); return { playing: false }; },
    async resume() {
      const a = MUSIC.audio;
      if (!a) throw new Error('音频尚未加载');
      try { await a.play(); await wait(160); } catch (e) {}
      return { playing: musicState().playing };
    },
    async toggle() { if (typeof toggleMusic === 'function') toggleMusic(); await wait(120); return { playing: musicState().playing }; },
    async next() { if (typeof musicNext === 'function') musicNext(1); return musicState(); },
    async prev() { if (typeof musicNext === 'function') musicNext(-1); return musicState(); },
    async seek(a) {
      const el = MUSIC.audio; if (!el) throw new Error('音频尚未加载');
      const dur = isFinite(el.duration) ? el.duration : 0;
      if (a.ratio != null) el.currentTime = Math.max(0, Math.min(dur || 0, dur * numArg(a.ratio, 0, 0, 1)));
      else el.currentTime = Math.max(0, Math.min(dur || numArg(a.seconds, 0, 0, 86400), numArg(a.seconds, 0, 0, 86400)));
      return { position: Math.round(el.currentTime || 0), duration: Math.round(dur) };
    },
    async set_volume(a) {
      const v = numArg(a.value != null ? a.value : a.volume, 50, 0, 100);
      if (MUSIC.audio) MUSIC.audio.volume = v / 100;
      const r = document.getElementById('musicVol'); if (r) { r.value = v; r.dispatchEvent(new Event('input', { bubbles: true })); }
      const st = musicState();
      saveMusicProbe({ volume: Math.round((MUSIC.audio ? (MUSIC.audio.volume == null ? 1 : MUSIC.audio.volume) : v / 100) * 100),
        playing: st.playing, current: st.current });
      return { volume: Math.round(v) };
    },
    async refresh() { await openMusicPlayer(MUSIC.current ? MUSIC.current.path : ''); return musicState(); },
    async get_state() { return snap(musicState()); },
  };

  /* ============================ 视频播放器 ============================ */
  function videoState() {
    const el = document.getElementById('mediaEl');
    const cur = VIDEO_STATE.current || null;
    return {
      current: cur ? { name: cur.name, path: cur.path } : null,
      index: VIDEO_STATE.index, total: (VIDEO_STATE.items || []).length,
      playing: !!(el && !el.paused && !el.ended),
      position: el ? Math.round(el.currentTime || 0) : 0,
      duration: el && isFinite(el.duration) ? Math.round(el.duration) : 0,
      progress: Math.round((VIDEO_STATE.progress || 0) * 100) / 100,
      volume: el ? Math.round((el.volume == null ? 1 : el.volume) * 100) : 100,
      speed: el ? el.playbackRate : 1,
      fullscreen: !!document.querySelector('.media-player.is-video.fullscreen, #panelBody.fullscreen'),
      pip: !!document.querySelector('.video-stage.pip-mode'),
      subtitle: S(document.getElementById('videoSubNow')?.textContent || '', 120),
      playlist: (VIDEO_STATE.items || []).slice(0, 60).map((it, i) => ({ index: i, name: it.name, path: it.path })),
    };
  }
  const videoAdapter = {
    async list() { return { items: (VIDEO_STATE.items || []).map((it, i) => ({ index: i, name: it.name, path: it.path })) }; },
    async play(a) {
      const i = findMediaIndex(VIDEO_STATE.items, a);
      const tr = document.querySelector('.track[data-i="' + i + '"]');
      if (!tr) throw new Error('视频列表中找不到对应项');
      tr.click();
      await wait(260);
      return Object.assign(videoState(), { playlist: undefined });
    },
    async pause() { const el = document.getElementById('mediaEl'); if (el) el.pause(); return { playing: false }; },
    async toggle() { if (VIDEO_CTL && typeof VIDEO_CTL.toggle === 'function') VIDEO_CTL.toggle(); await wait(100); return { playing: videoState().playing }; },
    async next() { if (VIDEO_CTL && VIDEO_CTL.next) VIDEO_CTL.next(1); await wait(120); return videoState(); },
    async prev() { if (VIDEO_CTL && VIDEO_CTL.next) VIDEO_CTL.next(-1); await wait(120); return videoState(); },
    async seek(a) {
      const el = document.getElementById('mediaEl'); if (!el) throw new Error('视频尚未加载');
      const dur = isFinite(el.duration) ? el.duration : 0;
      if (a.ratio != null) el.currentTime = Math.max(0, Math.min(dur || 0, dur * numArg(a.ratio, 0, 0, 1)));
      else el.currentTime = Math.max(0, Math.min(dur || numArg(a.seconds, 0, 0, 86400), numArg(a.seconds, 0, 0, 86400)));
      return { position: Math.round(el.currentTime || 0), duration: Math.round(dur) };
    },
    async set_volume(a) {
      const v = numArg(a.value != null ? a.value : a.volume, 50, 0, 100);
      const el = document.getElementById('mediaEl'); if (el) el.volume = v / 100;
      const r = document.getElementById('videoVol'); if (r) { r.value = v; r.dispatchEvent(new Event('input', { bubbles: true })); }
      return { volume: Math.round(v) };
    },
    async set_speed(a) {
      const rate = numArg(a.rate != null ? a.rate : a.value, 1, 0.25, 4);
      const sel = document.getElementById('videoSpeed');
      if (sel) { const v = String(rate); if (!Array.from(sel.options).some(o => o.value === v)) { const o = document.createElement('option'); o.value = v; o.textContent = v + '×'; sel.appendChild(o); } sel.value = v; sel.dispatchEvent(new Event('change', { bubbles: true })); }
      const el = document.getElementById('mediaEl'); if (el) el.playbackRate = rate;
      return { speed: rate };
    },
    async fullscreen(a) {
      const el = document.getElementById('mediaEl');
      const on = a.on === undefined ? !videoState().fullscreen : !!a.on;
      const btn = document.getElementById('videoFsBtn');
      if (btn && videoState().fullscreen !== on) btn.click();
      return { fullscreen: videoState().fullscreen };
    },
    async pip(a) {
      const on = a.on === undefined ? !videoState().pip : !!a.on;
      const btn = document.getElementById('videoPipBtn');
      if (btn && videoState().pip !== on) btn.click();
      await wait(180);
      return { pip: videoState().pip };
    },
    async load_subtitle(a) {
      const p = abs(a.path, 'path');
      const inp = document.getElementById('videoSubPath'); const btn = document.getElementById('videoSubLoad');
      if (!inp || !btn) throw new Error('字幕输入控件不存在');
      inp.value = p; inp.dispatchEvent(new Event('input', { bubbles: true })); btn.click();
      await wait(200);
      return { path: p, subtitle: videoState().subtitle };
    },
    async clear_subtitle() {
      const b = document.getElementById('videoSubOff'); if (!b) throw new Error('字幕清除按钮不存在');
      b.click(); await wait(120); return { subtitle: '' };
    },
    async refresh() { await openVideoPlayer(VIDEO_STATE.current ? VIDEO_STATE.current.path : ''); return videoState(); },
    async get_state() { return snap(videoState()); },
  };

  /* ============================ 磁盘 / 设备 ============================ */
  async function diskList() {
    const d = await get('/api/disk/list?auto=0');
    if (!d || d.ok === false) throw new Error((d && d.error) || '磁盘服务不可用');
    return (d.disks || []).map(k => ({
      path: k.path, name: k.name || '', model: S(k.model || '', 60), size_h: k.size_h || '',
      removable: !!k.removable, protected: !!k.protected,
      children: (k.children || []).map(p => ({ path: p.path, fstype: p.fstype || '', label: S(p.label || '', 40),
        mountpoint: p.mountpoint || '', size_h: p.size_h || '', protected: !!p.protected, mounted: !!p.mountpoint })),
    }));
  }
  function devConfirm(a, dev) {
    const want = dev.split('/').pop();
    if (a.confirm !== want && a.confirm !== true) throw new Error('危险操作需要 confirm:"' + want + '"（设备名）明确确认');
  }
  function isDevPath(p) {
    const d = S(p, 120);
    if (!/^\/dev\/[A-Za-z0-9_./\-]+$/.test(d) || d.includes('..')) throw new Error('device 必须是 /dev/... 路径');
    return d;
  }
  const devicesAdapter = {
    async list() { return { disks: await diskList() }; },
    async refresh() { await openDisks(); return { disks: await diskList() }; },
    async mount(a) {
      const dev = isDevPath(a.device || a.path);
      const r = await post('/api/disk/mount', { device: dev });
      if (!r || r.ok === false) throw new Error((r && r.error) || '挂载失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, mountpoint: r.mountpoint || '' };
    },
    async unmount(a) {
      const dev = isDevPath(a.device || a.path);
      const r = await post('/api/disk/unmount', { device: dev });
      if (!r || r.ok === false) throw new Error((r && r.error) || '卸载失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, unmounted: true };
    },
    async fsck(a) {
      const dev = isDevPath(a.device || a.path);
      const r = await post('/api/disk/fsck', { device: dev });
      if (!r || r.ok === false) throw new Error((r && r.error) || '检查失败');
      return { device: dev, log: S(r.log || '', 500) };
    },
    async smart(a) {
      const dev = isDevPath(a.device || a.path);
      const r = await get('/api/disk/smart?device=' + encodeURIComponent(dev));
      if (!r || r.ok === false) throw new Error((r && r.error) || 'SMART 不可用');
      return { device: dev, health: r.health || r.health_text || '', text: S(r.text || r.output || '', 900) };
    },
    async eject(a) {
      const dev = isDevPath(a.device || a.path);
      const r = await post('/api/disk/eject', { device: dev });
      if (!r || r.ok === false) throw new Error((r && r.error) || '弹出失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, ejected: true };
    },
    async label(a) {
      const dev = isDevPath(a.device || a.path); devConfirm(a, dev);
      const label = S(a.label, 15);
      const r = await post('/api/disk/label', { device: dev, label, confirm: dev.split('/').pop() });
      if (!r || r.ok === false) throw new Error((r && r.error) || '修改卷标失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, label: r.label || label };
    },
    async format(a) {
      const dev = isDevPath(a.device || a.path); devConfirm(a, dev);
      const fstype = S(a.fstype || 'ext4', 12).toLowerCase();
      if (!['ext4', 'vfat', 'exfat', 'ntfs', 'swap'].includes(fstype)) throw new Error('fstype 仅支持 ext4/vfat/exfat/ntfs/swap');
      const r = await post('/api/disk/format', { device: dev, fstype, label: S(a.label, 15), confirm: dev.split('/').pop() });
      if (!r || r.ok === false) throw new Error((r && r.error) || '格式化失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, fstype: r.fstype || fstype, label: r.label || '', log_tail: S(r.log || '', 400) };
    },
    async wipe(a) {
      const dev = isDevPath(a.device || a.path); devConfirm(a, dev);
      const r = await post('/api/disk/wipe', { device: dev, confirm: dev.split('/').pop() });
      if (!r || r.ok === false) throw new Error((r && r.error) || '擦除失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, wiped: true };
    },
    async mklabel(a) {
      const dev = isDevPath(a.device || a.path); devConfirm(a, dev);
      const scheme = S(a.scheme || 'gpt', 10).toLowerCase();
      if (!['gpt', 'msdos'].includes(scheme)) throw new Error('scheme 仅支持 gpt/msdos');
      const r = await post('/api/disk/mklabel', { device: dev, scheme, confirm: dev.split('/').pop() });
      if (!r || r.ok === false) throw new Error((r && r.error) || '重建分区表失败');
      try { if (typeof openDisks === 'function') openDisks(); } catch (e) {}
      return { device: dev, scheme, log_tail: S(r.log || '', 400) };
    },
    async get_state() {
      let disks = [];
      try { disks = await diskList(); } catch (e) {}
      return snap({ disks, text: bodyText(260) });
    },
  };

  /* ============================ 系统安装 ============================ */
  const installAdapter = {
    async list_disks() {
      const d = await get('/api/install/disks');
      if (!d || d.ok === false) throw new Error((d && d.error) || '无法读取磁盘');
      return { disks: (d.disks || []).map(x => ({ path: x.path, name: x.name || x.model || '', size_h: x.size_h || x.size || '',
        removable: !!x.removable, system: !!x.system, protected: !!x.protected, model: S(x.model || '', 60) })),
        target: d.target || undefined };
    },
    async plan(a) {
      const disk = isDevPath(a.disk || a.device);
      const d = await get('/api/install/plan?disk=' + encodeURIComponent(disk));
      if (!d || d.ok === false) throw new Error((d && d.error) || '无法生成安装方案');
      return { disk, plan: d };
    },
    async status() {
      const d = await get('/api/install/status');
      if (!d || d.ok === false) throw new Error((d && d.error) || '安装状态不可用');
      return { status: d };
    },
    async start(a) {
      const disk = isDevPath(a.disk || a.device);
      if (a.confirm !== 'ERASE' || a.erase_disk !== true) {
        throw new Error('写盘安装会清空目标磁盘。必须同时提供 confirm:"ERASE" 与 erase_disk:true 才会执行');
      }
      const r = await post('/api/install/start', { disk, confirm: 'ERASE', erase_disk: true,
        username: S(a.username || '', 32), password: a.password ? String(a.password) : undefined });
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法开始安装');
      return { started: true, disk, job: r.job || r.status || undefined };
    },
    async reboot() {
      const r = await post('/api/install/reboot', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '重启请求失败');
      return { rebooting: true };
    },
    async refresh() { await openInstall(); return { refreshed: true }; },
    async get_state() {
      let st = null; try { st = await get('/api/install/status'); } catch (e) {}
      return snap({ status: st && st.ok !== false ? st : undefined, text: bodyText(260) });
    },
  };

  /* ============================ 打印 ============================ */
  const printerAdapter = {
    async status() {
      const d = await get('/api/extras/printer');
      if (!d || d.ok === false) throw new Error((d && d.error) || '打印服务不可用');
      return { installed: !!d.installed, service_active: !!d.service_active, printers: (d.printers || []).map(p => ({
        name: p.name, model: p.model || '', status: p.status || p.state || '', device: p.device || p.uri || '', is_default: !!p.default || !!p.is_default,
      })), text: S(d.detail || d.note || '', 200) };
    },
    async install_cups() {
      const r = await post('/api/extras/printer/install', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法安装 CUPS');
      return { started: true, job: r.job || undefined };
    },
    async add(a) {
      const name = S(a.name, 40), uri = S(a.uri || a.device, 200), model = S(a.model || '', 120);
      if (!name || !uri) throw new Error('需要 name 与 uri（如 usb://... 或 ipp://...；可用 list_models 查询 model）');
      const r = await post('/api/extras/printer/add', { name, uri, model, default: !!a.default });
      if (!r || r.ok === false) throw new Error((r && r.error) || '添加失败');
      try { if (typeof openPrinter === 'function') openPrinter(); } catch (e) {}
      return { name, uri, model };
    },
    async action(a) {
      const act = S(a.act || a.action_name, 20).toLowerCase();
      if (!['default', 'test', 'enable', 'disable', 'cancel'].includes(act)) throw new Error('act 仅支持 default/test/enable/disable/cancel');
      const name = S(a.name || a.printer, 40);
      if (!name) throw new Error('需要 printer/name');
      const r = await post('/api/extras/printer/action', { action: act, name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '操作失败');
      try { if (typeof openPrinter === 'function') openPrinter(); } catch (e) {}
      return { action: act, name };
    },
    async remove(a) {
      const name = S(a.name || a.printer, 40); if (!name) throw new Error('需要 printer/name');
      const r = await post('/api/extras/printer/remove', { name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '删除失败');
      try { if (typeof openPrinter === 'function') openPrinter(); } catch (e) {}
      return { removed: name };
    },
    async list_models(a) {
      const d = await get('/api/extras/printer');
      const models = (d.models || d.drivers || []).map(m => typeof m === 'string' ? m : (m.id || m.name || ''));
      const q = S(a.q || '', 40).toLowerCase();
      return { models: models.filter(m => !q || m.toLowerCase().includes(q)).slice(0, 40) };
    },
    async refresh() { await openPrinter(); return printerAdapter.status(); },
    async get_state() {
      let st = null; try { st = await printerAdapter.status(); } catch (e) {}
      return snap({ status: st || undefined, text: bodyText(240) });
    },
  };

  /* ============================ 开发者工具 ============================ */
  let devTab = '';
  const devtoolsAdapter = {
    async open_tab(a) {
      const tab = S(a.tab, 20).toLowerCase();
      if (!['monitor', 'logs', 'sandbox', 'session', 'tablet'].includes(tab)) throw new Error('tab 仅支持 monitor/logs/sandbox/session/tablet');
      openDevTools(tab); devTab = tab; await wait(160);
      return { tab };
    },
    async monitor() {
      const d = await get('/api/monitor/sample');
      if (!d || d.ok === false) throw new Error((d && d.error) || '监控不可用');
      const procs = (d.top || d.top_procs || d.procs || []).slice(0, 10).map(p => ({ pid: p.pid, name: p.name || p.cmd || '', cpu: p.cpu, mem: p.mem || p.rss }));
      return { cpu: d.cpu, mem: d.mem || d.memory, load: d.load, uptime: d.uptime, proc_count: d.proc_count, net: d.net, disk_io: d.disk_io, top: procs };
    },
    async logs(a) {
      const source = S(a.source || 'desktop', 30);
      if (!/^[a-z0-9_\-]{1,30}$/i.test(source)) throw new Error('无效日志源');
      const lines = intArg(a.lines, 80, 1, 400);
      const d = await get('/api/monitor/logs?source=' + encodeURIComponent(source) + '&lines=' + lines);
      if (!d || d.ok === false) throw new Error((d && d.error) || '日志不可用');
      return { source, lines: S(d.text || d.log || d.output || '', 2500), sources: d.sources || undefined };
    },
    async sandbox() {
      const d = await get('/api/extras/sandbox');
      if (!d || d.ok === false) throw new Error((d && d.error) || '沙箱配置不可用');
      return { permissions: d.permissions || {}, isolation: d.isolation || d.tools || undefined };
    },
    async set_sandbox(a) {
      const app = S(a.app, 60); if (!app) throw new Error('需要 app');
      const d = await get('/api/extras/sandbox');
      const perms = clone((d && d.permissions) || {});
      const cur = perms[app] || { files: 'read', network: false, background: false };
      perms[app] = {
        files: ['none', 'read', 'write'].includes(a.files) ? a.files : cur.files,
        network: a.network === undefined ? !!cur.network : !!a.network,
        background: a.background === undefined ? !!cur.background : !!a.background,
      };
      const r = await post('/api/extras/sandbox', { permissions: perms });
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      if (devTab === 'sandbox' || document.querySelector('.dev-tab.on')?.dataset.devTab === 'sandbox') openDevTools('sandbox');
      return { app, permission: perms[app] };
    },
    async session() {
      const d = await get('/api/extras/session');
      if (!d || d.ok === false) throw new Error((d && d.error) || '会话配置不可用');
      return { protocol: d.protocol, wayland_compositor: d.wayland_compositor, available: d.available };
    },
    async set_session(a) {
      const protocol = S(a.protocol || 'x11', 16);
      if (!['x11', 'wayland'].includes(protocol)) throw new Error('protocol 仅支持 x11/wayland');
      const r = await post('/api/extras/session', { protocol, wayland_compositor: S(a.wayland_compositor || 'weston', 20) });
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      return { protocol, wayland_compositor: S(a.wayland_compositor || 'weston', 20), saved: true, note: '重启系统后生效' };
    },
    async tablet() {
      const d = await get('/api/extras/tablet');
      if (!d || d.ok === false) throw new Error((d && d.error) || '外设状态不可用');
      return { count: d.count, pressure_supported: !!d.pressure_supported, devices: (d.devices || []).slice(0, 10) };
    },
    async power_policy() {
      const d = await get('/api/power/policy');
      if (!d || d.ok === false) throw new Error((d && d.error) || '电源策略不可用');
      return { active: d.active, plugged: d.policy?.plugged, battery: d.policy?.battery, governor: d.governor };
    },
    async set_power_policy(a) {
      const body = {};
      ['plugged', 'battery'].forEach(sec => {
        if (a[sec] && typeof a[sec] === 'object') {
          const cur = {};
          if (a[sec].screenOff != null) cur.screenOff = intArg(a[sec].screenOff, 10, 1, 720);
          if (a[sec].sleep != null) cur.sleep = intArg(a[sec].sleep, 15, 0, 720);
          if (a[sec].performance != null) {
            if (!['powersave', 'balanced', 'performance'].includes(a[sec].performance)) throw new Error('performance 仅支持 powersave/balanced/performance');
            cur.performance = a[sec].performance;
          }
          body[sec] = cur;
        }
      });
      if (!Object.keys(body).length) throw new Error('需要 plugged 和/或 battery 对象（screenOff/sleep/performance）');
      const r = await post('/api/power/policy', body);
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存失败');
      return { policy: r.policy, active: r.active, governor_applied: r.governor_applied };
    },
    async lock_wallpaper(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/extras/lock-wallpaper', { wallpaper: p, type: 'image' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置失败');
      return { lock_wallpaper: p };
    },
    async clear_lock_wallpaper() {
      const r = await post('/api/extras/lock-wallpaper', { wallpaper: '', type: 'default' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '清除失败');
      return { cleared: true };
    },
    async backup_list() {
      const d = await get('/api/extras/backups');
      if (!d || d.ok === false) throw new Error((d && d.error) || '备份列表不可用');
      return { backups: (d.backups || d.items || []).slice(-20) };
    },
    async backup_export() {
      const r = await post('/api/extras/backup/export', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '导出失败');
      return { ok: true, path: r.path || r.file || '' };
    },
    async backup_import(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/extras/backup/import', { path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '导入失败');
      return { ok: true, path: p };
    },
    async update_status() {
      const d = await get('/api/extras/update/download');
      return { status: d };
    },
    async update_start() {
      const r = await post('/api/extras/update/download', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '更新启动失败');
      return { started: true };
    },
    async update_cancel() {
      const r = await post('/api/extras/update/cancel', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '取消失败');
      return { cancelled: true };
    },
    async refresh() { openDevTools(devTab || undefined); return { refreshed: true }; },
    async get_state() {
      const on = document.querySelector('.dev-tab.on') || document.querySelector('#devTabs .on');
      const tab = (on && (on.dataset.devTab || on.dataset.dtab)) || devTab || '';
      return snap({ tab, text: bodyText(500) });
    },
  };

  /* ============================ 系统保护 ============================ */
  const guardAdapter = {
    async status() {
      const d = await get('/api/guard/status');
      if (!d || (d.ok === false && d.available !== false)) throw new Error((d && d.error) || '守护状态不可用');
      return { status: d };
    },
    async refresh() { await openGuard(); return guardAdapter.status(); },
    async restart_desktop(a) {
      if (a.confirm !== 'RESTART') throw new Error('重启桌面会中断当前 AI 任务，需要 confirm:"RESTART" 明确确认');
      const r = await post('/api/guard', { action: 'restart-desktop' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '操作失败');
      return { restarted: true };
    },
    async free_memory(a) {
      if (a.confirm !== 'FREE') throw new Error('释放内存会停止本地 AI 并中断当前任务，需要 confirm:"FREE" 明确确认');
      const r = await post('/api/guard', { action: 'free-memory' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '操作失败');
      return { freed: true };
    },
    async get_state() {
      let st = null; try { st = await guardAdapter.status(); } catch (e) {}
      return snap({ status: st ? st.status : undefined, text: bodyText(260) });
    },
  };

  /* ============================ 默认应用 ============================ */
  const HANDLER_OPTIONS = ['image', 'video', 'music', 'editor', 'pdf', 'writer', 'sheetapp', 'ppt', 'system'];
  function saveDefaults(map) {
    try { localStorage.setItem('nova.defaults', JSON.stringify(map)); } catch (e) {}
  }
  const defaultsAdapter = {
    async list() {
      return {
        defaults: loadDefaults(),
        kinds: FILE_KINDS.map(k => ({ id: k.id, label: k.label })),
        handlers: HANDLER_OPTIONS.map(id => ({ id, name: HANDLER_NAMES[id] || id })),
      };
    },
    async set(a) {
      const kind = S(a.kind, 24);
      const app = S(a.app, 24);
      if (!FILE_KINDS.some(k => k.id === kind)) throw new Error('未知文件类型: ' + kind + '（可用：' + FILE_KINDS.map(k => k.id).join(', ') + '）');
      if (!HANDLER_OPTIONS.includes(app)) throw new Error('未知处理应用: ' + app + '（可用：' + HANDLER_OPTIONS.join(', ') + '）');
      const cur = loadDefaults(); cur[kind] = app; saveDefaults(cur);
      openDefaultApps();
      return { defaults: loadDefaults() };
    },
    async set_many(a) {
      const src = a.defaults && typeof a.defaults === 'object' ? a.defaults : a;
      const cur = loadDefaults(); const applied = {};
      Object.keys(src || {}).forEach(k => {
        if (k === 'ok') return;
        if (!FILE_KINDS.some(x => x.id === k)) throw new Error('未知文件类型: ' + k);
        if (!HANDLER_OPTIONS.includes(src[k])) throw new Error('未知处理应用: ' + src[k]);
        cur[k] = src[k]; applied[k] = src[k];
      });
      if (!Object.keys(applied).length) throw new Error('需要要修改的映射，例如 {"text":"editor"}');
      saveDefaults(cur); openDefaultApps();
      return { applied, defaults: loadDefaults() };
    },
    async reset() {
      try { localStorage.removeItem('nova.defaults'); } catch (e) {}
      openDefaultApps();
      return { defaults: loadDefaults() };
    },
    async get_state() {
      return snap({ defaults: loadDefaults(), text: bodyText(260) });
    },
  };

  /* ============================ 网络连接 ============================ */
  const netAdapter = {
    async status() {
      const [w, d] = await Promise.all([get('/api/net/wifi'), get('/api/net/devices')]);
      const nets = (w && w.networks) || [];
      const devs = (d && d.devices) || [];
      return {
        wifi_enabled: !!(w && w.wifi), wifi_error: S(w && w.error, 160),
        networks: nets.slice(0, 30).map(n => ({ ssid: n.ssid, signal: n.signal, security: n.security || n.sec || '', connected: !!n.active || !!n.connected })),
        devices: devs.map(x => ({ name: x.name || x.device, type: x.type, state: x.state, ip: x.ip || '' })),
        ip: (d && d.ip) || '',
      };
    },
    async scan() { await openNetworkSettings(); await wait(1200); return netAdapter.status(); },
    async connect(a) {
      const ssid = S(a.ssid, 80); if (!ssid) throw new Error('需要 ssid');
      const r = await post('/api/net/wifi/connect', { ssid, password: a.password ? String(a.password) : '' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '连接失败');
      return { connected: true, ssid };
    },
    async wired_up() {
      const r = await post('/api/net/wired/up', {});
      if (!r || r.ok === false) throw new Error((r && r.error) || '有线重连失败');
      return { wired_up: true };
    },
    async repair() {
      const r = await post('/api/net/repair', {});
      if (!r || r.ok === false) throw new Error((r && (r.log || r.error)) || '修复失败');
      return { repaired: true, log: S(r.log || '', 500) };
    },
    async restart_nm() {
      const r = await post('/api/net/restart', {});
      if (!r || r.ok === false) throw new Error((r && (r.log || r.error)) || '重启 NetworkManager 失败');
      return { restarted: true, log: S(r.log || '', 300) };
    },
    async wifi_power(a) {
      const on = boolArg(a.on, !(await netAdapter.status()).wifi_enabled);
      const r = await post('/api/net/wifi/power', { on });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置失败');
      return { wifi_enabled: on };
    },
    async refresh() { await openNetworkSettings(); return netAdapter.status(); },
    async get_state() {
      let st = null; try { st = await netAdapter.status(); } catch (e) {}
      return snap({ status: st || undefined, text: bodyText(240) });
    },
  };

  /* ============================ 兼容层 ============================ */
  function compatPrefix(a) {
    const el = document.getElementById('compatPfx');
    return S(a.prefix || (el && el.value) || 'default', 40) || 'default';
  }
  const compatAdapter = {
    async status() {
      const [d, st] = await Promise.all([get('/api/compat'), get('/api/compat/state')]);
      return {
        compat: d && d.ok !== false ? { wine_installed: !!d.wine_installed, wine_version: d.wine_version || '', arch: d.arch || '' } : { error: S(d && d.error, 160) },
        state: st && st.ok !== false ? st : undefined,
      };
    },
    async install_wine() {
      const r = await post('/api/compat', { action: 'install-wine-persist' });
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法开始安装 Wine');
      return { started: true, job: r.job || undefined };
    },
    async wine_progress() {
      const r = await get('/api/compat/wine-progress');
      return { progress: r };
    },
    async wine_check() {
      const r = await post('/api/compat', { action: 'wine-check' });
      if (!r || r.ok === false) throw new Error((r && (r.error || r.log)) || 'Wine 检查失败');
      return { check: r };
    },
    async prefix_init(a) {
      const name = compatPrefix(a); if (!/^[A-Za-z0-9_.\-]{1,40}$/.test(name)) throw new Error('无效前缀名');
      const r = await post('/api/compat', { action: 'prefix-init', name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '初始化前缀失败');
      return { prefix: name };
    },
    async prefix_create(a) {
      const name = compatPrefix(a); if (!/^[A-Za-z0-9_.\-]{1,40}$/.test(name)) throw new Error('无效前缀名');
      const r = await post('/api/compat', { action: 'prefix-create', name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '创建前缀失败');
      return { prefix: name };
    },
    async prefix_backup(a) {
      const name = compatPrefix(a);
      const r = await post('/api/compat', { action: 'prefix-backup', name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '备份失败');
      return { prefix: name, backup: r.path || r.file || true };
    },
    async prefix_reset(a) {
      const name = compatPrefix(a);
      if (a.confirm !== name && a.confirm !== true) throw new Error('重置前缀需要 confirm:"' + name + '"');
      const r = await post('/api/compat', { action: 'prefix-reset', name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '重置失败');
      return { prefix: name, reset: true };
    },
    async prefix_delete(a) {
      const name = compatPrefix(a);
      if (a.confirm !== name && a.confirm !== true) throw new Error('删除前缀需要 confirm:"' + name + '"');
      const r = await post('/api/compat', { action: 'prefix-delete', name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '删除失败');
      return { prefix: name, deleted: true };
    },
    async install_component(a) {
      const component = S(a.component, 40); if (!component) throw new Error('需要 component（例如 corefonts / dotnet48 / vcrun2022）');
      const name = compatPrefix(a);
      const r = await post('/api/compat', { action: 'install-component', component, prefix: name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '无法安装组件');
      return { component, prefix: name, started: true };
    },
    async scan_apps(a) {
      const name = compatPrefix(a);
      const r = await post('/api/compat', { action: 'scan-apps', prefix: name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '扫描失败');
      return { prefix: name, apps: (r.apps || []).slice(0, 40) };
    },
    async register_app(a) {
      const p = abs(a.path, 'path'); const name = compatPrefix(a);
      const r = await post('/api/compat', { action: 'register-app', path: p, prefix: name });
      if (!r || r.ok === false) throw new Error((r && r.error) || '登记失败');
      return { app: r.app || undefined, path: p, prefix: name };
    },
    async unregister_app(a) {
      const id = S(a.id, 100); if (!id) throw new Error('需要 id');
      const r = await post('/api/compat', { action: 'unregister-app', id });
      if (!r || r.ok === false) throw new Error((r && r.error) || '移除失败');
      return { removed: id };
    },
    async pe_info(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/compat', { action: 'pe-info', path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '读取 PE 信息失败');
      return { info: r.info || r };
    },
    async run_win(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/compat', { action: 'run-win', path: p, prefix: compatPrefix(a), force: !!a.force });
      if (!r || r.ok === false) throw new Error((r && r.error) || '启动失败（原生 Wine 程序不会显示在 AI 工作台）');
      return { started: true, path: p, note: 'Wine 程序是原生窗口，会启动在当前会话桌面' };
    },
    async run_appimage(a) {
      const p = abs(a.path, 'path');
      const r = await post('/api/compat', { action: 'run-appimage', path: p });
      if (!r || r.ok === false) throw new Error((r && r.error) || '启动失败');
      return { started: true, path: p, note: 'AppImage 是原生窗口，会启动在当前会话桌面' };
    },
    async refresh() { await openCompat(); return { refreshed: true }; },
    async get_state() {
      let st = null; try { st = await compatAdapter.status(); } catch (e) {}
      return snap({ status: st || undefined, text: bodyText(300) });
    },
  };

  /* ============================ 轻量浏览器 ============================ */
  const browserAdapter = {
    async search(a) {
      const q = S(a.query != null ? a.query : (a.q != null ? a.q : a.keyword), 120);
      if (!q) throw new Error('需要搜索关键词 query');
      if (typeof window.__ploxAIBrowserSearch !== 'function') throw new Error('浏览器搜索面板尚未就绪');
      const r = await window.__ploxAIBrowserSearch(q);
      if (!r || r.ok === false) throw new Error((r && r.error) || '搜索失败');
      const top = (r.results || []).slice(0, 3).map(x => ({
        title: S(x.title, 46), description: S(x.description, 62), author: S(x.author, 20),
      }));
      const text = top.map((x, i) => (i + 1) + '. 《' + x.title + '》\n简介：' + x.description).join('\n');
      return { site: 'bilibili', query: q, count: r.count || 0, top, text };
    },
    async web_search(a) {
      const q = S(a.query != null ? a.query : (a.q != null ? a.q : a.keyword), 160);
      if (!q) throw new Error('需要搜索关键词 query');
      const limit = intArg(a.limit, 5, 1, 8);
      const r = await get('/api/ai/search?q=' + encodeURIComponent(q) + '&limit=' + limit);
      if (!r || r.ok === false) throw new Error((r && r.error) || '联网搜索失败');
      const top = (r.results || []).slice(0, 5).map(x => ({
        title: S(x.title, 80), url: String(x.url || '').slice(0, 220),
        snippet: S(x.snippet, 130), site: S(x.site, 40),
      }));
      const text = top.slice(0, 3).map((x, i) =>
        '[' + (i + 1) + '] ' + x.title + ' | ' + x.snippet + ' | ' + x.url).join('\n');
      return { provider: r.provider || 'bing-rss', query: q, count: top.length,
        results: top.slice(0, 3), text: S(text, 1900) };
    },
    async web_fetch(a) {
      const u = String(a.url || '').trim();
      if (!/^https?:\/\//i.test(u)) throw new Error('需要公网 http/https 链接 url');
      const chars = intArg(a.max_chars != null ? a.max_chars : a.chars, 3000, 200, 12000);
      const r = await get('/api/ai/web_fetch?url=' + encodeURIComponent(u) + '&chars=' + chars);
      if (!r || r.ok === false) throw new Error((r && r.error) || '读取网页失败');
      return { url: r.url || u, title: S(r.title, 120), chars: r.chars || 0, text: S(r.text, 1900) };
    },
    async open_path(a) {
      const p = abs(a.path, 'path');
      if (typeof window.__ploxAIBrowserOpenPath !== 'function') throw new Error('浏览器预览面板尚未就绪');
      const r = await window.__ploxAIBrowserOpenPath(p);
      if (!r || r.ok === false) throw new Error((r && r.error) || '打开预览失败');
      return { preview: true, path: r.path || p, bytes: r.bytes || 0, is_html: !!r.is_html,
        title: r.title || '', ready: true };
    },
    async list_tabs() {
      const tabs = (typeof window.__ploxAIBrowserTabs === 'function') ? window.__ploxAIBrowserTabs() : [];
      return { tabs: tabs.map(t => ({
        id: t.id, title: S(t.title, 100), url: t.url, kind: t.kind || '',
        last_used: new Date(t.lastUsed || 0).toLocaleString('zh-CN', { hour12: false }),
        age_days: Math.max(0, Math.floor((Date.now() - Number(t.lastUsed || 0)) / 86400000)),
        uses: t.uses || 1 })), count: tabs.length };
    },
    async close_tabs(a) {
      if (typeof window.__ploxAIBrowserTidy !== 'function') throw new Error('标签页管理尚未就绪');
      const dup = boolArg(a.duplicates, true);
      const unusedDays = a.unused_days != null ? numArg(a.unused_days, 7, 1, 3650) : 7;
      const r = window.__ploxAIBrowserTidy({ duplicates: dup, unused_days: unusedDays });
      const closed = (r.closed || []).map(t => ({ title: S(t.title, 100), url: t.url, reason: t.close_reason || '' }));
      const remaining = (r.remaining || []).map(t => ({ title: S(t.title, 100), url: t.url }));
      // 紧凑结果：把可校验字段放最前，且不返回 detail 字段，
      // 这样 /api/ai/act 的 600 字序列化截断不会切掉字段，流程也能做 result_fields 校验。
      return { unused_days: unusedDays, duplicates: dup,
        closed_unused: closed.filter(t => t.reason === 'unused').length,
        closed_duplicates: closed.filter(t => t.reason === 'duplicate').length,
        before: r.before, after: r.after, closed_count: closed.length,
        message: '已关闭 ' + closed.length + ' 个标签页，剩余 ' + r.after + ' 个' };
    },
    async save_links(a) {
      const p = a.path ? abs(a.path, 'path') : '/home/user/Desktop/浏览器链接清单.txt';
      const tabs = (typeof window.__ploxAIBrowserTabs === 'function') ? window.__ploxAIBrowserTabs() : [];
      const title = S(a.title, 80) || '浏览器有用链接清单';
      const lines = [title, '生成时间：' + new Date().toLocaleString('zh-CN', { hour12: false }),
        '剩余标签页：' + tabs.length, ''];
      tabs.forEach((t, i) => {
        const dt = new Date(t.lastUsed || Date.now()).toLocaleString('zh-CN', { hour12: false });
        lines.push((i + 1) + '. ' + (t.title || t.url));
        lines.push('   ' + t.url);
        lines.push('   最近使用：' + dt + ' · 使用次数：' + (t.uses || 1));
        lines.push('');
      });
      const content = lines.join('\n').trim() + '\n';
      const r = await post('/api/fs/write', { path: p, content });
      if (!r || r.ok === false) throw new Error((r && r.error) || '保存链接清单失败');
      return { detail: '已保存 ' + tabs.length + ' 条有用链接到 ' + p, path: p, count: tabs.length };
    },
    async get_state() {
      const st = (typeof window.__ploxAIBrowserState === 'function') ? window.__ploxAIBrowserState() : null;
      if (st && st.mode === 'preview') return snap(st);
      const list = Array.from(document.querySelectorAll('#abResults .ab-card')).slice(0, 8).map(el => ({
        title: S(el.querySelector('.ab-title')?.textContent || '', 80),
        desc: S(el.querySelector('.ab-desc')?.textContent || '', 120),
      }));
      return snap({ query: S(document.getElementById('abQuery')?.value || '', 120), results: list });
    },
  };

  /* ============================ 截图工具 ============================ */
  const screenshotAdapter = {
    async capture(a) {
      const body = { dir: a.dir ? abs(a.dir, 'dir') : '/home/user/Desktop/screenshot' };
      if (a.prefix) body.prefix = S(a.prefix, 30);
      if (a.filename) body.filename = S(a.filename, 120);
      let r;
      if (typeof window.__ploxAIScreenshotCapture === 'function') {
        r = await window.__ploxAIScreenshotCapture(body);
      } else {
        r = await post('/api/screenshot/capture', body);
      }
      if (!r || r.ok === false) throw new Error((r && r.error) || '截图失败');
      return { path: r.path || '', filename: r.filename || '', dir: r.dir || body.dir,
        bytes: r.bytes || 0, captured_at: r.captured_at || '', url: r.url || '/api/ai/screenshot' };
    },
    async get_state() {
      let last = null;
      try { last = JSON.parse(localStorage.getItem('plox.ai.screenshot.last') || 'null'); } catch (e) {}
      return snap({ dir: state.shotDir || '/home/user/Desktop/screenshot', last: last || null,
        preview_visible: !!document.getElementById('shotPreview') });
    },
  };

  /* ============================ AI 提问窗口 ============================ */
  const assistantAdapter = {
    async set_mode(a) {
      const mode = S(a.mode, 12).toLowerCase() === 'operate' ? 'operate' : 'chat';
      const btn = document.querySelector('#aiApp [data-ai-mode="' + mode + '"]');
      if (btn) btn.click(); else {
        const r = await post('/api/ai/config', { mode });
        if (!r || r.ok === false) throw new Error((r && r.error) || '切换模式失败');
      }
      await wait(160);
      return { mode, hint: S(document.getElementById('aiModeHint')?.textContent || '', 160) };
    },
    async send(a) {
      const text = S(a.text || a.message, 2000);
      if (!text) throw new Error('需要 text');
      const inp = document.getElementById('aiInput'); if (!inp) throw new Error('AI 提问窗口尚未打开');
      inp.value = text; inp.dispatchEvent(new Event('input', { bubbles: true }));
      const btn = document.getElementById('aiSend'); if (btn) btn.click(); else if (typeof aiSend === 'function') aiSend(text);
      await wait(150);
      return { sent: true, text, note: 'AI 回复异步生成，稍后用 get_state 读取对话' };
    },
    async clear() { const b = document.getElementById('aiClear'); if (b) b.click(); return { cleared: true }; },
    async open_models() { const b = document.getElementById('aiOpenSheet'); if (b) b.click(); await wait(100); return { opened: true }; },
    async set_web_search(a) {
      const mode = S(a.mode, 8).toLowerCase() === 'on' ? 'on' : (S(a.mode, 8).toLowerCase() === 'off' ? 'off' : 'auto');
      const r = await post('/api/ai/config', { web_search: mode });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置联网搜索失败');
      if (typeof aiCfg !== 'undefined') aiCfg = r;
      if (typeof aiUpdateModeUI === 'function') aiUpdateModeUI();
      if (typeof aiRender === 'function') aiRender();
      return { web_search: mode };
    },
    async set_think(a) {
      const mode = S(a.mode, 8).toLowerCase() === 'on' ? 'on' : (S(a.mode, 8).toLowerCase() === 'off' ? 'off' : 'auto');
      const r = await post('/api/ai/config', { think: mode });
      if (!r || r.ok === false) throw new Error((r && r.error) || '设置思考策略失败');
      if (typeof aiCfg !== 'undefined') aiCfg = r;
      if (typeof aiUpdateModeUI === 'function') aiUpdateModeUI();
      if (typeof aiRender === 'function') aiRender();
      return { think: mode };
    },
    async search(a) {
      const text = S(a.query != null ? a.query : (a.text != null ? a.text : a.message), 500);
      if (!text) throw new Error('需要搜索内容 query');
      const mode = S(a.mode, 8).toLowerCase() === 'off' ? 'off' : 'on';
      await this.set_web_search({ mode });
      await this.send({ text });
      return { searching: true, web_search: mode, query: text };
    },
    async get_state() {
      const chat = document.getElementById('aiChat');
      return snap({
        mode: typeof aiMode === 'function' ? aiMode() : '',
        state: S(document.getElementById('aiState')?.textContent || '', 40),
        model: S(document.getElementById('aiModel')?.textContent || '', 80),
        messages: S(chat ? chat.innerText : '', 1500),
        input: document.getElementById('aiInput')?.value || '',
      });
    },
  };

  /* ============================ 调度 ============================ */
  const ADAPTERS = {
    settings: settingsAdapter,
    files: filesAdapter,
    editor: editorAdapter,
    terminal: terminalAdapter,
    calc: calcAdapter,
    about: aboutAdapter,
    market: marketAdapter,
    apps: appsAdapter,
    vault: vaultAdapter,
    transfer: transferAdapter,
    image: imageAdapter,
    ppt: pptAdapter,
    music: musicAdapter,
    video: videoAdapter,
    devices: devicesAdapter,
    install: installAdapter,
    printer: printerAdapter,
    devtools: devtoolsAdapter,
    guard: guardAdapter,
    defaults: defaultsAdapter,
    net: netAdapter,
    compat: compatAdapter,
    browser: browserAdapter,
    screenshot: screenshotAdapter,
    assistant: assistantAdapter,
  };

  async function getState() {
    if (APP === 'files' || APP === 'editor' || APP === 'terminal' || APP === 'calc' || APP === 'settings' ||
        APP === 'about' || APP === 'market' || APP === 'apps' || APP === 'vault' || APP === 'transfer' ||
        APP === 'image' || APP === 'ppt' || APP === 'music' || APP === 'video' || APP === 'devices' ||
        APP === 'install' || APP === 'printer' || APP === 'devtools' || APP === 'guard' ||
        APP === 'defaults' || APP === 'net' || APP === 'compat' || APP === 'browser' ||
        APP === 'screenshot' || APP === 'assistant') {
      const tb = ADAPTERS[APP];
      if (tb && typeof tb.get_state === 'function') {
        try { const r = await tb.get_state({}); if (r && r.ok !== false) return r; } catch (e) {}
      }
    }
    return snap();
  }

  window.ploxAIAppCmd = async function (action, args) {
    action = String(action || '').trim();
    args = args && typeof args === 'object' ? args : {};
    try {
      if (!APP) return fail('当前不是嵌入应用窗口');
      if (!action || action === 'get_state' || action === 'state') return await getState();
      const tb = ADAPTERS[APP];
      if (!tb) return fail('应用 ' + APP + ' 尚未接入 AI 语义接口');
      if (typeof tb[action] !== 'function' || action.charAt(0) === '_') {
        return fail('应用 ' + APP + ' 不支持动作 ' + action + '；支持：' + Object.keys(tb).filter(k => k.charAt(0) !== '_' && k !== 'get_state').join('/') + '（所有按钮也可用通用 click/hover/key 操作）');
      }
      const r = await tb[action](args);
      if (r && r.ok === false) return r;
      if (r && typeof r === 'object') return Object.assign({ ok: true }, r);
      return ok({ result: r });
    } catch (e) {
      return fail(e);
    }
  };
  window.__ploxAIAdapters = { app: APP, actions: ADAPTERS[APP] ? Object.keys(ADAPTERS[APP]).filter(k => k.charAt(0) !== '_' && k !== 'get_state').concat(['get_state']) : ['get_state'] };
})();