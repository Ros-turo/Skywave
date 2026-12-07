from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from skywave.eibi.http_layer import EibiAPI
from skywave.eibi.model import Broadcast
from skywave.eibi.parser import EibiParser


class Loader(QObject):

    broadcast_downloaded = Signal(Broadcast)

    def __init__(self, api: EibiAPI) -> None:
        super().__init__()
        self.api = api

    def load_csv(self) -> Path | None:
        return self.api.actualize_csv_files()


    def parse_actualize_csv_and_send_broadcast(self, parser: EibiParser) -> None:
        broadcast = parser.parse_file()
        self.broadcast_downloaded.emit(broadcast)


class Worker(QThread):

    def __init__(self, loader: Loader):
        super().__init__()
        self.loader = loader

    def run(self) -> None:
        if (path := self.loader.load_csv()) is not None:
            parser = EibiParser(path)
            self.loader.parse_actualize_csv_and_send_broadcast(parser)