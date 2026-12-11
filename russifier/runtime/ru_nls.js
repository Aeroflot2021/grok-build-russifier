/* Grok Build Russian UI — NLS bridge.
   Installed by "Grok Build на русском". Reversible: remove the script tags. */
(function () {
  'use strict';
  var RU = window.__CURSOR_RU_NLS__ || [];
  var current = [];
  function localize(arr) {
    if (!Array.isArray(arr)) return arr;
    var out = new Array(arr.length);
    for (var i = 0; i < arr.length; i++) {
      var ru = RU[i];
      out[i] = (typeof ru === 'string' && ru) ? ru : arr[i];
    }
    return out;
  }
  try {
    Object.defineProperty(window, '_VSCODE_NLS_MESSAGES', {
      configurable: true,
      enumerable: true,
      get: function () { return current; },
      set: function (v) { current = localize(v); }
    });
  } catch (e) {
    window._VSCODE_NLS_MESSAGES = localize(window._VSCODE_NLS_MESSAGES);
  }
})();
