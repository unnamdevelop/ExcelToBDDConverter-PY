/* ================================================================
   app.js — App initialisation and main conversion orchestration
   Backend: FastAPI POST /convert
   ================================================================ */
'use strict';

/* ── Global app state ────────────────────────────────────────── */
var S = {
  file:    null,
  ft:      null,      /* 'excel' | 'word' */
  raw:     null,      /* raw CSV or plain text (for preview only) */
  headers: [],
  rows:    [],
  results: []
};

/* ── Initialise on page load ─────────────────────────────────── */
function initApp() {
  /* Populate hidden extra-rules textarea with default BDD rules */
  var el = document.getElementById('extra-rules');
  if (el) el.value = DEFAULT_RULES;
}

document.addEventListener('DOMContentLoaded', initApp);
window.addEventListener('load', initApp);

/* ── Main conversion flow ────────────────────────────────────── */
function runConversion() {
  var feat = document.getElementById('feature-name').value.trim();
  var eb   = document.getElementById('err-box');
  eb.classList.remove('show');

  /* Validation */
  if (!S.file || !feat) {
    eb.textContent = 'Please upload a file and fill in the Feature Name.';
    eb.classList.add('show');
    return;
  }

  /* Start UI */
  var btn = document.getElementById('conv-btn');
  btn.classList.add('running');
  btn.disabled  = true;
  btn.innerHTML = '<div class="spin" style="display:block"></div> Converting with GPT-4o...';
  document.getElementById('output-full').classList.remove('show');
  document.getElementById('placeholder').style.display = 'block';
  document.getElementById('prog-wrap').classList.add('show');
  setProgress(10, 'Uploading file to server...');

  /* Build FormData to POST to FastAPI */
  var formData = new FormData();
  formData.append('file', S.file);
  formData.append('feature_name', feat);
  formData.append('bdd_style', document.getElementById('bdd-style').value);
  formData.append('extra_rules', document.getElementById('extra-rules').value);

  setProgress(25, 'GPT-4o reading document...');

  fetch('/convert', {
    method: 'POST',
    body: formData
  })
    .then(function(response) {
      if (!response.ok) {
        return response.json().then(function(err) {
          throw new Error(err.detail || 'Server error: ' + response.status);
        });
      }
      return response.json();
    })
    .then(function(data) {
      setProgress(80, 'Parsing Gherkin output...');
      var scenarios = data.scenarios;
      if (!scenarios || !scenarios.length) {
        throw new Error('No scenarios returned from server.');
      }
      setProgress(100, 'Done!');
      setTimeout(function() {
        document.getElementById('prog-wrap').classList.remove('show');
        renderResults(scenarios, feat);
      }, 300);
    })
    .catch(function(err) {
      console.error('Conversion error:', err);
      document.getElementById('prog-wrap').classList.remove('show');
      eb.textContent = 'Error: ' + err.message;
      eb.classList.add('show');
      document.getElementById('placeholder').style.display = 'block';
    })
    .finally(function() {
      btn.classList.remove('running');
      btn.disabled  = false;
      btn.innerHTML = '<span class="b-ico">Convert to BDD</span>';
    });
}
