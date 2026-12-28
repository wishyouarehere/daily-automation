"""rain_watch 적중 점검 — 평소 수준의 빗나감은 조용히, 진짜 나빠졌을 때만 알린다(2026-12-28)."""
from datetime import datetime, timedelta, timezone

import rain_watch as rw

KST = timezone(timedelta(hours=9))
START = datetime(2026, 12, 27, 14, 0, tzinfo=KST)


def rows(pattern):
    return [{"hit": {"o": True, "x": False, "-": None}[c]} for c in pattern]


def test_usual_misses_are_quiet():
    assert rw.miss_report(rows("oxxox")) is None                       # 12/27 헛경보 그대로
    assert rw.miss_report(rows("x-ooooooo-xoooooooooooo-o-xxox")) is None
    assert rw.miss_report(rows("")) is None


def test_streak_and_low_rate_warn():
    assert "4건 연속" in rw.miss_report(rows("oooooxx-xx"))              # 판정 불가는 건너뛰고 연속으로 센다
    assert rw.miss_report(rows("xxxo")) is None
    assert "최근 20건 중 8건" in rw.miss_report(rows("ooooo" + "xoxoo" * 4))


def test_old_misses_leave_window():
    assert rw.miss_report(rows("xxxxxxxx" + "o" * 20)) is None


def test_judge_without_frames_is_undecided():
    a = {"start": START.isoformat()}
    assert rw.judge(a, []) is None
    assert rw.judge(a, [(START, 0.3)]) is False
    assert rw.judge(a, [(START, 0.3), (START + timedelta(minutes=20), 0.5)]) is True


def _verify(monkeypatch, tmp_path, past, value):
    import json

    import radar
    import weather_brief as wb
    monkeypatch.setattr(wb, "STATE", tmp_path)
    monkeypatch.delenv("DRY_RUN", raising=False)
    sent = []
    monkeypatch.setattr(wb, "warn_ops", sent.append)
    monkeypatch.setattr(radar, "observed", lambda *a: [(START, value)])
    base = {"lat": 37.5, "lng": 127.0, "start": START.isoformat()}
    data = [dict(base, **r) for r in rows(past)] + [base]
    rw.alerts_path().write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    rw.verify_alerts(START + timedelta(hours=2))
    return sent, json.loads(rw.alerts_path().read_text(encoding="utf-8").splitlines()[-1])["hit"]


def test_verify_alerts_end_to_end(monkeypatch, tmp_path):
    assert _verify(monkeypatch, tmp_path, "oxxo", 0.0) == ([], False)
    sent, hit = _verify(monkeypatch, tmp_path, "oxxx", 0.0)
    assert hit is False and len(sent) == 1 and sent[0].startswith("비 알림이 4건 연속 빗나갔어요(rain_watch)\n")
    assert _verify(monkeypatch, tmp_path, "x" * 9, 1.0) == ([], True)     # 방금 건이 맞았으면 다시 울리지 않는다
