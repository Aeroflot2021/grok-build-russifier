/* Grok Build Russian UI — DOM translator.
   Installed by "Grok Build на русском". Reversible: remove the script tags. */
(function () {
  'use strict';
  var RAW = window.__CURSOR_RU_MAP__ || {};
  var MAP = Object.create(null);
  for (var k in RAW) {
    if (Object.prototype.hasOwnProperty.call(RAW, k)) {
      var nk = norm(k);
      if (nk && RAW[k]) MAP[nk] = RAW[k];
    }
  }
  function norm(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function lookup(s) {
    var n = norm(s);
    if (!n) return null;
    var r = MAP[n];
    return (r && r !== n) ? r : null;
  }

  var TEXT_SKIP = [
    'script', 'style', 'noscript', 'textarea', 'input', 'code', 'pre',
    '.monaco-editor', '.view-lines', '.ui-markdown', '[contenteditable="true"]',
    '[data-cursor-ru-skip]'
  ].join(',');
  var ATTR_SKIP = '.monaco-editor, [data-cursor-ru-skip]';
  var ATTRS = ['placeholder', 'title', 'aria-label', 'alt', 'data-tooltip'];

  var applying = false;
  var timer = null;
  var seenRoot = null;

  function skippedText(el) {
    try { return !!(el.closest && el.closest(TEXT_SKIP)); } catch (e) { return false; }
  }
  function skippedAttr(el) {
    try { return !!(el.closest && el.closest(ATTR_SKIP)); } catch (e) { return false; }
  }

  function setText(el, ru) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false);
    var first = null, node;
    while ((node = walker.nextNode())) {
      if (!node.nodeValue || !node.nodeValue.trim()) continue;
      if (!first) {
        var raw = node.nodeValue;
        var lead = raw.match(/^\s*/)[0];
        var trail = raw.match(/\s*$/)[0];
        node.nodeValue = lead + ru + trail;
        first = node;
      } else {
        node.nodeValue = '';
      }
    }
  }

  function translateTextNode(node) {
    if (!node || node.nodeType !== 3) return;
    var raw = node.nodeValue;
    if (!raw || !raw.trim()) return;
    var parent = node.parentElement;
    if (!parent || skippedText(parent)) return;
    var ru = lookup(raw);
    if (!ru) {
      var n = norm(raw);
      var more = n.match(/^Show (\d+) More$/i);
      if (more) ru = 'Показать ещё ' + more[1];
      else if (/^Show More$/i.test(n)) ru = 'Показать ещё';
      else if (/^Show Less$/i.test(n)) ru = 'Свернуть';
    }
    if (!ru) return;
    var lead = raw.match(/^\s*/)[0], trail = raw.match(/\s*$/)[0];
    node.nodeValue = lead + ru + trail;
  }

  function translateAttrs(el) {
    if (!el || el.nodeType !== 1 || skippedAttr(el)) return;
    for (var i = 0; i < ATTRS.length; i++) {
      var name = ATTRS[i];
      var val = el.getAttribute(name);
      if (!val) continue;
      var ru = lookup(val);
      if (!ru) {
        // "New Chat (Ctrl+N)" / "New Chat — Ctrl+N"
        var m = val.match(/^(.+?)(\s*[\(\u2014\u2013-]\s*(?:Ctrl|Cmd|Shift|Alt|F\d|Esc|Enter|Tab).*)$/);
        if (m) {
          var base = lookup(m[1]);
          if (base) ru = base + m[2];
        }
      }
      if (!ru) {
        // "rock, select project" / "This PC, select environment"
        var sel = val.match(/^(.+), select (project|environment)$/i);
        if (sel) ru = sel[1] + ', выбрать ' + (sel[2].toLowerCase() === 'project' ? 'проект' : 'окружение');
      }
      if (!ru) {
        // "Skip step 2 of 3"
        var step = val.match(/^Skip step (\d+) of (\d+)$/i);
        if (step) ru = 'Пропустить шаг ' + step[1] + ' из ' + step[2];
      }
      if (!ru) {
        // "academy-guide options"
        var opt = val.match(/^(.+) options$/i);
        if (opt) ru = 'Параметры: ' + opt[1];
      }
      if (ru && ru !== val) {
        try { el.setAttribute(name, ru); } catch (e) {}
      }
    }
  }

  function translateFormAttrs(root) {
    var list = root.querySelectorAll('input[placeholder], input[aria-label], textarea[placeholder]');
    for (var i = 0; i < list.length; i++) translateAttrs(list[i]);
  }

  function installStyles() {
    if (document.querySelector('style[data-cursor-ru="style"]')) return;
    var style = document.createElement('style');
    style.setAttribute('data-cursor-ru', 'style');
    style.textContent =
      '[data-placeholder="Plan, Build, / for skills, @ for context"]::before{' +
      'content:"План, Сборка, / — навыки, @ — контекст" !important;}';
    (document.head || document.documentElement).appendChild(style);
  }

  function hasMatchingChild(el) {
    var children = el.children;
    for (var i = 0; i < children.length; i++) {
      var c = children[i];
      if (c.nodeType === 1 && lookup(c.textContent)) return true;
    }
    return false;
  }

  function translateElement(el) {
    if (!el || el.nodeType !== 1) return;
    // Never touch live form/editor nodes: ProseMirror and React inputs react to
    // attribute mutations synchronously and can re-render in a loop.
    if (el.matches && el.matches('input, textarea, [contenteditable="true"]')) return;
    translateAttrs(el);
    if (skippedText(el)) return;
    // Avoid O(n^2) textContent walks over huge containers (long chat/skill
    // lists). Full phrases live in small label/menu elements; leaf text nodes
    // are handled separately below.
    if (el.children.length > 16) return;
    var full = norm(el.textContent || '');
    if (!full || full.length > 500) return;
    var ru = lookup(full);
    if (ru && ru !== full) {
      setText(el, ru);
      return;
    }
    // Leaf nodes not covered by a full-phrase element.
    var kids = el.childNodes;
    for (var i = 0; i < kids.length; i++) {
      var n = kids[i];
      if (n.nodeType === 3) translateTextNode(n);
    }
  }

  function translateAll(root) {
    root = root || document.body;
    if (!root) return;
    applying = true;
    try {
      if (root.nodeType === 1) translateElement(root);
      var all = root.querySelectorAll('*');
      for (var i = 0; i < all.length; i++) translateElement(all[i]);
      translateFormAttrs(root);
      // body text nodes directly under body/short wrappers
      var tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
      var n;
      while ((n = tw.nextNode())) translateTextNode(n);
      var t = document.title;
      if (t === 'Grok Build Agents') document.title = 'Grok Build — Агенты';
    } finally {
      applying = false;
    }
  }

  function schedule(root) {
    if (applying) return;
    if (root && root !== document.body) seenRoot = root;
    if (timer) return;
    timer = setTimeout(function () {
      timer = null;
      translateAll(seenRoot && seenRoot.isConnected ? seenRoot : document.body);
      seenRoot = null;
    }, 80);
  }

  function start() {
    installStyles();
    translateAll(document.body);
    var obs = new MutationObserver(function (muts) {
      if (applying) return;
      for (var i = 0; i < muts.length; i++) {
        var m = muts[i];
        if (m.type === 'characterData') {
          translateTextNode(m.target);
        } else if (m.addedNodes && m.addedNodes.length) {
          for (var j = 0; j < m.addedNodes.length; j++) {
            var a = m.addedNodes[j];
            if (a.nodeType === 1) {
              translateAll(a);
              var els = a.querySelectorAll ? a.querySelectorAll('*') : [];
              // translateAll already covers descendants; nothing else needed
            } else if (a.nodeType === 3) {
              translateTextNode(a);
            }
          }
        }
      }
      schedule(document.body);
    });
    obs.observe(document.documentElement, {
      childList: true, subtree: true, characterData: true
    });
    // Late React renders / remote content.
    setTimeout(function () { translateAll(document.body); }, 300);
    setTimeout(function () { translateAll(document.body); }, 1200);
    setTimeout(function () { translateAll(document.body); }, 3000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
