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
    ['blind-review', 'Blind replay review', 'Read a flip, then reveal the modeled sign and price path 30 minutes later.', 1, 2],
    ['decision-brief', 'Decision brief', 'Watch or pass on a frozen wall and call whether price will visit it.', 1, 2],
    ['level-watchlist', 'Level watchlist', 'Choose a wall by distance, inspect its drivers and compare with the closest.', 1, 2],
    ['watch-scorecard', 'Watch / Pass scorecard', 'Allocate a fixed Watch budget across saved sessions and inspect missed tests.', 2, 12, true],
    ['two-pass-scorecard', 'Two-pass scorecard', 'Compare distance-only picks with revised choices after seeing contract evidence.', 2, 12, true],
  ];
  const clock = new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Los_Angeles',
  });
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
  async function api(path, body) {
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
    const result = await response.json();
    if (!response.ok) throw new Error(result.error?.message || 'The local workspace could not complete the request.');
    return result;
  }

  function update() {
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
    if (!window.confirm('End all open tool sessions? Unsaved choices will be lost. Saved receipts will remain.')) return;
    perform(async () => {
      await api('close', {});
      notice('Tool sessions ended. You can open a new session here.');
    });
  });
  refresh();
})();
