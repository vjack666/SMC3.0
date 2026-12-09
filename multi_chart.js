/* Four independent, closed-bar OHLC views for the selected instrument. */
(function (root) {
  'use strict';
  const SECONDS = Object.freeze({D1: 86400, H4: 14400, H1: 3600, M15: 900});
  const FRAMES = Object.freeze(['D1', 'H4', 'H1', 'M15']);

  function closedRows(data, frame, cutoff = null) {
    if (!FRAMES.includes(frame) || !data || !Array.isArray(data.rows)) {
      throw new TypeError('Se requieren velas OHLC para D1, H4, H1 o M15.');
    }
    const rows = data.rows;
    const result = [];
    // MT5 position zero is live. A bar is admitted only when its successor
    // confirms closure and its nominal end is no later than the as-of cutoff.
    for (let i = 0; i + 1 < rows.length; i++) {
      const row = rows[i], next = rows[i + 1];
      if (!Array.isArray(row) || row.length < 5 || !Array.isArray(next) || next.length < 1) continue;
      const [time, open, high, low, close] = row;
      if (![time, open, high, low, close, next[0]].every(Number.isFinite)) continue;
      const closedAt = Math.min(time + SECONDS[frame], next[0]);
      if (cutoff == null || closedAt <= cutoff) result.push(row);
    }
    return result;
  }

  function draw(canvas, data, frame, cutoff = null) {
    const rows = closedRows(data, frame, cutoff);
    const width = Math.max(1, canvas.clientWidth || 360);
    const height = Math.max(1, canvas.clientHeight || 230);
    const ratio = root.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = '#101824';
    ctx.fillRect(0, 0, width, height);
    ctx.font = '11px system-ui';
    ctx.fillStyle = '#b8c7d8';
    ctx.fillText(frame, 10, 15);
    if (!rows.length) {
      ctx.fillStyle = '#9aa9b9';
      ctx.fillText('Sin velas cerradas al corte', 10, 38);
      return {frame, rows, drawn: 0};
    }
    const left = 10, right = width - 54, top = 24, bottom = height - 26;
    const visible = rows.slice(-Math.max(12, Math.floor((right - left) / 5)));
    const lo = Math.min(...visible.map(row => row[3]));
    const hi = Math.max(...visible.map(row => row[2]));
    const span = hi - lo || Math.max(Math.abs(hi) * 0.0001, 0.00001);
    const y = price => top + (hi - price) / span * (bottom - top);
    const step = (right - left) / visible.length;
    const body = Math.max(1, Math.min(8, step * 0.68));
    ctx.strokeStyle = '#26364a';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const yy = top + (bottom - top) * i / 4;
      ctx.beginPath(); ctx.moveTo(left, yy); ctx.lineTo(right, yy); ctx.stroke();
    }
    visible.forEach((row, i) => {
      const x = left + (i + 0.5) * step;
      const color = row[4] >= row[1] ? '#57cfaa' : '#f18186';
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.moveTo(x, y(row[2])); ctx.lineTo(x, y(row[3])); ctx.stroke();
      const yOpen = y(row[1]), yClose = y(row[4]);
      ctx.fillRect(x - body / 2, Math.min(yOpen, yClose), body, Math.max(1, Math.abs(yOpen - yClose)));
    });
    const digits = Number.isInteger(data.digits) ? data.digits : 5;
    ctx.fillStyle = '#b8c7d8';
    ctx.textAlign = 'right';
    ctx.fillText(hi.toFixed(digits), width - 4, top + 4);
    ctx.fillText(lo.toFixed(digits), width - 4, bottom);
    ctx.textAlign = 'left';
    const last = visible[visible.length - 1];
    ctx.fillText(new Date(last[0] * 1000).toISOString().slice(0, 16).replace('T', ' '), left, height - 7);
    return {frame, rows, drawn: visible.length};
  }

  const api = Object.freeze({FRAMES, SECONDS, closedRows, draw});
  root.ICT3MultiChart = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
