(function () {
  var BADGE_ID = 'ml-last-updated-badge';

  function injectBadge(label) {
    if (document.getElementById(BADGE_ID)) return;

    var style = document.createElement('style');
    style.textContent = [
      '#' + BADGE_ID + '{',
        'position:fixed;bottom:18px;right:20px;',
        'display:flex;align-items:center;gap:6px;',
        'background:rgba(15,23,42,0.82);',
        'border:1px solid rgba(99,102,241,0.35);',
        'color:#94a3b8;',
        'font-size:11.5px;font-family:Inter,ui-sans-serif,system-ui,sans-serif;',
        'padding:5px 12px 5px 10px;border-radius:9999px;',
        'z-index:8888;',
        'backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);',
        'box-shadow:0 2px 12px rgba(0,0,0,.35);',
        'pointer-events:none;user-select:none;',
        'animation:ml-lu-fade-in .4s ease;',
      '}',
      '@keyframes ml-lu-fade-in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}',
      '#' + BADGE_ID + ' .ml-lu-dot{',
        'width:6px;height:6px;border-radius:50%;',
        'background:#4ade80;flex-shrink:0;',
        'box-shadow:0 0 6px #4ade80;',
      '}',
      '#' + BADGE_ID + ' .ml-lu-label{color:#64748b;font-weight:500;margin-right:1px}',
      '#' + BADGE_ID + ' .ml-lu-value{color:#cbd5e1;font-weight:600}',
    ].join('');
    document.head.appendChild(style);

    var badge = document.createElement('div');
    badge.id = BADGE_ID;
    badge.innerHTML =
      '<span class="ml-lu-dot" title="Data is current"></span>' +
      '<span class="ml-lu-label">Last update</span>' +
      '<span class="ml-lu-value">' + label + '</span>';
    document.body.appendChild(badge);
  }

  function load() {
    fetch('./data/last_updated.json?_=' + Date.now())
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data && data.updated) injectBadge(data.updated);
      })
      .catch(function () { /* silently ignore if file missing */ });
  }

  // Wait for React to mount, same pattern as whats-new.js
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { setTimeout(load, 1000); });
  } else {
    setTimeout(load, 1000);
  }
})();
