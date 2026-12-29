import pytest


@pytest.fixture(autouse=True)
def _isolated_key(tmp_path, monkeypatch):
    """Every test gets its own signing key so nothing is written to the repo."""
    from sccs_core import chronos_logos

    monkeypatch.setenv("SCCS_SIGNING_KEY_PATH", str(tmp_path / "key.pem"))
    monkeypatch.setattr(chronos_logos, "_private_key", None)
    monkeypatch.setenv("SCCS_SLASHING_LOG", str(tmp_path / "slash.log"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
