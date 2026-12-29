// Background worker. Runs as its own process so API restarts do not interrupt jobs.
const crypto = require('crypto');
const { Worker } = require('bullmq');
const { Pool } = require('pg');
const config = require('./config');
const { QUEUE_NAME, createRedis } = require('./modules/scheduler/queue');

const pool = new Pool({ connectionString: config.databaseUrl() });
const connection = createRedis(config.redisUrl());

const worker = new Worker(
  QUEUE_NAME,
  async (job) => {
    const prompt = job.data.prompt || 'Auto-generated prompt';
    const hash = crypto.createHash('sha256').update(prompt).digest('hex');

    // STUB: no model is called yet. Replace this block with the real generation step.
    const start = Date.now();
    await new Promise((resolve) => setTimeout(resolve, 500));
    const executionTime = Date.now() - start;

    await pool.query(
      `INSERT INTO generation_logs (model_used, prompt_hash, prompt_text, response_text, execution_time_ms, status)
       VALUES ($1, $2, $3, $4, $5, $6)`,
      ['Neocortex-Chronos-V3-Hybrid', hash, prompt, 'Generated via BullMQ worker (stub).', executionTime, 'success'],
    );
    return { status: 'success' };
  },
  { connection },
);

worker.on('completed', (job) => console.log(`job ${job.id} completed`));
worker.on('failed', (job, err) => console.error(`job ${job && job.id} failed: ${err.message}`));

async function shutdown() {
  await worker.close();
  await connection.quit();
  await pool.end();
  process.exit(0);
}
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
