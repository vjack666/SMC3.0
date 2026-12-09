const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const multi = require('./multi_chart.js');

assert.deepEqual(multi.FRAMES, ['D1', 'H4', 'H1', 'M15']);
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const app = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8');
const server = fs.readFileSync(path.join(__dirname, 'smc.py'), 'utf8');
const diary = fs.readFileSync(path.join(__dirname, 'diario.py'), 'utf8');
assert.match(server, /"\/multi_chart\.js": \("multi_chart\.js", "text\/javascript; charset=utf-8"\)/);
assert.match(diary, /ICT3_TIMEFRAMES = frozenset\(\("D1", "H4", "H1", "M15"\)\)/);
for (const frame of multi.FRAMES) {
  assert.match(html, new RegExp(`id="chart${frame}" data-frame="${frame}"`));
  assert.match(app, new RegExp(`tf: frame`));
}
assert.match(app, /api\/chart\?' \+ new URLSearchParams\(\{symbol, tf: frame\}\)/);
assert.match(app, /ICT3MultiChart\.draw\(\$\('chart' \+ frame\), data, frame, fourChartCache\.cutoff\)/);

const base = 1_700_000_000;
const fixtures = Object.fromEntries(multi.FRAMES.map((frame, index) => {
  const seconds = multi.SECONDS[frame];
  const price = 1.1 + index * 0.1;
  return [frame, {digits: 5, rows: [
    [base, price, price + .03, price - .02, price + .01],
    [base + seconds, price + .01, price + .04, price, price + .02],
    // Position zero is an evolving candle and must never appear.
    [base + 2 * seconds, price + .02, price + .20, price - .20, price + .10],
  ]}];
}));

const drawn = [];
for (const frame of multi.FRAMES) {
  const data = fixtures[frame];
  const closed = multi.closedRows(data, frame, base + 2 * multi.SECONDS[frame]);
  assert.equal(closed.length, 2, `${frame} must contain two closed bars`);
  assert.equal(closed[0][1], data.rows[0][1]);
  assert.equal(closed[1][1], data.rows[1][1]);
  assert.ok(!closed.includes(data.rows[2]), `${frame} leaked the live position-zero candle`);
  assert.equal(multi.closedRows(data, frame, base + multi.SECONDS[frame]).length, 1,
    `${frame} must not leak a candle that closes after the as-of cutoff`);
  const calls = [];
  const context = new Proxy({}, {get(_target, name) {
    if (name === 'measureText') return value => ({width: String(value).length * 5});
    if (name === 'setTransform' || name === 'clearRect' || name === 'fillRect'
        || name === 'fillText' || name === 'beginPath' || name === 'moveTo'
        || name === 'lineTo' || name === 'stroke') return (...args) => calls.push([name, ...args]);
    return undefined;
  }});
  const result = multi.draw({clientWidth: 360, clientHeight: 220, getContext: () => context}, data,
    frame, base + 2 * multi.SECONDS[frame]);
  assert.equal(result.drawn, 2);
  assert.deepEqual(result.rows, closed);
  assert.ok(calls.some(call => call[0] === 'fillRect'), `${frame} did not draw OHLC candle bodies`);
  drawn.push(result.rows);
}
for (let i = 0; i < drawn.length; i++) {
  for (let j = i + 1; j < drawn.length; j++) {
    assert.notDeepEqual(drawn[i], drawn[j], 'timeframe series must not be clones');
  }
}
assert.throws(() => multi.closedRows(fixtures.D1, 'M1'), /D1, H4, H1 o M15/);
assert.throws(() => multi.closedRows(fixtures.D1, 'M5'), /D1, H4, H1 o M15/);
console.log('Four independent OHLC chart contracts passed.');
