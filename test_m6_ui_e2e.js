const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const vm = require('node:vm');

const [origin, requiredHost] = process.argv.slice(2);
if (!origin || !requiredHost) throw new Error('Pass local service origin and Host header');
const app = fs.readFileSync('app.js', 'utf8');
const helpersStart = app.indexOf("const SOURCE_STATE_KEY = 'ict3.marketSource.v1';");
const helpersEnd = app.indexOf('function symbolGroups(catalog) {', helpersStart);
const chartStart = app.indexOf('async function loadChart(changeScope = false) {');
const marketStart = app.indexOf('async function readMarket(scope, request) {', chartStart);
const ictStart = app.indexOf('async function loadIct(scope, cutoff, request) {', marketStart);
assert(helpersStart >= 0 && helpersEnd > helpersStart && chartStart >= 0
  && marketStart > chartStart && ictStart > marketStart, 'real UI flow functions exist');

const storage = new Map();
const renderCalls = [];
const notices = [];
function localFetch(path) {
  const target = new URL(path, origin);
  return new Promise((resolve, reject) => {
    const request = http.request({hostname: target.hostname, port: target.port, path: target.pathname + target.search,
      method: 'GET', headers: {Host: requiredHost}}, response => {
      let body = '';
      response.setEncoding('utf8');
      response.on('data', chunk => { body += chunk; });
      response.on('end', () => resolve({ok: response.statusCode >= 200 && response.statusCode < 300,
        status: response.statusCode, json: async () => JSON.parse(body)}));
    });
    request.on('error', reject);
    request.end();
  });
}
function makeUi() {
  let context;
  const elementIds = ['chart', 'chartPanel', 'chartFullscreen', 'chartTooltip', 'windowSize',
    'customWindowSize', 'sourceTransitionNotice', 'marketStatus', 'chartStatus', 'ictStatus',
    'ictZones', 'dailyLevels', 'fridayLevels', 'dailyEvents', 'book22Panel', 'symbol', 'tf',
    'markScope', 'openingSchedule', 'openingNotice'];
  const elements = Object.fromEntries(elementIds.map(id => [id, {
    value: id === 'symbol' ? 'EURUSD' : id === 'tf' ? 'M15' : '', textContent: '', hidden: false,
    classList: {toggle() {}},
  }]));
  context = {
    console, fetch: localFetch, Headers, URL, URLSearchParams, Intl, Date, JSON, Boolean, String, Math,
    localStorage: {getItem: key => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value)},
    window: {location: {origin}, history: {replaceState() {}}, prompt: () => null},
    $: id => elements[id] ?? (elements[id] = {textContent: '', hidden: false,
      classList: {toggle() {}}}),
    elements,
    api: async path => {
      const response = await localFetch(path);
      const result = await response.json();
      if (!response.ok) throw Object.assign(new Error(result.error || 'HTTP error'), {status: response.status});
      return result;
    },
    message: (id, text) => {
      const target = elements[id] ?? (elements[id] = {textContent: '', hidden: false,
        classList: {toggle() {}}});
      target.textContent = text;
      if (id === 'sourceTransitionNotice') notices.push(text);
    },
    scopeKey: scope => scope.symbol + ' ' + scope.tf,
    resetReferenceTool() {}, clearChartHover() {}, drawReferenceControls() {}, drawNotes() {},
    refreshOpenings: async () => {}, showIct() {}, render: () => renderCalls.push({
      source_id: context.chartSourceId,
      rows: context.chartData?.rows,
      markers: context.chartData?.markers,
    }),
    chartData: null, chartScope: null, chartSourceId: null, chartRequest: 0,
    requestedMarketScope: null, reviewAt: null, offset: 0, manualPriceRange: null,
    ictData: null, book22Selection: '', shownAnalysis: null, marketAvailable: undefined,
    pending: null,
    dateFormat: new Intl.DateTimeFormat('es-EC', {timeZone: 'UTC'}),
    timeFormat: new Intl.DateTimeFormat('es-EC', {timeZone: 'UTC'}),
    chartTime: value => String(value),
    frameSeconds: {M15: 900, H1: 3600, H4: 14400, D1: 86400},
  };
  context.drawReferenceControls = () => {};
  context.drawNotes = () => {};
  context.resetReferenceTool = () => {};
  context.clearChartHover = () => {};
  context.refreshOpenings = async () => {};
  context.showIct = () => {};
  context.render = () => renderCalls.push({
    source_id: vm.runInContext('chartSourceId', context),
    rows: vm.runInContext('chartData', context)?.rows,
    markers: vm.runInContext('chartData', context)?.markers,
  });
  context.renderCalls = renderCalls;
  vm.createContext(context);
  vm.runInContext(app.slice(helpersStart, helpersEnd), context);
  vm.runInContext(app.slice(chartStart, ictStart), context);
  return context;
}

async function main() {
  const first = makeUi();
  await vm.runInContext('loadChart(true)', first);
  assert.equal(vm.runInContext('chartSourceId', first), 'mt5:alpha-contract', JSON.stringify({
    chartStatus: first.elements.chartStatus.textContent,
    marketStatus: first.elements.marketStatus.textContent,
    vmSourceId: vm.runInContext('chartSourceId', first),
    vmChart: vm.runInContext('chartData', first),
  }));
  assert.deepEqual(Array.from(vm.runInContext('chartData', first).markers), ['alpha-poi']);

  await vm.runInContext('loadChart(false)', first);
  assert.equal(vm.runInContext('chartSourceId', first), 'mt5:alpha-contract');
  assert.deepEqual(Array.from(vm.runInContext('chartData', first).markers), ['alpha-poi'], 'warming retains old chart');
  assert.match(first.elements.chartStatus.textContent, /Histórico.*Broker-A.*recogiendo.*Broker-B/);
  assert.match(first.elements.sourceTransitionNotice.textContent, /Bróker: Broker-A → Broker-B/);
  assert.match(first.elements.sourceTransitionNotice.textContent, /EURUSD \(EURUSDpro\), D1\/H4\/H1\/M15/);
  assert.equal(notices.length, 1, 'transition has one visible notice');

  await vm.runInContext('loadChart(false)', first);
  assert.equal(vm.runInContext('chartSourceId', first), 'mt5:beta-contract');
  assert.deepEqual(Array.from(vm.runInContext('chartData', first).markers), ['beta-bos', 'beta-poi']);
  assert.deepEqual(Array.from(vm.runInContext('chartData', first).rows[0]), [200, 1.2, 1.3, 1.1, 1.25]);
  assert.equal(notices.length, 1, 'warming completion does not repeat notice');
  assert.equal(renderCalls.at(-1).source_id, 'mt5:beta-contract');
  assert.deepEqual(Array.from(renderCalls.at(-1).markers), ['beta-bos', 'beta-poi']);

  const reloaded = makeUi();
  await vm.runInContext('loadChart(true)', reloaded);
  assert.equal(vm.runInContext('chartSourceId', reloaded), 'mt5:beta-contract');
  assert.equal(notices.length, 1, 'reload does not repeat persisted notice');
  console.log('M6 service→UI E2E: historical warming, new-source chart markers, one persisted notice; PASS');
}

main().catch(error => { console.error(error); process.exitCode = 1; });
