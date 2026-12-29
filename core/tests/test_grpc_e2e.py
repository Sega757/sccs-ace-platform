import grpc
import pytest

from sccs_core import chronos_logos as logos
from sccs_core.chronos_nexus import RealityFilterServicer, build_server
from sccs_core.generated import chronos_interface_pb2 as pb
from sccs_core.generated import chronos_interface_pb2_grpc as pb_grpc


@pytest.fixture()
def stub():
    server, port = build_server("0", servicer=RealityFilterServicer(drop_rate=0.0))
    server.start()
    channel = grpc.insecure_channel(f"localhost:{port}")
    yield pb_grpc.RealityFilterStub(channel)
    channel.close()
    server.stop(0)


def test_full_pipeline_returns_verifiable_signature(stub):
    telemetry = stub.IngestTelemetry(pb.TelemetryRequest(session_id="a", query_target="ticks"))
    assert not telemetry.signal_absent and len(telemetry.raw_values) == 10

    ko = stub.SterilizeAndAlign(
        pb.SterilizationRequest(
            session_id="a", raw_values=list(telemetry.raw_values), huber_delta=1.35
        )
    )
    logos.get_public_key().verify(
        ko.ed25519_signature, logos.signing_message(ko.merkle_root_hash, ko.rfc8785_canonical_json)
    )


def test_corrupted_target_fails_fast(stub):
    resp = stub.IngestTelemetry(pb.TelemetryRequest(session_id="a", query_target="corrupted"))
    assert resp.signal_absent and list(resp.raw_values) == []


def test_empty_values_is_invalid_argument(stub):
    with pytest.raises(grpc.RpcError) as err:
        stub.SterilizeAndAlign(pb.SterilizationRequest(session_id="a", huber_delta=1.35))
    assert err.value.code() == grpc.StatusCode.INVALID_ARGUMENT
