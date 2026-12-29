"""Chronos Nexus: gRPC host for the Reality Filter service."""

from __future__ import annotations

import argparse
import logging
import os
import random
import signal
from concurrent import futures

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc

from sccs_core import chronos_logos
from sccs_core.generated import chronos_interface_pb2 as pb
from sccs_core.generated import chronos_interface_pb2_grpc as pb_grpc

log = logging.getLogger("sccs_core.nexus")

SERVICE_NAME = "sccs.v1.chronos.RealityFilter"
DEFAULT_HUBER_DELTA = 1.35


class RealityFilterServicer(pb_grpc.RealityFilterServicer):
    """Reality Filter service.

    IngestTelemetry currently produces SIMULATED telemetry (random walk with
    heavy-tailed spikes). Replace `_simulate_telemetry` with a real feed adapter
    before using this for anything other than demos and tests.
    """

    def __init__(self, drop_rate: float | None = None, rng: random.Random | None = None) -> None:
        if drop_rate is None:
            drop_rate = float(os.environ.get("SIMULATED_DROP_RATE", "0.0"))
        self.drop_rate = drop_rate
        self._rng = rng or random.Random()  # noqa: S311 - simulation only

    def _simulate_telemetry(self) -> list[float]:
        value = 100.0
        values: list[float] = []
        for _ in range(10):
            value += self._rng.gauss(0, 0.5)
            if self._rng.random() < 0.1:  # occasional Cauchy-like spike
                spike = self._rng.choice([1, -1]) * self._rng.uniform(50, 500)
                values.append(round(value + spike, 2))
            else:
                values.append(round(value, 2))
        return values

    def IngestTelemetry(self, request, context):  # noqa: N802 - gRPC naming
        log.info("ingest session=%s target=%s", request.session_id, request.query_target)

        # Deterministic fail-fast: corrupted/absent input never falls back to generated data.
        if request.query_target == "corrupted" or self._rng.random() < self.drop_rate:
            log.warning("fail-fast: signal absent (session=%s)", request.session_id)
            return pb.TelemetryResponse(
                session_id=request.session_id, raw_values=[], signal_absent=True
            )

        return pb.TelemetryResponse(
            session_id=request.session_id,
            raw_values=self._simulate_telemetry(),
            signal_absent=False,
        )

    def SterilizeAndAlign(self, request, context):  # noqa: N802 - gRPC naming
        log.info("sterilize session=%s n=%d", request.session_id, len(request.raw_values))
        delta = request.huber_delta or DEFAULT_HUBER_DELTA
        try:
            ko = chronos_logos.process_and_sign(request.session_id, list(request.raw_values), delta)
        except ValueError as exc:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(str(exc))
            return pb.KnowledgeObject()
        except Exception:
            log.exception("sterilization failed")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details("internal error")
            return pb.KnowledgeObject()

        return pb.KnowledgeObject(
            object_id=ko["object_id"],
            timestamp_utc_ms=ko["timestamp"],
            rfc8785_canonical_json=ko["json"],
            huber_residual_delta=ko["huber_residual"],
            signal_present=ko["signal_present"],
            ed25519_signature=ko["signature"],
            merkle_root_hash=ko["merkle_root"],
        )


def build_server(
    port: str = "50051", max_workers: int = 10, servicer=None
) -> tuple[grpc.Server, int]:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers))
    pb_grpc.add_RealityFilterServicer_to_server(servicer or RealityFilterServicer(), server)

    health_servicer = health.HealthServicer()
    health_servicer.set(SERVICE_NAME, health_pb2.HealthCheckResponse.SERVING)
    health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)

    bound_port = server.add_insecure_port(f"[::]:{port}")  # TLS is expected at the mesh/ingress
    return server, bound_port


def main() -> None:
    parser = argparse.ArgumentParser(description="SCCS Chronos V3 Reality Filter")
    parser.add_argument("--port", default=os.environ.get("GRPC_PORT", "50051"))
    args = parser.parse_args()

    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    chronos_logos.get_private_key()  # fail early if the key is unreadable
    server, port = build_server(args.port)
    server.start()
    log.info("Chronos V3 Reality Filter listening on :%s", port)

    stop = {"requested": False}

    def _shutdown(*_):
        stop["requested"] = True
        log.info("shutting down")
        server.stop(grace=5)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)
    server.wait_for_termination()


if __name__ == "__main__":
    main()
