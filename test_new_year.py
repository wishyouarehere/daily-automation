"""작년 같은 날 데일리가 섞이지 않는다(2026-12-25)."""
from datetime import date

import desk_sources


def test_weekday_separates_years(tmp_path, monkeypatch):
    monkeypatch.setattr(desk_sources, "PROJECT", tmp_path)
    (tmp_path / "Daily").mkdir()
    wd = "월화수목금토일"
    for day in (date(2026, 12, 28), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 4), date(2027, 3, 26)):
        this = f"{day.month}-{day.day}({wd[day.weekday()]}).md"
        last = day.replace(year=day.year - 1)
        old = f"{last.month}-{last.day}({wd[last.weekday()]}).md"
        (tmp_path / "Daily" / this).write_text("올해 그날에 적은 충분히 긴 메모입니다 " + str(day), encoding="utf-8")
        (tmp_path / "Daily" / old).write_text("작년 그날에 적은 충분히 긴 메모입니다 " + str(day), encoding="utf-8")
        got = desk_sources.workflowy_daily(day)
        assert "올해" in got and "작년" not in got, day
