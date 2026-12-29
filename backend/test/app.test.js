const test = require('node:test');
const assert = require('node:assert/strict');
const { createApp } = require('../src/app');

const baseConfig = { corsOrigins: ['http://localhost:8080'], adminApiKey: '', isProduction: false, huberDelta: 1.35 };

function startApp({ rowsFor = () => [], config = baseConfig, chronos, queue } = {}) {
  const calls = [];
  const pool = {
    query: async (sql, params) => {
      calls.push({ sql, params });
      return { rows: rowsFor(sql, params) };
    },
  };
  const app = createApp({
    pool,
    queue: queue || { add: async () => ({ id: '42' }) },
    chronos: chronos || { ingestTelemetry: async () => ({ signal_absent: true }), sterilizeAndAlign: async () => ({}) },
    config,
  });
  return new Promise((resolve) => {
    const server = app.listen(0, () => {
      const base = `http://127.0.0.1:${server.address().port}`;
      resolve({ base, calls, close: () => new Promise((r) => server.close(r)) });
    });
  });
}

test('health is public', async () => {
  const s = await startApp();
  const res = await fetch(`${s.base}/api/health`);
  assert.equal(res.status, 200);
  assert.equal((await res.json()).status, 'healthy');
  await s.close();
});

test('articles list only published rows', async () => {
  const s = await startApp();
  await fetch(`${s.base}/api/articles`);
  assert.match(s.calls[0].sql, /status = 'published'/);
  await s.close();
});

test('unknown slug returns 404', async () => {
  const s = await startApp({ rowsFor: () => [] });
  const res = await fetch(`${s.base}/api/articles/slug/nope`);
  assert.equal(res.status, 404);
  await s.close();
});

test('slug query is parameterized (no SQL injection surface)', async () => {
  const s = await startApp();
  await fetch(`${s.base}/api/articles/slug/${encodeURIComponent("x' OR '1'='1")}`);
  assert.deepEqual(s.calls[0].params, ["x' OR '1'='1"]);
  assert.ok(!s.calls[0].sql.includes('OR'));
  await s.close();
});

test('non-numeric article id is a 400, not a 500', async () => {
  const s = await startApp();
  const res = await fetch(`${s.base}/api/articles/abc/blocks`);
  assert.equal(res.status, 400);
  await s.close();
});

test('admin routes are disabled in production without a key', async () => {
  const s = await startApp({ config: { ...baseConfig, isProduction: true } });
  const res = await fetch(`${s.base}/api/logs`);
  assert.equal(res.status, 503);
  await s.close();
});

test('admin routes require the api key when configured', async () => {
  const s = await startApp({ config: { ...baseConfig, adminApiKey: 'secret' } });
  assert.equal((await fetch(`${s.base}/api/logs`)).status, 401);
  assert.equal((await fetch(`${s.base}/api/logs`, { headers: { 'x-api-key': 'wrong' } })).status, 401);
  assert.equal((await fetch(`${s.base}/api/logs`, { headers: { 'x-api-key': 'secret' } })).status, 200);
  await s.close();
});

test('generate validates the prompt and returns 202 with a job id', async () => {
  const s = await startApp();
  const post = (body) =>
    fetch(`${s.base}/api/generate`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  assert.equal((await post({})).status, 400);
  assert.equal((await post({ prompt: '   ' })).status, 400);
  const ok = await post({ prompt: 'hello' });
  assert.equal(ok.status, 202);
  assert.equal((await ok.json()).job_id, '42');
  await s.close();
});

test('malformed JSON is a 400', async () => {
  const s = await startApp();
  const res = await fetch(`${s.base}/api/generate`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{oops' });
  assert.equal(res.status, 400);
  await s.close();
});

test('verify returns fail-fast when the signal is absent', async () => {
  const s = await startApp();
  const res = await fetch(`${s.base}/api/verify`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ session_id: 's', query_target: 'corrupted' }),
  });
  assert.equal((await res.json()).status, 'fail-fast');
  await s.close();
});

test('verify passes telemetry through sterilization', async () => {
  const chronos = {
    ingestTelemetry: async () => ({ signal_absent: false, raw_values: [1, 2, 3] }),
    sterilizeAndAlign: async (req) => ({ object_id: 'KO_1', huber_delta: req.huber_delta, n: req.raw_values.length }),
  };
  const s = await startApp({ chronos });
  const res = await fetch(`${s.base}/api/verify`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ session_id: 's', query_target: 'ticks' }),
  });
  const body = await res.json();
  assert.equal(body.status, 'success');
  assert.equal(body.knowledge_object.n, 3);
  assert.equal(body.knowledge_object.huber_delta, 1.35);
  await s.close();
});

test('gRPC failure becomes 502', async () => {
  const chronos = {
    ingestTelemetry: async () => {
      throw Object.assign(new Error('14 UNAVAILABLE'), { code: 14, details: 'no connection' });
    },
  };
  const s = await startApp({ chronos });
  const res = await fetch(`${s.base}/api/verify`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ session_id: 's', query_target: 'ticks' }),
  });
  assert.equal(res.status, 502);
  await s.close();
});

test('security headers are set', async () => {
  const s = await startApp();
  const res = await fetch(`${s.base}/api/health`);
  assert.equal(res.headers.get('x-powered-by'), null);
  assert.ok(res.headers.get('x-content-type-options'));
  await s.close();
});
