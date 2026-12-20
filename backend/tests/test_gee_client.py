from datetime import date

import pytest

from data_layer import gee_client


class _FakeDate:
    def __init__(self, value):
        self.value = date.fromisoformat(value) if isinstance(value, str) else value

    def advance(self, days, _unit):
        from datetime import timedelta

        return _FakeDate(self.value + timedelta(days=days))


class _FakeImage:
    def clip(self, _roi):
        return self


class _FakeSize:
    def __init__(self, window_days, cloud_limit, has_scenes):
        self.window_days = window_days
        self.cloud_limit = cloud_limit
        self.has_scenes = has_scenes

    def getInfo(self):
        if self.has_scenes(self.window_days, self.cloud_limit):
            return 2
        return 0


class _FakeCollection:
    def __init__(self, has_scenes):
        self.has_scenes = has_scenes
        self.window_days = 0
        self.cloud_limit = 0

    def filterDate(self, start, end):
        self.window_days = (end.value - start.value).days
        return self

    def filter(self, condition):
        self.cloud_limit = condition[1]
        return self

    def size(self):
        return _FakeSize(self.window_days, self.cloud_limit, self.has_scenes)

    def median(self):
        return _FakeImage()


class _FakeEarthEngine:
    Date = _FakeDate

    class Filter:
        @staticmethod
        def lt(_property_name, threshold):
            return ("lt", threshold)


def test_period_search_relaxes_cloud_limit_before_widening_window(monkeypatch):
    monkeypatch.setattr(gee_client, "ee", _FakeEarthEngine)
    collection = _FakeCollection(lambda _days, cloud: cloud >= 60)

    image, metadata = gee_client._find_period_composite(
        collection, "2025-01-01", object(), max_window_days=180
    )

    assert isinstance(image, _FakeImage)
    assert metadata["window_days"] == 30
    assert metadata["cloud_cover_limit_percent"] == 60
    assert metadata["image_count"] == 2


def test_period_search_reports_expanded_search_limit_when_empty(monkeypatch):
    monkeypatch.setattr(gee_client, "ee", _FakeEarthEngine)
    collection = _FakeCollection(lambda _days, _cloud: False)

    with pytest.raises(gee_client.NoSatelliteImageryError, match="within 45 days"):
        gee_client._find_period_composite(
            collection, "2025-01-01", object(), max_window_days=45
        )
