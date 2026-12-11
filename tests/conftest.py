from datetime import time
from typing import Literal, List

import pytest
import os
from skywave.eibi.http_layer import EibiAPI
from skywave.eibi.model import StationData, EVERY_DAY, Broadcast
from skywave.eibi.parser import EibiParser


@pytest.fixture
def mozilla_user_agent() -> dict[str,str]:
    return {"User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:156.0) Gecko/20100101 Firefox/156.0"}

def make_station(
        frequency: float = 1000,
        station: str = "BBC",
        start: time = time(hour=0, minute=0, second=0),
        end: time = time(hour=23, minute=59, second=59),
        regularity: list[int] | Literal["irregular"] | Literal["Last7"] = EVERY_DAY,
        language: List[str] | None = None,
) -> StationData:
    return StationData(frequency=frequency, start_time=start, end_time=end,
                       regularity=regularity, station=station, language=language)

@pytest.fixture(scope="function")
def simple_broadcast_data() -> Broadcast:
    broadcast = Broadcast()
    broadcast.append_station(make_station(regularity=EVERY_DAY ,language=['English']))
    broadcast.append_station(make_station(regularity="irregular",language=['English']))
    broadcast.append_station(make_station(frequency=100.5,language=['English']))
    broadcast.append_station(make_station(language=['English', 'Russia']))
    broadcast.append_station(make_station(language=None))
    broadcast.append_station(make_station(start=time(23,50), end=time(1,00)))
    broadcast.append_station(make_station(regularity="Last7"))
    broadcast.append_station(make_station(regularity=[0,6]))
    return broadcast