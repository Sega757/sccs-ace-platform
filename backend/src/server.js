const { Pool } = require('pg');
const config = require('./config');
const { createApp } = require('./app');
const { createRedis, createQueue } = require('./modules/scheduler/queue');
const { createChronosClient } = require('./lib/chronosClient');

const pool = new Pool({ connectionString: config.databaseUrl() });
const redis = createRedis(config.redisUrl());
const queue = createQueue(redis);
const chronos = createChronosClient({
  host: config.chronosHost,
  protoDir: config.protoDir,
  timeoutMs: config.grpcTimeoutMs,
});

const app = createApp({
  pool,
  queue,
  chronos,
  config,
  isReady: async () => {
    await pool.query('SELECT 1');
    return (await redis.ping()) === 'PONG';
  },
});

const server = app.listen(config.port, () => {
  console.log(`SCCS Control Plane listening on :${config.port}`);
});

async function shutdown(signal) {
  console.log(`${signal} received, shutting down`);
  server.close();
  await Promise.allSettled([queue.close(), redis.quit(), pool.end()]);
  chronos.close();
  process.exit(0);
}
process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT', () => shutdown('SIGINT'));
