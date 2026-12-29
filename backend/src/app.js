const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const { requireAdmin } = require('./lib/auth');

const asyncRoute = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

const MAX_PROMPT_LENGTH = 4000;

/**
 * Build the Express app. Dependencies are injected so it can be tested without
 * Postgres, Redis or the gRPC service.
 */
function createApp({ pool, queue, chronos, config, isReady = async () => true }) {
  const app = express();
  const admin = requireAdmin(config);

  app.disable('x-powered-by');
  app.use(helmet());
  app.use(cors({ origin: config.corsOrigins }));
  app.use(express.json({ limit: '100kb' }));
  app.use('/api', rateLimit({ windowMs: 60_000, limit: 300, standardHeaders: true, legacyHeaders: false }));

  // --- health ---------------------------------------------------------------
  app.get('/api/health', (_req, res) => res.json({ status: 'healthy', service: 'SCCS Control Plane' }));
  app.get(
    '/api/ready',
    asyncRoute(async (_req, res) => {
      const ok = await isReady().catch(() => false);
      res.status(ok ? 200 : 503).json({ status: ok ? 'ready' : 'unavailable' });
    }),
  );

  // --- public read API ------------------------------------------------------
  app.get(
    '/api/sites',
    asyncRoute(async (_req, res) => {
      const { rows } = await pool.query('SELECT * FROM sites WHERE is_active = true ORDER BY id');
      res.json(rows);
    }),
  );

  app.get(
    '/api/categories',
    asyncRoute(async (_req, res) => {
      const { rows } = await pool.query('SELECT * FROM categories ORDER BY id');
      res.json(rows);
    }),
  );

  app.get(
    '/api/articles',
    asyncRoute(async (_req, res) => {
      const { rows } = await pool.query(
        `SELECT a.*, c.name AS category_name, c.frequency_type
           FROM articles a
           LEFT JOIN categories c ON a.category_id = c.id
          WHERE a.status = 'published'
          ORDER BY a.published_at DESC`,
      );
      res.json(rows);
    }),
  );

  app.get(
    '/api/articles/slug/:slug',
    asyncRoute(async (req, res) => {
      const { rows } = await pool.query(
        `SELECT a.*, c.name AS category_name, c.frequency_type
           FROM articles a
           LEFT JOIN categories c ON a.category_id = c.id
          WHERE a.slug = $1 AND a.status = 'published'`,
        [req.params.slug],
      );
      if (rows.length === 0) return res.status(404).json({ error: 'Article not found' });

      const article = rows[0];
      const blocks = await pool.query(
        'SELECT * FROM article_blocks WHERE article_id = $1 ORDER BY position ASC',
        [article.id],
      );
      article.blocks = blocks.rows;
      return res.json(article);
    }),
  );

  app.get(
    '/api/articles/:id/blocks',
    asyncRoute(async (req, res) => {
      const id = Number.parseInt(req.params.id, 10);
      if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid article id' });
      const { rows } = await pool.query(
        `SELECT b.* FROM article_blocks b
           JOIN articles a ON a.id = b.article_id
          WHERE b.article_id = $1 AND a.status = 'published'
          ORDER BY b.position ASC`,
        [id],
      );
      return res.json(rows);
    }),
  );

  app.get(
    '/api/metrics',
    asyncRoute(async (_req, res) => {
      const { rows } = await pool.query('SELECT * FROM metrics ORDER BY recorded_at ASC');
      const byArticle = {};
      for (const row of rows) byArticle[row.article_id] = row; // latest row wins
      res.json(byArticle);
    }),
  );

  // --- operational API (admin) ---------------------------------------------
  app.get(
    '/api/logs',
    admin,
    asyncRoute(async (_req, res) => {
      const { rows } = await pool.query('SELECT * FROM generation_logs ORDER BY created_at DESC LIMIT 50');
      res.json(rows);
    }),
  );

  app.post(
    '/api/generate',
    admin,
    asyncRoute(async (req, res) => {
      const prompt = req.body && req.body.prompt;
      if (typeof prompt !== 'string' || prompt.trim() === '' || prompt.length > MAX_PROMPT_LENGTH) {
        return res.status(400).json({ error: `prompt must be a non-empty string up to ${MAX_PROMPT_LENGTH} chars` });
      }
      const job = await queue.add('generateArticle', { prompt });
      return res.status(202).json({ status: 'queued', job_id: job.id });
    }),
  );

  // Run telemetry through the Reality Filter and return a signed Knowledge Object.
  app.post(
    '/api/verify',
    admin,
    asyncRoute(async (req, res) => {
      const { session_id: sessionId, query_target: queryTarget } = req.body || {};
      if (typeof sessionId !== 'string' || !sessionId || typeof queryTarget !== 'string' || !queryTarget) {
        return res.status(400).json({ error: 'session_id and query_target are required strings' });
      }

      const telemetry = await chronos.ingestTelemetry({ session_id: sessionId, query_target: queryTarget });
      if (telemetry.signal_absent) {
        return res.json({ status: 'fail-fast', message: 'Signal Absent' });
      }
      const knowledgeObject = await chronos.sterilizeAndAlign({
        session_id: sessionId,
        raw_values: telemetry.raw_values,
        huber_delta: config.huberDelta,
      });
      return res.json({ status: 'success', knowledge_object: knowledgeObject });
    }),
  );

  // --- errors ---------------------------------------------------------------
  app.use('/api', (_req, res) => res.status(404).json({ error: 'Not found' }));

  app.use((err, _req, res, _next) => {
    if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
    if (err.code !== undefined && typeof err.code === 'number' && err.details !== undefined) {
      return res.status(502).json({ error: 'Reality Filter unavailable' }); // gRPC error
    }
    console.error(err);
    return res.status(500).json({ error: 'Internal Server Error' });
  });

  return app;
}

module.exports = { createApp };
