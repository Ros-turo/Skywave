from collections.abc import Callable
import pytest
from PySide6.QtWidgets import QApplication

from skywave.eibi.model import Broadcast
from skywave.ui.table_model import BroadcastTableModel

@pytest.fixture
def table_model_maker(qapp: QApplication) -> Callable[[Broadcast], BroadcastTableModel]:
    def _factory(broadcast: Broadcast) -> BroadcastTableModel:
        return BroadcastTableModel(broadcast)
    return _factory