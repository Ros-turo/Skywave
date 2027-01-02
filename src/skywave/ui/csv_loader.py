from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from skywave.eibi.http_layer import EibiAPIActualizeCSV
from skywave.eibi.model import Broadcast
from skywave.eibi.parser import EibiParser, sked_csv_to_lines


class Loader(QObject):

    broadcast_downloaded = Signal(Broadcast)
    load_failed = Signal(str)
    already_actualized = Signal(str)

    def __init__(self, api: EibiAPIActualizeCSV) -> None:
        super().__init__()
        self.api = api

    def load_csv(self) -> Path | None:
        return self.api.actualize_csv_files()

    def emit_broadcast(self, broadcast: Broadcast) -> None:
        self.broadcast_downloaded.emit(broadcast)

    def emit_load_failed(self, exception: str) -> None:

        self.load_failed.emit(f"During download something went wrong: {exception}; Please try again later.")

    def emit_csv_already_actualized(self) -> None:
        self.already_actualized.emit("CSV is already newest")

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
            else:
                self.loader.emit_csv_already_actualized()
        except Exception as err:
            self.loader.emit_load_failed(str(err))
