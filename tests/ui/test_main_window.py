from typing import TypeVar

import pytest
from PySide6.QtCore import Qt, QAbstractItemModel
from pytestqt.qtbot import QtBot

from PySide6.QtWidgets import QLineEdit, QPushButton, QComboBox

from skywave.eibi.model import Broadcast
from skywave.ui.filter_proxy import BroadcastFilterProxyModel
from skywave.ui.main_window import MainWindow
from skywave.ui.table_model import BroadcastTableModel, Column
from tests.helpers import MOCK_DATA_STATION_NAMES

T = TypeVar("T")

@pytest.fixture
def main_window(
        mock_broadcast: Broadcast,
        qtbot: QtBot
) -> MainWindow:
    # Main window in test hasn`t On air = true by default
    main_window = MainWindow(mock_broadcast)
    qtbot.addWidget(main_window)
    air_now_turnoff(main_window, qtbot)
    return main_window

@pytest.fixture
def search_line(main_window: MainWindow) -> QLineEdit:
    return child_not_none_assert(main_window.findChild(QLineEdit, "searchLine"))

@pytest.fixture
def language_box(main_window: MainWindow) -> QComboBox:
    return child_not_none_assert(main_window.findChild(QComboBox, "languageBox"))

@pytest.fixture
def table_model(main_window: MainWindow) -> BroadcastTableModel:
    return child_not_none_assert(main_window.findChild(BroadcastTableModel))

@pytest.fixture
def proxy(main_window: MainWindow) -> BroadcastFilterProxyModel:
    return child_not_none_assert(main_window.findChild(BroadcastFilterProxyModel))

def air_now_turnoff(main_window: MainWindow, qtbot: QtBot) -> None:
    air_now = child_not_none_assert(main_window.findChild(QPushButton, "nowToggle"))
    if air_now.isChecked():
        qtbot.mouseClick(air_now, Qt.MouseButton.LeftButton)
    assert not air_now.isChecked()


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

def ordering_station_names(
        station_names: list[str],
) -> list[str]:
    return sorted(station_names)

def assert_stations_names_by_default(model: QAbstractItemModel) -> None:
    station_names = model_station_names(model)
    ord_station_names = ordering_station_names(station_names)
    ord_mock_station_names = sorted(MOCK_DATA_STATION_NAMES)
    assert ord_mock_station_names == ord_station_names

def assert_current_text_in_combo_box(
        combo_box: QComboBox,
        text: str
) -> None:
    assert combo_box.currentText() == text

@pytest.mark.parametrize(
    "model",
    [
        pytest.param(BroadcastFilterProxyModel, id="BroadcastFilterProxyModel"),
        pytest.param(BroadcastTableModel, id="BroadcastTableModel"),
    ]
)
def test_main_window_connect_model(
        table_model: BroadcastTableModel,
        qtbot: QtBot,
        model: type[BroadcastFilterProxyModel] | type[BroadcastTableModel]
) -> None:
    assert_stations_names_by_default(table_model)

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
    station_names = model_station_names(proxy)
    assert station_names == ["BBC"]
