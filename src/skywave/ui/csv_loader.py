from pathlib import Path
from typing import Protocol

from PySide6.QtCore import QObject, QThread, Signal

from skywave.eibi.model import Broadcast
from skywave.eibi.parser import EibiParser, sked_csv_to_lines


class Loader_Eibi_API(Protocol):

    def actualize_csv_files(self) -> Path | None: ...


class Loader(QObject):

    broadcast_downloaded = Signal(Broadcast)
    load_failed = Signal(str)

    def __init__(self, api: Loader_Eibi_API) -> None:
        super().__init__()
        self.api = api

    def load_csv(self) -> Path | None:
        return self.api.actualize_csv_files()

    def emit_broadcast(self, broadcast: Broadcast) -> None:
        self.broadcast_downloaded.emit(broadcast)

    def emit_load_failed(self, exception: str) -> None:

        self.load_failed.emit(f"During download something went wrong: {exception}; Please try again later.")


class Worker(QThread):

    def __init__(self, loader: Loader) -> None:
        super().__init__()
        self.loader = loader

    def run(self) -> None:
        try:
            if (path := self.loader.load_csv()) is not None:
                parser = EibiParser()
                lines = sked_csv_to_lines(path)
                broadcast = parser.parse(lines)
                self.loader.emit_broadcast(broadcast)
        except Exception as err:
            self.loader.emit_load_failed(str(err))
