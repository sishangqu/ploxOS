/* ploxOS AI 操作层前端桥接：语义 UI 地图上报 + 结构化 DOM/应用动作执行。
 * v4.54：补齐精细键鼠接口（悬停 / 左中右键 / 双击 / 长按 / 拖拽 / 滚轮 / 键盘 / 焦点 / 勾选），
 * 目标元数据新增 role/tag/options/checked/expanded/selected/readonly 等；
 * AI 任务进行中只采集/操作 AI 工作台窗口（.win.ai-win、data-ai-ws="ai"），绝不触碰用户桌面。
 */
(function () {
  'use strict';
  if (window.__ploxAIBridgeLoaded) return;
  window.__ploxAIBridgeLoaded = true;
  if (typeof IS_EMBED !== 'undefined' && IS_EMBED) return;

  var SELECTOR = [
    'button', 'a[href]', 'input', 'textarea', 'select', 'summary',
    '[role="button"]', '[role="tab"]', '[role="checkbox"]', '[role="switch"]', '[role="radio"]',
    '[role="option"]', '[role="menuitem"]', '[role="combobox"]', '[role="slider"]',
    '[role="spinbutton"]', '[role="link"]', '[tabindex]:not([tabindex="-1"])',
    '[data-open]', '[data-act]', '[data-set-go]', '[data-pref]', '[data-ai-ws="ai"] [data-aidesk-act]',
    '[data-vact]', '[data-mact]', '[data-mcat]', '[data-minst]', '[data-mrm]', '[data-pkg]',
    '[data-peer]', '[data-peer-del]', '[data-tr-del]', '[data-dev-tab]', '[data-bt-act]',
    '[data-pp]', '[data-comp]', '[data-wine-run]', '[data-wine-del]', '[data-pr-act]', '[data-pr-remove]',
    '[data-mount]', '[data-umount]', '[data-fmt]', '[data-fsck]', '[data-label]', '[data-wipe]',
    '[data-mklabel]', '[data-smart]', '[data-eject]', '[data-ico-app]', '[data-ico-color]',
    '[data-scale]', '[data-lock-min]', '[data-scheme]', '[data-kind]',
    '.appcard', '.frow[data-type]', '.market-card', '.ppt-thumb', '.track', '.tr-peer', '.crumb[data-path]', '.fm-rename-row', '.ai-plan-row',
    '[draggable="true"]', '[contenteditable="true"]'
  ].join(',');
  var MAX_TARGETS = 240;
  var OFFSCREEN_LEFT = 20000;
  var lastUiSig = '';
  var aiSince = 0;
  var polling = false;
  var readyToPoll = false;
  var reporting = false;
  var reportWatch = null;
  var reportSeq = 0;
  var lastReportError = '';
  var lastFocused = null;
  var manualDown = null;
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

  function wait(ms) { return new Promise(function (res) { setTimeout(res, ms); }); }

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
    for (var i = 0; i < ifr.length && i < 20; i++) {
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
    if (aiOnly && out.length > 2) {
      var head = out.slice(0, 1);
      var rest = out.slice(1);
      rest.sort(function (a, b) {
        var fa = a.winEl && a.winEl.classList.contains('focused') ? 0 : 1;
        var fb = b.winEl && b.winEl.classList.contains('focused') ? 0 : 1;
        return fa - fb;
      });
      out = head.concat(rest);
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
    try {
      var w = winOf(el);
      if (w && w.classList.contains('ws-hidden') && !w.classList.contains('ai-live')) return false;
    } catch (e) {}
    var r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) return false;
    try {
      var st = win.getComputedStyle(el);
      if (!st || st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
    } catch (e) {}
    return true;
  }

  function roleOf(el, tag) {
    var role = (el.getAttribute && el.getAttribute('role')) || '';
    if (role) return role.slice(0, 20);
    try { if (el.classList && el.classList.contains('hs-switch')) return 'switch'; } catch (e) {}
    if (tag === 'button' || tag === 'summary') return 'button';
    if (tag === 'a') return 'link';
    if (tag === 'textarea') return 'textbox';
    if (tag === 'select') return 'select';
    if (tag === 'input') {
      var t = (el.type || 'text').toLowerCase();
      if (t === 'checkbox') return 'checkbox';
      if (t === 'radio') return 'radio';
      if (t === 'range') return 'slider';
      if (t === 'number') return 'spinbutton';
      if (t === 'submit' || t === 'button' || t === 'reset') return 'button';
      if (t === 'file') return 'file';
      if (t === 'date' || t === 'time' || t === 'datetime-local' || t === 'month' || t === 'week') return 'date';
      if (t === 'password') return 'password';
      return 'textbox';
    }
    if (el.isContentEditable) return 'textbox';
    try {
      if (el.classList) {
        if (el.classList.contains('frow')) return 'row';
        if (el.classList.contains('appcard')) return 'app';
        if (el.classList.contains('market-card')) return 'card';
        if (el.classList.contains('ppt-thumb') || el.classList.contains('crumb')) return 'tab';
        if (el.classList.contains('track') || el.classList.contains('tr-peer')) return 'option';
      }
    } catch (e) {}
    if (el.hasAttribute && el.hasAttribute('data-open')) return 'app';
    return 'element';
  }

  function labelOf(el, tag, role) {
    var s = '';
    try {
      if (el.classList && el.classList.contains('hs-switch')) {
        var row = el.closest ? el.closest('.hs-row') : null;
        var hb = row ? row.querySelector('.hs-main b') : null;
        var swtxt = hb ? txt(hb.textContent, 40) : '';
        var swpref = el.getAttribute && el.getAttribute('data-pref');
        if (swtxt) s = swtxt + (swpref ? ' [' + swpref + ']' : '');
      }
    } catch (e) {}
    if (!s) s = el.getAttribute && (el.getAttribute('aria-label') || el.getAttribute('data-name') ||
      el.getAttribute('title') || el.getAttribute('placeholder'));
    if (!s) {
      try {
        if (el.classList) {
          if (el.classList.contains('frow')) {
            var fn = el.querySelector('.fname'); if (fn) s = fn.textContent;
          } else if (el.classList.contains('appcard')) {
            var h4 = el.querySelector('h4'); if (h4) s = h4.textContent;
          } else if (el.classList.contains('market-card')) {
            var mb = el.querySelector('.m-main b') || el.querySelector('b'); if (mb) s = mb.textContent;
          } else if (el.classList.contains('track')) {
            var tb = el.querySelector('.track-meta b') || el.querySelector('b'); if (tb) s = tb.textContent;
          } else if (el.classList.contains('tr-peer')) {
            var pb = el.querySelector('.tr-pmain b') || el.querySelector('b'); if (pb) s = pb.textContent;
          }
        }
      } catch (e) {}
    }
    if (!s) {
      if (tag === 'input' && el.value && /^(submit|button|reset)$/i.test(el.type || '')) s = el.value;
      else if (tag === 'select') {
        var opt = el.options && el.options[el.selectedIndex];
        s = opt ? opt.text : '';
      } else s = el.innerText || el.textContent || '';
    }
    return txt(s, 120) || (role + ' 控件');
  }

  function typeOfInput(el, tag) {
    if (tag === 'input') return String(el.type || 'text').toLowerCase();
    if (tag === 'textarea') return 'textarea';
    if (tag === 'select') return 'select';
    return '';
  }

  function optionsOf(el, tag) {
    if (tag !== 'select' || !el.options) return null;
    var out = [];
    for (var i = 0; i < el.options.length && i < 24; i++) {
      var o = el.options[i];
      out.push({ value: String(o.value || ''), label: txt(o.textContent || '', 60), selected: !!o.selected, disabled: !!o.disabled });
    }
    return out;
  }

  function checkedOf(el, role) {
    if (role === 'checkbox' || role === 'radio' || role === 'switch') {
      if (typeof el.checked === 'boolean') return el.checked;
      var ac = el.getAttribute && el.getAttribute('aria-checked');
      if (ac === 'true') return true;
      if (ac === 'false') return false;
      try { if (el.classList && el.classList.contains('hs-switch')) return el.classList.contains('on'); } catch (e) {}
    }
    return null;
  }

  function hintOf(el) {
    try {
      var s = (el.getAttribute && (el.getAttribute('aria-description') || '')) || '';
      var ids = el.getAttribute && el.getAttribute('aria-describedby');
      if (ids) {
        ids.split(/\s+/).slice(0, 3).forEach(function (id) {
          var n = el.ownerDocument && el.ownerDocument.getElementById(id);
          if (n) s += ' ' + n.textContent;
        });
      }
      return txt(s, 120);
    } catch (e) { return ''; }
  }

  function collect() {
    var frames = getFrames();
    var used = {};
    var targets = [];
    var trackLast = null;
    var active = taskActive();
    for (var fi = 0; fi < frames.length && targets.length < MAX_TARGETS; fi++) {
      var fr = frames[fi];
      try { attachDoc(fr); } catch (e) { continue; }
      var els;
      try { els = fr.doc.querySelectorAll(SELECTOR); } catch (e) { continue; }
      for (var i = 0; i < els.length && targets.length < MAX_TARGETS; i++) {
        var el = els[i];
        try {
        var winEl = fr.frameEl ? fr.winEl : winOf(el);
        if (active && !isAIScope(el, winEl || (fr.frameEl ? fr.winEl : null))) continue;
        if (fr.frameEl && active && !fr.aiWin) continue;
        if (!isVisible(el, fr.win)) continue;
        var tag = (el.tagName || '').toLowerCase();
        if (tag === 'html' || tag === 'body') continue;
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
        var disabled = !!(el.disabled) || (el.getAttribute && el.getAttribute('aria-disabled') === 'true');
        var actions = ['click', 'hover', 'focus'];
        if (!disabled) actions.push('right_click', 'double_click', 'middle_click', 'drag');
        var editable = (tag === 'textarea') || (tag === 'input' && !/^(checkbox|radio|button|submit|reset|file|range)$/i.test(el.type || '')) ||
          (tag === 'select') || !!el.isContentEditable;
        if (editable) actions.push('type', 'set_value', 'key');
        else actions.push('key');
        if (role === 'checkbox' || role === 'switch' || role === 'radio') actions.push('toggle', 'set_checked');
        if (role === 'slider') actions.push('set_value');
        var checked = checkedOf(el, role);
        var value = '';
        if (tag === 'input' || tag === 'textarea' || tag === 'select') value = txt(el.value, 120);
        else if (el.isContentEditable) value = txt(el.innerText || el.textContent || '', 120);
        var aiScoped = !!(winEl && winEl.classList.contains('ai-win')) ||
          (!!el.closest && !!el.closest('[data-ai-ws="ai"]'));
        targets.push({
          id: aid, role: role, tag: tag, type: typeOfInput(el, tag), label: label,
          text: txt(el.innerText || el.textContent || '', 160),
          value: value, placeholder: txt(el.getAttribute && el.getAttribute('placeholder'), 80),
          checked: checked, disabled: disabled, actions: actions,
          frame: fr.frame, app: app, win_id: winId, ai: aiScoped,
          editable: editable, multiline: tag === 'textarea' || !!el.isContentEditable,
          readonly: !!el.readOnly, required: !!el.required,
          expanded: el.getAttribute && el.getAttribute('aria-expanded') === 'true',
          pressed: el.getAttribute && el.getAttribute('aria-pressed') === 'true',
          selected: (el.getAttribute && el.getAttribute('aria-selected') === 'true') ||
            !!(el.classList && el.classList.contains('on')) || !!(el.classList && el.classList.contains('sel')),
          options: optionsOf(el, tag), hint: hintOf(el),
          href: tag === 'a' ? txt(el.getAttribute('href') || '', 160) : '',
          min: el.getAttribute && el.getAttribute('min') != null ? String(el.getAttribute('min')) : '',
          max: el.getAttribute && el.getAttribute('max') != null ? String(el.getAttribute('max')) : '',
          step: el.getAttribute && el.getAttribute('step') != null ? String(el.getAttribute('step')) : '',
          rect: { x: Math.max(0, Math.round(x)), y: Math.max(0, Math.round(y)),
                  w: Math.max(0, Math.round(r.width)), h: Math.max(0, Math.round(r.height)) }
        });
        if (lastFocused && lastFocused.el === el) trackLast = aid;
        } catch (e) {}
      }
    }
    var apps = [];
    try {
      if (typeof APPS !== 'undefined' && Array.isArray(APPS)) {
        APPS.forEach(function (a) {
          if (a && a.id) apps.push({ id: a.id, name: a.name || a.id, desc: a.desc || '',
            kind: a.exec ? 'native' : (a.id === 'browser' ? 'native' : 'web') });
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
    // v4.66 加固：上报若被挂起（连接池/网络异常）不能永久锁死 reporting；看门狗超时释放，下一轮继续。
    var mySeq = ++reportSeq;
    clearTimeout(reportWatch);
    reportWatch = setTimeout(function () { reporting = false; lastReportError = 'report-timeout seq=' + mySeq; }, 5000);
    try {
      var payload = collect();
      payload.report_seq = mySeq;
      if (lastReportError) payload.error = lastReportError;
      var compact = payload.targets.map(function (t) {
        return [t.id, t.role, t.label, t.value, t.rect.x, t.rect.y, t.rect.w, t.rect.h,
          t.disabled ? 1 : 0, t.ai ? 1 : 0, t.checked === null ? 2 : (t.checked ? 1 : 0),
          t.expanded ? 1 : 0, t.selected ? 1 : 0, t.options ? t.options.length : 0];
      });
      var sig = JSON.stringify([compact, payload.active_window, taskActive()]);
      if (sig === lastUiSig) { clearTimeout(reportWatch); reporting = false; return; }
      fetch('/api/ai/ui', {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload)
      }).then(function () { clearTimeout(reportWatch); lastUiSig = sig; reporting = false; },
        function (e) { clearTimeout(reportWatch); lastReportError = 'fetch ' + mySeq + ': ' + (e && e.message ? e.message : e); reporting = false; });
    } catch (e) {
      clearTimeout(reportWatch);
      lastReportError = 'collect ' + mySeq + ': ' + (e && e.message ? e.message : e);
      reporting = false;
    }
  }

  function scheduleReport(ms) {
    clearTimeout(reportTimer);
    reportTimer = setTimeout(reportUI, ms || 0);
  }

  var mutationQueued = false;
  function queueReportAfterMutation() {
    if (mutationQueued) return;
    mutationQueued = true;
    setTimeout(function () {
      mutationQueued = false;
      if (document.hidden) return;
      lastUiSig = '';
      scheduleReport(0);
    }, 140);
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

  function requireTarget(id) {
    var t = findTarget(String(id || ''));
    if (!t) throw new Error('目标不存在或已刷新: ' + id);
    return t;
  }

  function isDisabled(el) {
    if (!el) return true;
    if (el.disabled) return true;
    if (el.getAttribute && el.getAttribute('aria-disabled') === 'true') return true;
    try { if (el.classList && el.classList.contains('disabled')) return true; } catch (e) {}
    return false;
  }

  function normAt(at) {
    if (!Array.isArray(at) || at.length < 2) return [0.5, 0.5];
    var rx = Number(at[0]), ry = Number(at[1]);
    if (!isFinite(rx) || !isFinite(ry)) return [0.5, 0.5];
    return [Math.max(0, Math.min(1, rx)), Math.max(0, Math.min(1, ry))];
  }

  function normMods(mods) {
    var out = { ctrl: false, shift: false, alt: false, meta: false };
    if (Array.isArray(mods)) {
      mods.forEach(function (m) {
        m = String(m || '').toLowerCase();
        if (m === 'ctrl' || m === 'control') out.ctrl = true;
        else if (m === 'shift') out.shift = true;
        else if (m === 'alt' || m === 'option') out.alt = true;
        else if (m === 'meta' || m === 'cmd' || m === 'command' || m === 'win') out.meta = true;
      });
    }
    return out;
  }

  function anyMod(m) { return !!(m && (m.ctrl || m.shift || m.alt || m.meta)); }

  function focusEl(el, win) {
    try { el.scrollIntoView({ block: 'center', inline: 'center' }); } catch (e) {}
    try { if (typeof el.focus === 'function') el.focus({ preventScroll: true }); } catch (e) {
      try { if (typeof el.focus === 'function') el.focus(); } catch (e2) {}
    }
  }

  function coordsFor(t, at) {
    var rel = normAt(at);
    var r = t.el.getBoundingClientRect();
    return {
      x: r.left + r.width * rel[0],
      y: r.top + r.height * rel[1],
      r: r
    };
  }

  function fireMouse(win, el, type, x, y, opt) {
    opt = opt || {};
    var m = opt.mods || { ctrl: false, shift: false, alt: false, meta: false };
    var isPointer = type.indexOf('pointer') === 0 && !!win.PointerEvent;
    var Ev = isPointer ? win.PointerEvent : win.MouseEvent;
    var init = {
      bubbles: type !== 'pointerenter' && type !== 'pointerleave' && type !== 'mouseenter' && type !== 'mouseleave',
      cancelable: type !== 'pointerenter' && type !== 'pointerleave' && type !== 'mouseenter' && type !== 'mouseleave',
      view: win, clientX: x, clientY: y, screenX: x, screenY: y,
      button: opt.button || 0, buttons: opt.buttons == null ? 0 : opt.buttons,
      detail: opt.detail == null ? 1 : opt.detail,
      relatedTarget: opt.relatedTarget || null,
      ctrlKey: m.ctrl, shiftKey: m.shift, altKey: m.alt, metaKey: m.meta
    };
    if (isPointer) {
      init.pointerId = 1;
      init.pointerType = 'mouse';
      init.isPrimary = true;
      init.pressure = init.buttons ? 0.5 : 0;
    }
    var ev;
    try { ev = new Ev(type, init); } catch (e) {
      try { ev = new win.MouseEvent(type, init); } catch (e2) { return true; }
    }
    try { return el.dispatchEvent(ev); } catch (e) { return true; }
  }

  function sendEnter(t, x, y, mods) {
    var m = mods || normMods();
    fireMouse(t.win, t.el, 'pointerover', x, y, { mods: m });
    fireMouse(t.win, t.el, 'pointerenter', x, y, { mods: m });
    fireMouse(t.win, t.el, 'mouseover', x, y, { mods: m });
    fireMouse(t.win, t.el, 'mouseenter', x, y, { mods: m });
    fireMouse(t.win, t.el, 'pointermove', x, y, { mods: m });
    fireMouse(t.win, t.el, 'mousemove', x, y, { mods: m });
  }

  function sendLeave(t, mods) {
    var m = mods || normMods();
    fireMouse(t.win, t.el, 'pointerout', -1, -1, { mods: m });
    fireMouse(t.win, t.el, 'pointerleave', -1, -1, { mods: m });
    fireMouse(t.win, t.el, 'mouseout', -1, -1, { mods: m });
    fireMouse(t.win, t.el, 'mouseleave', -1, -1, { mods: m });
  }

  function buttonCode(name) {
    name = String(name || 'left').toLowerCase();
    if (name === 'right') return 2;
    if (name === 'middle') return 1;
    return 0;
  }

  function buttonMask(btn) {
    return btn === 2 ? 2 : (btn === 1 ? 4 : 1);
  }

  async function doClick(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + id);
    var at = normAt(cmd.at);
    focusEl(t.el, t.win);
    var c = coordsFor(t, at);
    var button = String(cmd.button || 'left').toLowerCase();
    var btn = buttonCode(button);
    var count = Math.max(1, Math.min(3, parseInt(cmd.count || 1, 10) || 1));
    var mods = normMods(cmd.modifiers);
    var buttons = buttonMask(btn);
    var hold = Math.max(0, Math.min(5000, parseInt(cmd.hold_ms || 0, 10) || 0));
    sendEnter(t, c.x, c.y, mods);
    for (var i = 1; i <= count; i++) {
      fireMouse(t.win, t.el, 'pointerdown', c.x, c.y, { button: btn, buttons: buttons, detail: i, mods: mods });
      fireMouse(t.win, t.el, 'mousedown', c.x, c.y, { button: btn, buttons: buttons, detail: i, mods: mods });
      if (hold) await wait(hold);
      fireMouse(t.win, t.el, 'pointerup', c.x, c.y, { button: btn, buttons: 0, detail: i, mods: mods });
      fireMouse(t.win, t.el, 'mouseup', c.x, c.y, { button: btn, buttons: 0, detail: i, mods: mods });
      if (btn === 2) {
        fireMouse(t.win, t.el, 'contextmenu', c.x, c.y, { button: 2, buttons: 0, detail: i, mods: mods });
        break;
      }
      if (btn === 1) {
        fireMouse(t.win, t.el, 'auxclick', c.x, c.y, { button: 1, buttons: 0, detail: i, mods: mods });
        break;
      }
      var plain = (i === 1 && count === 1 && !anyMod(mods));
      if (plain && typeof t.el.click === 'function') {
        try { t.el.click(); } catch (e) {
          fireMouse(t.win, t.el, 'click', c.x, c.y, { button: 0, buttons: 0, detail: i, mods: mods });
        }
      } else {
        fireMouse(t.win, t.el, 'click', c.x, c.y, { button: 0, buttons: 0, detail: i, mods: mods });
      }
      if (count >= 2 && i === 2) {
        fireMouse(t.win, t.el, 'dblclick', c.x, c.y, { button: 0, buttons: 0, detail: 2, mods: mods });
      }
      if (count > 1 && i < count) await wait(30);
    }
    return button + ' click x' + count + ' ' + id;
  }

  async function doHover(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + id);
    var at = normAt(cmd.at);
    focusEl(t.el, t.win);
    var c = coordsFor(t, at);
    sendEnter(t, c.x, c.y, normMods(cmd.modifiers));
    var dur = Math.max(0, Math.min(5000, parseInt(cmd.duration_ms == null ? 80 : cmd.duration_ms, 10) || 0));
    if (dur) await wait(dur);
    if (cmd.leave) sendLeave(t, normMods(cmd.modifiers));
    return 'hovered ' + id + (dur ? ' ' + dur + 'ms' : '');
  }

  async function doPointer(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    var phase = String(cmd.phase || 'move').toLowerCase();
    if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + id);
    var at = normAt(cmd.at);
    focusEl(t.el, t.win);
    var c = coordsFor(t, at);
    var mods = normMods(cmd.modifiers);
    var btn = buttonCode(cmd.button);
    var mask = buttonMask(btn);
    if (phase === 'move') {
      sendEnter(t, c.x, c.y, mods);
      return 'moved ' + id;
    }
    if (phase === 'down') {
      sendEnter(t, c.x, c.y, mods);
      fireMouse(t.win, t.el, 'pointerdown', c.x, c.y, { button: btn, buttons: mask, detail: 1, mods: mods });
      fireMouse(t.win, t.el, 'mousedown', c.x, c.y, { button: btn, buttons: mask, detail: 1, mods: mods });
      manualDown = { el: t.el, x: c.x, y: c.y, button: btn, ts: Date.now() };
      var hold = Math.max(0, Math.min(5000, parseInt(cmd.hold_ms || 0, 10) || 0));
      if (hold) await wait(hold);
      return 'pointer down ' + id;
    }
    if (phase === 'up') {
      fireMouse(t.win, t.el, 'pointerup', c.x, c.y, { button: btn, buttons: 0, detail: 1, mods: mods });
      fireMouse(t.win, t.el, 'mouseup', c.x, c.y, { button: btn, buttons: 0, detail: 1, mods: mods });
      var same = manualDown && manualDown.el === t.el && manualDown.button === btn;
      manualDown = null;
      if (same && btn === 2) {
        fireMouse(t.win, t.el, 'contextmenu', c.x, c.y, { button: 2, buttons: 0, detail: 1, mods: mods });
      } else if (same && btn === 1) {
        fireMouse(t.win, t.el, 'auxclick', c.x, c.y, { button: 1, buttons: 0, detail: 1, mods: mods });
      } else if (same && btn === 0 && cmd.click !== false) {
        if (!anyMod(mods) && typeof t.el.click === 'function') { try { t.el.click(); } catch (e) { fireMouse(t.win, t.el, 'click', c.x, c.y, { mods: mods }); } }
        else fireMouse(t.win, t.el, 'click', c.x, c.y, { mods: mods });
      }
      return 'pointer up ' + id;
    }
    throw new Error('未知 pointer phase: ' + phase + '（支持 move/down/up）');
  }

  async function doDrag(cmd) {
    var id = String(cmd.target_id || '');
    var s = requireTarget(id);
    if (isDisabled(s.el)) throw new Error('目标处于禁用状态: ' + id);
    var at = normAt(cmd.at);
    focusEl(s.el, s.win);
    var c1 = coordsFor(s, at);
    var x2, y2, dest = s;
    if (cmd.to_target_id) {
      dest = requireTarget(String(cmd.to_target_id));
      if (dest.doc !== s.doc) throw new Error('拖拽起点和终点必须在同一个应用窗口内');
      var d2 = normAt(cmd.to);
      var r2 = dest.el.getBoundingClientRect();
      x2 = r2.left + r2.width * d2[0];
      y2 = r2.top + r2.height * d2[1];
    } else {
      var rel = normAt(cmd.to);
      x2 = c1.r.left + c1.r.width * rel[0];
      y2 = c1.r.top + c1.r.height * rel[1];
    }
    x2 += Number(cmd.dx) || 0;
    y2 += Number(cmd.dy) || 0;
    var steps = Math.max(1, Math.min(60, parseInt(cmd.steps || 8, 10) || 8));
    var dur = Math.max(20, Math.min(5000, parseInt(cmd.duration_ms || 220, 10) || 220));
    var mods = normMods(cmd.modifiers);
    var btn = buttonCode(cmd.button);
    var mask = buttonMask(btn);
    var x1 = c1.x, y1 = c1.y;
    var hit = s.el;
    sendEnter(s, x1, y1, mods);
    fireMouse(s.win, s.el, 'pointerdown', x1, y1, { button: btn, buttons: mask, detail: 1, mods: mods });
    fireMouse(s.win, s.el, 'mousedown', x1, y1, { button: btn, buttons: mask, detail: 1, mods: mods });
    var prev = s.el;
    for (var i = 1; i <= steps; i++) {
      var px = x1 + (x2 - x1) * i / steps;
      var py = y1 + (y2 - y1) * i / steps;
      var cur = null;
      try { cur = s.doc.elementFromPoint(px, py); } catch (e) {}
      if (!cur) cur = dest.el || s.el;
      if (cur !== prev) {
        fireMouse(s.win, prev, 'pointerout', px, py, { button: btn, buttons: mask, mods: mods, relatedTarget: cur });
        fireMouse(s.win, prev, 'mouseout', px, py, { button: btn, buttons: mask, mods: mods, relatedTarget: cur });
        fireMouse(s.win, cur, 'pointerover', px, py, { button: btn, buttons: mask, mods: mods, relatedTarget: prev });
        fireMouse(s.win, cur, 'mouseover', px, py, { button: btn, buttons: mask, mods: mods, relatedTarget: prev });
        prev = cur;
        hit = cur;
      }
      fireMouse(s.win, cur, 'pointermove', px, py, { button: btn, buttons: mask, mods: mods });
      fireMouse(s.win, cur, 'mousemove', px, py, { button: btn, buttons: mask, mods: mods });
      await wait(Math.max(1, Math.round(dur / steps)));
    }
    fireMouse(s.win, hit, 'pointerup', x2, y2, { button: btn, buttons: 0, detail: 1, mods: mods });
    fireMouse(s.win, hit, 'mouseup', x2, y2, { button: btn, buttons: 0, detail: 1, mods: mods });
    if (btn === 2) fireMouse(s.win, hit, 'contextmenu', x2, y2, { button: 2, buttons: 0, mods: mods });
    return 'dragged (' + Math.round(x1) + ',' + Math.round(y1) + ')->(' + Math.round(x2) + ',' + Math.round(y2) + ') on ' + id;
  }

  function scrollInfo(el) {
    return {
      top: Math.round(el.scrollTop || 0), left: Math.round(el.scrollLeft || 0),
      height: Math.round(el.scrollHeight || 0), width: Math.round(el.scrollWidth || 0),
      viewH: Math.round(el.clientHeight || 0), viewW: Math.round(el.clientWidth || 0)
    };
  }

  function findScrollable(t) {
    var doc = t ? t.doc : document;
    var win = t ? t.win : window;
    var node = t ? t.el : null;
    while (node && node !== doc.body && node !== doc.documentElement) {
      try {
        var st = win.getComputedStyle(node);
        var canY = (node.scrollHeight > node.clientHeight + 2) && /(auto|scroll|overlay)/.test(st.overflowY || '');
        var canX = (node.scrollWidth > node.clientWidth + 2) && /(auto|scroll|overlay)/.test(st.overflowX || '');
        if (canY || canX) return { el: node, doc: doc, win: win };
      } catch (e) {}
      node = node.parentElement;
    }
    return { el: doc.scrollingElement || doc.documentElement || doc.body, doc: doc, win: win };
  }

  async function doWheel(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    var sc = findScrollable(t);
    var times = Math.max(1, Math.min(50, parseInt(cmd.times || 1, 10) || 1));
    var dy = (Number(cmd.dy) || 0) * times;
    var dx = (Number(cmd.dx) || 0) * times;
    if (!dy && !dx) throw new Error('wheel 需要 dy 或 dx（非零）');
    var before = scrollInfo(sc.el);
    var canWheel = true;
    try {
      var Ev = sc.win.WheelEvent || sc.win.MouseEvent;
      var ev = new Ev('wheel', { bubbles: true, cancelable: true, view: sc.win, deltaX: dx, deltaY: dy, deltaMode: 0 });
      canWheel = t.el.dispatchEvent(ev);
    } catch (e) {}
    if (canWheel) {
      try {
        sc.el.scrollTop = Math.max(0, Math.min(Math.max(0, sc.el.scrollHeight - sc.el.clientHeight), before.top + dy));
        sc.el.scrollLeft = Math.max(0, Math.min(Math.max(0, sc.el.scrollWidth - sc.el.clientWidth), before.left + dx));
      } catch (e) {}
    }
    return JSON.stringify({ scrolled: canWheel, before: before, after: scrollInfo(sc.el) });
  }

  async function doScrollTo(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    var sc = findScrollable(t);
    var el = sc.el;
    var before = scrollInfo(el);
    var to = String(cmd.to || '').toLowerCase();
    var maxTop = Math.max(0, (el.scrollHeight || 0) - (el.clientHeight || 0));
    var maxLeft = Math.max(0, (el.scrollWidth || 0) - (el.clientWidth || 0));
    if (to === 'top') el.scrollTop = 0;
    else if (to === 'bottom') el.scrollTop = maxTop;
    else if (to === 'left') el.scrollLeft = 0;
    else if (to === 'right') el.scrollLeft = maxLeft;
    else if (!to && cmd.y == null && cmd.x == null) throw new Error('scroll_to 需要 to 或 y/x');
    if (cmd.y != null && isFinite(Number(cmd.y))) el.scrollTop = Math.max(0, Math.min(maxTop, Number(cmd.y)));
    if (cmd.x != null && isFinite(Number(cmd.x))) el.scrollLeft = Math.max(0, Math.min(maxLeft, Number(cmd.x)));
    return JSON.stringify({ before: before, after: scrollInfo(el) });
  }

  function normalizeKeyName(k) {
    k = String(k || '');
    var map = {
      esc: 'Escape', escape: 'Escape', enter: 'Enter', return: 'Enter', tab: 'Tab',
      space: ' ', spacebar: ' ', backspace: 'Backspace', delete: 'Delete', del: 'Delete',
      up: 'ArrowUp', down: 'ArrowDown', left: 'ArrowLeft', right: 'ArrowRight',
      arrowup: 'ArrowUp', arrowdown: 'ArrowDown', arrowleft: 'ArrowLeft', arrowright: 'ArrowRight',
      pageup: 'PageUp', pagedown: 'PageDown', home: 'Home', end: 'End', insert: 'Insert'
    };
    var low = k.toLowerCase();
    if (map[low]) return map[low];
    if (k === 'Space') return ' ';
    return k;
  }

  function keyCodeOf(key) {
    var m = { Enter: 13, Escape: 27, Tab: 9, Backspace: 8, Delete: 46, ArrowUp: 38, ArrowDown: 40,
      ArrowLeft: 37, ArrowRight: 39, PageUp: 33, PageDown: 34, Home: 36, End: 35, ' ': 32 };
    if (m[key] != null) return m[key];
    if (key.length === 1) return key.toUpperCase().charCodeAt(0);
    return 0;
  }

  function focusablesIn(doc) {
    try {
      return Array.prototype.slice.call(doc.querySelectorAll(
        'a[href],button:not([disabled]),input:not([disabled]),textarea:not([disabled]),select:not([disabled]),[tabindex]:not([tabindex="-1"])'
      )).filter(function (el) {
        try {
          var r = el.getBoundingClientRect();
          if (r.width < 3 || r.height < 3) return false;
          if (el.getAttribute('aria-hidden') === 'true') return false;
          var st = doc.defaultView.getComputedStyle(el);
          return st.display !== 'none' && st.visibility !== 'hidden';
        } catch (e) { return false; }
      });
    } catch (e) { return []; }
  }

  async function doKey(cmd) {
    var key = normalizeKeyName(cmd.key || cmd.keys || '');
    var mods = normMods(cmd.modifiers);
    if (!key) throw new Error('key 不能为空');
    // v4.62 修复：plox_ai 总是附带 modifiers 对象（默认全 false），组合键必须始终解析 "ctrl+x" 这类 key 字符串。
    if (key.indexOf('+') > 0) {
      var parts = key.split('+');
      key = normalizeKeyName(parts.pop());
      parts.forEach(function (p) {
        p = p.trim().toLowerCase();
        if (p === 'ctrl' || p === 'control') mods.ctrl = true;
        else if (p === 'shift') mods.shift = true;
        else if (p === 'alt' || p === 'option') mods.alt = true;
        else if (p === 'meta' || p === 'cmd' || p === 'command') mods.meta = true;
      });
    }
    var t = null;
    if (cmd.target_id) t = requireTarget(String(cmd.target_id));
    else if (taskActive()) throw new Error('AI 任务中 key 必须提供 target_id');
    if (t) {
      if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + cmd.target_id);
      focusEl(t.el, t.win);
    } else if (lastFocused && lastFocused.el && lastFocused.doc && lastFocused.doc.body &&
               lastFocused.doc.body.contains(lastFocused.el)) {
      t = { el: lastFocused.el, win: lastFocused.win, doc: lastFocused.doc, winEl: lastFocused.winEl };
    } else throw new Error('找不到按键目标，请提供 target_id');
    if (taskActive() && !isAIScope(t.el, t.winEl)) throw new Error('目标不属于 AI 工作台');
    var count = Math.max(1, Math.min(20, parseInt(cmd.count || 1, 10) || 1));
    var kc = keyCodeOf(key);
    var code = key.length === 1 ? (/[a-z]/i.test(key) ? 'Key' + key.toUpperCase() : (/[0-9]/.test(key) ? 'Digit' + key : '')) : key;
    var el = t.el;
    var lastNotCanceled = true;
    for (var i = 0; i < count; i++) {
      var init = {
        key: (mods.shift && /^[a-z]$/.test(key)) ? key.toUpperCase() : key,
        code: code, keyCode: kc, which: kc,
        bubbles: true, cancelable: true, view: t.win,
        ctrlKey: mods.ctrl, shiftKey: mods.shift, altKey: mods.alt, metaKey: mods.meta,
        repeat: i > 0
      };
      var KEv = t.win.KeyboardEvent || t.win.Event;
      var ev;
      try { ev = new KEv('keydown', init); } catch (e) { ev = new KEv('keydown', { key: key, bubbles: true, cancelable: true }); }
      try { lastNotCanceled = el.dispatchEvent(ev); } catch (e) { lastNotCanceled = true; }
      if (key.length === 1 || key === 'Enter') {
        try { el.dispatchEvent(new KEv('keypress', init)); } catch (e) {}
      }
      try { el.dispatchEvent(new KEv('keyup', init)); } catch (e) {}
      if (i === 0 && lastNotCanceled) {
        var tag = (el.tagName || '').toLowerCase();
        if (key === 'Enter') {
          try {
            if (el.form && typeof el.form.requestSubmit === 'function') el.form.requestSubmit();
            else if (t.doc.activeElement && t.doc.activeElement.form && typeof t.doc.activeElement.form.requestSubmit === 'function') t.doc.activeElement.form.requestSubmit();
          } catch (e) {}
        } else if (key === ' ' && (tag === 'button' || (el.getAttribute && el.getAttribute('role') === 'button'))) {
          try { el.click(); } catch (e) {}
        } else if (key === 'Tab') {
          try {
            var list = focusablesIn(t.doc);
            var idx = list.indexOf(el);
            if (idx >= 0) {
              var nidx = (idx + (mods.shift ? -1 : 1) + list.length) % list.length;
              if (list[nidx] && typeof list[nidx].focus === 'function') list[nidx].focus();
            }
          } catch (e) {}
        }
      }
      if (lastNotCanceled) {
        var tag2 = (el.tagName || '').toLowerCase();
        var itype = tag2 === 'input' ? String(el.type || 'text').toLowerCase() : '';
        var kl = String(key || '').toLowerCase();
        var isText = (tag2 === 'textarea') ||
          (tag2 === 'input' && !/^(checkbox|radio|button|submit|reset|file|range|color|image|hidden)$/i.test(itype)) ||
          !!el.isContentEditable;
        if (tag2 === 'input' && itype === 'range') {
          var rmin = parseFloat(el.min || '0'); if (!isFinite(rmin)) rmin = 0;
          var rmax = parseFloat(el.max || '100'); if (!isFinite(rmax)) rmax = 100;
          var rstep = parseFloat(el.step || '1'); if (!isFinite(rstep) || rstep <= 0) rstep = 1;
          var rv = parseFloat(el.value || String(rmin)); if (!isFinite(rv)) rv = rmin;
          var nv = rv;
          if (key === 'ArrowRight' || key === 'ArrowUp') nv = rv + rstep;
          else if (key === 'ArrowLeft' || key === 'ArrowDown') nv = rv - rstep;
          else if (key === 'Home') nv = rmin;
          else if (key === 'End') nv = rmax;
          else if (key === 'PageUp') nv = rv + rstep * 10;
          else if (key === 'PageDown') nv = rv - rstep * 10;
          if (nv !== rv) {
            nv = Math.max(rmin, Math.min(rmax, nv));
            el.value = String(nv);
            try { el.dispatchEvent(new t.win.Event('input', { bubbles: true })); } catch (e) {}
            try { el.dispatchEvent(new t.win.Event('change', { bubbles: true })); } catch (e) {}
          }
        } else if (isText) {
          var editing = false;
          if (mods.ctrl || mods.meta) {
            if (kl === 'a' && typeof el.select === 'function' && typeof el.value === 'string') {
              try { el.select(); editing = true; } catch (e) {}
            }
          } else if (typeof el.value === 'string' && !el.isContentEditable) {
            var vs = el.selectionStart, ve = el.selectionEnd;
            if (vs == null || vs < 0) { vs = el.value.length; ve = vs; }
            var changed = false;
            if (key === 'Backspace' || key === 'Delete') {
              if (vs === ve) {
                if (key === 'Backspace' && vs > 0) vs--;
                else if (key === 'Delete' && ve < el.value.length) ve++;
              }
              el.value = el.value.slice(0, vs) + el.value.slice(ve);
              try { if (typeof el.setSelectionRange === 'function') el.setSelectionRange(vs, vs); } catch (e) {}
              changed = true;
            } else if (key === 'ArrowLeft' || key === 'ArrowRight' || key === 'Home' || key === 'End') {
              var np = vs;
              if (key === 'ArrowLeft') np = Math.max(0, vs - 1);
              else if (key === 'ArrowRight') np = Math.min(el.value.length, ve + 1);
              else if (key === 'Home') np = 0;
              else if (key === 'End') np = el.value.length;
              try { if (typeof el.setSelectionRange === 'function') el.setSelectionRange(np, np); } catch (e) {}
            } else if (key.length === 1 && !mods.ctrl && !mods.meta && !mods.alt) {
              el.value = el.value.slice(0, vs) + key + el.value.slice(ve);
              try { if (typeof el.setSelectionRange === 'function') el.setSelectionRange(vs + key.length, vs + key.length); } catch (e) {}
              changed = true;
            }
            if (changed) {
              editing = true;
              try { el.dispatchEvent(new t.win.Event('input', { bubbles: true })); } catch (e) {}
            }
          } else if (el.isContentEditable && (key === 'Backspace' || key === 'Delete')) {
            try { t.doc.execCommand(key === 'Backspace' ? 'delete' : 'forwardDelete'); } catch (e) {}
          }
        }
      }
      if (count > 1) await wait(20);
    }
    var modNames = [];
    if (mods.ctrl) modNames.push('ctrl');
    if (mods.shift) modNames.push('shift');
    if (mods.alt) modNames.push('alt');
    if (mods.meta) modNames.push('meta');
    return 'pressed ' + (modNames.length ? modNames.join('+') + '+' : '') + key + ' on ' + (cmd.target_id || 'focused');
  }

  function doFocus(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + id);
    focusEl(t.el, t.win);
    if (cmd.select) {
      try { if (typeof t.el.select === 'function') t.el.select(); else if (t.doc.getSelection) { var range = t.doc.createRange(); range.selectNodeContents(t.el); var sel = t.doc.getSelection(); sel.removeAllRanges(); sel.addRange(range); } } catch (e) {}
    }
    return 'focused ' + id;
  }

  async function doSetChecked(cmd) {
    var id = String(cmd.target_id || '');
    var t = requireTarget(id);
    if (isDisabled(t.el)) throw new Error('目标处于禁用状态: ' + id);
    var desired = !!cmd.checked;
    var tag = (t.el.tagName || '').toLowerCase();
    var role = roleOf(t.el, tag);
    if (tag !== 'input' || !/^(checkbox|radio)$/i.test(t.el.type || '')) {
      if (role !== 'checkbox' && role !== 'radio' && role !== 'switch') throw new Error('目标不是可勾选控件: ' + id);
    }
    if (role === 'radio' && !desired) throw new Error('单选框不能直接取消勾选，请改选同组其他选项');
    var cur = (typeof t.el.checked === 'boolean') ? !!t.el.checked :
      (t.el.getAttribute && t.el.getAttribute('aria-checked') === 'true');
    if (!cur && role === 'switch' && t.el.classList && t.el.classList.contains('hs-switch')) cur = t.el.classList.contains('on');
    if (cur === desired) return 'already ' + (desired ? 'checked' : 'unchecked') + ' ' + id;
    var at = normAt(cmd.at);
    focusEl(t.el, t.win);
    var c = coordsFor(t, at);
    sendEnter(t, c.x, c.y, normMods());
    fireMouse(t.win, t.el, 'pointerdown', c.x, c.y, { buttons: 1 });
    fireMouse(t.win, t.el, 'mousedown', c.x, c.y, { buttons: 1 });
    fireMouse(t.win, t.el, 'pointerup', c.x, c.y, {});
    fireMouse(t.win, t.el, 'mouseup', c.x, c.y, {});
    try { t.el.click(); } catch (e) { fireMouse(t.win, t.el, 'click', c.x, c.y, {}); }
    return 'set ' + (desired ? 'checked' : 'unchecked') + ' ' + id;
  }

  function setValue(el, win, value, selectBy) {
    var tag = (el.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea') {
      var type = String(el.type || '').toLowerCase();
      if (tag === 'input' && (type === 'checkbox' || type === 'radio')) {
        el.checked = !!value && value !== 'false' && value !== '0';
        el.dispatchEvent(new win.Event('input', { bubbles: true }));
        el.dispatchEvent(new win.Event('change', { bubbles: true }));
        return;
      }
      var proto = tag === 'textarea' ? win.HTMLTextAreaElement.prototype : win.HTMLInputElement.prototype;
      var desc = Object.getOwnPropertyDescriptor(proto, 'value');
      var sv = String(value == null ? '' : value);
      try { if (desc && desc.set) desc.set.call(el, sv); else el.value = sv; } catch (e) { el.value = sv; }
      el.dispatchEvent(new win.Event('input', { bubbles: true }));
      el.dispatchEvent(new win.Event('change', { bubbles: true }));
    } else if (el.isContentEditable) {
      el.textContent = value;
      el.dispatchEvent(new win.Event('input', { bubbles: true }));
    } else if (tag === 'select') {
      var idx = -1;
      var opts = el.options || [];
      var raw = String(value == null ? '' : value);
      var by = String(selectBy || 'value').toLowerCase();
      if (by === 'index') idx = parseInt(raw, 10);
      else if (by === 'label') {
        for (var i = 0; i < opts.length; i++) if (txt(opts[i].textContent, 120) === raw || String(opts[i].textContent || '').trim() === raw) { idx = i; break; }
        if (idx < 0) for (var j = 0; j < opts.length; j++) if (String(opts[j].textContent || '').indexOf(raw) >= 0) { idx = j; break; }
      } else {
        for (var k = 0; k < opts.length; k++) if (String(opts[k].value) === raw) { idx = k; break; }
        if (idx < 0 && /^\d+$/.test(raw)) idx = parseInt(raw, 10);
        if (idx < 0) for (var q = 0; q < opts.length; q++) if (String(opts[q].textContent || '').trim() === raw) { idx = q; break; }
      }
      if (!isFinite(idx) || idx < 0 || idx >= opts.length) throw new Error('下拉选项不存在: ' + raw);
      el.selectedIndex = idx;
      el.dispatchEvent(new win.Event('input', { bubbles: true }));
      el.dispatchEvent(new win.Event('change', { bubbles: true }));
    } else {
      throw new Error('目标不是可输入控件');
    }
  }

  function doType(cmd, append) {
    var target = null;
    if (cmd.target_id) target = requireTarget(String(cmd.target_id));
    else if (!taskActive() && lastFocused && lastFocused.el && lastFocused.doc && lastFocused.doc.body &&
             lastFocused.doc.body.contains(lastFocused.el)) {
      target = { el: lastFocused.el, win: lastFocused.win, doc: lastFocused.doc, winEl: lastFocused.winEl };
    }
    if (!target) throw new Error('找不到输入目标，请提供 target_id');
    if (taskActive() && !isAIScope(target.el, target.winEl)) throw new Error('目标不属于 AI 工作台');
    if (isDisabled(target.el)) throw new Error('目标处于禁用状态: ' + cmd.target_id);
    focusEl(target.el, target.win);
    var tag = (target.el.tagName || '').toLowerCase();
    var text = String(cmd.text || '');
    if (append) {
      if (tag === 'input' || tag === 'textarea') text = String(target.el.value || '') + text;
      else if (target.el.isContentEditable) text = String(target.el.innerText || '') + text;
    }
    setValue(target.el, target.win, text, cmd.select_by);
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
    if (tag === 'select') {
      var opt = target.el.options && target.el.options[target.el.selectedIndex];
      return 'selected ' + (opt ? txt(opt.textContent, 60) : '') + ' (' + target.el.value + ')';
    }
    return 'typed ' + text.length + ' chars';
  }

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
    var iframe = await waitAppReady(app, 12000);
    if (!iframe) throw new Error('AI 工作台应用未打开或尚未就绪: ' + app + '（先 open_app）');
    var res;
    try {
      res = await iframe.contentWindow.ploxAIAppCmd(String(c.action || ''), c.args || {});
    } catch (e) {
      throw new Error('应用 ' + app + ' 执行失败：' + (e && e.message ? e.message : e));
    }
    if (res && res.ok === false) throw new Error(res.error || '应用动作失败');
    return res ? JSON.stringify(res).slice(0, 600) : 'ok';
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
      if (!known) {
        try { known = typeof findApp === 'function' && !!findApp(id); } catch (e) {}
      }
      if (!known) {
        try { known = !!(window.ploxAIAllowedApps && window.ploxAIAllowedApps().indexOf(id) >= 0); } catch (e) {}
      }
      if (!known) throw new Error('应用不存在: ' + id);
      if (c.ws === 'ai' || aiTask) {
        if (window.ploxAISyncTask) { try { await window.ploxAISyncTask(); } catch (e) {} }
        if (!taskActive()) throw new Error('AI 工作台未启动：当前没有进行中的 AI 任务');
        var opts = { ws: 'ai', background: true };
        if (c.arg) opts.arg = String(c.arg);
        // v4.57：先回传 open_app 确认，再异步创建窗口。首次创建嵌入 iframe 时 WebKit 需解析/布局整页，
        // 在低配/无硬件加速环境可能占用主线程数秒；若先同步 openApp 再 reportResult，会错过服务端确认超时。
        try {
          if (window.ploxAIAllowedApps) {
            var allowedApps = window.ploxAIAllowedApps();
            if (allowedApps && allowedApps.indexOf(id) < 0) throw new Error('AI 工作台精简桌面不允许打开：' + id);
          }
        } catch (e) { if (e && /不允许打开/.test(String(e.message || e))) throw e; }
        setTimeout(function () {
          try { window.openApp(id, opts); } catch (e) { /* 异步失败由后续 app_cmd 就绪等待报告 */ }
        }, 20);
        return 'opened ai app ' + id;
      }
      // v4.59：非 AI 工作台也支持 open_app 的 arg（如文件管理器直接进入指定目录，便于深链与自动化验证）
      window.openApp(id, c.arg ? { arg: String(c.arg) } : undefined);
      return 'opened app ' + id;
    }
    if (c.cmd === 'click') return await doClick(c);
    if (c.cmd === 'hover') return await doHover(c);
    if (c.cmd === 'pointer') return await doPointer(c);
    if (c.cmd === 'drag') return await doDrag(c);
    if (c.cmd === 'wheel') return await doWheel(c);
    if (c.cmd === 'scroll_to') return await doScrollTo(c);
    if (c.cmd === 'key') return await doKey(c);
    if (c.cmd === 'focus') return doFocus(c);
    if (c.cmd === 'set_checked') return await doSetChecked(c);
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
    try {
      if (typeof MutationObserver !== 'undefined' && document.body) {
        new MutationObserver(queueReportAfterMutation).observe(document.body, { childList: true, subtree: true });
      }
    } catch (e) {}
    scheduleReport(500);
    setInterval(function () { if (!document.hidden) scheduleReport(0); }, 1800);
    fetch('/api/ai/bridge').then(function (r) { return r.json(); }).then(function (s) {
      if (s && typeof s.seq === 'number' && s.seq > aiSince) aiSince = s.seq;
      readyToPoll = true;
    }, function () { readyToPoll = true; });
    setInterval(pollCmds, 150);
    window.addEventListener('resize', function () { lastUiSig = ''; scheduleReport(300); });
    window.addEventListener('load', function () { lastUiSig = ''; scheduleReport(300); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();