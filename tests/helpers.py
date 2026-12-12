from datetime import time
from typing import Literal

from skywave.eibi.model import EVERY_DAY, StationData


def make_station(
        frequency: float = 1000,
        station: str = "BBC",
        start: time = time(hour=0, minute=0, second=0),
        end: time = time(hour=23, minute=59, second=59),
        regularity: list[int] | Literal["irregular"] | Literal["Last7"] = EVERY_DAY,
        language: list[str] | None = None,
) -> StationData:
    return StationData(frequency=frequency, start_time=start, end_time=end,
                       regularity=regularity, station=station, language=language)