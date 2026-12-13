from collections.abc import Callable
from datetime import time, datetime
from typing import cast

import pytest
from PySide6.QtCore import Qt
from pytestqt.plugin import qtmodeltester
from pytestqt.modeltest import ModelTester

from skywave.eibi.model import Broadcast
from skywave.ui.filter_proxy import BroadcastFilterProxyModel
from skywave.ui.table_model import BroadcastTableModel, Column
from tests.helpers import make_station, MON_NOON, SUN_LATE


@pytest.fixture
def broadcast_for_proxy() -> Broadcast:
    broadcast = Broadcast()
    broadcast.append_station(make_station(frequency=1000, station="BBC"))
    broadcast.append_station(make_station(frequency=1000.5, station="Voice of America", regularity="irregular", start=time(9,00), end=time(10,00)))
    broadcast.append_station(make_station(frequency=900, station="Voice of Africa",language=["English"], start=time(0,0),end=time(1,30)))
    broadcast.append_station(make_station(frequency=500, station="Voice of Russia",language=["Russia", "English"], start=time(23,30), end=time(1,30)))
    broadcast.append_station(make_station(frequency=1500,station="Voice of Korea",start=time(12,00), end=time(12,30)))
    return broadcast

@pytest.fixture
def broadcast_station_names(broadcast_for_proxy: Broadcast) -> list[str]:
    return [s.station for s in broadcast_for_proxy]

@pytest.fixture
def table_model(
        table_model_maker: Callable[[Broadcast], BroadcastTableModel],
        broadcast_for_proxy: Broadcast
) -> BroadcastTableModel:
    return table_model_maker(broadcast_for_proxy)

@pytest.fixture
def proxy(table_model: BroadcastTableModel) -> BroadcastFilterProxyModel:
    proxy = BroadcastFilterProxyModel()
    proxy.setSourceModel(table_model)
    return proxy

def proxy_station_names(proxy: BroadcastFilterProxyModel) -> list[str]:
    return [proxy.data(proxy.index(row, Column.STATION), Qt.ItemDataRole.DisplayRole)
            for row in range(proxy.rowCount())]



def test_proxy_with_qtmodeltester(
        proxy: BroadcastFilterProxyModel,
        qtmodeltester: ModelTester
) -> None:
    qtmodeltester.check(proxy)  # type: ignore[no-untyped-call]



def test_data_without_filter(
        proxy: BroadcastFilterProxyModel,
        broadcast_station_names: list[str]
) -> None:
    assert proxy_station_names(proxy) == broadcast_station_names

@pytest.mark.parametrize(
    "text, expected_stations",
    [
        pytest.param("BBC", ["BBC"], id="BBC"),
        pytest.param("bbc", ["BBC"], id="bbc"),
        pytest.param("voice",
                     ["Voice of America", "Voice of Africa", "Voice of Russia", "Voice of Korea"],
                     id="Voices"),
        pytest.param("america", ["Voice of America"], id="America"),
    ]
)
def test_station_filter(
        proxy: BroadcastFilterProxyModel,
        text: str,
        expected_stations: list[str]
) -> None:
    proxy.set_text(text)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == expected_stations

def test_reset_station_filter(
        proxy: BroadcastFilterProxyModel,
        broadcast_station_names: list[str]
) -> None:
    proxy.set_text("BBC")
    proxy.set_text("")
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == broadcast_station_names


@pytest.mark.parametrize(
    "language, expected_stations",
    [
        pytest.param("English", ["Voice of Africa", "Voice of Russia"], id="English"),
        pytest.param("Russia", ["Voice of Russia"], id="Russia"),
    ]
)
def test_language_filter(
        proxy: BroadcastFilterProxyModel,
        language:str,
        expected_stations: list[str]
) -> None:
    proxy.set_language(language)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == expected_stations

@pytest.mark.parametrize(
    "language",
    [
        pytest.param("", id="Empty string"),
        pytest.param(None, id="None value"),
    ]
)
def test_reset_language_filter(
        proxy: BroadcastFilterProxyModel,
        language: str | None,
        broadcast_station_names: list[str]
) -> None:
    proxy.set_language("English")
    proxy.set_language(language)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == broadcast_station_names

@pytest.mark.parametrize(
    "now, expected_stations",
    [
        pytest.param(MON_NOON, ["BBC", "Voice of Korea"], id="Monday Noon"),
        pytest.param(SUN_LATE, ["BBC", "Voice of Russia"], id="Sunday 23:59:59")
    ]
)
def test_on_air_filter(
        proxy: BroadcastFilterProxyModel,
        now: datetime,
        expected_stations: list[str]
) -> None:
    proxy.set_now(now)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == expected_stations

def test_reset_on_air_filter(
        proxy: BroadcastFilterProxyModel,
        broadcast_station_names: list[str]
) -> None:
    proxy.set_now(MON_NOON)
    proxy.set_now(None)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == broadcast_station_names

@pytest.mark.parametrize(
    "language, text, now, expected_stations",
    [
        pytest.param("Russia", "Voice", None, ["Voice of Russia"], id="language + text"),
        pytest.param(None, "Voice", MON_NOON, ["Voice of Korea"], id="now + text"),
        pytest.param("English", "", SUN_LATE, ["Voice of Russia"], id="now + language"),
    ]
)
def test_filter_combination(
        proxy: BroadcastFilterProxyModel,
        language: str | None,
        text: str,
        now: datetime | None,
        expected_stations: list[str]
) -> None:
    proxy.set_language(language)
    proxy.set_text(text)
    proxy.set_now(now)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == expected_stations


def test_proxy_frequency_sorting(
        proxy: BroadcastFilterProxyModel
) -> None:
    proxy.sort(Column.FREQUENCY)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == ["Voice of Russia", "Voice of Africa", "BBC", "Voice of America", "Voice of Korea"]


def test_proxy_see_actualized_table(
        proxy: BroadcastFilterProxyModel
) -> None:
    proxy.set_text("brand")
    assert proxy_station_names(proxy) == []
    new_broadcast = Broadcast()
    new_broadcast.append_station(make_station(station="New_station"))
    new_broadcast.append_station(make_station(station="Brand_new_station"))
    proxy.table_model.actualize_table(new_broadcast)
    proxy_view = proxy_station_names(proxy)
    assert proxy_view == ["Brand_new_station"]
