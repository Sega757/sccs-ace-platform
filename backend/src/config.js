const path = require('path');

// Load .env from the repository root when running locally (Docker passes real env vars).
require('dotenv').config({ path: path.join(__dirname, '../../.env') });

const env = process.env;

function required(name) {
  const value = env[name];
  if (!value) throw new Error(`Missing required environment variable: ${name}`);
  return value;
}

const isProduction = env.NODE_ENV === 'production';

module.exports = {
  isProduction,
  port: Number(env.PORT || 3000),
  databaseUrl: () => required('DATABASE_URL'),
  redisUrl: () => required('REDIS_URL'),
  chronosHost: env.CHRONOS_GRPC_HOST || 'localhost:50051',
  protoDir: env.PROTO_DIR || path.join(__dirname, '../../proto'),
  corsOrigins: (env.CORS_ORIGINS || 'http://localhost:8080')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean),
  adminApiKey: env.ADMIN_API_KEY || '',
  grpcTimeoutMs: Number(env.GRPC_TIMEOUT_MS || 5000),
  huberDelta: Number(env.HUBER_DELTA || 1.35),
};
