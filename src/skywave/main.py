import sys
from collections.abc import Callable

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from skywave.eibi.http_layer import EibiAPI, EibiAPIActualizeCSV
from skywave.eibi.model import Broadcast
from skywave.eibi.parser import EibiParser, sked_csv_to_lines
from skywave.path_worker import (
    get_local_csv_files,
    remove_old_csv_files_and_return_newest_one,
)
from skywave.settings import settings
from skywave.ui.csv_loader import Loader, Worker
from skywave.ui.main_window import MainWindow


def main() -> None:
    setup()

def setup() -> None:
    setup_csv_file()
    setup_gui(get_broadcast())


def setup_csv_file() -> None:
    try:
        local_csv_files = get_local_csv_files(settings.path.LOCAL_DIR)
    except FileNotFoundError:
        settings.path.ACTUAL_CSV = None
    else:
        settings.SKED_POSTFIX = remove_old_csv_files_and_return_newest_one(local_csv_files, settings.path.LOCAL_DIR)
        settings.path.ACTUAL_CSV = settings.path.LOCAL_DIR / settings.SKED_POSTFIX


def get_broadcast() -> Broadcast:
    if settings.path.ACTUAL_CSV is None:
        broadcast = Broadcast()
    else:
        parser = EibiParser()
        lines = sked_csv_to_lines(settings.path.ACTUAL_CSV)
        broadcast = parser.parse(lines)
    return broadcast

def setup_gui(broadcast: Broadcast) -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(settings.path.GUI_THEME.read_text(encoding="utf-8"))
    window = MainWindow(broadcast)
    window.show()
    csv_loader = csv_loader_setup(window, EibiAPI())
    worker = worker_setup(window, csv_loader)
    app_teardown(app, worker.wait)
    QTimer.singleShot(0, worker.start)
    sys.exit(app.exec())

def app_teardown(app: QApplication, *cleanup_callbacks: Callable[[], object]) -> None:
    for callback in cleanup_callbacks:
        app.aboutToQuit.connect(callback)


def csv_loader_setup(window: MainWindow, api: EibiAPIActualizeCSV) -> Loader:
    csv_loader = Loader(api)
    csv_loader.broadcast_downloaded.connect(window.on_download_csv)
    csv_loader.load_failed.connect(window.error_in_statusbar)
    csv_loader.already_actualized.connect(window.info_msg_in_status_bar)
    return csv_loader

def worker_setup(window: MainWindow, csv_loader: Loader) -> Worker:

    worker = Worker(csv_loader)
    worker.started.connect(window.start_download_csv)
    return worker


if __name__ == '__main__':
    main()
