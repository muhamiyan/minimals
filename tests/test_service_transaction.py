"""ServiceBase transaction helpers: rollback ke savepoint saat nested."""
from __future__ import annotations

from app.auth.models import Role
from framework.base.service import ServiceBase
from framework.exceptions import Conflict
from framework.extensions import db


class _ProbeService(ServiceBase):
    repository_class = object

    def probe_flush(self) -> None:
        self._flush()


def test_flush_integrity_error_rolls_back_to_savepoint(app):
    """Integrity error di dalam savepoint tidak boleh membunuh transaksi luar."""
    service = _ProbeService()

    with app.app_context():
        db.session.add(Role(name="SavepointProbe"))
        db.session.begin_nested()
        db.session.add(Role(name="SavepointProbe"))
        try:
            service.probe_flush()
        except Conflict as exc:
            assert exc.message == "integrity_error"
        else:
            raise AssertionError("expected Conflict")

        assert (
            db.session.query(Role)
            .filter_by(name="SavepointProbe")
            .count()
            == 1
        )
        db.session.commit()
