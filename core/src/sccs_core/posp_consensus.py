"""Proof of Sampling (PoSP) arbiter: challenge probability and slashing audit trail."""

from __future__ import annotations

import datetime
import hashlib
import logging
import os
import secrets
from pathlib import Path

log = logging.getLogger(__name__)

_rng = secrets.SystemRandom()


class PoSPArbiter:
    """Game-theoretic consensus arbiter (pure-strategy Nash equilibrium target E[U_cheat] < 0).

    C: computation cost, R: reward, S: slashed stake, r: adversary ratio.
    """

    def __init__(
        self,
        cost_c: float = 1.0,
        reward_r: float = 10.0,
        stake_s: float = 100.0,
        adversary_ratio_r: float = 0.1,
        db_url: str | None = None,
        audit_log_path: str | None = None,
    ) -> None:
        self.C = cost_c
        self.R = reward_r
        self.S = stake_s
        self.r = adversary_ratio_r
        # No default credentials: DATABASE_URL must be provided by the environment.
        self.db_url = db_url or os.environ.get("DATABASE_URL")
        self.audit_log_path = Path(
            audit_log_path or os.environ.get("SCCS_SLASHING_LOG", "./slashing_audit.log")
        )

    def _get_db_connection(self):
        if not self.db_url:
            return None
        try:
            import psycopg2

            return psycopg2.connect(self.db_url)
        except Exception as exc:  # noqa: BLE001 - DB is optional, fall back to file log
            log.warning("Could not connect to DB for PoSP: %s", exc)
            return None

    def calculate_challenge_probability(self) -> float:
        """Minimum audit probability implemented by this module (plus a 0.01 safety margin).

        p_min = C * (1 - r) / (R + S)
        """
        denominator = self.R + self.S
        if denominator == 0:
            return 1.0
        p_min = self.C * (1.0 - self.r) / denominator
        return min(1.0, p_min + 0.01)

    @staticmethod
    def trigger_challenge(p_threshold: float) -> bool:
        return _rng.random() <= p_threshold

    def slash_stake(
        self,
        node_id: str,
        reason: str = "Reasoning trace discrepancy / Huber bounds exceeded",
    ) -> bool:
        log.warning("SLASHING EXECUTED: node %s burned %s stake", node_id, self.S)
        conn = self._get_db_connection()
        if conn is None:
            with self.audit_log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    f"[{datetime.datetime.now(datetime.UTC).isoformat()}] "
                    f"SLASHED node={node_id} stake={self.S} reason={reason}\n"
                )
            return True

        try:
            with conn, conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO generation_logs "
                    "(model_used, prompt_hash, prompt_text, response_text, "
                    " execution_time_ms, status, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (
                        "Arbiter_PoSP_Engine",
                        hashlib.sha256(f"slash_{node_id}".encode()).hexdigest(),
                        f"Audit of node {node_id}",
                        f"SLASHED: {self.S} stake burned. Reason: {reason}",
                        0,
                        "error",
                        datetime.datetime.now(datetime.UTC),
                    ),
                )
        except Exception:
            log.exception("Error logging slash to DB")
            raise
        finally:
            conn.close()
        return True
