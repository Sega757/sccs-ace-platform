const { Queue } = require('bullmq');
const Redis = require('ioredis');

const QUEUE_NAME = 'sccsGenerationQueue';

/** BullMQ requires maxRetriesPerRequest: null on its Redis connections. */
function createRedis(url) {
  return new Redis(url, { maxRetriesPerRequest: null });
}

function createQueue(connection) {
  return new Queue(QUEUE_NAME, { connection });
}

module.exports = { QUEUE_NAME, createRedis, createQueue };
