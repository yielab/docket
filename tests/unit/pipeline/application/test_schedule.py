"""Routine schedule specs.

Covers ``schedule.py``'s two spec forms: ``@every <N><s|m|h>`` and the standard 5-field
``minute hour dom month dow`` cron (``*``, integers, ``a-b`` ranges, ``/step`` and comma lists,
numeric fields only -- no ``JAN``/``MON`` aliases, see that module's docstring for the scope
cut). Stdlib-only, per ROADMAP §4.5's dependency ban.
"""

from __future__ import annotations

from docket.pipeline.application import schedule as _sched

SUBJECT = "docket.pipeline.application.schedule"


class TestParseCronField:
    def test_every_minute(self) -> None:
        fields = _sched.parse_cron("* * * * *")
        assert fields is not None
        minute, hour, dom, month, dow = fields
        assert minute == frozenset(range(0, 60))
        assert hour == frozenset(range(0, 24))
        assert dom == frozenset(range(1, 32))
        assert month == frozenset(range(1, 13))
        assert dow == frozenset(range(0, 8))

    def test_single_values(self) -> None:
        fields = _sched.parse_cron("5 9 1 6 3")
        assert fields is not None
        minute, hour, dom, month, dow = fields
        assert minute == frozenset({5})
        assert hour == frozenset({9})
        assert dom == frozenset({1})
        assert month == frozenset({6})
        assert dow == frozenset({3})

    def test_range(self) -> None:
        fields = _sched.parse_cron("0 9-17 * * *")
        assert fields is not None
        assert fields[1] == frozenset(range(9, 18))

    def test_step_on_star(self) -> None:
        fields = _sched.parse_cron("*/15 * * * *")
        assert fields is not None
        assert fields[0] == frozenset({0, 15, 30, 45})

    def test_step_on_range(self) -> None:
        fields = _sched.parse_cron("0 9-17/2 * * *")
        assert fields is not None
        assert fields[1] == frozenset({9, 11, 13, 15, 17})

    def test_comma_list(self) -> None:
        fields = _sched.parse_cron("0,15,30,45 * * * *")
        assert fields is not None
        assert fields[0] == frozenset({0, 15, 30, 45})

    def test_comma_list_mixing_ranges_and_singles(self) -> None:
        fields = _sched.parse_cron("0 0-5,12,20-22 * * *")
        assert fields is not None
        assert fields[1] == frozenset({0, 1, 2, 3, 4, 5, 12, 20, 21, 22})

    def test_dow_seven_means_sunday(self) -> None:
        """Standard cron convention: both 0 and 7 mean Sunday."""
        fields = _sched.parse_cron("0 0 * * 7")
        assert fields is not None
        assert fields[4] == frozenset({7})


class TestParseCronRejects:
    def test_wrong_field_count_is_not_cron(self) -> None:
        assert _sched.parse_cron("* * * *") is None
        assert _sched.parse_cron("* * * * * *") is None

    def test_out_of_range_value_rejected(self) -> None:
        assert _sched.parse_cron("60 * * * *") is None
        assert _sched.parse_cron("0 24 * * *") is None
        assert _sched.parse_cron("0 0 32 * *") is None
        assert _sched.parse_cron("0 0 * 13 *") is None
        assert _sched.parse_cron("0 0 * * 8") is None

    def test_backwards_range_rejected(self) -> None:
        assert _sched.parse_cron("50-10 * * * *") is None

    def test_non_numeric_field_rejected(self) -> None:
        assert _sched.parse_cron("JAN * * * *") is None
        assert _sched.parse_cron("MON * * * *") is None

    def test_zero_or_negative_step_rejected(self) -> None:
        assert _sched.parse_cron("*/0 * * * *") is None
        assert _sched.parse_cron("*/-5 * * * *") is None

    def test_empty_comma_part_rejected(self) -> None:
        assert _sched.parse_cron("1,,2 * * * *") is None

    def test_at_every_spec_is_not_cron(self) -> None:
        assert _sched.parse_cron("@every 5m") is None

    def test_daily_time_spec_is_not_cron(self) -> None:
        assert _sched.parse_cron("09:00") is None

    def test_garbage_is_not_cron(self) -> None:
        assert _sched.parse_cron("not a cron expression") is None


class TestParseInterval:
    def test_seconds_minutes_hours(self) -> None:
        assert _sched.parse_interval("@every 30s") == 30
        assert _sched.parse_interval("@every 5m") == 300
        assert _sched.parse_interval("@every 2h") == 7200

    def test_other_shapes_are_not_intervals(self) -> None:
        assert _sched.parse_interval("every 5m") is None
        assert _sched.parse_interval("@every 5x") is None
        assert _sched.parse_interval("09:00") is None
