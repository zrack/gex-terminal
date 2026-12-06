(() => {
  'use strict';
  function bindWatchlist(panel, symbol, token) {
    const $ = id => panel.querySelector('#' + id);
    let state;
    let busy = false;
    const fmt = n => n.toLocaleString('en-US', {maximumFractionDigits: 4});
    const gex = n => n === null ? 'unavailable' : n.toLocaleString('en-US', {maximumFractionDigits: 1, signDisplay: 'exceptZero'});
    const roles = values => values.map(role => role[0].toUpperCase() + role.slice(1)).join(' / ');
    const node = (tag, value) => {
      const element = document.createElement(tag);
      if (value !== undefined) element.textContent = value;
      return element;
    };
    async function api(path, data, blob = false) {
      const options = {headers: {'X-GEX-Capability': token || ''}};
      if (data !== undefined) {
        options.method = 'POST';
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(data);
      }
      const response = await fetch('/api/level-watchlist' + path + '?symbol=' + symbol, options);
      if (!response.ok) throw Error((await response.json()).error?.message || 'The local request failed.');
      return blob ? response.blob() : response.json();
    }
    async function action(fn) {
      if (busy) return;
      busy = true;
      panel.setAttribute('aria-busy', 'true');
      $('notice').classList.remove('error');
      $('notice').textContent = 'Working…';
      try {
        $('notice').textContent = await fn() || '';
      } catch (error) {
        $('notice').textContent = error.message;
        $('notice').classList.add('error');
      } finally {
        busy = false;
        panel.removeAttribute('aria-busy');
      }
    }

    function wallCard(wall) {
      const card = node('div');
      card.className = 'wall';
      const label = node('label');
      const radio = node('input');
      radio.type = 'radio';
      radio.name = 'level';
      radio.value = wall.level;
      radio.checked = wall.level === (state.watch_pick || state.distance_pick)?.level;
      radio.disabled = Boolean(state.watch_pick);
      radio.addEventListener('change', () => { $('lock').disabled = false; });
      label.append(radio, node('strong', fmt(wall.level)));
      const distance = wall.distance_ticks;
      card.append(label, node('p', distance === 0 ? 'At spot' :
        fmt(Math.abs(distance)) + ' ticks ' + (distance > 0 ? 'above' : 'below') + ' spot'));
      if (!wall.roles) return card;
      const heading = node('p', roles(wall.roles) + ' wall');
      heading.className = 'roles';
      const remaining = wall.without_update_roles;
      const removal = remaining === null ? 'Unavailable. ' + state.removal_reason :
        remaining.length ? roles(remaining) + ' wall' : 'No wall at this price';
      const details = node('details');
      const list = node('ul');
      for (const driver of wall.drivers) {
        list.append(node('li', driver.provider + ' · ' + driver.contract_id + ' (' + driver.option_type +
          ') · GEX ' + gex(driver.net_gex) + ' · change ' + gex(driver.delta_gex)));
      }
      details.append(node('summary', 'Contract drivers (' + wall.drivers.length + ')'), list);
      card.append(heading, node('p', 'Without the flip update · ' + removal));
      const lead = wall.drivers[0];
      if (lead) card.append(node('p', lead.delta_gex
        ? lead.contract_id + ' changed GEX by ' + gex(lead.delta_gex) + '.'
        : lead.contract_id + ' held ' + gex(lead.net_gex) + ' GEX through the flip.'));
      card.append(details);
      return card;
    }

    function renderOutcome(outcome) {
      const names = {'1': 'Gained one test', '-1': 'Lost one test', '0': 'Tied closest'};
      $('score').textContent = names[outcome.delta_vs_closest] || 'Comparison unresolved';
      const score = n => n === null ? 'unresolved' : n + '/1';
      $('score-detail').textContent = 'Your Watch ' + fmt(state.watch_pick.level) + ' · ' + score(outcome.watch_score) +
        '     |     Closest ' + fmt(outcome.closest_level) + ' · ' + score(outcome.closest_score) +
        '     |     Distance pick ' + fmt(state.distance_pick.level) + ' · ' + score(outcome.distance_score);
      const observation = outcome.observation;
      $('wall-tests').replaceChildren();
      const traces = [];
      const start = Date.parse(state.cutoff);
      const minutes = point => (Date.parse(point.as_of) - start) / 60000;
      for (const [index, wall] of outcome.walls.entries()) {
        const row = node('tr');
        const label = wall.actual === null ? 'Unresolved' : wall.actual === 'tests' ? 'Tested' : 'No test';
        for (const value of [fmt(wall.level), roles(state.candidates[index].roles), label,
                             wall.actual === null ? wall.reason : wall.first_test?.as_of || '—']) row.append(node('td', value));
        $('wall-tests').append(row);
        const color = wall.level === state.watch_pick.level ? '#ffbd35' : '#9daec7';
        traces.push({x: [0, 30], y: [wall.level, wall.level], mode: 'lines', name: fmt(wall.level),
          line: {color, dash: 'dash', width: 1.5}});
        if (wall.actual === 'tests') traces.push({x: [minutes(wall.first_test)], y: [wall.first_test.price],
          mode: 'markers', name: 'First test of ' + fmt(wall.level), marker: {size: 11, symbol: 'diamond', color}});
      }
      const x = [], y = [];
      let previous = null;
      for (const point of observation.price_path) {
        const at = minutes(point);
        if (previous !== null && (at - previous) * 60 > state.test_rule.max_gap_seconds_for_no_test) {
          x.push(null);
          y.push(null);
        }
        x.push(at);
        y.push(point.price);
        previous = at;
      }
      traces.unshift({x, y,
        mode: 'lines+markers', marker: {size: 4}, line: {color: '#37cee9'}, name: 'Observed ' + state.symbol});
      Plotly.react($('path'), traces, {paper_bgcolor: '#0b1520', plot_bgcolor: '#0b1520', font: {color: '#c2d1e5'},
        margin: {l: 64, r: 16, t: 12, b: 48}, showlegend: false, hovermode: 'closest',
        xaxis: {title: {text: 'Minutes after flip'}, range: [-0.25, 30.25], gridcolor: '#253849'},
        yaxis: {title: {text: state.symbol + ' price'}, gridcolor: '#253849', automargin: true}},
        {responsive: true, displayModeBar: false});
      $('coverage').textContent = fmt(observation.observations) + ' matching price observations · ' +
        state.price_basis + ' · Largest gap ' + fmt(observation.largest_gap_seconds) + ' s';
    }

    function render(next) {
      state = next;
      const blind = state.stage === 'distance';
      const revealed = state.stage === 'revealed';
      $('selection').hidden = false;
      $('capture').textContent = 'Capture ' + state.capture_sha256.slice(0, 12) + ' · Flip ' + state.sequence +
        ' · ' + state.cutoff + (state.underlying_contract_id ? ' · ' + state.underlying_contract_id : '');
      $('spot').textContent = fmt(state.spot);
      $('step').textContent = blind ? 'Pick by distance' : revealed ? 'Locked Watch · ' + fmt(state.watch_pick.level) : 'Review the drivers';
      $('guide').textContent = blind ? 'Choose one price to watch for the next 30 minutes. Equal distances rank the lower price first.' :
        'Distance pick ' + fmt(state.distance_pick.level) + (revealed ? '' : ' · Keep it or switch before revealing the price path.');
      if (state.candidates.length === 1) $('guide').textContent += ' This flip has one distinct wall price.';
      $('event').hidden = blind;
      if (!blind) $('event').textContent = state.model + ' · Flip update ' + state.event.type +
        (state.event.contract_id ? ' · ' + state.event.contract_id : '') + ' · GEX in USD per 1% ' + state.symbol + ' move';
      $('levels').replaceChildren(...state.candidates.map(wallCard));
      $('lock').hidden = revealed;
      $('lock').textContent = blind ? 'Lock distance pick and see drivers' :
        state.stage === 'locked' ? 'Reveal locked Watch' : 'Lock Watch and reveal';
      $('lock').disabled = blind;
      $('outcome').hidden = !revealed;
      if (revealed && panel.isConnected) renderOutcome(state.outcome);
      $('save').hidden = !revealed || Boolean(state.receipt_sha256);
      $('download').hidden = !state.receipt_sha256;
    }

    async function receipts() {
      const rows = await api('/receipts');
      $('reopen').hidden = !rows.length;
      $('receipts').hidden = !rows.length && state.stage !== 'revealed';
      $('saved').replaceChildren(...rows.map(row => new Option(
        (row.name ? row.name + ' · ' : '') + row.created_at + ' · ' + row.id.slice(0, 8), row.id)));
      if (state.receipt_sha256) $('saved').value = state.receipt_sha256;
    }
    $('pick').addEventListener('submit', event => {
      event.preventDefault();
      const selected = $('pick').querySelector('input:checked');
      if (!selected) return;
      action(async () => {
        render(await api(state.stage === 'distance' ? '/distance' : '/watch', {level: Number(selected.value)}));
        if (state.stage === 'revealed') await receipts();
        return state.stage === 'drivers' ? 'Distance pick locked. Contract drivers are available.' : 'Watch locked. Wall tests revealed.';
      });
    });
    $('save').addEventListener('submit', event => {
      event.preventDefault();
      action(async () => {
        render(await api('/save', {name: $('name').value}));
        await receipts();
        return 'Saved receipt ' + state.receipt_sha256.slice(0, 12);
      });
    });
    $('reopen').addEventListener('submit', event => {
      event.preventDefault();
      action(async () => {
        render(await api('/reopen', {id: $('saved').value}));
        await receipts();
        return 'Receipt reopened and verified against this capture.';
      });
    });
    $('download').addEventListener('click', () => action(async () => {
      const blob = await api('/receipts/' + state.receipt_sha256 + '/export', undefined, true);
      const url = URL.createObjectURL(blob);
      const link = node('a');
      link.href = url;
      link.download = state.symbol.toLowerCase() + '-level-watchlist.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      return 'Receipt downloaded.';
    }));
    return () => {
      if (!state) action(async () => { render(await api('')); await receipts(); });
      else if (state.stage === 'revealed') renderOutcome(state.outcome);
    };
  }

  const storageKey = 'gex.level-watchlist.capability:' + location.origin;
  let token = new URLSearchParams(location.hash.slice(1)).get('cap');
  try {
    if (token) sessionStorage.setItem(storageKey, token);
    else token = sessionStorage.getItem(storageKey);
  } catch (_) { /* A fresh launch link supplies the capability. */ }
  if (token) history.replaceState(null, '', location.pathname);
  const picker = document.getElementById('saved-market');
  const container = document.getElementById('market-panel');
  const heading = document.querySelector('#watchlist h1');
  const views = new Map();
  for (const template of document.querySelectorAll('template[data-symbol]')) {
    const symbol = template.dataset.symbol;
    const panel = template.content.firstElementChild;
    views.set(symbol, {panel, activate: bindWatchlist(panel, symbol, token)});
    template.remove();
  }
  // Keep the selected market through a refresh of this particular launch.
  const selectionKey = storageKey + '.market.' + token;
  try {
    const previous = sessionStorage.getItem(selectionKey);
    if (views.has(previous)) picker.value = previous;
  } catch (_) { /* Switching also works without browser storage. */ }

  function selectMarket() {
    const symbol = picker.value;
    const view = views.get(symbol);
    container.replaceChildren(view.panel);
    heading.textContent = symbol + ' Level Watchlist';
    document.title = heading.textContent + ' · GEX Wind Tunnel';
    try { sessionStorage.setItem(selectionKey, symbol); } catch (_) {}
    view.activate();
  }
  document.getElementById('market-picker').hidden = views.size < 2;
  picker.addEventListener('change', selectMarket);
  selectMarket();
})();
