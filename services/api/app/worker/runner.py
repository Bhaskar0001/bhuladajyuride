"""PostgreSQL-backed background worker for BHULADAJYU RIDE (no Redis required).

Phase 1 implements safe polling with FOR UPDATE SKIP LOCKED.
Job handlers are registered as each phase lands (matching, expiry, doc expiry, push).
"""

from __future__ import annotations

import logging
import signal
import time
from collections.abc import Callable
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import SessionLocal

logger = logging.getLogger("bhuladajyu.worker")
JobHandler = Callable[[Session, dict[str, Any]], None]

HANDLERS: dict[str, JobHandler] = {}
_running = True


def _handle_stop(_signum: int, _frame: object) -> None:
    global _running
    _running = False


def claim_next_job(db: Session) -> dict[str, Any] | None:
    row = db.execute(
        text(
            """
            UPDATE jobs
            SET status = 'RUNNING', attempts = attempts + 1, updated_at = now()
            WHERE id = (
                SELECT id FROM jobs
                WHERE status = 'PENDING' AND run_at <= now()
                ORDER BY run_at ASC, id ASC
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            RETURNING id, job_type, payload, attempts, max_attempts
            """
        )
    ).mappings().first()
    if row is None:
        return None
    db.commit()
    return dict(row)


def run_once() -> bool:
    with SessionLocal() as db:
        job = claim_next_job(db)
        if job is None:
            return False

        job_id = job["id"]
        job_type = job["job_type"]
        handler = HANDLERS.get(job_type)
        if handler is None:
            db.execute(
                text(
                    "UPDATE jobs SET status = 'FAILED', last_error = :err, updated_at = now() "
                    "WHERE id = :id"
                ),
                {"id": job_id, "err": f"No handler registered for {job_type}"},
            )
            db.commit()
            return True

        try:
            handler(db, job["payload"] or {})
            db.execute(
                text("UPDATE jobs SET status = 'DONE', updated_at = now() WHERE id = :id"),
                {"id": job_id},
            )
            db.commit()
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            next_status = "FAILED" if job["attempts"] >= job["max_attempts"] else "PENDING"
            db.execute(
                text(
                    """
                    UPDATE jobs
                    SET status = :status,
                        last_error = :err,
                        run_at = now() + interval '15 seconds',
                        updated_at = now()
                    WHERE id = :id
                    """
                ),
                {"id": job_id, "status": next_status, "err": type(exc).__name__},
            )
            db.commit()
        return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    logger.info("BHULADAJYU worker started (handlers=%d)", len(HANDLERS))
    while _running:
        try:
            worked = run_once()
            if not worked:
                time.sleep(2)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Worker poll error: %s", type(exc).__name__)
            time.sleep(5)
    logger.info("BHULADAJYU worker stopped cleanly")


if __name__ == "__main__":
    main()
