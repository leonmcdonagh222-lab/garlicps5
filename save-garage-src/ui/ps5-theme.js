// JOSIAH SAVE EDITOR custom build: white and blue PS5 theme, no premium or Discord controls,
// and nothing goes to the original servers.
(function () {
  'use strict';
  var root = document.documentElement;
  function lockTitle() { if (document.title !== 'JOSIAH SAVE EDITOR') document.title = 'JOSIAH SAVE EDITOR'; }
  function lockTheme() {
    if (root.getAttribute('data-theme') !== 'light') root.setAttribute('data-theme', 'light');
    if (root.hasAttribute('data-palette')) root.removeAttribute('data-palette');
  }
  lockTheme();
  lockTitle();
  try { localStorage.setItem('save-garage-theme', 'light'); } catch (e) {}
  new MutationObserver(lockTheme).observe(root, {attributes: true, attributeFilter: ['data-theme', 'data-palette']});

  // Nothing in the page may contact any server except this app's own local server.
  var OWN = (location.hostname || '').toLowerCase();
  function localHost(h) {
    return !h || h === OWN || h === '127.0.0.1' || h === 'localhost' || h === '::1' || h === '[::1]';
  }
  function hostOf(u) {
    try {
      var x = new URL(String(u), location.href);
      if (x.protocol === 'blob:' || x.protocol === 'data:' || x.protocol === 'about:') return '';
      return x.hostname.toLowerCase();
    } catch (e) { return ''; }
  }
  function blocked(u) {
    var h = hostOf(u);
    return !!h && !localHost(h);
  }
  if (window.fetch) {
    var realFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      var u = typeof input === 'string' ? input : (input && input.url) || '';
      if (blocked(u)) return Promise.reject(new TypeError('This custom build does not contact other servers.'));
      return realFetch(input, init);
    };
  }
  if (window.XMLHttpRequest) {
    var realOpen = XMLHttpRequest.prototype.open;
    var realSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url) {
      this.__sgBlocked = blocked(url);
      return realOpen.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function () {
      if (this.__sgBlocked) { this.__sgBlocked = false; return; }
      return realSend.apply(this, arguments);
    };
  }
  if (navigator.sendBeacon) {
    var realBeacon = navigator.sendBeacon.bind(navigator);
    navigator.sendBeacon = function (url, data) { return blocked(url) ? false : realBeacon(url, data); };
  }
  if (window.WebSocket) {
    var RealWS = window.WebSocket;
    window.WebSocket = new Proxy(RealWS, {construct: function (T, args) {
      if (blocked(args[0])) throw new Error('This custom build does not contact other servers.');
      return new T(args[0], args[1]);
    }});
  }
  if (window.EventSource) {
    var RealES = window.EventSource;
    window.EventSource = new Proxy(RealES, {construct: function (T, args) {
      if (blocked(args[0])) throw new Error('This custom build does not contact other servers.');
      return new T(args[0], args[1]);
    }});
  }

  // Original Save Garage, GarlicSaves, GitHub, Discord and shop links are never left on screen.
  var BAD_HOSTS = ['savegarage.dev', 'garlicsaves.com', 'api.vty.dev', 'vty.dev', 'discord.com', 'discord.gg',
    'discordapp.com', 'github.com', 'api.github.com', 'raw.githubusercontent.com', 'ko-fi.com', 'patreon.com'];
  function badLink(a) {
    var h = hostOf(a.href || a.getAttribute('href') || '');
    return !!h && BAD_HOSTS.some(function (d) { return h === d || h.slice(-(d.length + 1)) === '.' + d; });
  }
  function drop(el) { if (el && el.parentNode) el.remove(); }
  function byText(sel, re) {
    document.querySelectorAll(sel).forEach(function (el) {
      if (re.test((el.textContent || '').trim())) drop(el);
    });
  }
  var BAD_SEL = [
    '#discord-pill', '#support-pill', '#vip-pill', '#update-pill', '#update', '#discord', '.gs-live', '.nav-workers',
    '[data-sg-discord]', '.vip-link', '.support-link', '[data-act="vip"]', '[data-act="support"]',
    '[data-act="update-open"]', '[data-act="update-check"]', '[data-act="update-auto"]',
    '[data-act="support-open"]', '[data-act="support-dismiss"]', '[data-act="support-nudge-dismiss"]',
    '[data-view="discord"]', '[data-view="support"]', '.gs-priority', '.guide-link', '.st3-guide', '.mast-art'
  ].join(',');
  function fixText() {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    var n;
    while ((n = w.nextNode())) {
      var t = n.nodeValue, o = t;
      if (!t || !/Discord|Priority key|savegarage\.dev|official releases|Save Garage|GarlicSaves|workers? online|Josiah Saves right now|Update automatically|Check for updates/i.test(t)) continue;
      t = t.replace(/Have a Priority key\?[^]*?all it takes\.?/gi, '');
      t = t.replace(/send them to us on Discord or GitHub/gi, 'send them to the developer');
      t = t.replace(/on Discord or GitHub/gi, 'to the developer');
      t = t.replace(/Discord or GitHub/gi, 'the developer');
      t = t.replace(/on the Save Garage Discord/gi, 'in this build');
      t = t.replace(/join (the )?save garage discord/gi, 'community');
      if (/savegarage\.dev/i.test(t)) t = t.replace(/savegarage\.dev/gi, 'this custom build');
      t = t.replace(/Josiah Saves right now:\s*/gi, '');
      t = t.replace(/Josiah Saves has no workers online right now\.?/gi, 'This console step needs a PS5 worker.');
      t = t.replace(/Josiah Saves has no workers online\.?/gi, 'This console step needs a PS5 worker.');
      t = t.replace(/no workers online/gi, 'local tools ready');
      if (n.parentNode && !(n.parentNode.closest && n.parentNode.closest('.legal'))) {
        t = t.replace(/\bSave Garage\b/g, 'JOSIAH SAVE EDITOR');
        t = t.replace(/\bGarlicSaves\b/g, 'Josiah Saves');
      }
      if (t !== o) n.nodeValue = t;
    }
  }
  function hideServiceOptions() {
    // Hide sign-in advanced options for original online services that are off in this build.
    byText('label', /Save Garage pool|use .*pool|backup service|waiting line/i);
    byText('summary, button, a', /^(Support|Support the project|Get VIP|Join Discord|Check for updates|Update automatically|Restart now|What’s new)$/i);
    byText('p, .note, .callout, details', /Priority key|Priority comes with|Josiah Saves Priority|Save Garage pool|backup service|Check for updates|Update automatically/i);
    document.querySelectorAll('.mast-side a[href], .foot a[href]').forEach(function (a) {
      var h = hostOf(a.getAttribute('href') || '');
      if (h && BAD_HOSTS.some(function (d) { return h === d || h.slice(-(d.length + 1)) === '.' + d; })) drop(a);
    });
  }
  function clean() {
    try {
      document.querySelectorAll(BAD_SEL).forEach(drop);
      document.querySelectorAll('a[href]').forEach(function (a) {
        if (badLink(a)) {
          var label = (a.textContent || '').trim();
          if (/source|release|github|discord|savegarage|vip|support|tip|donat|update|download/i.test(label + ' ' + (a.className || ''))) {
            drop(a);
          } else {
            a.removeAttribute('href');
            a.style.pointerEvents = 'none';
          }
        }
      });
      hideServiceOptions();
      fixText();
      var brandImg = document.querySelector('.brand img');
      if (brandImg) {
        if (!/\/pfp\.svg(\?|$)/.test(brandImg.getAttribute('src') || '')) brandImg.setAttribute('src', 'art/pfp.svg');
        brandImg.setAttribute('alt', 'JOSIAH SAVE EDITOR');
        brandImg.style.width = '44px'; brandImg.style.height = '44px';
      }
      var sub = document.querySelector('.brand-sub');
      if (sub) sub.textContent = 'JOSIAH SAVE EDITOR';
      var legal = document.querySelector('.legal');
      if (legal && /NotHGM/.test(legal.textContent || '')) legal.innerHTML = 'Save Garage is by NotHGM and contributors, GPL-3.0. JOSIAH SAVE EDITOR custom build.';
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', clean);
  else clean();
  new MutationObserver(function () { if (!clean._q) clean._q = requestAnimationFrame(function () { clean._q = null; clean(); }); })
    .observe(document.documentElement, {childList: true, subtree: true});

  // Never follow a link to an original server, even from a click on something drawn late.
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (a && badLink(a)) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
})();
