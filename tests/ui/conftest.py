from collections.abc import Callable

import pytest
from PySide6.QtWidgets import QApplication

from skywave.eibi.model import Broadcast
from skywave.eibi.parser import EibiParser, sked_csv_to_lines
from skywave.ui.table_model import BroadcastTableModel
from tests.helpers import MOCK_CSV_PATH


@pytest.fixture
def table_model_maker(qapp: QApplication) -> Callable[[Broadcast], BroadcastTableModel]:
    def _factory(broadcast: Broadcast) -> BroadcastTableModel:
        return BroadcastTableModel(broadcast)
    return _factory

@pytest.fixture
def mock_broadcast() -> Broadcast:
    parser = EibiParser()
    lines = sked_csv_to_lines(MOCK_CSV_PATH)
    broadcast = parser.parse(lines)
    return broadcast
