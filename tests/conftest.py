from collections.abc import Callable, Generator

import pytest

from skywave.ui.csv_loader import Loader, Worker
from tests.helpers import MODE, FakeEibiAPIToLoader


@pytest.fixture
def loader_getter() -> Callable[[MODE], Loader]:
    def loader_mode(mode: MODE) -> Loader:
        api = FakeEibiAPIToLoader(mode)
        return Loader(api)
    return loader_mode

@pytest.fixture
def make_worker() -> Generator[Callable[[Loader], Worker], None, None]:
    workers: set[Worker] = set()

    def factory(loader: Loader) -> Worker:
        worker = Worker(loader)
        workers.add(worker)
        return worker

    yield factory
    for worker in workers:
        worker.wait()
