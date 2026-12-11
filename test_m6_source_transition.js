const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const app = fs.readFileSync('app.js', 'utf8');
const start = app.indexOf("const SOURCE_STATE_KEY = 'ict3.marketSource.v1';");
const end = app.indexOf('function symbolGroups(catalog) {', start);
assert(start >= 0 && end > start, 'source transition helper block exists');
const helpers = app.slice(start, end);
const storage = new Map();
function runtime(chartSourceId, chartData) {
  const notices = [];
  const elements = {sourceTransitionNotice: {hidden: true}};
  const context = {
    localStorage: {
      getItem: key => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value),
    },
    Intl, Date, JSON, Boolean, String,
    chartData, chartSourceId,
    $: id => elements[id],
    message: (id, value) => { notices.push(value); elements[id].textContent = value; },
  };
  vm.runInNewContext(helpers, context);
  return {observe: context.observeMarketSource, notices, elements};
}

const alpha = {provider: 'MT5', server: 'Alpha-Demo', source_id: 'mt5:alpha',
  canonical_symbol: 'EURUSD', broker_symbol: 'EURUSD.a',
  timeframes: ['D1', 'H4', 'H1', 'M15'], status: 'CURRENT',
  range: {first_open: 1796000000, last_open: 1796700000, timeframe: 'M15'}};
const beta = {...alpha, server: 'Beta-Live', source_id: 'mt5:beta', broker_symbol: 'EURUSDpro',
  status: 'WARMING', range: null};

const first = runtime(null, null);
first.observe(alpha);
const switched = runtime('mt5:alpha', {rows: [[1], [2]]});
switched.observe(beta);
assert.equal(switched.notices.length, 1);
assert.match(switched.notices[0], /Bróker: Alpha-Demo → Beta-Live/);
assert.match(switched.notices[0], /EURUSD ↔ EURUSD\.a · histórico/);
assert.match(switched.notices[0], /EURUSD \(EURUSDpro\), D1\/H4\/H1\/M15/);
assert.equal(switched.elements.sourceTransitionNotice.hidden, false);

const refresh = runtime(null, null);
refresh.observe(beta);
assert.equal(refresh.notices.length, 0, 'refresh/restart does not repeat same transition');

const ready = runtime(null, null);
ready.observe({...beta, status: 'CURRENT', range: {
  first_open: 1796800000, last_open: 1797000000, timeframe: 'M15'}});
assert.equal(ready.notices.length, 0, 'transition notice stays one-shot after warmup');

const selectedAnotherInstrument = runtime(null, null);
selectedAnotherInstrument.observe({...beta, source_id: 'mt5:gbpusd-contract',
  canonical_symbol: 'GBPUSD', broker_symbol: 'GBPUSD', status: 'CURRENT'});
assert.equal(selectedAnotherInstrument.notices.length, 0,
  'selecting another instrument on the same source is not a broker transition');
console.log('M6 source transition: one notice, persistent dedupe, explicit historical label; PASS');
