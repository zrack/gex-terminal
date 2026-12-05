/* Reconciled, adjacent-cutoff model changes. Also used when reopening a saved flip. */
(function () {
  'use strict';

  const fmt = new Intl.NumberFormat('en-US', {maximumSignificantDigits: 8});
  const signed = new Intl.NumberFormat('en-US', {maximumSignificantDigits: 7, signDisplay: 'exceptZero'});
  const percent = new Intl.NumberFormat('en-US', {style: 'percent', maximumFractionDigits: 1});
  const previewRows = 6;

  function element(tag, content, cls) {
    const node = document.createElement(tag);
    if (content !== undefined) node.textContent = content;
    if (cls) node.className = cls;
    return node;
  }

  // Opposing contracts at one strike can nearly cancel. Retain small residuals.
  function sum(values) {
    let total = 0, correction = 0;
    for (const value of values) {
      const next = total + value;
      correction += Math.abs(total) >= Math.abs(value) ? (total - next) + value : (value - next) + total;
      total = next;
    }
    return total + correction;
  }

  function strikeRows(contracts) {
    const groups = new Map();
    for (const row of contracts) {
      if (!groups.has(row.strike)) groups.set(row.strike, []);
      groups.get(row.strike).push(row);
    }
    return Array.from(groups, ([strike, rows]) => ({
      strike, delta_gex: sum(rows.map(row => row.delta_gex)), count: rows.length
    })).sort((a, b) => Math.abs(b.delta_gex) - Math.abs(a.delta_gex) || a.strike - b.strike);
  }

  function barRow(row, max, grouped, synthetic) {
    const item = element('li', undefined, 'gex-rank-row');
    const side = {C: 'call', P: 'put'}[row.option_type] || row.option_type;
    const name = grouped ? fmt.format(row.strike) : fmt.format(row.strike) + ' ' + side;
    const label = element('span', name, 'gex-rank-label');
    if (grouped) {
      const unit = (synthetic ? 'strike/side row' : 'contract') + (row.count === 1 ? '' : 's');
      label.append(element('small', row.count + ' ' + unit));
    } else if (!synthetic) {
      label.append(element('small', [row.provider, row.contract_id, row.expiry_timestamp || row.expiry].filter(Boolean).join(' · ')));
    }
    const track = element('span', undefined, 'gex-rank-track');
    track.setAttribute('aria-hidden', 'true');
    const bar = element('span', undefined, 'gex-rank-bar');
    bar.style.width = (max ? 50 * (Math.abs(row.delta_gex) / max) : 0) + '%';
    track.append(bar);
    const value = element('span', signed.format(row.delta_gex), 'gex-rank-value');
    value.title = String(row.delta_gex) + ' USD per 1% move';
    item.setAttribute('data-sign', row.delta_gex < 0 ? 'negative' : row.delta_gex > 0 ? 'positive' : 'zero');
    item.append(label, track, value);
    return item;
  }

  window.renderStrikeContributions = function (target, report, {synthetic = false} = {}) {
    const contracts = report.contributions.filter(row => row.delta_gex !== 0)
      .sort((a, b) => Math.abs(b.delta_gex) - Math.abs(a.delta_gex));
    const chart = element('figure', undefined, 'gex-rank');
    const title = element('figcaption', 'Strike contributions');
    chart.append(title);
    target.replaceChildren(chart);
    if (!contracts.length) {
      chart.append(element('p', 'No contract changed the priced net GEX at this cutoff.'));
      return;
    }

    const strikes = strikeRows(contracts);
    const gross = sum(contracts.map(row => Math.abs(row.delta_gex)));
    const noun = synthetic ? 'strike/side row' : 'contract';
    const share = Math.abs(contracts[0].delta_gex) / gross;
    let leader = percent.format(share);
    if (contracts.length > 1 && share > 0.999) leader = '>99.9%';
    if (share < 0.001) leader = '<0.1%';
    chart.append(element('p', `${contracts.length} ${noun}${contracts.length === 1 ? '' : 's'} across ${strikes.length} strike${strikes.length === 1 ? '' : 's'}. Largest ${noun}: ${leader} of absolute change.`, 'gex-rank-summary'));

    const controls = element('div', undefined, 'gex-rank-controls');
    const label = element('label', 'Rank by ');
    const select = element('select');
    for (const [value, name] of [['contract', synthetic ? 'Strike and side' : 'Contract'], ['strike', 'Strike total']]) {
      const option = element('option', name);
      option.value = value;
      select.append(option);
    }
    label.append(select);
    controls.append(label, element('span', 'Net change ' + signed.format(report.net_gex_delta), 'gex-rank-total'));
    const units = element('p', 'After minus before · USD per 1% underlying move · ranked by magnitude', 'gex-rank-units');
    const list = element('ol', undefined, 'gex-rank-list');
    const more = element('button', undefined, 'secondary-button');
    more.type = 'button';
    chart.append(controls, units, list, more);

    let expanded = false;
    function draw() {
      const grouped = select.value === 'strike';
      const rows = grouped ? strikes : contracts;
      const max = Math.abs(rows[0].delta_gex);
      const visible = expanded ? rows : rows.slice(0, previewRows);
      list.replaceChildren(...visible.map(row => barRow(row, max, grouped, synthetic)));
      more.hidden = rows.length <= previewRows;
      more.textContent = expanded ? 'Show top ' + previewRows : 'Show all ' + rows.length;
      more.setAttribute('aria-expanded', String(expanded));
    }
    select.addEventListener('change', () => { expanded = false; draw(); });
    more.addEventListener('click', () => { expanded = !expanded; draw(); });
    draw();
  };
})();
