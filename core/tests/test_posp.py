import pytest

from sccs_core.posp_consensus import PoSPArbiter


def test_probability_matches_formula_with_margin():
    arb = PoSPArbiter(cost_c=1.0, reward_r=10.0, stake_s=100.0, adversary_ratio_r=0.1)
    assert arb.calculate_challenge_probability() == pytest.approx(0.9 / 110 + 0.01)


def test_probability_is_capped_at_one():
    assert PoSPArbiter(cost_c=1e6).calculate_challenge_probability() == 1.0
    assert PoSPArbiter(reward_r=0, stake_s=0).calculate_challenge_probability() == 1.0


def test_challenge_extremes():
    assert PoSPArbiter.trigger_challenge(1.0) is True
    assert PoSPArbiter.trigger_challenge(-1.0) is False


def test_slash_falls_back_to_file_without_database(tmp_path):
    log_path = tmp_path / "audit.log"
    arb = PoSPArbiter(audit_log_path=str(log_path))
    assert arb.slash_stake("node-7", reason="test") is True
    assert "node=node-7" in log_path.read_text()


def test_no_default_database_credentials():
    assert PoSPArbiter().db_url is None
