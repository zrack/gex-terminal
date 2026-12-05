(function decisionPage(){
  'use strict';
  const key = `gex.decision-brief.capability:${location.origin}`;
  let capability = new URLSearchParams(location.hash.slice(1)).get('cap');
  try {
    if (capability) sessionStorage.setItem(key, capability);
    else capability = sessionStorage.getItem(key);
  } catch (_) { /* A fresh launch link also works without browser storage. */ }
  if (capability) history.replaceState(null, '', location.pathname + location.search);
  const api = '/api/decision-brief';
  const fmt = value => value.toLocaleString('en-US', {maximumFractionDigits: 4});
  const sign = value => ({'-1': 'negative', 0: 'flat', 1: 'positive'})[value];
  const call = value => value === 'tests' ? 'Tests' : 'No test';
  async function apiRequest(path, data, download = false) {
    const options = {headers: {'X-GEX-Capability': capability || ''}};
    if (data !== undefined) {
      options.method = 'POST';
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(data);
    }
    const response = await fetch(api + path, options);
    if (!response.ok) {
      const error = await response.json();
      throw Error(error.error?.message || error.message || 'The local request failed.');
    }
    return download ? response.blob() : response.json();
  }

  function downloadReceipt(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function renderLevelMap($, brief) {
    const {level, spot, distance_ticks: ticks, test_rule: rule} = brief;
    const band = rule.tick_size * rule.tolerance_ticks;
    const padding = Math.max(2 * rule.tick_size, Math.abs(level - spot) * 0.12);
    const low = Math.floor((Math.min(spot, level - band) - padding) / rule.tick_size) * rule.tick_size;
    const high = Math.ceil((Math.max(spot, level + band) + padding) / rule.tick_size) * rule.tick_size;
    const position = price => (100 * (price - low) / (high - low)) + '%';
    const scale = $('scale').style;
    scale.setProperty('--spot-position', position(spot));
    scale.setProperty('--wall-position', position(level));
    scale.setProperty('--band-start', position(level - band));
    scale.setProperty('--band-end', position(level + band));
    $('level').textContent = fmt(level);
    $('spot').textContent = fmt(spot);
    $('scale-min').textContent = fmt(low);
    $('scale-max').textContent = fmt(high);
    $('band').textContent = `Test band ${fmt(level - band)}–${fmt(level + band)}`;
    const units = Math.abs(ticks) === 1 ? 'tick' : 'ticks';
    $('distance').textContent = ticks === 0 ? 'Wall at spot' : `Wall ${fmt(Math.abs(ticks))} ${units} ${ticks > 0 ? 'above' : 'below'} spot`;
    $('source').textContent = [brief.underlying_provider, brief.underlying_contract_id, brief.price_basis].filter(Boolean).join(' · ');
  }

  let chartUnit = 'price';
  const ordinate = (price, brief) => chartUnit === 'ticks' ? (price - brief.level) / brief.test_rule.tick_size : price;

  function plotRange(brief, outcome) {
    const tick = brief.test_rule.tick_size;
    const band = tick * brief.test_rule.tolerance_ticks;
    const low = Math.min(brief.level - band, brief.spot, outcome.low ?? brief.spot);
    const high = Math.max(brief.level + band, brief.spot, outcome.high ?? brief.spot);
    const padding = Math.max(tick, (high - low) * 0.12);
    return [ordinate(low - padding, brief), ordinate(high + padding, brief)];
  }

  function priceChart(plot, brief, outcome, range) {
    const anchor = Date.parse(brief.cutoff);
    const elapsed = point => (Date.parse(point.as_of) - anchor) / 60000;
    const horizon = brief.test_rule.horizon_minutes;
    const band = brief.test_rule.tick_size * brief.test_rule.tolerance_ticks;
    const y = price => ordinate(price, brief);
    function markers(name, points, marker) {
      return {type: 'scatter', mode: 'markers', name, x: points.map(elapsed), y: points.map(p => y(p.price)),
        text: points.map(p => `${name} · #${p.sequence}<br>${p.as_of}<br>${brief.symbol} ${fmt(p.price)}`),
        hovertemplate: '%{text}<extra></extra>', cliponaxis: false, marker};
    }
    const points = outcome.price_path;
    const traces = [markers('Spot at flip', points.slice(0, 1), {symbol: 'square-open', size: 9, color: '#e2edf5'}),
      markers('Recorded price', points.slice(1), {size: points.length > 100 ? 4 : 7, color: '#65d9e8'})];
    if (outcome.first_test) {
      traces.push(markers('First test', [outcome.first_test], {symbol: 'diamond', size: 11, color: '#ffc25a',
        line: {color: '#18202a', width: 1}}));
    }
    const line = {type: 'line', xref: 'paper', x0: 0, x1: 1, y0: y(brief.level), y1: y(brief.level),
      layer: 'below', line: {color: '#dda952', dash: 'dot', width: 1}};
    const area = {type: 'rect', xref: 'paper', x0: 0, x1: 1, y0: y(brief.level - band), y1: y(brief.level + band),
      layer: 'below', fillcolor: 'rgba(255,194,90,.16)', line: {width: 0}};
    const axis = {fixedrange: true, zeroline: false, gridcolor: '#283744', tickfont: {size: 11}};
    return Plotly.react(plot, traces, {height: 208, width: plot.clientWidth,
      margin: {t: 12, b: 34, l: 58, r: 22}, showlegend: false, hovermode: 'closest',
      paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: '#0b141d', font: {family: 'system-ui', color: '#b0c2d0'},
      xaxis: {...axis, range: [0, horizon], tickvals: [0, horizon / 3, 2 * horizon / 3, horizon],
        ticktext: ['Flip', '10 min', '20 min', horizon + ' min']},
      yaxis: {...axis, range, ticklabelstandoff: 7, nticks: 5, separatethousands: true},
      shapes: [area, line]}, {displayModeBar: false, scrollZoom: false, displaylogo: false});
  }

  function createView(option, multiple) {
    const slot = option.value;
    const market = option.dataset.symbol;
    const label = option.textContent;
    const query = new URLSearchParams(slot === market ? {symbol: market} : {session: slot});
    const prefix = multiple ? slot.toLowerCase() + '-' : '';
    const panel = document.createElement('article');
    panel.hidden = true;
    const template = document.getElementById('decision-template');
    panel.innerHTML = template.innerHTML.replaceAll('{{market}}', market)
      .replaceAll('{{prefix}}', prefix).replaceAll('{{session_label}}', label);
    document.getElementById('brief-panels').append(panel);
    panel.setAttribute('aria-label', label + ' decision brief');
    const $ = id => document.getElementById(prefix + id);
    let state;
    let busy = false;

    const request = (path, data, download) => apiRequest(path + '?' + query, data, download);

    function render(next) {
      state = next;
      const b = state.brief;
      const c = state.commit;
      $('content').hidden = false;
      $('context').textContent = `Saved ${b.symbol} · ${b.capture_sha256.slice(0, 12)} · Flip #${b.sequence} · ${b.cutoff}`;
      renderLevelMap($, b);
      $('regime').textContent = b.model;
      const alt = b.without_update;
      for (const [id, value] of [['sign-before', b.sign_before], ['sign-at', b.sign_after], ['sign-removed', alt?.net_sign]]) {
        const word = sign(value) || 'Unavailable';
        $(id).textContent = word;
        $(id).dataset.sign = word;
      }
      const event = `${b.event.type.replaceAll('_', ' ')}${b.event.contract_id ? ` on ${b.event.contract_id}` : ''}`;
      $('removal').textContent = alt
        ? `Remove the ${event} at the same cutoff. Net GEX becomes ${sign(alt.net_sign)} and the wall ${alt.gamma_wall == null ? 'is unavailable' : alt.gamma_wall === b.level ? `stays at ${fmt(b.level)}` : `moves to ${fmt(alt.gamma_wall)}`}.`
        : `Removing the ${event} leaves the wall unavailable. ${b.removal_reason || ''}`;
      $('driver').textContent = b.driver ? `Largest contract change: ${b.driver.contract_id} (${b.driver.option_type}, strike ${fmt(b.driver.strike)}), ${b.driver.delta_gex > 0 ? '+' : ''}${fmt(b.driver.delta_gex)} USD per 1% move.` : '';
      $('models').textContent = Object.entries(b.models).map(([name, m]) => {
        const label = name === 'open_interest' ? 'Open interest' : 'Raw trade volume';
        return m.summary ? `${label}: ${sign(m.summary.net_sign)} net GEX, wall ${m.summary.gamma_wall == null ? 'unavailable' : fmt(m.summary.gamma_wall)}.` : `${label}: unavailable at this cutoff.`;
      }).join(' ');
      const band = b.test_rule.tick_size * b.test_rule.tolerance_ticks;
      $('rule').textContent = `A test requires a recorded ${b.symbol} price from ${fmt(b.level - band)} to ${fmt(b.level + band)}, inclusive, after the flip and through minute 30. A no-test score requires the full window and price gaps of five minutes or less.`;
      for (const group of ['attention', 'forecast']) {
        $(group).disabled = !!c;
        if (c) panel.querySelector(`input[name="${group}"][value="${c[group]}"]`).checked = true;
      }
      $('committed').hidden = !c;
      $('committed').textContent = c ? `${c.attention === 'watch' ? 'Watch' : 'Pass'} · ${call(c.forecast)} · Committed ${c.committed_at}` : '';
      $('submit').hidden = !!state.outcome;
      $('submit').textContent = c ? 'Retry reveal' : 'Commit and reveal';
      $('outcome').hidden = !state.outcome;
      if (state.outcome) renderOutcome(state.outcome);
      $('save-form').hidden = !!state.receipt_sha256;
      $('export').hidden = !state.receipt_sha256;
    }

    let plottedOutcome, plotSettings;
    const plot = $('plot');
    function drawOutcome() {
      const outcome = state?.outcome;
      const width = plot.clientWidth;
      if (!outcome || !width || !window.Plotly) return;
      const ranges = chartUnit === 'ticks' && picker.value === compareMode
        ? pairViews.filter(view => view.revealed).map(view => view.range())
        : [plotRange(state.brief, outcome)];
      const range = [Math.min(...ranges.map(r => r[0])), Math.max(...ranges.map(r => r[1]))];
      const settings = [width, chartUnit, ...range].join('/');
      $('unit').value = chartUnit;
      const unitLabel = chartUnit === 'price' ? 'Price' : 'Ticks from wall';
      $('chart-unit-note').textContent = chartUnit === 'ticks'
        ? (ranges.length === 2 ? 'Both charts use the same tick scale. Zero is the wall.' : 'Zero is the frozen wall.') : '';
      plot.setAttribute('aria-label', `${state.brief.symbol} ${unitLabel.toLowerCase()} for 30 minutes. ${$('verdict').textContent}. Exact prices follow in the table.`);
      if (plottedOutcome === outcome && plotSettings === settings) return;
      plottedOutcome = outcome;
      plotSettings = settings;
      priceChart(plot, state.brief, outcome, range).catch(() => {
        plottedOutcome = null;
        $('chart-note').textContent = 'Chart unavailable. Inspect the recorded prices below.';
      });
    }
    new ResizeObserver(drawOutcome).observe(plot);
    $('unit').addEventListener('change', () => {
      chartUnit = $('unit').value;
      pairViews.forEach(view => view.drawOutcome());
    });

    function renderOutcome(o) {
      $('verdict').textContent = o.actual == null ? 'Unscored' : `${o.actual === 'tests' ? 'Level tested' : 'No test observed'} · Forecast ${o.correct ? 'correct' : 'missed'}`;
      const first = o.first_test;
      $('test-key').hidden = !first;
      $('unit').disabled = !window.Plotly;
      $('chart-note').textContent = window.Plotly
        ? (o.sampling === 'all_matching_updates' ? 'Points show individual updates.' : 'Points show recorded minute extrema.')
          + ' The square marks the cutoff price.'
        : 'Chart unavailable. Inspect the recorded prices below.';
      pairViews.forEach(view => view.drawOutcome());
      $('observation').textContent = [o.reason, first && `First price in the band was ${fmt(first.price)} at ${first.as_of} (update #${first.sequence}).`,
        o.low != null && `Observed range ${fmt(o.low)}–${fmt(o.high)}.`].filter(Boolean).join(' ');
      $('coverage').textContent = `${fmt(o.observations)} matching price updates · ${o.underlying_contract_id || 'Contract ID unavailable'} · ${o.price_bases.join(', ') || 'No matching price source'} · Largest observation gap including window edges ${fmt(o.largest_gap_seconds)}s · Horizon ${o.target}.`;
      $('prices').replaceChildren(...o.price_path.map(p => {
        const row = document.createElement('tr');
        for (const item of [p.as_of, p.sequence, fmt(p.price)]) row.insertCell().textContent = item;
        return row;
      }));
      $('sampling').textContent = `First row is the cutoff anchor. ${o.sampling === 'all_matching_updates' ? 'All matching updates shown.' : 'Minute extrema shown. Every matching update was checked.'}`;
    }

    async function loadContributions() {
      const target = $('contributions');
      const retry = $('retry-contributions');
      retry.hidden = true;
      try {
        const report = await request('/contributions');
        const brief = state.brief;
        if (report.capture_sha256 !== brief.capture_sha256 || report.sequence !== brief.sequence || report.symbol !== brief.symbol) {
          throw Error('The contribution chart belongs to a different capture or flip.');
        }
        window.renderStrikeContributions(target, report);
      } catch (error) {
        target.textContent = 'Strike contributions unavailable. ' + error.message;
        retry.hidden = false;
      }
    }
    $('retry-contributions').addEventListener('click', () => perform(loadContributions));

    async function listReceipts() {
      const {receipts} = await request('/receipts');
      const select = $('receipts');
      select.replaceChildren(...receipts.map(r => new Option(`${r.name ? `${r.name} · ` : ''}${r.created_at} · ${r.id.slice(0, 12)}`, r.id)));
      $('open-form').hidden = !receipts.length;
      $('empty').textContent = receipts.length ? 'Reopening restores the decision recorded in that receipt.' : 'No saved decisions for this capture and flip.';
    }

    async function perform(action) {
      if (busy) return;
      busy = true;
      updateComparisonControls();
      for (const button of panel.querySelectorAll('button')) button.disabled = true;
      $('notice').classList.remove('error');
      $('notice').textContent = 'Working…';
      try { $('notice').textContent = (await action()) || ''; }
      catch (error) {
        const message = error.message;
        // A commit can succeed before the reveal or the response fails.
        try { render(await request('')); } catch (_) { /* Keep the original error visible. */ }
        $('notice').classList.add('error');
        $('notice').textContent = message;
      } finally {
        busy = false;
        for (const button of panel.querySelectorAll('button')) button.disabled = false;
        refreshComparison();
      }
    }

    $('decision-form').addEventListener('submit', e => {
      e.preventDefault();
      const values = state.commit || Object.fromEntries(new FormData(e.target));
      perform(async () => {
        render(await request('/commit', {attention: values.attention, forecast: values.forecast}));
        if (!panel.hidden) $('outcome-title').focus();
        await listReceipts();
      });
    });
    $('save-form').addEventListener('submit', e => {
      e.preventDefault();
      perform(async () => {
        const {id} = await request('/save', {name: $('name').value});
        render({...state, receipt_sha256: id});
        await listReceipts();
        return `Saved receipt ${id.slice(0, 12)}.`;
      });
    });
    $('open-form').addEventListener('submit', e => {
      e.preventDefault();
      perform(async () => {
        render(await request('/reopen', {id: $('receipts').value}));
        if (!panel.hidden) $('outcome-title').focus();
        await listReceipts();
        return 'Receipt verified. The original decision and outcome reproduced exactly.';
      });
    });
    $('export').addEventListener('click', () => perform(async () => {
      const blob = await request(`/receipts/${state.receipt_sha256}/export`, undefined, true);
      downloadReceipt(blob, `${state.brief.symbol.toLowerCase()}-decision-${state.receipt_sha256.slice(0, 12)}.json`);
      return 'Receipt downloaded.';
    }));

    return {
      panel, render, listReceipts, drawOutcome,
      range() { return plotRange(state.brief, state.outcome); },
      get ready() { return !!state; },
      get revealed() { return !!state?.outcome; },
      get busy() { return busy; },
      open() {
        if (!state) perform(async () => {
          render(await request(''));
          await loadContributions();
          await listReceipts();
        });
      }
    };
  }

  const picker = document.getElementById('market');
  const options = Array.from(picker.options);
  const views = new Map(options.map(option => [option.value, createView(option, options.length > 1)]));
  const markets = options.map(option => option.dataset.symbol);
  const sameMarket = markets.length === 2 && markets[0] === markets[1];
  const pairLabel = sameMarket ? `${markets[0]} sessions` : markets.join(' and ');
  const filenamePrefix = markets.join('-').toLowerCase();
  const $ = id => document.getElementById(id);
  const compareMode = 'compare';
  const pairViews = Array.from(views.values());
  let comparisonId = null;
  let comparisonBusy = false;
  let inventoryVersion = 0;

  function updateComparisonControls() {
    if (picker.value !== compareMode) return;
    const bothRevealed = pairViews.every(view => view.revealed);
    const canAct = !comparisonBusy && pairViews.every(view => view.ready && !view.busy);
    $('comparison-guide').hidden = bothRevealed;
    $('comparison-save').hidden = !!comparisonId;
    $('comparison-save').querySelector('button').disabled = !canAct || !bothRevealed;
    $('comparison-download').hidden = !comparisonId;
    $('comparison-download').disabled = !canAct;
    $('comparison-open').querySelector('button').disabled = !canAct;
  }

  async function refreshComparison() {
    const version = ++inventoryVersion;
    updateComparisonControls();
    if (picker.value !== compareMode || comparisonBusy || pairViews.some(view => !view.ready || view.busy)) return;
    try {
      const data = await apiRequest('/comparison');
      if (version !== inventoryVersion) return;
      comparisonId = data.receipt_sha256;
      const select = $('comparison-saved');
      const previous = select.value;
      select.replaceChildren(...data.receipts.map(r => new Option(`${r.name ? r.name + ' · ' : ''}${r.created_at} · ${r.id.slice(0, 12)}`, r.id)));
      if (data.receipts.some(r => r.id === previous)) select.value = previous;
      $('comparison-open').hidden = !data.receipts.length;
      updateComparisonControls();
    } catch (error) {
      if (version === inventoryVersion) $('comparison-status').textContent = error.message;
    }
  }

  async function performComparison(action) {
    if (comparisonBusy || pairViews.some(view => view.busy || !view.ready)) return;
    comparisonBusy = true;
    ++inventoryVersion;
    picker.disabled = true;
    $('brief-panels').inert = true;
    updateComparisonControls();
    const notice = $('comparison-status');
    notice.classList.remove('error');
    notice.textContent = 'Working…';
    try { notice.textContent = await action(); }
    catch (error) {
      notice.classList.add('error');
      notice.textContent = error.message;
    } finally {
      comparisonBusy = false;
      picker.disabled = false;
      $('brief-panels').inert = false;
      await refreshComparison();
    }
  }

  $('comparison-save').addEventListener('submit', event => {
    event.preventDefault();
    performComparison(async () => {
      const result = await apiRequest('/comparison/save', {name: $('comparison-name').value});
      comparisonId = result.id;
      return `Saved comparison ${comparisonId.slice(0, 12)}.`;
    });
  });
  $('comparison-open').addEventListener('submit', event => {
    event.preventDefault();
    performComparison(async () => {
      const result = await apiRequest('/comparison/reopen', {id: $('comparison-saved').value});
      comparisonId = result.id;
      for (const [slot, view] of views) view.render(result.briefs[slot]);
      await Promise.all(pairViews.map(view => view.listReceipts()));
      return 'Both decisions and outcomes reproduced exactly.';
    });
  });
  $('comparison-download').addEventListener('click', () => performComparison(async () => {
    const blob = await apiRequest(`/comparison/receipts/${comparisonId}/export`, undefined, true);
    downloadReceipt(blob, `${filenamePrefix}-decision-comparison-${comparisonId.slice(0, 12)}.json`);
    return 'Comparison receipt downloaded.';
  }));

  function selectMarket() {
    const selected = picker.value;
    const comparing = selected === compareMode;
    const label = picker.selectedOptions[0].textContent;
    const heading = comparing ? (sameMarket ? `Compare ${pairLabel}` : `${pairLabel} decision briefs`) : `${label} decision brief`;
    document.title = `${heading} · GEX Wind Tunnel`;
    $('brief-heading').textContent = heading;
    $('brief').classList.toggle('comparing', comparing);
    $('comparison-receipt').hidden = !comparing;
    for (const [slot, view] of views) {
      view.panel.hidden = !comparing && slot !== selected;
      if (!view.panel.hidden) { view.open(); view.drawOutcome(); }
    }
    refreshComparison();
  }
  if (views.size === 2) {
    picker.add(new Option(pairLabel + ' side by side', compareMode));
    $('comparison-name').value = sameMarket ? `${markets[0]} session comparison` : pairLabel + ' decision comparison';
    if (sameMarket || new URLSearchParams(location.search).get('view') === compareMode) picker.value = compareMode;
  }
  $('market-picker').hidden = views.size < 2;
  picker.addEventListener('change', selectMarket);
  selectMarket();
})();
