'use strict';

// A read-only projection of a single calculation. Never reconstruct gamma or
// pretend that the next visible expiry is the cohort removed by the engine.
const GammaPersistence = (() => {
  const pacific = new Intl.DateTimeFormat('en-US', {
    timeZone: 'America/Los_Angeles', month: 'short', day: 'numeric', year: 'numeric',
    hour: 'numeric', minute: '2-digit', timeZoneName: 'short'
  });
  const price = value => value.toLocaleString('en-US', {maximumFractionDigits: 8});
  function amount(value) {
    if (!Number.isFinite(value)) return '—';
    if (value === 0) return '0';
    const n = Math.abs(value);
    const [scale, unit] = n >= 1e9 ? [1e9, 'B'] : n >= 1e6 ? [1e6, 'M'] : n >= 1e3 ? [1e3, 'K'] : [1, ''];
    return (value < 0 ? '−' : '+') + (n < .01 ? '<0.01' : (n / scale).toFixed(2) + unit);
  }

  function percent(share) {
    if (share === null) return 'Unknown';
    if (share > 0 && share < .001) return '<0.1%';
    if (share > .999 && share < 1) return '>99.9%';
    return (share * 100).toFixed(1) + '%';
  }

  function cohort(contract, columns) {
    const stamp = contract.expiry_authority === 'exact_timestamp' ? Date.parse(contract.expiry_timestamp) : NaN;
    if (Number.isFinite(stamp)) return columns.get(stamp) ?? {key: stamp, label: pacific.format(stamp), exact: true};
    // Never turn a pricing fallback into a dated expiration.
    const reported = contract.expiry_authority === 'contract_dte';
    const key = reported ? 'Reported DTE' : 'Assumed DTE';
    return {key, label: key, exact: false};
  }

  function project(state, columns, strikes, coverageOf) {
    const cells = new Map(), totals = new Map();
    const rows = state.status === 'available' ? state.contracts : [];
    for (const contract of rows) {
      const {strike, net_gex: net} = contract;
      const expiry = cohort(contract, columns);
      columns.set(expiry.key, expiry);
      strikes.add(strike);
      if (!cells.has(strike)) cells.set(strike, new Map());
      const line = cells.get(strike);
      if (!line.has(expiry.key)) line.set(expiry.key, {net: 0, count: 0});
      const cell = line.get(expiry.key);
      cell.net += net;
      cell.count++;
    }
    // The engine's strike matrix is the authority for both scenario totals.
    if (state.status === 'available') {
      state.matrix.strikes.forEach((strike, i) => totals.set(strike, state.matrix.net_gex[i]));
    }
    const coverage = coverageOf(state);
    const partial = state.status === 'available' && (!coverage || coverage.unpriced_contract_count !== 0);
    return {cells, totals, partial, wall: state.summary?.gamma_wall, spot: state.spot};
  }

  function build(report, coverageOf) {
    const columns = new Map(), prices = new Set();
    const original = project(report.baseline, columns, prices, coverageOf);
    const scenario = project(report.scenario, columns, prices, coverageOf);
    const expiries = [...columns.values()].sort((a, b) =>
      a.exact && b.exact ? a.key - b.key : Number(b.exact) - Number(a.exact));
    const strikes = [...prices].sort((a, b) => b - a);
    let peak = 0;
    for (const side of [original, scenario]) {
      for (const line of side.cells.values()) {
        for (const cell of line.values()) peak = Math.max(peak, Math.abs(cell.net));
      }
    }
    return {original, scenario, expiries, strikes, peak};
  }

  function frontShare(grid, strike) {
    const line = grid.original.cells.get(strike);
    if (!line || grid.original.partial || grid.expiries.some(e => !e.exact)) return null;
    const nearest = line.get(grid.expiries[0].key);
    if (!nearest) return null;
    let gross = 0;
    for (const cell of line.values()) gross += Math.abs(cell.net);
    return gross ? Math.abs(nearest.net) / gross : null;
  }

  function element(tag, text, className) {
    const el = document.createElement(tag);
    el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function mount(root, toggleNearest, coverageOf) {
    const get = selector => root.querySelector(selector);
    const table = get('table'), detail = get('.persistence-detail'), message = get('.persistence-message');
    const view = get('select'), control = get('.persistence-toggle');
    let grid, selected, rowStart = 0, colStart = 0;
    const pageRows = 15, pageCols = 6;

    function inspect() {
      const {original, scenario} = grid;
      const share = frontShare(grid, selected);
      const before = original.totals.get(selected), after = scenario.totals.get(selected);
      const stats = [
        ['Selected strike', price(selected)],
        ['Nearest share¹', percent(share)],
        ['Original net', amount(before)], ['Scenario net', amount(after)]
      ];
      detail.replaceChildren(...stats.map(([label, value]) => {
        const item = element('div', '');
        item.append(element('span', label), element('strong', value));
        return item;
      }));
      for (const button of table.querySelectorAll('button')) {
        const active = Number(button.value) === selected;
        button.setAttribute('aria-pressed', String(active));
        button.closest('tr').classList.toggle('pinned', active);
      }
    }

    function page(name, start, limit, size) {
      const bar = get('.persistence-' + name);
      bar.hidden = size <= limit;
      bar.querySelector('span').textContent = (start + 1) + '–' + Math.min(start + limit, size) + ' of ' + size + ' ' + name;
      bar.querySelector('button:first-child').disabled = start === 0;
      bar.querySelector('button:last-child').disabled = start + limit >= size;
    }

    let selection;
    function draw() {
      const side = grid[view.value];
      const columns = grid.expiries.slice(colStart, colStart + pageCols);
      const header = element('tr', '');
      for (const title of ['Strike', ...columns.map(e => e.label), 'Original net', 'Scenario net']) {
        const th = element('th', title);
        if (columns.some(e => e.label === title && e.key === selection?.Expiry)) th.classList.add('selected-expiry');
        th.scope = 'col';
        header.append(th);
      }
      const head = element('thead', ''), body = element('tbody', '');
      head.append(header);
      for (const strike of grid.strikes.slice(rowStart, rowStart + pageRows)) {
        const tr = element('tr', ''), th = element('th', ''), button = element('button', price(strike));
        th.scope = 'row';
        button.type = 'button';
        button.value = strike;
        button.addEventListener('click', () => {selected = strike; if (selection) selection.Strike = strike; inspect();});
        th.append(button);
        tr.append(th);
        for (const expiry of columns) {
          const cell = side.cells.get(strike)?.get(expiry.key);
          const td = element('td', amount(cell?.net), cell ? 'priced' : 'absent');
          if (cell) {
            const hue = cell.net < 0 ? '244, 106, 125' : '32, 214, 193';
            const weight = grid.peak ? Math.sqrt(Math.abs(cell.net) / grid.peak) : 0;
            if (weight) td.style.backgroundColor = 'rgba(' + hue + ',' + (.09 + .78 * weight) + ')';
            if (weight > .64) td.classList.add('intense');
            td.title = cell.net + ' USD per 1% move · ' + cell.count + ' priced contract(s)';
            td.setAttribute('aria-label', td.title);
            td.addEventListener('click', () => button.click());
          } else td.setAttribute('aria-label', 'No priced contribution');
          tr.append(td);
        }
        for (const name of ['original', 'scenario']) {
          const total = element('td', amount(grid[name].totals.get(strike)), 'persistence-total ' + name);
          if (strike === grid[name].wall) total.append(element('small', 'Wall'));
          tr.append(total);
        }
        body.append(tr);
      }
      table.replaceChildren(head, body);
      get('.persistence-spot').textContent = 'Spot ' + price(side.spot);
      get('.persistence-scale').textContent = 'Peak magnitude ' + amount(grid.peak).replace('+', '');
      page('strikes', rowStart, pageRows, grid.strikes.length);
      page('expiries', colStart, pageCols, grid.expiries.length);
      inspect();
    }

    view.addEventListener('change', draw);
    control.addEventListener('click', toggleNearest);
    for (const name of ['strikes', 'expiries']) {
      get('.persistence-' + name).querySelectorAll('button').forEach((button, i) => {
        button.addEventListener('click', () => {
          if (name === 'strikes') rowStart += i ? pageRows : -pageRows;
          else colStart += i ? pageCols : -pageCols;
          draw();
        });
      });
    }

    return function update(report, drill) {
      grid = report && build(report, coverageOf);
      const available = Boolean(grid?.strikes.length);
      get('.persistence-content').hidden = !available;
      if (!available) {
        table.replaceChildren();
        detail.replaceChildren();
        message.textContent = report ? (report.scenario.reason || report.baseline.reason || 'No priced contracts.') : 'Waiting for a valid calculation.';
        return;
      }
      if (drill !== selection) {
        selection = drill;
        selected = drill?.Strike;
        colStart = Math.max(0,grid.expiries.findIndex(e => e.key === drill?.Expiry));
        view.value = 'original';
      }
      const notes = [];
      if (report.scenario.status !== 'available') notes.push('Scenario unavailable. ' + report.scenario.reason);
      if (report.baseline.status !== 'available') notes.push('Original unavailable. ' + report.baseline.reason);
      if (grid.original.partial || grid.scenario.partial) notes.push('Pricing coverage is partial or unknown. Only priced contracts appear.');
      if (grid.expiries.some(e => !e.exact)) notes.push('Undated contracts are pooled by DTE source. Exact expiry concentration is unknown.');
      message.textContent = notes.join(' ');
      control.textContent = report.request.exclude_nearest_expiry ? 'Restore nearest expiry' : 'Remove nearest expiry';
      const index = grid.strikes.indexOf(selected);
      if (index < 0) selected = grid.original.wall ?? grid.scenario.wall ?? grid.strikes[0];
      rowStart = Math.floor(grid.strikes.indexOf(selected) / pageRows) * pageRows;
      if (colStart >= grid.expiries.length) colStart = 0;
      draw();
    };
  }
  return {build, frontShare, percent, mount};
})();
