from collections.abc import Callable

from pytestqt.qtbot import QtBot

from skywave.eibi.model import Broadcast
from skywave.ui.csv_loader import Loader, Worker
from tests.helpers import MOCK_CSV_VALID_ROW, MODE


def test_loader_emit_broadcast(
        loader_getter: Callable[[MODE], Loader],
        make_worker: Callable[[Loader], Worker],
        qtbot: QtBot
) -> None:
    loader = loader_getter("Path")
    worker = make_worker(loader)
    with qtbot.wait_signal(loader.broadcast_downloaded, timeout=5000) as blocker:
        worker.start()
    emitted_broadcast: Broadcast = blocker.args[0]
    assert len(emitted_broadcast) == MOCK_CSV_VALID_ROW

def test_loader_not_emit_broadcast(
        loader_getter: Callable[[MODE], Loader],
        make_worker: Callable[[Loader], Worker],
        qtbot: QtBot
) -> None:
    loader = loader_getter("None")
    worker = make_worker(loader)
    with qtbot.assert_not_emitted(loader.broadcast_downloaded, wait=1000):
        worker.start()

def test_loader_get_exception(
        loader_getter: Callable[[MODE], Loader],
        make_worker: Callable[[Loader], Worker],
        qtbot: QtBot
) -> None:
    loader = loader_getter("Error")
    worker = make_worker(loader)
    with qtbot.assert_not_emitted(loader.broadcast_downloaded, wait=150):
        with qtbot.wait_signal(loader.load_failed, timeout=5000) as blocker:
            worker.start()
    exception: str = blocker.args[0]
    assert "Eibi not available" in exception


def test_already_newest_csv_emitted_msg_to_status_bar(
        loader_getter: Callable[[MODE], Loader],
        make_worker: Callable[[Loader],Worker],
        qtbot: QtBot
) -> None:
    loader = loader_getter("None")
    worker = make_worker(loader)
    with qtbot.wait_signal(loader.already_actualized, timeout=5000) as blocker:
        worker.start()
    message = blocker.args[0]
    assert message == "CSV is already newest"
