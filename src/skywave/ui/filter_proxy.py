from datetime import datetime
from typing import cast

from PySide6.QtCore import QSortFilterProxyModel, QModelIndex, QPersistentModelIndex, QObject

from skywave.eibi.matching import match_station_name, match_language, is_on_air
from skywave.ui.table_model import BroadcastTableModel


class BroadcastFilterProxyModel(QSortFilterProxyModel):

    def __init__(self, parent : QObject | None=None) -> None:
        super().__init__(parent)
        self._text = ""
        self._language: str | None  = None
        self._now: datetime | None = None

    def set_text(self, text: str) -> None:
        self.beginFilterChange()
        self._text = text
        self.endFilterChange(self.Direction.Rows)

    def set_language(self, language: str | None) -> None:
        self.beginFilterChange()
        self._language = language
        self.endFilterChange(QSortFilterProxyModel.Direction.Rows)

    def set_now(self, now: datetime | None) -> None:
        self.beginFilterChange()
        self._now = now
        self.endFilterChange(self.Direction.Rows)

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex | QPersistentModelIndex) -> bool:
        model = cast(BroadcastTableModel, self.sourceModel())
        station = model.rows[source_row]
        return match_station_name(station, self._text) and match_language(station, self._language) and (self._now is None or is_on_air(station, self._now))