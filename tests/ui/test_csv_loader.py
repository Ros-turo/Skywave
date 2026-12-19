from collections.abc import Callable, Generator
from pathlib import Path
from typing import Literal

import pytest
from pytestqt.qtbot import QtBot

from skywave.eibi.model import Broadcast
from skywave.ui.csv_loader import Loader, Worker

MODE = Literal["Path","None","Error"]
MOCK_CSV_PATH = Path(__file__).parent.parent / "data" / "sked-test.csv"
MOCK_CSV_LEN = 10

class FakeEibiAPIToLoader:

    def __init__(self, mode: MODE) -> None:
        self.mode = mode

    def actualize_csv_files(self) -> Path | None:
        if self.mode == "Path":
            return MOCK_CSV_PATH
        elif self.mode == "None":
            return None
        else:
            raise ConnectionError("Eibi not available")


@pytest.fixture
def loader_getter() -> Callable[[MODE], Loader]:
    def loader_mode(mode: MODE) -> Loader:
        api = FakeEibiAPIToLoader(mode)
        return Loader(api)
    return loader_mode

@pytest.fixture
def make_worker() -> Generator[Callable[[Loader], Worker], None, None]:
    workers = set()

    def factory(loader: Loader) -> Worker:
        worker = Worker(loader)
        workers.add(worker)
        return worker

    yield factory
    for worker in workers:
        worker.wait()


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
    assert len(emitted_broadcast) == MOCK_CSV_LEN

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
    exception: Exception = blocker.args[0]
    assert "Eibi not available" in str(exception)


