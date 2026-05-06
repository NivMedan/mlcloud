(function () {
  var STORAGE_KEY = 'ml_whats_new_views';
  var MAX_VIEWS = 2;

  var views = parseInt(localStorage.getItem(STORAGE_KEY) || '0', 10);
  if (views >= MAX_VIEWS) return;

  function mountModal() {
    var style = document.createElement('style');
    style.textContent = [
      '#ml-wn-overlay{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:9999;display:flex;align-items:center;justify-content:center;animation:ml-wn-fade-in .2s ease}',
      '@keyframes ml-wn-fade-in{from{opacity:0}to{opacity:1}}',
      '#ml-wn-card{background:#fff;border-radius:12px;box-shadow:0 20px 60px rgba(0,0,0,.25);width:min(560px,92vw);max-height:88vh;overflow-y:auto;font-family:Inter,system-ui,sans-serif;color:#1a1a2e;animation:ml-wn-slide-up .22s ease}',
      '@keyframes ml-wn-slide-up{from{transform:translateY(18px);opacity:0}to{transform:translateY(0);opacity:1}}',
      '#ml-wn-header{display:flex;align-items:flex-start;justify-content:space-between;padding:24px 24px 0}',
      '#ml-wn-title{font-size:1.2rem;font-weight:700;line-height:1.3;margin:0}',
      '#ml-wn-badge{font-size:.7rem;font-weight:600;background:#e8f0fe;color:#1a56db;border-radius:20px;padding:2px 10px;margin-top:4px;display:inline-block}',
      '#ml-wn-close{background:none;border:none;cursor:pointer;color:#6b7280;font-size:1.3rem;line-height:1;padding:2px 4px;border-radius:6px;transition:background .15s}',
      '#ml-wn-close:hover{background:#f3f4f6}',
      '#ml-wn-body{padding:16px 24px 24px}',
      '.ml-wn-section-title{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:#6b7280;margin:18px 0 8px}',
      '.ml-wn-section-title:first-child{margin-top:4px}',
      '.ml-wn-list{margin:0;padding:0;list-style:none}',
      '.ml-wn-list li{display:flex;gap:8px;padding:5px 0;font-size:.88rem;line-height:1.45;border-bottom:1px solid #f3f4f6}',
      '.ml-wn-list li:last-child{border-bottom:none}',
      '.ml-wn-icon{flex-shrink:0;font-size:1rem;width:20px;text-align:center}',
      '.ml-wn-label{font-weight:600;color:#111827}',
      '.ml-wn-known li{color:#92400e}',
      '.ml-wn-known .ml-wn-label{color:#92400e}',
      '.ml-wn-known-box{background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:4px 10px;margin-top:2px}',
      '#ml-wn-footer{padding:0 24px 20px;text-align:right}',
      '#ml-wn-btn{background:#1a56db;color:#fff;border:none;border-radius:8px;padding:9px 22px;font-size:.88rem;font-weight:600;cursor:pointer;transition:background .15s}',
      '#ml-wn-btn:hover{background:#1648c0}'
    ].join('');
    document.head.appendChild(style);

    var overlay = document.createElement('div');
    overlay.id = 'ml-wn-overlay';

    var features = [
      ['🌍', 'Country Filter', 'Filter all dashboard data by country, in addition to region and customer.'],
      ['📥', 'Export to CSV', 'Download the currently filtered dataset directly from the dashboard.'],
      ['📊', 'Simulation Statistics — Site Filter', 'The dialog auto-scopes to your selected site and includes a manual site dropdown.'],
      ['🤖', 'RobotiX Mentor', 'Now recognised as a simulator type throughout the dashboard.'],
    ];

    var fixes = [
      ['🔧', 'Region Drill-Down', 'Clicking a region in charts now correctly filters all panels.'],
      ['🔍', 'Hover Previews', 'Simulation Statistics hover now reflects the active site filter.'],
      ['📡', 'Latest Version Threshold', 'Firmware version tracking corrected.'],
      ['🏥', 'Site Analysis', 'Session and case counts are now correctly scoped per site.'],
      ['📄', 'PDF Case Data', 'Case column included in exported reports.'],
    ];

    var known = [
      ['⚠️', 'AI-Powered Insights', 'Currently in training / development — results may be inaccurate.'],
    ];

    function renderList(items, extraClass) {
      return '<ul class="ml-wn-list' + (extraClass ? ' ' + extraClass : '') + '">' +
        items.map(function (i) {
          return '<li><span class="ml-wn-icon">' + i[0] + '</span><span><span class="ml-wn-label">' + i[1] + '</span> — ' + i[2] + '</span></li>';
        }).join('') +
        '</ul>';
    }

    overlay.innerHTML =
      '<div id="ml-wn-card">' +
        '<div id="ml-wn-header">' +
          '<div><p id="ml-wn-title">What\'s New in MentorLearn Cloud</p><span id="ml-wn-badge">May 2026</span></div>' +
          '<button id="ml-wn-close" aria-label="Close">✕</button>' +
        '</div>' +
        '<div id="ml-wn-body">' +
          '<p class="ml-wn-section-title">🆕 New Features</p>' +
          renderList(features) +
          '<p class="ml-wn-section-title">🐛 Bug Fixes &amp; Improvements</p>' +
          renderList(fixes) +
          '<p class="ml-wn-section-title">⚠️ Known Issues</p>' +
          '<div class="ml-wn-known-box">' + renderList(known, 'ml-wn-known') + '</div>' +
        '</div>' +
        '<div id="ml-wn-footer"><button id="ml-wn-btn">Got it</button></div>' +
      '</div>';

    document.body.appendChild(overlay);

    // Record view
    localStorage.setItem(STORAGE_KEY, String(views + 1));

    function close() {
      overlay.style.animation = 'ml-wn-fade-in .15s ease reverse';
      setTimeout(function () { overlay.remove(); style.remove(); }, 150);
    }

    document.getElementById('ml-wn-close').addEventListener('click', close);
    document.getElementById('ml-wn-btn').addEventListener('click', close);
    overlay.addEventListener('click', function (e) { if (e.target === overlay) close(); });
    document.addEventListener('keydown', function esc(e) {
      if (e.key === 'Escape') { close(); document.removeEventListener('keydown', esc); }
    });
  }

  // Wait for DOM + a short delay so the React app renders first
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { setTimeout(mountModal, 800); });
  } else {
    setTimeout(mountModal, 800);
  }
})();
