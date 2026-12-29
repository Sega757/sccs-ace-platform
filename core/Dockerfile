# Build context is the REPOSITORY ROOT (the image needs /proto):
#   docker build -f core/Dockerfile .
FROM python:3.12-slim AS build
WORKDIR /repo
RUN pip install --no-cache-dir build grpcio-tools
COPY core ./core
COPY proto ./proto
COPY scripts ./scripts
RUN sh scripts/gen_protos.sh && python -m build --wheel --outdir /dist ./core

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    SCCS_SIGNING_KEY_PATH=/var/lib/sccs/keys/ed25519_private.pem
RUN useradd --system --uid 10001 --create-home sccs \
 && mkdir -p /var/lib/sccs/keys && chown -R sccs:sccs /var/lib/sccs
COPY --from=build /dist/*.whl /tmp/
RUN pip install /tmp/*.whl && rm -f /tmp/*.whl
USER sccs
WORKDIR /home/sccs
EXPOSE 50051
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=5 \
  CMD ["python", "-c", "import grpc,sys;from grpc_health.v1 import health_pb2 as p,health_pb2_grpc as g;r=g.HealthStub(grpc.insecure_channel('localhost:50051')).Check(p.HealthCheckRequest(),timeout=3);sys.exit(0 if r.status==p.HealthCheckResponse.SERVING else 1)"]
CMD ["sccs-core", "--port", "50051"]
