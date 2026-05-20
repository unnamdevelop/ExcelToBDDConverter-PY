/* ================================================================
   fileParser.js — Excel (.xlsx/.xls) and Word (.docx) parsing
   Depends on: config.js (S state)
               CDN: XLSX.js, Mammoth.js
   ================================================================ */
'use strict';

/* ── Drag-and-drop handlers ─────────────────────────────────── */
function onDragOver(e) {
  e.preventDefault();
  document.getElementById('upload-zone').classList.add('drag-over');
}
function onDragLeave(e) {
  document.getElementById('upload-zone').classList.remove('drag-over');
}
function onDrop(e) {
  e.preventDefault();
  document.getElementById('upload-zone').classList.remove('drag-over');
  var f = e.dataTransfer.files[0];
  if (f) processFile(f);
}
function onFileSelect(e) {
  var f = e.target.files[0];
  if (f) processFile(f);
}

/* ── Entry point ─────────────────────────────────────────────── */
function processFile(file) {
  var ext = file.name.split('.').pop().toLowerCase();
  if (['xlsx', 'xls'].indexOf(ext) >= 0) {
    S.ft = 'excel';
  } else if (ext === 'docx') {
    S.ft = 'word';
  } else {
    alert('Please upload .xlsx, .xls or .docx only');
    return;
  }
  S.file = file;
  document.getElementById('file-name').textContent = file.name;
  document.getElementById('file-meta').textContent = 'Loading...';
  document.getElementById('file-loaded').classList.add('show');
  if (S.ft === 'excel') parseExcel(file);
  else parseWord(file);
}

/* ── Excel parsing ───────────────────────────────────────────── */
function parseExcel(file) {
  var reader = new FileReader();
  reader.onload = function(e) {
    try {
      var wb   = XLSX.read(e.target.result, { type: 'array' });
      var ws   = wb.Sheets[wb.SheetNames[0]];
      var data = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
      if (!data.length) return;
      S.headers = data[0].map(String);
      S.rows    = data.slice(1).filter(function(r) {
        return r.some(function(c) { return String(c).trim(); });
      });
      S.raw = XLSX.utils.sheet_to_csv(ws);
      document.getElementById('file-meta').textContent =
        'Excel . ' + wb.SheetNames[0] + ' . ' + S.rows.length + ' rows . ' +
        (file.size / 1024).toFixed(1) + ' KB';
      renderPreview();
    } catch (err) {
      document.getElementById('file-meta').textContent = 'Could not parse file';
      console.error('Excel parse error:', err);
    }
  };
  reader.readAsArrayBuffer(file);
}

/* ── Word parsing ────────────────────────────────────────────── */
function parseWord(file) {
  var reader = new FileReader();
  reader.onload = function(e) {
    mammoth.extractRawText({ arrayBuffer: e.target.result }).then(function(r) {
      S.raw     = r.value;
      S.headers = [];
      S.rows    = [];
      var lines = S.raw.split('\n').filter(function(l) { return l.trim(); }).length;
      document.getElementById('file-meta').textContent =
        'Word . ' + lines + ' lines . ' + (file.size / 1024).toFixed(1) + ' KB';
      renderWordPreview();
    });
  };
  reader.readAsArrayBuffer(file);
}

/* ── Preview — Excel ─────────────────────────────────────────── */
function renderPreview() {
  document.getElementById('preview-wrap').classList.add('show');
  var tbl = document.getElementById('preview-table');
  var th  = '<thead><tr>' +
    S.headers.map(function(h) { return '<th>' + esc(h) + '</th>'; }).join('') +
    '</tr></thead>';
  var tb  = '<tbody>' +
    S.rows.slice(0, 6).map(function(row) {
      return '<tr>' +
        S.headers.map(function(h, i) {
          return '<td>' + esc(String(row[i] || '').substring(0, 40)) + '</td>';
        }).join('') +
        '</tr>';
    }).join('') +
    '</tbody>';
  tbl.innerHTML = th + tb;
  document.getElementById('preview-count').textContent =
    'First 6 of ' + S.rows.length + ' rows . ' + S.headers.length + ' columns';
}

/* ── Preview — Word ──────────────────────────────────────────── */
function renderWordPreview() {
  document.getElementById('preview-wrap').classList.add('show');
  var tbl   = document.getElementById('preview-table');
  var lines = S.raw.split('\n').filter(function(l) { return l.trim(); }).slice(0, 8);
  tbl.innerHTML =
    '<thead><tr><th>Document Preview</th></tr></thead><tbody>' +
    lines.map(function(l) {
      return '<tr><td>' + esc(l.substring(0, 120)) + '</td></tr>';
    }).join('') +
    '</tbody>';
  document.getElementById('preview-count').textContent = 'First 8 lines';
}

/* ── Remove file ─────────────────────────────────────────────── */
function removeFile() {
  S.file = S.ft = S.raw = null;
  S.headers = [];
  S.rows    = [];
  document.getElementById('file-loaded').classList.remove('show');
  document.getElementById('preview-wrap').classList.remove('show');
  document.getElementById('file-input').value = '';
}
