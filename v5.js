(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const data = JSON.parse(byId('walkthrough-data').textContent);
  const setText = (id, value) => { byId(id).textContent = value; };
  document.querySelectorAll('[data-js]').forEach(element => { element.hidden = false; });


  const control = byId('scenario');
  function updateDraft() {
    const keep = control.checked;
    const state = byId('ledger-state');
    state.classList.toggle('missing', !keep);
    state.querySelector('path').setAttribute('d', keep ? 'm4 12 5 5L20 6' : 'M5 12h14');
    state.lastChild.textContent = keep ? 'SOURCED' : 'UNPROVEN';
    byId('ledger-source').hidden = !keep;
    byId('no-source').hidden = keep;
    byId('kept').hidden = !keep;
    setText('reason', keep ? data.reason : data.missing);
    setText('plan-status', keep ? data.kept : data.omitted);
  }
  // Move the matching words once, only when both ends can be seen.
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let transfer;
  function settle() {
    if (transfer) { transfer.remove(); transfer = null; }
  }
  reduced.addEventListener('change', settle);
  control.addEventListener('change', () => {
    settle();
    updateDraft();
    if (!control.checked || reduced.matches || !Element.prototype.animate) return;
    const start = byId('ledger-source').querySelector('q').getBoundingClientRect();
    const end = byId('kept').getBoundingClientRect();
    if (start.top < 0 || end.bottom > innerHeight || end.height > 40) return;
    const slip = document.createElement('span');
    slip.dir = 'ltr';
    slip.lang = 'en';
    slip.className = 'transfer';
    slip.textContent = byId('kept').textContent;
    slip.setAttribute('aria-hidden', 'true');
    document.body.append(slip);
    transfer = slip;
    const place = box => 'translate(' + (box.left - 5) + 'px,' + (box.top - 3) + 'px)';
    const motion = slip.animate([
      { transform: place(start) + ' scale(.82)' },
      { transform: place(end), offset: .83, opacity: 1 },
      { transform: place(end), opacity: 0 }
    ], {duration: 460, easing: 'ease-in-out'});
    motion.onfinish = () => slip.remove();
  });
  window.addEventListener('pageshow', updateDraft);
  updateDraft();

  const checks = [...document.querySelectorAll('[data-check]')];
  const storageKey = data.product + ':checklist:' + data.locale;
  const status = message => setText('worksheet-status', message);
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (Array.isArray(saved)) {
      checks.forEach((check, i) => { check.checked = saved[i] === true; });
      status(data.restored);
    }
  } catch { status(data.unavailable); }
  byId('save-checks').addEventListener('click', () => {
    try {
      localStorage.setItem(storageKey, JSON.stringify(checks.map(check => check.checked)));
      status(data.saved);
    } catch { status(data.unavailable); }
  });
  byId('delete-checks').addEventListener('click', () => {
    try {
      localStorage.removeItem(storageKey);
      checks.forEach(check => { check.checked = false; });
      clearPreview();
      status(data.deleted);
    } catch { status(data.unavailable); }
  });
  const preview = byId('card-preview');
  const download = byId('download-card');
  const practice = byId('practice');
  const clearPreview = () => {
    preview.textContent = '';
    preview.hidden = true;
    download.hidden = true;
  };
  practice.addEventListener('input', clearPreview);
  practice.addEventListener('reset', clearPreview);
  checks.forEach(check => check.addEventListener('change', clearPreview));
  practice.addEventListener('submit', event => {
    event.preventDefault();
    const values = [...practice.querySelectorAll('[data-field]')].map(input => input.value.trim());
    const lines = [data.practice, ...data.labels.map((label, i) => values[i] ? label + ' — ' + values[i] : '').filter(Boolean)];

    lines.push('', ...data.checks.map((label,i) => (checks[i].checked ? '[x] ' : '[ ] ') + label));
    preview.textContent = lines.join('\n');
    preview.hidden = false;
    download.hidden = false;
    status(data.ready);
    preview.focus();
  });
  download.addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([preview.textContent], {type:'text/plain;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = data.product + '-practice.txt';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
})();

