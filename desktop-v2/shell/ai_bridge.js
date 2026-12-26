/* ploxOS AI 操作层前端桥接：语义 UI 地图上报 + 结构化 DOM/应用动作执行。
 * v4.50：AI 任务进行中只采集/操作 AI 工作台窗口（.win.ai-win、data-ai-ws="ai"），
 * 绝不触碰用户桌面；支持 ai_bridge 内置应用语义命令 app_cmd。
 */
(function () {
  'use strict';
  if (window.__ploxAIBridgeLoaded) return;
  window.__ploxAIBridgeLoaded = true;
  if (typeof IS_EMBED !== 'undefined' && IS_EMBED) return;

  var SELECTOR = [
    'button', 'a[href]', 'input', 'textarea', 'select',
    '[role="button"]', '[role="tab"]', '[role="checkbox"]', '[role="switch"]',
    '[data-open]', '[data-act]', '[data-ai-ws="ai"] [data-aidesk-act]', '[contenteditable="true"]'
  ].join(',');
  var MAX_TARGETS = 160;
  var OFFSCREEN_LEFT = 20000;
  var lastUiSig = '';
  var aiSince = 0;
  var polling = false;
  var readyToPoll = false;
  var reporting = false;
  var lastFocused = null;
  var seenDocs = typeof WeakSet !== 'undefined' ? new WeakSet() : null;
  var reportTimer = 0;
  var booted = false;

  function txt(v, n) {
    return String(v == null ? '' : v).replace(/\s+/g, ' ').trim().slice(0, n || 120);
  }

  function hashStr(s) {
    var h = 5381, i;
    for (i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
    return (h >>> 0).toString(36);
  }

  function cssEscape(s) {
    if (window.CSS && typeof window.CSS.escape === 'function') return window.CSS.escape(s);
    return String(s).replace(/["\\]/g, '\\$&');
  }

  function taskActive() {
    try { return !!(window.ploxAITaskActive && window.ploxAITaskActive()); } catch (e) { return false; }
  }

  function winOf(el) {
    try { return el && el.closest ? el.closest('.win') : null; } catch (e) { return null; }
  }

  function isAIScope(el, winEl) {
    if (!taskActive()) return true;
    if (winEl && winEl.classList && winEl.classList.contains('ai-win')) return true;
    try { return !winEl && !!(el && el.closest && el.closest('[data-ai-ws="ai"]')); } catch (e) { return false; }
  }

  function normalizeX(x, winEl) {
    if (winEl && winEl.classList && winEl.classList.contains('ai-live') && x < -OFFSCREEN_LEFT / 2) {
      return x + OFFSCREEN_LEFT;
    }
    return x;
  }

  function normalizeY(y, winEl) {
    if (winEl && winEl.classList && winEl.classList.contains('ai-live') && y < -400) {
      return y + 400;
    }
    return y;
  }

  function getFrames() {
    var out = [{ win: window, doc: document, frame: 'main', frameEl: null, winEl: null, aiWin: false }];
    var ifr = document.querySelectorAll('.win iframe');
    var aiOnly = taskActive();
    for (var i = 0; i < ifr.length && i < 16; i++) {
      try {
        var winEl = winOf(ifr[i]);
        var aiWin = !!(winEl && winEl.classList.contains('ai-win'));
        if (aiOnly && !aiWin) continue;
        var d = ifr[i].contentDocument;
        if (!d || !ifr[i].contentWindow) continue;
        var r = ifr[i].getBoundingClientRect();
        if (r.width < 2 || r.height < 2) continue;
        out.push({ win: ifr[i].contentWindow, doc: d, frame: 'f' + i,
          frameEl: ifr[i], winEl: winEl, aiWin: aiWin });
      } catch (e) {}
    }
    return out;
  }

  function attachDoc(frame) {
    var doc = frame.doc;
    if (!doc || (seenDocs && seenDocs.has(doc))) return;
    if (seenDocs) seenDocs.add(doc);
    try {
      doc.addEventListener('focusin', function (e) {
        lastFocused = { win: frame.win, doc: doc, el: e.target, winEl: frame.winEl };
      }, true);
    } catch (e) {}
    try {
      if (frame.frameEl) {
        frame.frameEl.addEventListener('load', function () { lastUiSig = ''; scheduleReport(250); });
      }
    } catch (e) {}
  }

  function appOf(el, frame) {
    try {
      var w = el.closest && el.closest('.win');
      if (w && w.dataset && w.dataset.app) return w.dataset.app;
    } catch (e) {}
    try {
      if (frame.winEl && frame.winEl.dataset && frame.winEl.dataset.app) return frame.winEl.dataset.app;
      if (frame.frameEl) {
        var w2 = frame.frameEl.closest('.win');
        if (w2 && w2.dataset && w2.dataset.app) return w2.dataset.app;
      }
    } catch (e) {}
    return '';
  }

  function isVisible(el, win) {
    if (!el || !el.getBoundingClientRect) return false;
    if (el.getAttribute && el.getAttribute('aria-hidden') === 'true') return false;
    if (el.disabled) return false;
    try {
      var w = winOf(el);
      if (w && w.classList.contains('ws-hidden') && !w.classList.contains('ai-live')) return false;
    } catch (e) {}
    var r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return false;
    try {
      var st = win.getComputedStyle(el);
      if (!st || st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
    } catch (e) {}
    return true;
  }

  function roleOf(el, tag) {
    var role = (el.getAttribute && el.getAttribute('role')) || '';
    if (role) return role.slice(0, 20);
    if (tag === 'button') return 'button';
    if (tag === 'a') return 'link';
    if (tag === 'textarea') return 'textbox';
    if (tag === 'select') return 'select';
    if (tag === 'input') {
      var t = (el.type || 'text').toLowerCase();
      if (t === 'checkbox') return 'checkbox';
      if (t === 'radio') return 'radio';
      if (t === 'submit' || t === 'button') return 'button';
      return 'textbox';
    }
    if (el.isContentEditable) return 'textbox';
    if (el.hasAttribute && el.hasAttribute('data-open')) return 'app';
    return 'element';
  }

  function labelOf(el, tag, role) {
    var s = el.getAttribute && (el.getAttribute('aria-label') || el.getAttribute('data-name') ||
      el.getAttribute('title') || el.getAttribute('placeholder'));
    if (!s) {
      if (tag === 'input' && el.value && /^(submit|button)$/i.test(el.type || '')) s = el.value;
      else if (tag === 'select') {
        var opt = el.options && el.options[el.selectedIndex];
        s = opt ? opt.text : '';
      } else s = el.innerText || el.textContent || '';
    }
    return txt(s, 120) || (role + ' 控件');
  }

  function collect() {
    var frames = getFrames();
    var used = {};
    var targets = [];
    var trackLast = null;
    var active = taskActive();
    for (var fi = 0; fi < frames.length && targets.length < MAX_TARGETS; fi++) {
      var fr = frames[fi];
      attachDoc(fr);
      var els;
      try { els = fr.doc.querySelectorAll(SELECTOR); } catch (e) { continue; }
      for (var i = 0; i < els.length && targets.length < MAX_TARGETS; i++) {
        var el = els[i];
        var winEl = fr.frameEl ? fr.winEl : winOf(el);
        if (active && !isAIScope(el, winEl || (fr.frameEl ? fr.winEl : null))) continue;
        if (fr.frameEl && active && !fr.aiWin) continue;
        if (!isVisible(el, fr.win)) continue;
        var tag = (el.tagName || '').toLowerCase();
        var role = roleOf(el, tag);
        var label = labelOf(el, tag, role);
        var r = el.getBoundingClientRect();
        var x = r.left, y = r.top;
        if (fr.frameEl) {
          var fRect = fr.frameEl.getBoundingClientRect();
          var fx = normalizeX(fRect.left, fr.winEl);
          var fy = normalizeY(fRect.top, fr.winEl);
          x += fx; y += fy;
        } else if (winEl) {
          var wr = winEl.getBoundingClientRect();
          x = normalizeX(x, winEl);
          y = normalizeY(y, winEl);
        }
        var app = appOf(el, fr);
        var winId = winEl && winEl.dataset ? (winEl.dataset.winId || winEl.dataset.app || '') : '';
        var aid = el.getAttribute && el.getAttribute('data-aiid');
        if (!aid) {
          var base = fr.frame + '|' + tag + '|' + role + '|' + label + '|' + app + '|' +
            Math.round(x / 32) + '|' + Math.round(y / 32);
          aid = 'ai-' + hashStr(base);
          var n = 2;
          while (used[aid] && used[aid] !== el) aid = 'ai-' + hashStr(base + '#' + n++);
          try { el.setAttribute('data-aiid', aid); } catch (e) {}
        }
        if (used[aid]) continue;
        used[aid] = el;
        var actions = ['click'];
        if (role === 'textbox' || tag === 'textarea' || el.isContentEditable) actions.push('type', 'set_value');
        if (role === 'checkbox' || role === 'switch' || role === 'radio' || role === 'select') actions.push('toggle');
        var checked = null;
        if (role === 'checkbox' || role === 'radio' || role === 'switch') checked = !!el.checked;
        var value = '';
        if (tag === 'input' || tag === 'textarea' || tag === 'select') value = txt(el.value, 160);
        var aiScoped = !!(winEl && winEl.classList.contains('ai-win')) ||
          (!!el.closest && !!el.closest('[data-ai-ws="ai"]'));
        targets.push({
          id: aid, role: role, label: label, text: txt(el.innerText || el.textContent || '', 160),
          value: value, placeholder: txt(el.getAttribute && el.getAttribute('placeholder'), 80),
          checked: checked, disabled: !!(el.disabled), actions: actions,
          frame: fr.frame, app: app, win_id: winId, ai: aiScoped,
          rect: { x: Math.max(0, Math.round(x)), y: Math.max(0, Math.round(y)),
                  w: Math.max(0, Math.round(r.width)), h: Math.max(0, Math.round(r.height)) }
        });
        if (lastFocused && lastFocused.el === el) trackLast = aid;
      }
    }
    var apps = [];
    try {
      if (typeof APPS !== 'undefined' && Array.isArray(APPS)) {
        APPS.forEach(function (a) {
          if (a && a.id) apps.push({ id: a.id, name: a.name || a.id, desc: a.desc || '',
            kind: a.exec ? 'native' : 'web' });
        });
      }
    } catch (e) {}
    try {
      for (var j = 0; j < frames.length; j++) {
        var btns = frames[j].doc.querySelectorAll('[data-open]');
        for (var k = 0; k < btns.length && apps.length < 100; k++) {
          var id = btns[k].getAttribute('data-open');
          var nm = btns[k].getAttribute('data-name') || txt(btns[k].textContent, 40);
          if (id && !apps.some(function (a) { return a.id === id; })) {
            apps.push({ id: id, name: nm || id, desc: '', kind: btns[k].getAttribute('data-exec') ? 'native' : 'web' });
          }
        }
      }
    } catch (e) {}
    var activeWin = '';
    try {
      if (active) {
        var aiw = document.querySelector('.win.ai-win.focused') || document.querySelectorAll('.win.ai-win');
        if (aiw && aiw.dataset) activeWin = aiw.dataset.winId || aiw.dataset.app || '';
        else if (aiw && aiw.length) {
          var last = aiw[aiw.length - 1];
          activeWin = last.dataset.winId || last.dataset.app || '';
        }
      } else {
        var fw = document.querySelector('.win.focused');
        if (fw && fw.dataset) activeWin = fw.dataset.winId || fw.dataset.app || '';
      }
    } catch (e) {}
    return {
      targets: targets, apps: apps, active_window: activeWin,
      screen: { w: window.innerWidth, h: window.innerHeight }
    };
  }

  function reportUI() {
    if (document.hidden || reporting) return;
    reporting = true;
    try {
      var payload = collect();
      var compact = payload.targets.map(function (t) {
        return [t.id, t.label, t.value, t.rect.x, t.rect.y, t.rect.w, t.rect.h, t.disabled ? 1 : 0, t.ai ? 1 : 0];
      });
      var sig = JSON.stringify([compact, payload.active_window, taskActive()]);
      if (sig === lastUiSig) { reporting = false; return; }
      fetch('/api/ai/ui', {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload)
      }).then(function () { lastUiSig = sig; reporting = false; }, function () { reporting = false; });
    } catch (e) {
      reporting = false;
    }
  }

  function scheduleReport(ms) {
    clearTimeout(reportTimer);
    reportTimer = setTimeout(reportUI, ms || 0);
  }

  function findTarget(id) {
    var sel = '[data-aiid="' + cssEscape(id) + '"]';
    var frames = getFrames();
    for (var i = 0; i < frames.length; i++) {
      try {
        var el = frames[i].doc.querySelector(sel);
        if (!el) continue;
        var winEl = frames[i].frameEl ? frames[i].winEl : winOf(el);
        if (taskActive() && !isAIScope(el, winEl)) {
          throw new Error('目标不属于 AI 工作台，已拒绝以保护用户桌面');
        }
        return { el: el, win: frames[i].win, doc: frames[i].doc, winEl: winEl, frame: frames[i] };
      } catch (e) {
        if (e && e.message && e.message.indexOf('AI 工作台') >= 0) throw e;
      }
    }
    return null;
  }

  function focusEl(el, win) {
    try { el.scrollIntoView({ block: 'center', inline: 'center' }); } catch (e) {}
    try { if (typeof el.focus === 'function') el.focus({ preventScroll: true }); } catch (e) {
      try { if (typeof el.focus === 'function') el.focus(); } catch (e2) {}
    }
  }

  function fireMouse(win, el, type, x, y) {
    var Ev = win.PointerEvent || win.MouseEvent;
    var ev;
    try {
      ev = new Ev(type, { bubbles: true, cancelable: true, view: win,
        clientX: x, clientY: y, button: 0, buttons: type.indexOf('down') >= 0 ? 1 : 0,
        pointerId: 1, pointerType: 'mouse', isPrimary: true });
    } catch (e) {
      try { ev = new win.MouseEvent(type, { bubbles: true, cancelable: true, view: win, clientX: x, clientY: y }); } catch (e2) { return; }
    }
    try { el.dispatchEvent(ev); } catch (e) {}
  }

  function doClick(id) {
    var t = findTarget(id);
    if (!t) throw new Error('目标不存在或已刷新: ' + id);
    focusEl(t.el, t.win);
    var r = t.el.getBoundingClientRect();
    var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    fireMouse(t.win, t.el, 'pointerdown', cx, cy);
    fireMouse(t.win, t.el, 'mousedown', cx, cy);
    fireMouse(t.win, t.el, 'pointerup', cx, cy);
    fireMouse(t.win, t.el, 'mouseup', cx, cy);
    try {
      if (typeof t.el.click === 'function') t.el.click();
      else fireMouse(t.win, t.el, 'click', cx, cy);
    } catch (e) { fireMouse(t.win, t.el, 'click', cx, cy); }
    return 'clicked ' + id;
  }

  function setValue(el, win, value) {
    var tag = (el.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea') {
      var proto = tag === 'textarea' ? win.HTMLTextAreaElement.prototype : win.HTMLInputElement.prototype;
      var desc = Object.getOwnPropertyDescriptor(proto, 'value');
      try { if (desc && desc.set) desc.set.call(el, value); else el.value = value; } catch (e) { el.value = value; }
      el.dispatchEvent(new win.Event('input', { bubbles: true }));
      el.dispatchEvent(new win.Event('change', { bubbles: true }));
    } else if (el.isContentEditable) {
      el.textContent = value;
      el.dispatchEvent(new win.Event('input', { bubbles: true }));
    } else if (tag === 'select') {
      el.value = value;
      el.dispatchEvent(new win.Event('change', { bubbles: true }));
    } else {
      throw new Error('目标不是可输入控件');
    }
  }

  function doType(cmd, append) {
    var target = null;
    if (cmd.target_id) target = findTarget(cmd.target_id);
    else if (!taskActive() && lastFocused && lastFocused.el && lastFocused.doc && lastFocused.doc.body &&
             lastFocused.doc.body.contains(lastFocused.el)) {
      target = { el: lastFocused.el, win: lastFocused.win, doc: lastFocused.doc, winEl: lastFocused.winEl };
    }
    if (!target) throw new Error('找不到输入目标，请提供 target_id');
    if (taskActive() && !isAIScope(target.el, target.winEl)) throw new Error('目标不属于 AI 工作台');
    focusEl(target.el, target.win);
    var text = String(cmd.text || '');
    if (append) {
      var tag = (target.el.tagName || '').toLowerCase();
      var cur = (tag === 'input' || tag === 'textarea') ? String(target.el.value || '') : '';
      text = cur + text;
    }
    setValue(target.el, target.win, text);
    if (cmd.submit) {
      var init = { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true };
      try {
        target.el.dispatchEvent(new target.win.KeyboardEvent('keydown', init));
        target.el.dispatchEvent(new target.win.KeyboardEvent('keypress', init));
        target.el.dispatchEvent(new target.win.KeyboardEvent('keyup', init));
      } catch (e) {}
      try {
        if (target.el.form && typeof target.el.form.requestSubmit === 'function') target.el.form.requestSubmit();
      } catch (e) {}
    }
    return 'typed ' + text.length + ' chars';
  }

  function wait(ms) { return new Promise(function (res) { setTimeout(res, ms); }); }

  async function waitAppReady(app, timeoutMs) {
    var deadline = Date.now() + (timeoutMs || 2200);
    while (Date.now() < deadline) {
      var winEl = document.querySelector('.win.ai-win[data-app="' + cssEscape(app) + '"]');
      if (winEl) {
        var iframe = winEl.querySelector('iframe');
        try {
          if (iframe && iframe.contentWindow && typeof iframe.contentWindow.ploxAIAppCmd === 'function') {
            return iframe;
          }
        } catch (e) {}
      }
      await wait(80);
    }
    return null;
  }

  async function runAppCmd(c) {
    if (window.ploxAISyncTask) { try { await window.ploxAISyncTask(); } catch (e) {} }
    if (!taskActive()) throw new Error('AI 工作台未启动：当前没有进行中的 AI 任务');
    var app = String(c.app || '');
    var iframe = await waitAppReady(app, 2500);
    if (!iframe) throw new Error('AI 工作台应用未打开或尚未就绪: ' + app + '（先 open_app）');
    var res;
    try {
      res = await iframe.contentWindow.ploxAIAppCmd(String(c.action || ''), c.args || {});
    } catch (e) {
      throw new Error('应用 ' + app + ' 执行失败：' + (e && e.message ? e.message : e));
    }
    if (res && res.ok === false) throw new Error(res.error || '应用动作失败');
    return res ? JSON.stringify(res).slice(0, 240) : 'ok';
  }

  async function runCmd(c) {
    var aiTask = taskActive();
    if (c.cmd === 'open_app') {
      if (typeof window.openApp !== 'function') throw new Error('openApp 尚未就绪');
      var id = String(c.app_id || '');
      var known = false;
      try {
        if (typeof APPS !== 'undefined' && Array.isArray(APPS)) {
          known = APPS.some(function (a) { return a && a.id === id; });
        }
      } catch (e) {}
      if (!known) {
        try { known = !!document.querySelector('[data-open="' + cssEscape(id) + '"]'); } catch (e) {}
      }
      if (!known) throw new Error('应用不存在: ' + id);
      if (c.ws === 'ai' || aiTask) {
        if (window.ploxAISyncTask) { try { await window.ploxAISyncTask(); } catch (e) {} }
        if (!taskActive()) throw new Error('AI 工作台未启动：当前没有进行中的 AI 任务');
        var opts = { ws: 'ai', background: true };
        if (c.arg) opts.arg = String(c.arg);
        window.openApp(id, opts);
        return 'opened ai app ' + id;
      }
      window.openApp(id);
      return 'opened app ' + id;
    }
    if (c.cmd === 'click') return doClick(String(c.target_id || ''));
    if (c.cmd === 'type') return doType(c, true);
    if (c.cmd === 'set_value') return doType(c, false);
    if (c.cmd === 'app_cmd') return await runAppCmd(c);
    throw new Error('未知 AI 命令: ' + c.cmd);
  }

  function reportResult(seq, ok, detail) {
    try {
      fetch('/api/ai/result', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ seq: seq, ok: ok, detail: String(detail || '').slice(0, 600) })
      }).catch(function () {});
    } catch (e) {}
  }

  function pollCmds() {
    if (!readyToPoll || document.hidden || polling) return;
    polling = true;
    fetch('/api/ai/cmd?since=' + aiSince).then(function (r) { return r.json(); }).then(async function (r) {
      if (!r || !Array.isArray(r.cmds)) { polling = false; return; }
      for (var i = 0; i < r.cmds.length; i++) {
        var c = r.cmds[i];
        aiSince = Math.max(aiSince, Number(c.seq) || aiSince);
        var ok = true, detail = '';
        try { detail = await runCmd(c) || 'ok'; } catch (e) {
          ok = false;
          detail = String(e && e.message ? e.message : e).slice(0, 600);
        }
        reportResult(c.seq, ok, detail);
        lastUiSig = '';
        scheduleReport(ok ? 120 : 50);
      }
      polling = false;
    }, function () { polling = false; });
  }

  function boot() {
    if (booted) return;
    booted = true;
    scheduleReport(500);
    setInterval(function () { if (!document.hidden) scheduleReport(0); }, 1800);
    fetch('/api/ai/bridge').then(function (r) { return r.json(); }).then(function (s) {
      if (s && typeof s.seq === 'number' && s.seq > aiSince) aiSince = s.seq;
      readyToPoll = true;
    }, function () { readyToPoll = true; });
    setInterval(pollCmds, 400);
    window.addEventListener('resize', function () { lastUiSig = ''; scheduleReport(300); });
    window.addEventListener('load', function () { lastUiSig = ''; scheduleReport(300); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
