const grpc = require('@grpc/grpc-js');
const protoLoader = require('@grpc/proto-loader');
const path = require('path');

/** Create a promise-based client for sccs.v1.chronos.RealityFilter. */
function createChronosClient({ host, protoDir, timeoutMs = 5000 }) {
  const definition = protoLoader.loadSync(path.join(protoDir, 'chronos_interface.proto'), {
    keepCase: true,
    longs: String,
    enums: String,
    defaults: true,
    oneofs: true,
  });
  const { RealityFilter } = grpc.loadPackageDefinition(definition).sccs.v1.chronos;
  const client = new RealityFilter(host, grpc.credentials.createInsecure());

  const call = (method, request) =>
    new Promise((resolve, reject) => {
      client[method](request, { deadline: Date.now() + timeoutMs }, (err, res) =>
        err ? reject(err) : resolve(res),
      );
    });

  return {
    ingestTelemetry: (req) => call('IngestTelemetry', req),
    sterilizeAndAlign: (req) => call('SterilizeAndAlign', req),
    close: () => client.close(),
  };
}

module.exports = { createChronosClient };
