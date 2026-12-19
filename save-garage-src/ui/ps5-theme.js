// Josiah Modz custom build: always the white and blue PS5 theme; nothing goes to the original servers.
(function () {
  'use strict';
  var root = document.documentElement;
  function lockTheme() {
    if (root.getAttribute('data-theme') !== 'light') root.setAttribute('data-theme', 'light');
    if (root.hasAttribute('data-palette')) root.removeAttribute('data-palette');
  }
  lockTheme();
  try { localStorage.setItem('save-garage-theme', 'light'); } catch (e) {}
  new MutationObserver(lockTheme).observe(root, {attributes: true, attributeFilter: ['data-theme', 'data-palette']});

  // Original Save Garage, GarlicSaves, Discord, Velocity and GitHub services are off.
  var BLOCK = ['savegarage.dev', 'garlicsaves.com', 'api.vty.dev', 'discord.com', 'discord.gg', 'discordapp.com', 'api.github.com'];
  function hostOf(u) { try { return new URL(String(u), location.href).hostname.toLowerCase(); } catch (e) { return ''; } }
  function blocked(u) {
    var h = hostOf(u);
    return !!h && BLOCK.some(function (d) { return h === d || h.slice(-(d.length + 1)) === '.' + d; });
  }
  if (window.fetch) {
    var realFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      var u = typeof input === 'string' ? input : (input && input.url) || '';
      if (blocked(u)) return Promise.reject(new TypeError('This custom build does not contact the original servers.'));
      return realFetch(input, init);
    };
  }
  if (window.XMLHttpRequest) {
    var realOpen = XMLHttpRequest.prototype.open, realSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url) { this.__sgBlocked = blocked(url); return realOpen.apply(this, arguments); };
    XMLHttpRequest.prototype.send = function () { if (this.__sgBlocked) { this.__sgBlocked = false; return; } return realSend.apply(this, arguments); };
  }
  if (navigator.sendBeacon) {
    var realBeacon = navigator.sendBeacon.bind(navigator);
    navigator.sendBeacon = function (url, data) { return blocked(url) ? false : realBeacon(url, data); };
  }

  // Remove premium, donation and Discord controls from every view as it is drawn.
  var BAD = ['#discord-pill', '[data-sg-discord]', '.vip-link', '.support-link', '[data-act="vip"]', '[data-act="support"]',
    '[data-view="discord"]', 'a[href*="discord.gg"]', 'a[href*="discord.com"]', 'a[href*="savegarage.dev"]', 'a[href*="garlicsaves.com"]'].join(',');
  function clean() {
    try {
      document.querySelectorAll(BAD).forEach(function (el) { el.remove(); });
      document.querySelectorAll('.faq-item, details, li').forEach(function (el) {
        var t = (el.textContent || '').toLowerCase();
        if (t.indexOf('get vip') >= 0 || t.indexOf('custom role') >= 0 || t.indexOf('support save garage') >= 0) {
          if (t.length < 2500) el.remove();
        }
      });
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', clean); else clean();
  new MutationObserver(function () { if (!clean._q) clean._q = requestAnimationFrame(function () { clean._q = null; clean(); }); })
    .observe(document.documentElement, {childList: true, subtree: true});

  function leaveDiscord() {
    if (/discord/i.test(location.hash || '')) history.replaceState(null, '', location.pathname + location.search);
    var m = document.getElementById('main');
    if (m && /Join the Save Garage Discord/i.test(m.textContent || '')) { var pill = document.querySelector('.mast-pill'); if (pill) pill.click(); }
  }
  window.addEventListener('hashchange', leaveDiscord);
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-view="discord"], [data-act="vip"], [data-act="support"]') : null;
    if (t) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
  document.addEventListener('DOMContentLoaded', leaveDiscord);
})();
