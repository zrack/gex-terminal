(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const base = '/api/watch-scorecard';
  const tokenKey = 'gex.watch.' + location.origin;
  let token = new URLSearchParams(location.hash.slice(1)).get('cap');
  try {
    if (token) sessionStorage.setItem(tokenKey, token);
    else token = sessionStorage.getItem(tokenKey);
  } catch (_) { /* A launch link supplies its own capability. */ }
  if (token) history.replaceState(null, '', location.pathname);
  const fmt = n => n.toLocaleString('en-US', {maximumFractionDigits: 3});
  const sign = value => ({'-1':'negative', 0:'flat', 1:'positive'})[value] || 'unavailable';
  const attention = x => x === 'watch' ? 'Watch' : 'Pass';
  const forecast = x => x === 'tests' ? 'Tests' : 'No test';
  let state, active, busy = false;
  let draft = {}, pairs = {}, initializedRead;
  const isTwoPass = () => state.mode === 'two-pass-scorecard';
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const caseNo = key => 'Case ' + (Object.keys(state.cases).indexOf(key) + 1);
  async function request(path, data) {
    const options = {headers:{'X-GEX-Capability':token || ''}};
    if (data !== undefined) {
      options.method = 'POST';
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(data);
    }
    const response = await fetch(base + path, options);
    if (!response.ok) throw Error((await response.json()).error?.message || 'Request failed.');
    return response;
  }
  async function work(action, message) {
    if (busy) return;
    busy = true;
    for (const part of document.querySelectorAll('#watch section')) part.inert = true;
    $('notice').className = '';
    $('notice').textContent = message;
    try { await action(); $('notice').textContent = ''; }
    catch (error) { $('notice').className = 'error'; $('notice').textContent = error.message; }
    finally { busy = false; for (const part of document.querySelectorAll('#watch section')) part.inert = false; }
  }
  async function load(path, data) {
    state = await (await request(path, data)).json();
    if (state.result) state.cases = Object.fromEntries(Object.entries(state.result.cases).map(([k,row])=>[k,row.cutoff]));
    if (state.first_sha256 && initializedRead !== state.first_sha256) {
      initializedRead = state.first_sha256;
      draft = Object.fromEntries(Object.entries(state.first_read.calls).map(([k,call]) => [k,{...call}]));
      pairs = {};
    }
    if (state.final_pairs) pairs = {...state.final_pairs};
    render();
  }
  function renderSetup() {
    $('sources').replaceChildren(...state.captures.map(({id,name}) => {
      const label = el('label');
      const input = el('input'); input.type = 'checkbox'; input.value = id; input.checked = true;
      label.append(input, ' ' + name + ' · ' + id.slice(0,12));
      return label;
    }));
    function limits() {
      const count = $('sources').querySelectorAll(':checked').length;
      $('budget').max = Math.max(1,count-1);
      $('start-form').querySelector('button').disabled = count < 2;
    }
    $('sources').onchange = limits;
    limits();
  }
  function matches(key) {
    if (!state.result) return true;
    const row = state.result.cases[key];
    switch ($('filter').value) {
      case 'revised': return row.first_call.attention !== row.call.attention || row.first_call.forecast !== row.call.forecast;
      case 'different': return (row.call.attention === 'watch') !== row.closest_wall;
      case 'miss': return row.call.attention === 'pass' && row.closest_wall && row.outcome.actual === 'tests';
      case 'unknown': return row.outcome.actual === null;
      default: return true;
    }
  }
  function showQueue() {
    const keys = Object.keys(state.cases).filter(matches);
    if (!keys.includes(active)) active = keys[0];
    $('queue').replaceChildren(...keys.map(key => {
      const row = state.result?.cases[key];
      const call = row?.call || state.committed_calls?.[key] || draft[key] || {};
      const button = el('button',caseNo(key) + ' · ' + fmt(state.cases[key].brief.level));
      button.setAttribute('aria-current', String(key === active));
      let description = call.attention ? attention(call.attention) : 'Choose Watch or Pass';
      if (call.forecast) description += ' · ' + forecast(call.forecast);
      if (row) description += ' · ' + (row.outcome.actual === null ? 'Unscored' : row.outcome.actual === 'tests' ? 'Tested' : 'Untested');
      button.append(el('small',description));
      button.onclick = () => { active = key; showQueue(); showCase(); };
      return button;
    }));
  }
  function updateProgress() {
    const keys = Object.keys(state.cases), calls = state.committed_calls || draft;
    const watched = keys.filter(k => calls[k]?.attention === 'watch').length;
    const complete = keys.filter(k => calls[k]?.attention && calls[k]?.forecast).length;
    $('progress').textContent = watched + ' / ' + state.budget + ' Watch · ' + complete + ' / ' + keys.length + ' calls complete';
    const paired = renderPairing(calls);
    $('submit').disabled = complete !== keys.length || watched !== state.budget || !paired;
    $('gate').textContent = state.stage === 'distance' ? 'Lock these calls to open the contract drivers and removal results.' :
      'The 30-minute outcomes unlock together after every call is committed.';
  }
  function renderPairing(calls) {
    const box = $('pairing');
    box.replaceChildren();
    box.hidden = true;
    if (!isTwoPass() || !state.first_read || state.result) return true;
    const before = state.first_read.calls;
    const added = Object.keys(before).filter(k => before[k].attention === 'pass' && calls[k]?.attention === 'watch');
    const dropped = Object.keys(before).filter(k => before[k].attention === 'watch' && calls[k]?.attention === 'pass');
    pairs = Object.fromEntries(Object.entries(pairs).filter(([a,d]) => added.includes(a) && dropped.includes(d)));
    if (added.length !== dropped.length) return false;
    if (!added.length) return true;
    box.hidden = false;
    box.append(el('h3','Watch swaps'));
    if (added.length === 1) pairs[added[0]] = dropped[0];
    for (const key of added) {
      const label = el('label',caseNo(key) + ' replaces ');
      const select = el('select');
      select.add(new Option('Choose dropped Watch',''));
      dropped.forEach(d => select.add(new Option(caseNo(d) + ' · ' + fmt(state.cases[d].brief.level),d)));
      select.value = pairs[key] || '';
      select.disabled = added.length === 1 || Boolean(state.committed_calls);
      select.onchange = () => { pairs[key] = select.value; updateProgress(); };
      label.append(select); box.append(label);
    }
    return added.every(k => dropped.includes(pairs[k])) && new Set(Object.values(pairs)).size === added.length;
  }
  function metric(label, value) {
    const box = el('div',null,'metric'); box.append(el('small',label),el('strong',value)); return box;
  }
  function choice(key, field, title, options) {
    const label = el('label',title), input = el('select');
    input.setAttribute('aria-label',title);
    input.add(new Option('Choose…',''));
    for (const [value,text] of options) input.add(new Option(text,value));
    input.value = (state.committed_calls || draft)[key]?.[field] || '';
    input.disabled = Boolean(state.committed_calls);
    input.onchange = () => {
      (draft[key] ||= {})[field] = input.value;
      updateProgress(); showQueue();
    };
    label.append(input);
    return label;
  }
  function showPath(target, brief, outcome) {
    const points = outcome.price_path, band = brief.test_rule.tick_size * brief.test_rule.tolerance_ticks;
    const minutes = stamp => (Date.parse(stamp)-Date.parse(brief.cutoff))/60000;
    const traces = [{x:points.map(p=>minutes(p.as_of)), y:points.map(p=>p.price), mode:'markers',
      marker:{color:'#46cfe3',size:6}, name:'Recorded price', hovertemplate:'%{x:.2f} min · %{y}<extra></extra>'}];
    if (outcome.first_test) traces.push({x:[minutes(outcome.first_test.as_of)],y:[outcome.first_test.price],
      mode:'markers',marker:{color:'#ffbd35',symbol:'diamond',size:11},name:'First test'});
    const prices = [brief.level-band,brief.level+band,brief.spot,outcome.low??brief.spot,outcome.high??brief.spot];
    const pad = Math.max(band,(Math.max(...prices)-Math.min(...prices))*.1);
    Plotly.newPlot(target,traces,{height:220,margin:{l:64,r:16,t:12,b:46},showlegend:false,
      paper_bgcolor:'transparent',plot_bgcolor:'#0b1520',font:{color:'#b8c8d9'},
      xaxis:{title:{text:'Minutes after flip'},range:[0,30],fixedrange:true},yaxis:{range:[Math.min(...prices)-pad,Math.max(...prices)+pad],fixedrange:true},
      shapes:[{type:'rect',xref:'paper',x0:0,x1:1,y0:brief.level-band,y1:brief.level+band,layer:'below',fillcolor:'rgba(255,189,53,.2)',line:{width:0}},
              {type:'line',xref:'paper',x0:0,x1:1,y0:brief.level,y1:brief.level,line:{color:'#ffbd35',dash:'dot'}}]},
      {responsive:true,displayModeBar:false});
  }
  function showEvidence(panel,item) {
    const b = item.brief;
    const e = b.event, side = {C:'call',P:'put'}[e.option_type];
    const update = e.type === 'underlying_tick' ? 'Futures price updated to ' + fmt(e.price) :
      side ? fmt(e.strike) + ' ' + side + ' update' : e.type.replaceAll('_',' ');
    panel.append(el('p','Driving update: ' + update + '.'));
    const removed = b.without_update;
    panel.append(el('p','Net GEX ' + sign(b.sign_before) + ' → ' + sign(b.sign_after) + '. Removing the driving update leaves the sign ' +
      sign(removed?.net_sign) + (removed?.gamma_wall != null ? ' and the wall at ' + fmt(removed.gamma_wall) : '') + '.'));
    if (b.removal_reason) panel.append(el('p',b.removal_reason));
    const chart = el('div'); panel.append(chart); window.renderStrikeContributions(chart,item);
  }
  function showCase() {
    const panel = $('case'), oldPlot = panel.querySelector('.price-plot');
    if (oldPlot) Plotly.purge(oldPlot);
    panel.replaceChildren();
    if (!active) { panel.append(el('p','No cases match this filter.')); return; }
    const key = active, item = state.cases[key], b = item.brief;
    panel.append(el('h3',caseNo(key) + ' · ES flip #' + b.sequence),el('p', b.cutoff + ' · ' + key.slice(0,12),'identity'));
    panel.append(el('p',state.captures.find(c=>c.id===key).name,'identity'));
    const metrics = el('div',null,'metrics');
    metrics.append(metric('Frozen gamma wall',fmt(b.level)),metric('Spot at flip',fmt(b.spot)));
    const distance = b.distance_ticks === 0 ? 'at spot' : fmt(Math.abs(b.distance_ticks)) + ' ticks ' + (b.distance_ticks > 0 ? 'above' : 'below') + ' spot';
    const context = state.stage === 'distance' ? '' : ' · ' + b.price_basis + ' · ' + (b.underlying_contract_id || 'contract unidentified');
    panel.append(metrics, el('p','Wall ' + distance + context));
    if (state.stage !== 'distance') showEvidence(panel,item);
    if (state.first_read) {
      const original = state.first_read.calls[key];
      panel.append(el('p','Distance-only read · ' + attention(original.attention) + ' · ' + forecast(original.forecast),'first-read'));
    }
    const choices = el('div',null,'choices');
    choices.append(choice(key,'attention','Attention',[['watch','Watch'],['pass','Pass']]),
      choice(key,'forecast','30-minute price call',[['tests','Tests'],['no_test','No test']]));
    panel.append(choices);
    const row = state.result?.cases[key];
    if (row) {
      const o = row.outcome;
      panel.append(el('h3','30-minute price test'),el('p','Closest-wall rule: ' + (row.closest_wall?'Watch':'Pass') + '. ' +
        (o.actual === null ? 'Unscored. ' + o.reason : o.actual === 'tests' ? 'Tested at ' + o.first_test.as_of + ' · ' + fmt(o.first_test.price) + '.' : 'No observed test.')));
      const plot = el('div',null,'price-plot'); panel.append(plot); showPath(plot,b,o);
      panel.append(el('p',o.observations + ' matching price updates · shaded one-tick test band · diamond marks the first test.'));
    }
  }
  function showScores() {
    const result = state.result;
    $('forecast').textContent = result.forecast_correct + ' / ' + result.forecast_scored + ' price forecasts correct · ' + result.unscored + (result.unscored === 1 ? ' case unscored.' : ' cases unscored.');
    const card = (title, s) => {
      const box = el('div',null,'score');
      box.append(el('h3',title),el('strong',s.caught + (s.caught === 1 ? ' test caught' : ' tests caught')),el('p',s.passed_tests + (s.passed_tests === 1 ? ' tested level passed' : ' tested levels passed')),
        el('small',s.selected + (s.selected === 1 ? ' watch · ' : ' watches · ') + s.selected_no_test + ' watched without a test · ' + s.selected_unscored + ' watched unscored · ' + s.passed_unscored + ' passed unscored'));
      return box;
    };
    const cards = [card(isTwoPass() ? 'With GEX evidence' : 'Your selections',result.operator),card('Closest walls',result.closest)];
    if (isTwoPass()) {
      cards.unshift(card('Distance-only read',result.distance_read));
      $('forecast').textContent = 'Correct 30-minute forecasts: ' + result.first_forecast_correct + ' distance-only · ' +
        result.forecast_correct + ' with GEX evidence · ' + result.forecast_scored + ' scored · ' + result.unscored + ' unscored.';
      showSwaps(result.swaps,result.net_tests_gained);
    }
    $('score-grid').replaceChildren(...cards);
  }
  function showSwaps(swaps,net) {
    const box = $('swap-results');
    box.hidden = false;
    box.replaceChildren(el('h3','What changed after seeing GEX'));
    if (!swaps.length) { box.append(el('p','You kept the same Watches.')); return; }
    const unknown = swaps.filter(s => s.delta === null).length;
    box.append(el('p',net === null ? 'Overall change unscored. Swaps with insufficient coverage: ' + unknown + '.' :
      'Net change in tests caught: ' + (net > 0 ? '+' : '') + net + '.'));
    function jump(key, verb) {
      const btn = el('button',verb + ' ' + caseNo(key) + ' · ' + fmt(state.cases[key].brief.level));
      btn.onclick = () => { $('filter').value = 'all'; active = key; showQueue(); showCase(); $('case').scrollIntoView({block:'start'}); };
      return btn;
    }
    for (const swap of swaps) {
      const row = el('div',null,'swap-row');
      const meaning = swap.delta === null ? 'Unscored · insufficient coverage' :
        ({'-1':'Lost one observed test',0:'Same number of tests',1:'Gained one observed test'})[swap.delta];
      row.append(jump(swap.dropped,'Dropped'),jump(swap.added,'Added'),el('strong',meaning));
      box.append(row);
    }
  }
  function render() {
    const setup = state.stage === 'setup', revealed = Boolean(state.result);
    $('setup').hidden = !setup; $('study').hidden = setup; $('scores').hidden = !revealed;
    $('phase').textContent = revealed ? 'Case review' : 'Blind review';
    if (isTwoPass()) {
      $('title').textContent = document.title = 'Two-pass ES scorecard';
      if ($('name').value === 'ES Watch/Pass scorecard') $('name').value = 'Two-pass ES scorecard';
      $('setup-guide').textContent = 'Choose a watch budget. Make your first read from spot and wall distance, then review the same flips with GEX evidence.';
      $('phase').textContent = revealed ? 'Case review' : state.first_read ? 'Read 2 · GEX evidence' : 'Read 1 · Wall distance';
      $('submit').textContent = state.first_read ? 'Lock second read and reveal outcomes' : 'Lock first read and show GEX';
      $('revised-option').hidden = false;
    }
    $('lock').hidden = revealed;
    if (setup) renderSetup();
    else { if (revealed) showScores(); updateProgress(); showQueue(); showCase(); }
    $('receipts').hidden = !revealed && !state.receipts.length;
    $('save-form').hidden = !revealed || !!state.receipt_id; $('download').hidden = !state.receipt_id;
    $('open-form').hidden = !state.receipts.length;
    $('saved').replaceChildren(...state.receipts.map(r => new Option(r.created_at + ' · ' + r.id.slice(0,12),r.id)));
  }
  $('start-form').onsubmit = e => { e.preventDefault(); work(()=>load('/start',{captures:[...$('sources').querySelectorAll(':checked')].map(x=>x.value),budget:Number($('budget').value)}),'Opening the first flip in each capture…'); };
  $('submit').onclick = () => work(async () => {
    const first = state.stage === 'distance';
    const body = {study_id:state.study_id,calls:state.committed_calls || draft};
    if (isTwoPass() && !first) Object.assign(body,{first_sha256:state.first_sha256,pairs});
    try { await load(first ? '/first-read' : '/submit',body); }
    catch (error) { await load(''); throw error; }
  },state.stage === 'distance' ? 'Locking first read…' : 'Locking calls and checking later prices…');
  $('filter').onchange = () => { showQueue(); showCase(); };
  $('save-form').onsubmit = e => { e.preventDefault(); work(()=>load('/save',{name:$('name').value}),'Saving receipt…'); };
  $('open-form').onsubmit = e => { e.preventDefault(); work(()=>load('/reopen',{id:$('saved').value}),'Replaying the original captures…'); };
  $('download').onclick = () => work(async () => {
    const blob = await (await request('/receipts/'+state.receipt_id+'/export')).blob();
    const url = URL.createObjectURL(blob), link = el('a'); link.href = url; link.download = (isTwoPass() ? 'es-two-pass-' : 'es-watch-scorecard-')+state.receipt_id.slice(0,12)+'.json';
    link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  },'Preparing receipt…');
  work(()=>load(''),'Opening saved captures…');
})();
