/* ================================================================
   gherkin.js — Build, highlight, render and download Gherkin output
   Depends on: config.js (S state)
   ================================================================ */
'use strict';

/* ── Syntax highlighter ──────────────────────────────────────── */
function hlGherkin(text) {
  return text.split('\n').map(function(line) {
    var t = line.trim();
    var e = escLine(line);
    if (/^(Feature:|Scenario(?:\s+Outline)?:|Background:|Rule:|Examples:)/i.test(t))
      return '<span class="gk">' + e + '</span>';
    if (/^@/.test(t))
      return '<span class="gt">' + e + '</span>';
    if (/^(Given|When|Then|And|But)\b/i.test(t))
      return '<span class="gw">' + e + '</span>';
    if (t.charAt(0) === '#')
      return '<span class="gc">' + e + '</span>';
    if (t.charAt(0) === '|')
      return '<span class="gv">' + e + '</span>';
    return e;
  }).join('\n');
}

function escLine(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"([^"]*)"/g, '<span class="gv">"$1"</span>')
    .replace(/&lt;([^&]*)&gt;/g, '<span class="gv">&lt;$1&gt;</span>');
}

/* ── Build single scenario Gherkin text ──────────────────────── */
function buildGherkin(sc, feature, inclFeat, bgSteps) {
  var out = '';
  if (inclFeat) out += 'Feature: ' + feature + '\n\n';
  if (bgSteps && bgSteps.length) {
    out += '  Background:\n';
    bgSteps.forEach(function(s) { out += '    ' + s.keyword + ' ' + s.text + '\n'; });
    out += '\n';
  }
  if (sc.tags && sc.tags.length) out += '  ' + sc.tags.join(' ') + '\n';

  var kw = sc.type === 'outline' ? 'Scenario Outline' : 'Scenario';
  var nm = sc.name || 'Unnamed';
  /* Ensure Scenario Outline always uses <scenario> placeholder */
  if (sc.type === 'outline' && nm.indexOf('<scenario>') === -1) {
    nm = nm.split('_')[0] + '_<scenario>';
  }
  out += '  ' + kw + ': ' + nm + '\n';

  (sc.steps || []).forEach(function(s) {
    out += '    ' + s.keyword + ' ' + s.text + '\n';
  });

  if (sc.type === 'outline' && sc.examples) {
    var hdrs = sc.examples.headers || [];
    var rows = sc.examples.rows    || [];
    /* Ensure scenario is always the first Examples column */
    if (hdrs.indexOf('scenario') === -1) {
      hdrs = ['scenario'].concat(hdrs);
      rows = rows.map(function(r, i) { return ['Test_case_' + (i + 1)].concat(r); });
    }
    out += '\n    Examples:\n';
    out += '      | ' + hdrs.join(' | ') + ' |\n';
    rows.forEach(function(r) { out += '      | ' + r.join(' | ') + ' |\n'; });
  }
  return out;
}

/* ── Build full Feature file text ────────────────────────────── */
function buildFull() {
  var feature = document.getElementById('feature-name').value.trim() || 'Feature';
  var mods    = {};
  S.results.forEach(function(sc) {
    var m = sc.module || 'General';
    if (!mods[m]) mods[m] = [];
    mods[m].push(sc);
  });
  var out = 'Feature: ' + feature + '\n';
  Object.keys(mods).forEach(function(m) {
    var scs = mods[m];
    var bg  = scs[0] && scs[0].background ? scs[0].background : [];
    if (bg.length) {
      out += '\n  Background:\n';
      bg.forEach(function(s) { out += '    ' + s.keyword + ' ' + s.text + '\n'; });
    }
    scs.forEach(function(sc) { out += '\n' + buildGherkin(sc, feature, false, null); });
  });
  return out;
}

/* ── Download .feature file ──────────────────────────────────── */
function dlFeature() {
  var text = buildFull();
  var feat = document.getElementById('feature-name').value.trim() || 'feature';
  var fn   = feat.toLowerCase().replace(/[^a-z0-9]+/g, '_') + '.feature';
  var blob = new Blob([text], { type: 'text/plain' });
  var url  = URL.createObjectURL(blob);
  var a    = document.createElement('a');
  a.href = url; a.download = fn;
  document.body.appendChild(a); a.click();
  document.body.removeChild(a); URL.revokeObjectURL(url);
}

/* ── Copy all to clipboard ───────────────────────────────────── */
function copyAll() {
  navigator.clipboard.writeText(buildFull()).then(function() {
    document.querySelectorAll('.out-btn').forEach(function(b) {
      if (b.textContent.indexOf('Copy') >= 0) {
        b.textContent = 'Copied!';
        setTimeout(function() {
          b.textContent = b.textContent.indexOf('All') >= 0 ? 'Copy All' : 'Copy';
        }, 2000);
      }
    });
  });
}

/* ── View switching ──────────────────────────────────────────── */
function swView(id, btn) {
  document.querySelectorAll('.view-tab').forEach(function(b) { b.classList.remove('active'); });
  document.getElementById('view-full').classList.remove('active');
  document.getElementById('view-list').classList.remove('active');
  document.getElementById('sc-detail').classList.remove('active');
  btn.classList.add('active');
  document.getElementById('view-' + id).classList.add('active');
}

/* ── Render results ──────────────────────────────────────────── */
function renderResults(scenarios, feature) {
  if (!scenarios || !scenarios.length) scenarios = mockScenarios();
  S.results = scenarios;

  var totalSteps = scenarios.reduce(function(a, s) {
    return a + (s.steps ? s.steps.length : 0);
  }, 0);
  var tags = {};
  scenarios.forEach(function(sc) {
    (sc.tags || []).forEach(function(t) { tags[t] = 1; });
  });
  var covered = Object.keys(tags).length;

  document.getElementById('st-sc').textContent   = scenarios.length;
  document.getElementById('st-st').textContent   = totalSteps;
  document.getElementById('st-cov').textContent  = S.rows.length > 0
    ? covered + '/' + S.rows.length
    : covered;
  document.getElementById('out-count').textContent =
    scenarios.length + ' scenario' + (scenarios.length !== 1 ? 's' : '');
  document.getElementById('gh-info').textContent =
    scenarios.length + ' scenarios . ' + totalSteps + ' steps . editable';

  document.getElementById('gh-editor').innerHTML = hlGherkin(buildFull());

  document.getElementById('sc-list').innerHTML = scenarios.map(function(sc, idx) {
    var isOu = sc.type === 'outline';
    return '<div class="sc-row" id="sr-' + idx + '" onclick="showSc(' + idx + ')">' +
      '<div class="sc-idx">' + (idx + 1) + '</div>' +
      '<div class="sc-info">' +
        '<div class="sc-name">' + esc(sc.name || 'Scenario') + '</div>' +
        '<div class="sc-steps-lbl">' + ((sc.steps || []).length) + ' steps</div>' +
      '</div>' +
      '<span class="sc-badge ' + (isOu ? 'sc-badge-ou' : 'sc-badge-sc') + '">' +
        (isOu ? 'OUTLINE' : 'SCENARIO') +
      '</span>' +
    '</div>';
  }).join('');

  document.getElementById('view-tabs').style.display = 'flex';
  document.getElementById('output-full').classList.add('show');
  document.getElementById('placeholder').style.display = 'none';
  swView('full', document.querySelector('.view-tab'));
}

/* ── Show single scenario detail ─────────────────────────────── */
function showSc(idx) {
  var sc   = S.results[idx];
  var feat = document.getElementById('feature-name').value.trim() || 'Feature';
  var g    = buildGherkin(sc, feat, false, null);
  document.querySelectorAll('.sc-row').forEach(function(r) { r.classList.remove('active'); });
  var row = document.getElementById('sr-' + idx);
  if (row) row.classList.add('active');
  var cd = document.getElementById('sc-code');
  cd.innerHTML   = hlGherkin(g);
  cd.dataset.raw = g;
  document.getElementById('sc-detail').classList.add('active');
}

function closeDetail() {
  document.getElementById('sc-detail').classList.remove('active');
  document.querySelectorAll('.sc-row').forEach(function(r) { r.classList.remove('active'); });
}

function cpDetail() {
  var raw = document.getElementById('sc-code').dataset.raw || '';
  navigator.clipboard.writeText(raw).then(function() {
    var b = document.querySelector('.sc-btns .sc-btn');
    b.textContent = 'Copied!';
    setTimeout(function() { b.textContent = 'Copy scenario'; }, 2000);
  });
}

/* ── Progress bar ────────────────────────────────────────────── */
function setProgress(pct, txt) {
  document.getElementById('prog-fill').style.width = pct + '%';
  document.getElementById('prog-txt').textContent  = txt;
  document.getElementById('prog-pct').textContent  = pct + '%';
}

/* ── Fallback mock scenarios ─────────────────────────────────── */
function mockScenarios() {
  return [{
    name:    'Login_<scenario>',
    type:    'outline',
    module:  'Login',
    tags:    ['@TC_LOGIN_001', '@TC_LOGIN_002', '@TC_LOGIN_003'],
    background: [],
    steps: [
      { keyword: 'Given', text: 'the banking application is launched'          },
      { keyword: 'When',  text: 'the user navigates to the login page'         },
      { keyword: 'And',   text: 'the user enters <username> and <password>'    },
      { keyword: 'And',   text: 'the user clicks the Login button'             },
      { keyword: 'Then',  text: '<expected_result>'                            }
    ],
    examples: {
      headers: ['scenario', 'username', 'password', 'expected_result'],
      rows: [
        ['Valid_credentials',   'valid username', 'valid password',   'the account dashboard is displayed'              ],
        ['Invalid_credentials', 'valid username', 'invalid password', 'an invalid credentials error message is displayed'],
        ['Empty_username',      '',               'valid password',   'a username required validation message is displayed']
      ]
    }
  }];
}

/* ── Shared escape helper ────────────────────────────────────── */
function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}
