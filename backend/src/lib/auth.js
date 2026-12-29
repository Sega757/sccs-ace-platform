const crypto = require('crypto');

/**
 * Guards operational endpoints (logs, generate, verify).
 * - ADMIN_API_KEY set  -> request must send it in `x-api-key`.
 * - not set, production -> endpoint is disabled (503) rather than silently open.
 * - not set, development -> open, for local convenience.
 */
function requireAdmin({ adminApiKey, isProduction }) {
  return (req, res, next) => {
    if (!adminApiKey) {
      if (isProduction) return res.status(503).json({ error: 'Admin API disabled: set ADMIN_API_KEY' });
      return next();
    }
    const given = Buffer.from(String(req.get('x-api-key') || ''));
    const expected = Buffer.from(adminApiKey);
    const ok = given.length === expected.length && crypto.timingSafeEqual(given, expected);
    if (!ok) return res.status(401).json({ error: 'Unauthorized' });
    return next();
  };
}

module.exports = { requireAdmin };
