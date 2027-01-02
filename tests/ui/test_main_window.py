from collections.abc import Callable
from datetime import datetime
from typing import TypeVar

import pytest
from PySide6.QtCore import QAbstractItemModel, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox, QLineEdit, QPushButton, QTableView
from pytest import MonkeyPatch
from pytestqt.qtbot import QtBot

from skywave.eibi.model import Broadcast
from skywave.ui.filter_proxy import BroadcastFilterProxyModel
from skywave.ui.main_window import MainWindow, utc_now
from skywave.ui.table_model import BroadcastTableModel, Column
from tests.helpers import MOCK_DATA_STATION_NAMES, MON_NOON, SUN_LATE, make_station

T = TypeVar("T")

@pytest.fixture
def clock() -> Callable[[], datetime]:
    return utc_now

@pytest.fixture
def main_window(
        mock_broadcast: Broadcast,
        qtbot: QtBot,
        clock: Callable[[], datetime],
) -> MainWindow:
    # Main window in test hasn`t On air = true by default
    main_window = MainWindow(mock_broadcast, clock)
    qtbot.addWidget(main_window)
    now_toggle = child_not_none_assert(main_window.findChild(QPushButton, "nowToggle"))
    now_toggle_turnoff(now_toggle, qtbot)
    return main_window

@pytest.fixture
def search_line(main_window: MainWindow) -> QLineEdit:
    return child_not_none_assert(main_window.findChild(QLineEdit, "searchLine"))

@pytest.fixture
def language_box(main_window: MainWindow) -> QComboBox:
    return child_not_none_assert(main_window.findChild(QComboBox, "languageBox"))

@pytest.fixture
def now_toggle(main_window: MainWindow) -> QPushButton:
    return child_not_none_assert(main_window.findChild(QPushButton, "nowToggle"))

@pytest.fixture
def table_model(main_window: MainWindow) -> BroadcastTableModel:
    return child_not_none_assert(main_window.findChild(BroadcastTableModel))

@pytest.fixture
def proxy(main_window: MainWindow) -> BroadcastFilterProxyModel:
    return child_not_none_assert(main_window.findChild(BroadcastFilterProxyModel))


def now_toggle_turnoff(now_toggle: QPushButton, qtbot: QtBot) -> None:
    if now_toggle.isChecked():
        qtbot.mouseClick(now_toggle, Qt.MouseButton.LeftButton)
    assert not now_toggle.isChecked()


def model_station_names(model: QAbstractItemModel) -> list[str]:
    station_names = []
    for row in range(model.rowCount()):
        station_name = model.data(model.index(row, Column.STATION), Qt.ItemDataRole.DisplayRole)
        assert isinstance(station_name, str)
        station_names.append(station_name)
    return station_names

def child_not_none_assert(child: T | None) -> T:
    assert child is not None
    return child

def assert_stations_names_by_default(model: QAbstractItemModel) -> None:
    station_names = model_station_names(model)
    ord_station_names = sorted(station_names)
    ord_mock_station_names = sorted(MOCK_DATA_STATION_NAMES)
    assert ord_mock_station_names == ord_station_names

def assert_current_text_in_combo_box(
        combo_box: QComboBox,
        text: str
) -> None:
    assert combo_box.currentText() == text

def test_main_window_connect_table_model(
        table_model: BroadcastTableModel,
) -> None:
    assert_stations_names_by_default(table_model)

def test_main_window_connect_proxy(
        proxy: BroadcastFilterProxyModel,
) -> None:
    assert_stations_names_by_default(proxy)

def test_searching_station_names_connected(
        proxy: BroadcastFilterProxyModel,
        search_line: QLineEdit,
        qtbot: QtBot
) -> None:
    qtbot.keyClicks(search_line, "Prague")

    station_names = model_station_names(proxy)

    assert station_names == ["Radio Prague"]

    #asserting return to default
    qtbot.keyClick(search_line , Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    qtbot.keyClick(search_line, Qt.Key.Key_Backspace)
    assert_stations_names_by_default(proxy)

def test_language_filtering_connected(
        proxy: BroadcastFilterProxyModel,
        language_box: QComboBox,
        qtbot: QtBot
) -> None:
    language_box.setCurrentText("Czech")
    assert_current_text_in_combo_box(language_box, "Czech")

    station_names = model_station_names(proxy)

    assert station_names == ["Radio Prague"]

    #assert return to default
    language_box.setCurrentText("Any language")
    assert_current_text_in_combo_box(language_box, "Any language")

    assert_stations_names_by_default(proxy)

def test_intersection_search_and_language_filtering(
        proxy: BroadcastFilterProxyModel,
        language_box: QComboBox,
        search_line: QLineEdit,
        qtbot: QtBot,
) -> None:
    qtbot.keyClicks(search_line, "bbc")
    language_box.setCurrentText("English")
    assert_current_text_in_combo_box(language_box, "English")
    station_names = model_station_names(proxy)
    assert station_names == ["BBC"]

def fake_clock(fake_time: datetime) -> Callable[[], datetime]:
    def factory() -> datetime:
        return fake_time
    return factory

@pytest.mark.parametrize(
    "clock, expected_stations",
    [
        pytest.param(fake_clock(MON_NOON), ["Voice of Korea"], id="MON_NOON"),
        pytest.param(fake_clock(SUN_LATE), ['Voice of America'], id="SUN_LATE"),
    ]
)
def test_now_toggle_enabled(
        proxy: BroadcastFilterProxyModel,
        now_toggle: QPushButton,
        qtbot: QtBot,
        expected_stations: list[str],
) -> None:
    now_toggle_turnoff(now_toggle, qtbot)

    qtbot.mouseClick(now_toggle, Qt.MouseButton.LeftButton)
    assert now_toggle.isChecked()
    air_now = model_station_names(proxy)
    assert air_now == expected_stations

    now_toggle_turnoff(now_toggle, qtbot)
    assert_stations_names_by_default(proxy)


def test_main_window_open_stream(
        main_window: MainWindow,
        proxy: BroadcastFilterProxyModel,
        search_line: QLineEdit,
        qtbot: QtBot,
        monkeypatch: MonkeyPatch,
) -> None:
    with qtbot.waitExposed(main_window):
        main_window.show()

    qtbot.keyClicks(search_line, "Radio Prague")
    index = proxy.index(0, Column.FREQUENCY)

    main_table = child_not_none_assert(main_window.findChild(QTableView, "table"))
    rect = main_table.visualRect(index)
    center = rect.center()

    opened_urls: list[str] = []
    def record_url(url: QUrl) -> None:
        opened_urls.append(url.toString())

    monkeypatch.setattr(QDesktopServices, "openUrl", record_url)

    status_bar_msg = "6055 kHz · Radio Prague"
    assert main_window.statusBar().currentMessage() != status_bar_msg

    qtbot.mouseClick(main_table.viewport(), Qt.MouseButton.LeftButton, pos=center)
    qtbot.mouseDClick(main_table.viewport(), Qt.MouseButton.LeftButton, pos=center)

    assert opened_urls == ['http://websdr.ewi.utwente.nl:8901/?tune=6055.0am']
    assert main_window.statusBar().currentMessage() == status_bar_msg


def test_main_window_react_on_download_csv(
        main_window: MainWindow,
        proxy: BroadcastFilterProxyModel,
        table_model: BroadcastTableModel,
) -> None:
    new_broadcast = Broadcast()
    new_broadcast.append_station(make_station(station="not original BBC"))
    main_window.on_download_csv(new_broadcast)

    new_proxy_data = model_station_names(proxy)
    new_model_data = model_station_names(table_model)

    assert new_proxy_data == new_model_data
    assert new_model_data == ["not original BBC"]

    assert main_window.statusBar().currentMessage() == "Ready"


def test_main_window_filtering_work_after_download_csv(
        main_window: MainWindow,
        qtbot: QtBot,
        search_line: QLineEdit,
        proxy: BroadcastFilterProxyModel,
) -> None:
    qtbot.keyClicks(search_line, "BBC")
    proxy_data = model_station_names(proxy)
    assert proxy_data == ["BBC", "BBC"]

    new_broadcast = Broadcast()
    new_broadcast.append_station(make_station(station="not original BBC"))
    new_broadcast.append_station(make_station(station="another one station"))
    main_window.on_download_csv(new_broadcast)

    new_proxy_data = model_station_names(proxy)
    assert new_proxy_data == ["not original BBC"]

def test_main_window_start_download_csv_msg_into_status_bar(
        main_window: MainWindow,
) -> None:
    start_download_msg = "Look up for new csv file"
    assert main_window.statusBar().currentMessage() != start_download_msg
    main_window.start_download_csv()
    assert main_window.statusBar().currentMessage() == start_download_msg

def test_main_window_error_msg_into_status_bar(
        main_window: MainWindow,
) -> None:
    error_msg = "This is an error message"
    main_window.error_in_statusbar(error_msg)
    assert main_window.statusBar().currentMessage() == error_msg

def test_main_window_info_msg_in_status_bar(
        main_window: MainWindow,
) -> None:
    msg = "Test msg"
    assert main_window.statusBar().currentMessage() != msg
    main_window.info_msg_in_status_bar(msg)
    assert main_window.statusBar().currentMessage() == msg
