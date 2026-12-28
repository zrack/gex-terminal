'use strict';
(() => {
  const $ = selector => document.querySelector(selector);
  const launchKey = new URLSearchParams(location.hash.slice(1)).get('cap');
  const storageKey = 'gex.wind-tunnel.workspace:' + location.origin;
  let capability = launchKey;
  try {
    if (launchKey) sessionStorage.setItem(storageKey, launchKey);
    else capability = sessionStorage.getItem(storageKey);
  } catch (_) { /* The initial link works when tab storage is disabled. */ }
  if (launchKey) history.replaceState(null, '', location.pathname);
  const tools = [
    ['explore', 'Explore & investigate', 'Inspect strike exposure, test model assumptions and trace the contracts behind a flip.', 0, 2],
    ['blind-study', 'Blind replay study', 'Lock a set of calls before scoring them against the always-holds baseline.', 0, 8, true],
    ['blind-review', 'Blind replay review', 'Outcome-blind flip study. Use Personal baseline for a price-first decision.', 1, 2],
    ['decision-brief', 'Decision brief', 'Watch or pass on a frozen wall and call whether price will visit it.', 1, 2],
    ['level-watchlist', 'Level watchlist', 'Choose a wall by distance, inspect its drivers and compare with the closest.', 1, 2],
    ['watch-scorecard', 'Watch / Pass scorecard', 'Allocate a fixed Watch budget across saved sessions and inspect missed tests.', 2, 12, true],
    ['two-pass-scorecard', 'Two-pass scorecard', 'Compare distance-only picks with revised choices after seeing contract evidence.', 2, 12, true],
  ];
  const clock = new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Los_Angeles',
  });
  const explored = new Set();
  function familiar(id) {
    try { return explored.has(id) || localStorage.getItem('gex.explored.' + id) === 'yes'; }
    catch { return explored.has(id); }
  }
  let captures = [], selected = [], mode = 'explore', busy = false;
  const buttons = new Map();

  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (className) el.className = className;
    return el;
  }
  function notice(message, error = false) {
    const status = $('#status');
    status.textContent = message;
    status.classList.toggle('error', error);
    if (error) status.scrollIntoView({block: 'nearest'});
  }
  async function api(path, body, blob = false) {
    if (!capability) throw new Error('Open this page from the local workspace launch link.');
    const headers = {'X-GEX-Capability': capability};
    const options = {headers, cache: 'no-store', redirect: 'error'};
    if (body) {
      headers['Content-Type'] = 'application/json';
      options.method = 'POST';
      options.body = JSON.stringify(body);
    }
    const response = await fetch('/api/' + path, options);
    if (response.status === 403) {
      capability = null;
      try { sessionStorage.removeItem(storageKey); } catch (_) {}
      throw new Error('This session has expired. Open the latest workspace launch link.');
    }
    if (blob && response.ok) return response.blob();
    const result = await response.json();
    if (!response.ok) throw new Error(result.error?.message || 'The local workspace could not complete the request.');
    return result;
  }

  function update() {
    updateBaseline();
    ledgerControls();
    const count = selected.length;
    const markets = new Set(captures.filter(c => selected.includes(c.id)).map(c => c.symbol));
    $('#selection').textContent = count ? count + ' of ' + captures.length + ' selected' : 'Bundled examples selected';
    $('#context').textContent = count ? [...markets].join(' + ') + ' · Saved' : 'Synthetic data';
    $('#clear').disabled = busy || !count;
    $('#refresh').disabled = busy;
    $('#close').disabled = busy || !buttons.size;
    for (const input of document.querySelectorAll('#captures input')) {
      input.checked = selected.includes(input.value);
      input.disabled = busy || (!input.checked && count >= 12);
    }
    for (const [key, , , min, max, single] of tools) {
      const button = buttons.get(key);
      if (!button) continue;
      const valid = count >= min && count <= max && (!single || markets.size <= 1);
      button.disabled = busy || !valid;
      const label = button.querySelector('strong');
      if (valid) {
        label.textContent = count ? 'Open with selection' : 'Try synthetic data';
        if (key.startsWith('blind-') && selected.some(familiar)) {
          label.append(node('span', ' · Familiar source', 'warning'));
        }
        if (key === mode) label.append(node('span', ' · Selected', 'return'));
      } else {
        label.textContent = 'Select ' + Math.max(min, 1) + '–' + max + (single ? ' from one market' : ' saved sessions');
      }
    }
  }

  async function perform(operation) {
    if (busy) return;
    busy = true;
    update();
    try { await operation(); }
    catch (error) { notice(error.message, true); }
    finally { busy = false; update(); }
  }

  function choose(ids) {
    const previous = selected;
    selected = ids;
    return perform(async () => {
      try { await api('preferences', {mode, captures: ids}); }
      catch (error) { selected = previous; throw error; }
      notice('');
    });
  }

  function library() {
    const list = $('#captures');
    list.replaceChildren();
    if (!captures.length) {
      const sample = node('div', null, 'sample');
      sample.append(node('b', 'ES / NQ'), node('span', 'Synthetic examples'));
      list.append(sample);
    }
    for (const capture of captures) {
      const label = node('label');
      const input = node('input');
      input.type = 'checkbox';
      input.value = capture.id;
      input.addEventListener('change', () => choose(input.checked ?
        [...selected, capture.id] : selected.filter(id => id !== capture.id)));
      const name = node('span', capture.name);
      name.append(node('small', ' · ' + capture.id.slice(0, 8), 'muted'));
      label.append(input, node('b', capture.symbol), name);
      list.append(label);
    }
    const help = node('p', 'Register authorized local captures at workspace startup with ');
    help.append(node('code', '--saved-es-capture'), ' or ', node('code', '--saved-nq-capture'), '. Repeat for additional files.');
    $('#help').replaceChildren(node('p', captures.length ?
      'Choose up to 12 captures. Clear the selection to return to synthetic examples.' :
      'Start with Explore or try a blind study. The other tools need saved captures.'), help);
  }

  function launch(key) {
    return perform(async () => {
      // Reserve a tab during the click, then detach it before any navigation.
      let launched = false;
      const tab = window.open('about:blank', '_blank');
      if (!tab) throw new Error('Allow new tabs for this workspace, then reopen the tool.');
      try {
        tab.opener = null;
        tab.document.title = 'Opening Wind Tunnel';
        tab.document.body.textContent = 'Preparing the local session…';
        notice('Preparing the local session…');
        const result = await api('launch', {mode: key, captures: selected});
        const link = new URL(result.url);
        if (link.protocol !== 'http:' || link.hostname !== '127.0.0.1' || !link.port ||
            link.username || link.password || link.pathname !== '/' || link.search ||
            !new URLSearchParams(link.hash.slice(1)).get('cap')) {
          throw new Error('The workspace did not return a valid local launch link.');
        }
        if (tab.closed) throw new Error('The new tab was closed. Open the tool again to continue.');
        tab.location.replace(link.href);
        launched = true;
        if (key === 'explore') {
          for (const id of selected) {
            explored.add(id);
            try { localStorage.setItem('gex.explored.' + id, 'yes'); } catch {}
          }
          updateBaseline();
        }
        mode = key;
        await api('preferences', {mode, captures: selected});
        notice('Tool opened in a separate tab. Refresh this workspace to see newly saved receipts.');
      } catch (error) {
        if (!launched) tab.close();
        throw error;
      }
    });
  }

  function renderTools() {
    if (buttons.size) return;
    for (const [key, title, detail] of tools) {
      const button = node('button', null, 'tool');
      button.type = 'button';
      button.id = 'launch-' + key;
      const arrow = node('span', '↗', 'arrow');
      arrow.setAttribute('aria-hidden', 'true');
      button.append(node('strong'), node('span', title, 'title'), node('span', detail, 'detail'), arrow);
      button.addEventListener('click', () => launch(key));
      buttons.set(key, button);
      $('#modes').append(button);
    }
  }

  function renderHistory(receipts, unavailable = []) {
    const list = $('#history');
    list.replaceChildren();
    if (unavailable.length) {
      const missing = unavailable.map(mode => tools.find(([key]) => key === mode)?.[1] || mode);
      const warning = node('p', 'Receipt history is incomplete. Unable to verify the saved records for ' +
        missing.join(', ') + '. Check those tool directories before relying on this list.', 'warning');
      warning.setAttribute('role', 'alert');
      list.append(warning);
    }
    if (!receipts.length) {
      if (!unavailable.length) {
        list.append(node('p', 'No receipts yet. Save a review or scenario inside its tool, then refresh here.'));
      }
      return;
    }
    for (const receipt of receipts) {
      const row = node('div', null, 'record');
      const title = node('b', receipt.title);
      title.append(node('small', receipt.id.slice(0, 12)));
      const when = new Date(receipt.created_at);
      const date = node('time', Number.isFinite(when.valueOf()) ? clock.format(when) : 'Time unavailable');
      const toolName = tools.find(([key]) => key === receipt.mode)?.[1];
      row.append(title, node('span', toolName || receipt.kind.replaceAll('-', ' '), 'muted'), date);
      list.append(row);
    }
    list.append(node('p', 'To revisit a receipt, select its original sessions and open the matching tool. Use its saved records to reproduce the result.'));
  }

  // The baseline is bound to one explicit cutoff and never inferred from a flip.
  const base = $('#baseline');
  const cutoff = $('#baseline-cutoff');
  const field = $('#baseline-price');
  const reason = $('#baseline-reason');
  const plot = $('#baseline-chart');
  const price = value => Number(value).toLocaleString('en-US', {
    minimumFractionDigits: 2, maximumFractionDigits: 4,
  });
  const shortTime = new Intl.DateTimeFormat('en-US', {
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'America/Los_Angeles',
  });
  let review = null, source = '';

  function baselineNotice(message, error = false) {
    $('#baseline-status').textContent = message;
    $('#baseline-status').classList.toggle('error', error);
    if (error) $('#baseline-status').scrollIntoView({block: 'nearest'});
  }
  function resetReview() {
    review = null;
    base.dataset.stage = 'idle';
    delete base.dataset.recordId;
    $('#baseline-archived').hidden = true;
    $('#baseline-review').hidden = true;
    $('#baseline-result').hidden = true;
    field.value = reason.value = '';
    baselineNotice('');
  }
  function updateBaseline() {
    const nextSource = selected.join(',');
    if (source !== nextSource) {
      source = nextSource;
      cutoff.value = '';
      resetReview();
    }
    const capture = captures.find(item => item.id === selected[0]);
    const eligible = selected.length <= 1;
    const synthetic = !selected.length;
    $('#baseline-source').textContent = !eligible ? 'Choose a single session' : synthetic ?
      'Synthetic ES practice' : capture.symbol + ' · ' + capture.name;
    $('#baseline-hint').textContent = !eligible ? 'Select one saved session or clear the selection to practice.' :
      synthetic ? 'The synthetic example uses a fixed 7:00 a.m. Pacific cutoff. Practice outcomes are illustrative.' :
      'Leave the cutoff blank for the default 7:00 a.m. Pacific review. Select a date and time for another cutoff.';
    if (eligible && !synthetic && familiar(selected[0])) {
      $('#baseline-hint').textContent += ' Familiar source · exploration opened in this browser. Use unseen cases for research.';
    }
    $('#es-preset').disabled = busy || !eligible || synthetic || capture.symbol !== 'ES';
    if ($('#es-preset').disabled && !busy) $('#es-preset').value = '';
    cutoff.disabled = busy || synthetic || !eligible;
    $('#baseline-start').disabled = busy || !buttons.size || !eligible;
    for (const el of base.querySelectorAll('#baseline-form button, .choices button, #baseline-download, #baseline-price, #baseline-reason')) {
      el.disabled = busy;
    }
  }
  function drawChart() {
    if (!review) return;
    const chart = review.chart;
    const series = chart.prices.map(p => ({time: Date.parse(p.time), price: p.price}));
    plot.replaceChildren();
    if (!series.length) {
      plot.append(node('p', 'No earlier observations for this cutoff.'));
      return;
    }
    const width = Math.max(240, plot.clientWidth);
    const left = 6, right = width - 78, top = 16, bottom = 185;
    const start = series[0].time, end = Date.parse(chart.cutoff);
    const low = series.reduce((n, p) => Math.min(n, p.price), chart.spot);
    const high = series.reduce((n, p) => Math.max(n, p.price), chart.spot);
    const span = Math.max(high - low, .25);
    const x = t => left + (right - left) * (end === start ? 1 : (t - start) / (end - start));
    const y = p => bottom - (bottom - top) * (p - low) / span;
    function svg(tag, attrs, text) {
      const obj = document.createElementNS('http://www.w3.org/2000/svg', tag);
      for (const [name, value] of Object.entries(attrs)) obj.setAttribute(name, value);
      if (text !== undefined) obj.textContent = text;
      return obj;
    }
    const image = svg('svg', {viewBox: '0 0 ' + width + ' 216', role: 'img',
      'aria-label': 'Recorded prices through the cutoff. Low ' + price(low) + ', high ' + price(high) + '.'});
    for (let i = 0; i <= 4; i++) {
      const value = low + span * i / 4;
      image.append(svg('line', {x1: left, x2: right, y1: y(value), y2: y(value), stroke: '#263c50'}),
        svg('text', {x: width - 2, y: y(value) + 4, 'text-anchor': 'end'}, price(value)));
    }
    const steps = width < 400 ? 2 : 4;
    for (let i = 0; i <= steps; i++) {
      if (end === start && i < steps) continue;
      const t = start + (end - start) * i / steps;
      image.append(svg('text', {x: x(t), y: 207, 'text-anchor': i ? 'middle' : 'start'}, shortTime.format(t)));
    }
    const points = series.map(p => x(p.time) + ',' + y(p.price)).join(' ');
    image.append(svg('polyline', {fill: 'none', stroke: '#41d2ed', 'stroke-width': 2, points}));
    const last = series[series.length - 1];
    image.append(svg('circle', {cx: x(last.time), cy: y(last.price), r: 3, fill: '#41d2ed'}));
    const pick = review.final?.price ?? field.valueAsNumber;
    if (pick >= low && pick <= high) {
      image.append(svg('line', {x1: left, x2: right, y1: y(pick), y2: y(pick), stroke: '#ffbd35',
        'stroke-width': 1.5, 'stroke-dasharray': '5 4'}));
    }
    plot.append(image);
  }

  function levelChoices(levels) {
    const group = node('div', null, 'choices');
    const locked = review.stage === 'revealed';
    for (const level of levels) {
      const option = node(locked ? 'span' : 'button', level.label + ' ');
      const tick = Math.round(level.price * 4) / 4;
      option.append(node('b', price(level.price)));
      if (!locked) {
        option.type = 'button';
        if (tick !== level.price) option.append(' → Watch ' + price(tick));
        option.addEventListener('click', () => {
          field.value = tick.toFixed(2);
          drawChart();
          reason.focus();
        });
      }
      group.append(option);
    }
    return group;
  }

  function resultLine(label, choice, observation) {
    const line = node('p');
    const verdict = observation.actual === 'tests' ? 'Tested' : observation.actual === 'no_test' ? 'No test' : 'Unknown';
    line.append(node('b', label + ' · ' + price(choice.price)), node('br'), verdict);
    if (observation.first_test?.as_of) {
      line.append(' at ' + shortTime.format(new Date(observation.first_test.as_of)) + ' PT');
    }
    if (observation.reason) line.append(' · ' + observation.reason);
    if (choice.rationale) line.append(node('br'), node('span', choice.rationale, 'muted'));
    return line;
  }

  function renderBaseline(data) {
    const {chart, stage, first, final, arm, evidence, outcome} = data;
    const revealed = stage === 'revealed';
    review = data;
    $('#baseline-archived').hidden = true;
    base.dataset.recordId = data.id;
    $('#baseline-review').hidden = false;
    for (const step of base.querySelectorAll('[data-step]')) {
      if (step.dataset.step === stage) step.setAttribute('aria-current', 'step');
      else step.removeAttribute('aria-current');
    }
    $('#baseline-asof').textContent = [chart.synthetic ? 'Synthetic' : 'Saved', chart.symbol, chart.contract,
      clock.format(new Date(chart.cutoff)) + ' PT'].filter(Boolean).join(' · ');
    $('#baseline-spot').textContent = 'At cutoff ' + price(chart.spot);
    $('#baseline-chart-note').textContent = chart.price_basis + ' · Pacific time · Lines connect displayed prices through the cutoff. ' +
      (revealed ? 'Gold marks the final Watch when in range.' : 'Choose a level below or enter your own. Gold marks your Watch when in range.');
    $('#baseline-levels').replaceChildren(levelChoices(chart.levels));
    $('#baseline-missing').hidden = !chart.unavailable.length;
    $('#baseline-missing summary').textContent = 'Unavailable reference levels (' + chart.unavailable.length + ')';
    $('#baseline-missing ul').replaceChildren(...chart.unavailable.map(note => node('li', note)));
    $('#baseline-step-title').textContent = revealed ? '30-minute comparison' :
      first ? 'Keep or revise your Watch' : 'Set your price-only Watch';
    const original = $('#baseline-original');
    original.replaceChildren();
    if (first && !revealed) original.append(node('b', 'First Watch · ' + price(first.price)), node('br'), first.rationale);
    const extra = $('#baseline-evidence');
    extra.replaceChildren();
    if (first) {
      extra.append(node('strong', arm === 'gamma' ? 'Second look · Gamma evidence' : 'Second look · Chart only'));
      if (arm === 'gamma') {
        if (evidence?.levels?.length) extra.append(levelChoices(evidence.levels));
        if (evidence?.note) extra.append(node('p', evidence.note, 'fine'));
      } else if (!revealed) {
        extra.append(node('p', 'Reconsider the same chart without additional indicators.', 'fine'));
      }
    }
    $('#baseline-form').hidden = revealed;
    $('#baseline-result').hidden = !revealed;
    field.value = first ? first.price : '';
    reason.value = '';
    reason.setCustomValidity('');
    $('#baseline-lock').textContent = first ? 'Lock final choice & reveal' : 'Lock first choice';
    if (revealed) {
      const delta = outcome.delta;
      const summary = delta === null ? 'Unknown · Incomplete coverage' : delta > 0 ? 'Gained one test' :
        delta < 0 ? 'Lost one test' : first.price === final.price ? 'Unchanged Watch' : 'Tie · No change in tests';
      const result = $('#baseline-outcome');
      result.replaceChildren(node('p', null));
      result.firstChild.append(node('strong', summary));
      result.append(resultLine('First', first, outcome.first), resultLine('Final', final, outcome.final));
      if (outcome.closest?.price != null) result.append(resultLine('Closest', outcome.closest, outcome.closest));
    }
    drawChart();
    base.dataset.stage = stage;
    $('#baseline-review').scrollIntoView({block: 'nearest'});
  }

  function submitBaseline(route, body) {
    return perform(async () => {
      baselineNotice(route === 'start' ? 'Building the price-only chart…' : 'Locking your choice…');
      try {
        const data = await api('baseline/' + route, body);
        renderBaseline(data);
        baselineNotice('');
      } catch (error) { baselineNotice(error.message, true); }
    });
  }
  const preset = $('#es-preset');
  function applyPreset() {
    if (preset.value && cutoff.value) cutoff.value = cutoff.value.slice(0,11) + preset.value;
    resetReview();
    ledgerControls();
  }
  preset.addEventListener('change', applyPreset);
  cutoff.addEventListener('input', () => { if (preset.value) return applyPreset(); resetReview(); ledgerControls(); });
  field.addEventListener('input', drawChart);
  reason.addEventListener('input', () => reason.setCustomValidity(''));
  if (window.ResizeObserver) new ResizeObserver(drawChart).observe(plot);
  $('#baseline-start').addEventListener('click', () => {
    if (preset.value && !cutoff.value) return baselineNotice('Choose a saved session date for this preset.', true);
    if (!cutoff.reportValidity()) return;
    hideLedger();
    submitBaseline('start', {capture: selected[0] || null, cutoff: cutoff.value});
  });
  $('#baseline-form').addEventListener('submit', event => {
    event.preventDefault();
    if (!review || review.stage === 'revealed') return;
    const rationale = reason.value.trim();
    if (!rationale || /[\x00-\x1f\x7f]/.test(rationale)) {
      reason.setCustomValidity('Enter a one-line rationale in plain text.');
      reason.reportValidity();
      return;
    }
    submitBaseline(review.stage === 'chart' ? 'first' : 'final',
      {id: review.id, price: field.valueAsNumber, rationale});
  });
  $('#baseline-download').addEventListener('click', () => perform(async () => {
    if (review?.stage !== 'revealed') return;
    try {
      const bytes = await api('baseline/receipt/' + encodeURIComponent(review.id), undefined, true);
      download(bytes, 'baseline-' + review.id + '.json');
      baselineNotice('Decision record downloaded. Keep your original capture to reproduce it.');
    } catch (error) { baselineNotice(error.message, true); }
  }));

  function download(bytes, name) {
    const link = node('a');
    link.href = URL.createObjectURL(bytes);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  }

  const ledger = $('#ledger');
  const ledgerPanel = $('#ledger-panel');
  const sourceFilter = $('#ledger-source');
  const period = $('#ledger-period');
  const range = $('#ledger-range');
  let decisions = [], journal = null, incomplete = false;

  function ledgerNotice(message, error = false) {
    $('#ledger-status').textContent = message;
    $('#ledger-status').classList.toggle('error', error);
    if (error) $('#ledger-status').scrollIntoView({block: 'nearest'});
  }
  function ledgerControls() {
    const blind = review && review.stage !== 'revealed';
    $('#ledger-open').disabled = busy || !buttons.size || Boolean(blind);
    $('#ledger-open').textContent = ledgerPanel.hidden ? 'Review decisions' : 'Refresh decisions';
    $('#ledger-help').textContent = blind ? 'Finish your active baseline before opening prior decisions.' :
      'Open completed baseline decisions after practice. The dashboard reveals earlier outcomes.';
    $('#ledger-close').hidden = ledgerPanel.hidden;
    for (const input of ledger.querySelectorAll('#ledger-close, #ledger-panel button, select, input')) {
      input.disabled = busy;
    }
  }
  function hideJournal() {
    journal = null;
    $('#ledger-journal').hidden = true;
    $('#ledger-note').value = '';
    $('#ledger-notes').replaceChildren();
  }
  function hideLedger() {
    hideJournal();
    decisions = [];
    ledgerPanel.hidden = true;
    $('#ledger-rows').replaceChildren();
    ledgerNotice('');
    ledgerControls();
  }

  function periodKey(day) {
    if (period.value === 'month') return day.slice(0, 7);
    // Use UTC only for date arithmetic on the already assigned Pacific session day.
    const date = new Date(day + 'T00:00:00Z');
    date.setUTCDate(date.getUTCDate() - (date.getUTCDay() + 6) % 7);
    return date.toISOString().slice(0, 10);
  }
  function condition(row) {
    if (row.delta === null) return 'unknown';
    if (row.first === row.final) return 'unchanged';
    return row.delta > 0 ? 'gain' : row.delta < 0 ? 'loss' : 'tie';
  }
  function timeBucket(row) {
    const pt = shortTime.format(new Date(row.cutoff));
    return pt < '06:30' ? 'early' : pt < '09:00' ? 'open' : pt < '13:00' ? 'mid' : 'late';
  }
  function matchesFilters(row) {
    const market = $('#ledger-market').value;
    const time = $('#ledger-time').value;
    const arm = $('#ledger-arm').value;
    const result = $('#ledger-condition').value;
    return (period.value === 'all' || periodKey(row.session_day) === range.value)
      && (market === 'all' || market === row.symbol)
      && (time === 'all' || time === timeBucket(row))
      && (arm === 'all' || arm === row.arm || (arm === 'available' && row.gamma_available === true)
        || (arm === 'missing' && row.gamma_available === false))
      && (result === 'all' || condition(row) === result || (result === 'changed' && row.first !== row.final));
  }

  function counts(rows) {
    const scored = rows.filter(row => row.delta !== null);
    const tally = key => rows.filter(row => condition(row) === key).length;
    return {
      total: rows.length, paired: scored.length,
      first: scored.filter(row => row.first_actual === 'tests').length,
      final: scored.filter(row => row.final_actual === 'tests').length,
      net: scored.reduce((sum, row) => sum + row.delta, 0),
      gains: tally('gain'), losses: tally('loss'), ties: tally('tie'),
      unchanged: tally('unchanged'), unknown: tally('unknown'),
    };
  }
  function netLabel(values) {
    if (incomplete || values.unknown || !values.paired) return '—';
    return values.net > 0 ? '+' + values.net : String(values.net);
  }
  function metric(label, value, denominator) {
    const item = node('div');
    item.append(node('span', label), node('strong', denominator ? value + ' / ' + denominator : value));
    if (denominator) {
      const bar = node('progress');
      bar.max = denominator;
      bar.value = value;
      bar.setAttribute('aria-label', label);
      item.append(bar);
    }
    return item;
  }
  function groupSummary(rows, arm) {
    const group = rows.filter(row => row.arm === arm);
    const values = counts(group);
    const block = node('div');
    block.append(node('b', arm === 'gamma' ? 'Gamma assigned' : 'Chart only'));
    const availability = arm === 'gamma' ? ' · ' + group.filter(r => r.gamma_available).length + ' with levels' : '';
    block.append(node('span', values.paired + ' of ' + values.total + ' paired' + availability));
    if (values.paired) {
      block.append(node('span', 'First ' + values.first + ' → final ' + values.final + ' · Net ' + netLabel(values)));
    }
    return block;
  }
  function showTotals(rows) {
    const included = rows.filter(row => !row.duplicate);
    const totals = counts(included);
    const caption = $('#ledger-caption');
    caption.dataset.source = sourceFilter.value;
    const filters = [...ledger.querySelectorAll('.ledger-filters select')].filter(el =>
      el !== sourceFilter && el !== period && (el !== range || period.value !== 'all') && el.value !== 'all');
    const summary = filters.map(el => el.selectedOptions[0]?.textContent).filter(Boolean);
    caption.textContent = [sourceFilter.value === 'synthetic' ? 'Synthetic practice only' : 'Saved captures only',
      ...(summary.length ? summary : ['All decisions']), 'Pacific time'].join(' · ');
    $('#ledger-metrics').replaceChildren(
      metric('Distinct sessions', totals.total),
      metric('First tests / paired', totals.paired ? totals.first : '—', totals.paired),
      metric('Final tests / paired', totals.paired ? totals.final : '—', totals.paired),
      metric('Net tests', netLabel(totals)));
    $('#ledger-groups').replaceChildren(groupSummary(included, 'chart'), groupSummary(included, 'gamma'));
    $('#ledger-coverage').textContent = [totals.gains + ' gained', totals.losses + ' lost',
      totals.ties + ' tied', totals.unchanged + ' unchanged', totals.unknown + ' unknown',
      (rows.length - totals.total) + ' repeat sessions excluded'].join(' · ');
  }

  function showJournal(row) {
    journal = row;
    $('#ledger-journal').hidden = false;
    $('#ledger-journal-title').textContent = 'Journal · ' + row.symbol + ' · ' + clock.format(new Date(row.cutoff)) + ' PT';
    $('#ledger-notes').replaceChildren(...row.notes.map(note => {
      const entry = node('li');
      entry.append(node('time', clock.format(new Date(note.at)) + ' PT'), note.text);
      return entry;
    }));
    $('#ledger-note').value = '';
    $('#ledger-note').focus();
  }
  function ledgerTask(task) {
    return perform(async () => {
      ledgerNotice('');
      try { await task(); }
      catch (error) { ledgerNotice(error.message, true); }
    });
  }
  function openRecord(row) {
    return ledgerTask(async () => {
      const record = await api('baseline/receipt/' + encodeURIComponent(row.id));
      if (record.id !== row.id || record.sha256 !== row.sha256) throw new Error('Record changed. Refresh decisions before opening it.');
      renderBaseline({...record, stage: 'revealed'});
      const label = $('#baseline-archived');
      label.hidden = false;
      label.textContent = 'Archived decision · v' + row.version + ' · ' + (row.synthetic ? 'Synthetic' : 'Saved') +
        ' · ' + row.contract + ' · Capture ' + record.capture_sha256.slice(0, 12) +
        '. The session selector above applies only to a new review. ';
      const back = node('a', 'Back to ledger');
      back.href = '#ledger';
      label.append(back);
      label.scrollIntoView({block: 'start'});
    });
  }
  function renderDecision(row) {
    const item = node('div', null, 'ledger-row');
    item.dataset.key = row.id;
    const session = node('div', row.symbol + ' · ' + clock.format(new Date(row.cutoff)) + ' PT');
    session.append(node('small', row.contract + ' · v' + row.version + ' · ' + row.id.slice(0, 8)));
    if (row.duplicate) session.append(node('small', 'Repeat session · excluded', 'duplicate'));
    const choices = node('div', price(row.first) + ' → ' + price(row.final));
    choices.append(node('small', row.arm === 'chart' ? 'Chart only' :
      row.gamma_available ? 'Gamma with levels' : 'Gamma without levels'));
    const status = condition(row);
    const labels = {gain: 'Gained a test', loss: 'Lost a test', tie: 'Tied', unchanged: 'Unchanged', unknown: 'Unknown'};
    const verdict = node('div', labels[status], status);
    const closest = row.closest_actual === 'tests' ? 'tested' : row.closest_actual === 'no_test' ? 'no test' : 'unknown';
    verdict.append(node('small', 'Closest · ' + closest));
    const actions = node('div', null, 'actions');
    const inspect = node('button', 'Review', 'review');
    inspect.addEventListener('click', () => openRecord(row));
    const notes = node('button', 'Journal (' + row.notes.length + ')', 'journal');
    notes.addEventListener('click', () => showJournal(row));
    actions.append(inspect, notes);
    item.append(session, choices, verdict, actions);
    return item;
  }

  function showLedger(resetRange) {
    hideJournal();
    const sourceRows = decisions.filter(row => row.synthetic === (sourceFilter.value === 'synthetic'));
    $('#ledger-range-label').hidden = period.value === 'all';
    if (resetRange && period.value !== 'all') {
      const keys = [...new Set(sourceRows.map(row => periodKey(row.session_day)))].sort().reverse();
      range.replaceChildren(...keys.map(key => {
        const option = node('option', period.value === 'week' ? 'Week of ' + key : key);
        option.value = key;
        return option;
      }));
    }
    const rows = sourceRows.filter(matchesFilters);
    showTotals(rows);
    const list = $('#ledger-rows');
    list.replaceChildren(...rows.map(renderDecision));
    if (!rows.length) list.append(node('p', 'No completed decisions match these filters. Try another source or date.'));
  }

  sourceFilter.value = 'saved';
  ledger.querySelector('.ledger-filters').addEventListener('change', event => {
    ledgerNotice('');
    showLedger(event.target === period || event.target === sourceFilter);
  });
  $('#ledger-close').addEventListener('click', hideLedger);
  $('#ledger-open').addEventListener('click', () => ledgerTask(async () => {
    const previous = range.value;
    hideLedger();
    ledgerNotice('Checking decision records…');
    const data = await api('ledger');
    decisions = data.rows;
    incomplete = Boolean(data.invalid);
    $('#ledger-warning').textContent = [
      data.pending ? data.pending + ' unfinished reviews' : '',
      data.invalid ? data.invalid + ' invalid items excluded. History is incomplete.' : '',
    ].filter(Boolean).join(' · ');
    showLedger(true);
    if (period.value !== 'all' && [...range.options].some(option => option.value === previous)) {
      range.value = previous;
      showLedger(false);
    }
    ledgerPanel.hidden = false;
    ledgerNotice('');
  }));
  $('#ledger-note-form').addEventListener('submit', event => {
    event.preventDefault();
    if (!journal) return;
    ledgerTask(async () => {
      const row = journal;
      const note = await api('ledger/note', {id: row.id, text: $('#ledger-note').value.trim()});
      row.notes.push(note);
      const line = [...$('#ledger-rows').children].find(item => item.dataset.key === row.id);
      if (line) line.querySelector('.journal').textContent = 'Journal (' + row.notes.length + ')';
      showJournal(row);
      ledgerNotice('Note saved locally.');
    });
  });
  $('#ledger-print').addEventListener('click', () => window.print());
  $('#ledger-export').addEventListener('click', () => ledgerTask(async () => {
    download(await api('ledger/export', undefined, true), 'decision-ledger.json');
    ledgerNotice('Full private export downloaded. Protect records and notes according to your data permissions.');
  }));

  function refresh() {
    return perform(async () => {
      notice('Loading local sessions…');
      const result = await api('workspace');
      captures = result.captures;
      selected = result.preferences.captures.filter(id => captures.some(item => item.id === id));
      mode = result.preferences.mode;
      document.title = 'Research workspace · Wind Tunnel ' + result.version;
      library();
      renderTools();
      renderHistory(result.receipts, result.unavailable);
      notice(selected.length === result.preferences.captures.length ? '' :
        'Some previous selections are missing. Check the registered sessions before opening a tool.',
        selected.length !== result.preferences.captures.length);
    });
  }
  $('#refresh').addEventListener('click', refresh);
  $('#clear').addEventListener('click', () => choose([]));
  $('#close').addEventListener('click', () => {
    if (!window.confirm('End open tool tabs? Unsaved choices in those sessions will be lost. The baseline and saved records will remain.')) return;
    perform(async () => {
      await api('close', {});
      notice('Tool sessions ended. You can open a new session here.');
    });
  });
  refresh();
})();
