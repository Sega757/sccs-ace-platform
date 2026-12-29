"""Chronos Logos: noise sterilization (Huber / ALS-IRLS), Merkle root and Ed25519 signing."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import uuid
from pathlib import Path

import numpy as np
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

log = logging.getLogger(__name__)

DEFAULT_KEY_PATH = "./.keys/ed25519_private.pem"


def key_path() -> Path:
    """Location of the signing key. Override with SCCS_SIGNING_KEY_PATH."""
    return Path(os.environ.get("SCCS_SIGNING_KEY_PATH", DEFAULT_KEY_PATH))


def load_or_generate_key(path: Path | None = None) -> ed25519.Ed25519PrivateKey:
    """Load the Ed25519 key, creating it (mode 0600) on first use.

    The key is never written next to the source code and is git-ignored.
    In Docker, mount a volume at the key path so the key survives restarts.
    """
    path = path or key_path()
    if path.exists():
        key = serialization.load_pem_private_key(path.read_bytes(), password=None)
        if not isinstance(key, ed25519.Ed25519PrivateKey):
            raise ValueError(f"{path} is not an Ed25519 private key")
        return key

    key = ed25519.Ed25519PrivateKey.generate()
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(pem)
    log.warning("Generated new Ed25519 signing key at %s", path)
    return key


_private_key: ed25519.Ed25519PrivateKey | None = None


def get_private_key() -> ed25519.Ed25519PrivateKey:
    """Lazily load the key (importing this module must not touch the filesystem)."""
    global _private_key
    if _private_key is None:
        _private_key = load_or_generate_key()
    return _private_key


def get_public_key() -> ed25519.Ed25519PublicKey:
    return get_private_key().public_key()


def compute_huber_loss(residuals: np.ndarray, delta: float = 1.35) -> np.ndarray:
    residuals = np.asarray(residuals, dtype=float)
    abs_res = np.abs(residuals)
    return np.where(abs_res <= delta, 0.5 * residuals**2, delta * (abs_res - 0.5 * delta))


def als_irls_sterilize(raw_values, delta: float = 1.35) -> tuple[float, float]:
    """Robust baseline via iteratively re-weighted least squares with Huber weights.

    Returns (baseline, mean Huber loss of the final residuals).
    """
    y = np.asarray(raw_values, dtype=float)
    if y.size == 0:
        raise ValueError("Cannot process empty telemetry.")
    if not np.isfinite(y).all():
        raise ValueError("Telemetry contains NaN or infinite values.")
    if delta <= 0:
        raise ValueError("huber_delta must be positive.")

    baseline = float(np.median(y))
    for _ in range(5):
        abs_res = np.abs(y - baseline)
        weights = np.ones_like(y)
        outliers = abs_res > delta
        safe_res = np.where(abs_res == 0, 1e-8, abs_res)
        weights[outliers] = delta / safe_res[outliers]
        baseline = float(np.sum(weights * y) / np.sum(weights))

    huber_loss = float(np.mean(compute_huber_loss(y - baseline, delta)))
    return baseline, huber_loss


def generate_merkle_root(values) -> str:
    """SHA-256 Merkle root over str(value); odd levels duplicate the last node."""
    hashes = [hashlib.sha256(str(v).encode("utf-8")).hexdigest() for v in values]
    while len(hashes) > 1:
        if len(hashes) % 2:
            hashes.append(hashes[-1])
        hashes = [
            hashlib.sha256((hashes[i] + hashes[i + 1]).encode("utf-8")).hexdigest()
            for i in range(0, len(hashes), 2)
        ]
    return hashes[0] if hashes else ""


def canonical_json(obj) -> str:
    """Deterministic JSON (sorted keys, no whitespace).

    Note: this is RFC 8785-style for the ASCII/str/float payloads produced here,
    not a complete JCS implementation.
    """
    return json.dumps(obj, separators=(",", ":"), sort_keys=True)


def signing_message(merkle_root: str, canonical_str: str) -> bytes:
    """Bytes that are signed: merkle_root || sha256(canonical_json)."""
    payload_hash = hashlib.sha256(canonical_str.encode("utf-8")).digest()
    return merkle_root.encode("utf-8") + payload_hash


def process_and_sign(session_id: str, raw_values, delta: float) -> dict:
    """Sterilize telemetry and return a signed Knowledge Object (as a dict)."""
    if raw_values is None or len(raw_values) == 0:
        raise ValueError("Cannot process empty telemetry.")

    baseline, huber_loss = als_irls_sterilize(raw_values, delta)
    merkle_root = generate_merkle_root(raw_values)

    object_id = f"KO_CHRONOS_VERIFIED_{uuid.uuid4().hex[:8].upper()}"
    canonical_str = canonical_json(
        {"object_id": object_id, "baseline_value": float(baseline), "source": "chronos_logos.py"}
    )
    signature = get_private_key().sign(signing_message(merkle_root, canonical_str))

    return {
        "object_id": object_id,
        "timestamp": int(time.time() * 1000),
        "json": canonical_str,
        "huber_residual": huber_loss,
        "signal_present": True,
        "signature": signature,
        "merkle_root": merkle_root,
    }
