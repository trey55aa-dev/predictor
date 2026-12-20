import pytest
import typer

from app import cli


class _FakeSession:
    def close(self):
        pass


def test_is_game_day_dense_exits_0(monkeypatch):
    monkeypatch.setattr(cli, "SessionLocal", _FakeSession)
    monkeypatch.setattr(cli, "should_run_dense_cadence", lambda db, season: True)

    with pytest.raises(typer.Exit) as excinfo:
        cli.is_game_day_cmd()

    assert excinfo.value.exit_code == 0


def test_is_game_day_quiet_exits_1(monkeypatch):
    monkeypatch.setattr(cli, "SessionLocal", _FakeSession)
    monkeypatch.setattr(cli, "should_run_dense_cadence", lambda db, season: False)

    with pytest.raises(typer.Exit) as excinfo:
        cli.is_game_day_cmd()

    assert excinfo.value.exit_code == 1


def test_is_game_day_crash_does_not_look_like_a_quiet_day(monkeypatch):
    """Reproduces the real failure mode: when the database is unreachable
    (e.g. the Neon project hit its quota), `should_run_dense_cadence` raises
    instead of returning False. Before this fix, the only exit codes this
    command could produce were 0 and 1, so a caller's `if is-game-day; then
    dense else quiet` treated the crash as a routine quiet day and silently
    skipped the late-night run -- masking the outage instead of surfacing it."""

    def _boom(db, season):
        raise RuntimeError("connection to server failed: quota exceeded")

    monkeypatch.setattr(cli, "SessionLocal", _FakeSession)
    monkeypatch.setattr(cli, "should_run_dense_cadence", _boom)

    with pytest.raises(typer.Exit) as excinfo:
        cli.is_game_day_cmd()

    assert excinfo.value.exit_code not in (0, 1)
