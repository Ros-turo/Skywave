from collections.abc import Callable
from datetime import time

import pytest
from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QFont, QColor
from pytestqt.modeltest import ModelTester
from pytestqt.plugin import qtmodeltester
from pytestqt.qtbot import QtBot

from skywave.eibi.model import Broadcast, EVERY_DAY
from skywave.ui.table_model import BroadcastTableModel, AMBER, GREY, FONTS_FAMILY, Column
from tests.helpers import make_station

TEST_COLUMNS = ["kHz","Station","Time","Days","Language"]

@pytest.fixture(scope="function")
def broadcast_for_table_model() -> Broadcast:
    broadcast = Broadcast()
    broadcast.append_station(make_station(regularity=EVERY_DAY ,language=['English']))
    broadcast.append_station(make_station(regularity="irregular",language=['English']))
    broadcast.append_station(make_station(frequency=100.5,language=['English']))
    broadcast.append_station(make_station(language=['English', 'Russia']))
    broadcast.append_station(make_station(language=None))
    broadcast.append_station(make_station(start=time(23,50), end=time(1,00)))
    broadcast.append_station(make_station(regularity="Last7"))
    broadcast.append_station(make_station(regularity=[0,6]))
    return broadcast

@pytest.fixture
def table_model(
        table_model_maker: Callable[[Broadcast], BroadcastTableModel],
        broadcast_for_table_model: Broadcast
) -> BroadcastTableModel:
    return table_model_maker(broadcast_for_table_model)


def test_table_model_with_qt_model_tester(
        table_model: BroadcastTableModel,
        qtmodeltester: ModelTester
) -> None:
    qtmodeltester.check(table_model)    # type: ignore[no-untyped-call]
    table_model.actualize_table(Broadcast())

def test_horizontal_header_data_in_range(
        table_model: BroadcastTableModel
) -> None:
    colnum = table_model.columnCount()
    asserting_columns_list = [
        table_model.headerData(section, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
        for section in range(colnum)
    ]
    assert asserting_columns_list == TEST_COLUMNS

@pytest.mark.parametrize(
    "section",
    [
        pytest.param(len(TEST_COLUMNS), id="Out of range"),
        pytest.param(-1, id="Negative index"),
    ],

)
def test_horizontal_header_data_out_of_range(
        table_model: BroadcastTableModel,
        section: int,
) -> None:
    horizontal_header_data = table_model.headerData(section, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
    assert horizontal_header_data is None



def test_vertical_header_data(
        table_model: BroadcastTableModel,
) -> None:
    verical_header_data = table_model.headerData(0,Qt.Orientation.Vertical, Qt.ItemDataRole.DisplayRole)
    assert verical_header_data is None

def test_data_not_valid_index(
        table_model: BroadcastTableModel,
) -> None:
    data = table_model.data(QModelIndex())
    assert data is None

@pytest.mark.parametrize(
    "row, predicted_cells",
    [
        pytest.param(0, [1000, "BBC", "00:00-23:59", "Every day", "English"], id="default data"),
        pytest.param(1, [1000, "BBC", "00:00-23:59", "irregular", "English"], id="irregular"),
        pytest.param(2, [100.5, "BBC", "00:00-23:59", "Every day", "English"], id="float frequency"),
        pytest.param(3, [1000, "BBC", "00:00-23:59", "Every day", "English Russia"], id="double language"),
        pytest.param(4, [1000, "BBC", "00:00-23:59", "Every day", ""], id="None language"),
        pytest.param(5, [1000, "BBC", "23:50-01:00", "Every day", ""], id="day bridging"),
        pytest.param(6, [1000,"BBC", "00:00-23:59", "Last Sunday", ""], id="Last7"),
        pytest.param(7,[1000,"BBC", "00:00-23:59", "Mo Su", ""], id="Monday is 0, Sunday is 6")
    ]
)
def test_data_display_role(
        table_model: BroadcastTableModel,
        row: int,
        predicted_cells: list[ float | str],
) -> None:
    cells = [table_model.data(table_model.index(row, column), Qt.ItemDataRole.DisplayRole) for column in range(len(TEST_COLUMNS))]
    assert cells == predicted_cells


@pytest.mark.parametrize(
    "row, predicted_colors",
    [
        pytest.param(0, [AMBER, None, None, None, None], id="default"),
        pytest.param(1, [GREY, GREY, GREY, GREY, GREY], id="irregular"),
        pytest.param(6,[AMBER, None, None, None, None], id="Last7")
    ]
)
def test_data_foreground_role(
        table_model: BroadcastTableModel,
        row: int,
        predicted_colors: list[QColor | None],
) -> None:
    colors = [table_model.data(table_model.index(row,column), Qt.ItemDataRole.ForegroundRole) for column in range(len(TEST_COLUMNS))]
    assert colors == predicted_colors


@pytest.mark.parametrize(
    "row",
    [pytest.param(row, id=f"Station with row {row}") for row in range(7)]
)
@pytest.mark.parametrize(
    "column, predicted_font",
    [
        pytest.param(Column.FREQUENCY, FONTS_FAMILY, id="frequency"),
        pytest.param(Column.STATION,None, id="station name"),
        pytest.param(Column.TIME, FONTS_FAMILY, id="time"),
        pytest.param(Column.DAYS, None, id="days"),
        pytest.param(Column.LANGUAGE, None, id="language"),
    ]
)
def test_data_font_role(
        table_model: BroadcastTableModel,
        row: int,
        column: int,
        predicted_font: list[str] | None,
) -> None:
    asserting_font = table_model.data(table_model.index(row ,column), Qt.ItemDataRole.FontRole)
    if isinstance(asserting_font, QFont):
        assert asserting_font.families() == predicted_font
    else:
        assert asserting_font == predicted_font

def test_data_non_exist_index_return_none(
        table_model: BroadcastTableModel,
) -> None:
    index = table_model.index(9999, 0)
    data = table_model.data(index)
    assert data is None

def test_actualize_table_send_reset_signal(
        table_model: BroadcastTableModel,
        qtbot: QtBot
) -> None:
    with qtbot.waitSignal(table_model.modelReset, timeout=1000):
        table_model.actualize_table(Broadcast())

def test_actualize_table_get_new_rows(
        table_model: BroadcastTableModel,
) -> None:
    new_broadcast = Broadcast()
    new_station_names = ["Test_new_station_0", "Test_new_station_1"]
    new_broadcast.append_station(make_station(station=new_station_names[0]))
    new_broadcast.append_station(make_station(station=new_station_names[1]))
    table_model.actualize_table(new_broadcast)
    assert table_model.rowCount() == 2
    station_names_in_table = [table_model.data(table_model.index(row, Column.STATION), Qt.ItemDataRole.DisplayRole) for row in range(len(new_station_names))]
    assert station_names_in_table == new_station_names



