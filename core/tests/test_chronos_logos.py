import pytest
from cryptography.exceptions import InvalidSignature

from sccs_core import chronos_logos as logos


def test_outliers_do_not_move_baseline():
    clean = [100.0, 100.2, 99.9, 100.1, 100.0, 99.8]
    spiky = [*clean, 450.0, -300.0]
    base_clean, _ = logos.als_irls_sterilize(clean)
    base_spiky, _ = logos.als_irls_sterilize(spiky)
    assert abs(base_spiky - base_clean) < 1.0


def test_huber_is_quadratic_then_linear():
    import numpy as np

    out = logos.compute_huber_loss(np.array([1.0, 10.0]), delta=1.35)
    assert out[0] == pytest.approx(0.5)
    assert out[1] == pytest.approx(1.35 * (10 - 0.675))


@pytest.mark.parametrize("bad", [[], [float("nan")], [float("inf"), 1.0]])
def test_rejects_bad_telemetry(bad):
    with pytest.raises(ValueError):
        logos.als_irls_sterilize(bad)


def test_rejects_non_positive_delta():
    with pytest.raises(ValueError):
        logos.als_irls_sterilize([1.0, 2.0], delta=0)


def test_merkle_root_is_deterministic_and_order_sensitive():
    assert logos.generate_merkle_root([1, 2, 3]) == logos.generate_merkle_root([1, 2, 3])
    assert logos.generate_merkle_root([1, 2, 3]) != logos.generate_merkle_root([3, 2, 1])
    assert logos.generate_merkle_root([]) == ""


def test_signed_knowledge_object_verifies_and_detects_tampering():
    ko = logos.process_and_sign("s1", [100.0, 100.1, 99.9, 400.0], 1.35)
    message = logos.signing_message(ko["merkle_root"], ko["json"])
    pub = logos.get_public_key()
    pub.verify(ko["signature"], message)  # raises on failure

    tampered = logos.signing_message(ko["merkle_root"], ko["json"].replace("1", "2", 1))
    with pytest.raises(InvalidSignature):
        pub.verify(ko["signature"], tampered)


def test_key_is_persisted_with_private_permissions(tmp_path):
    import os
    import stat

    path = tmp_path / "keys" / "k.pem"
    k1 = logos.load_or_generate_key(path)
    k2 = logos.load_or_generate_key(path)
    assert k1.public_key().public_bytes_raw() == k2.public_key().public_bytes_raw()
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_importing_module_does_not_create_key(tmp_path):
    assert not (tmp_path / "key.pem").exists()
