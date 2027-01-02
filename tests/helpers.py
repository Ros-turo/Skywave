from datetime import UTC, datetime, time
from pathlib import Path
from typing import Literal

from skywave.eibi.model import EVERY_DAY, StationData

MON_NOON = datetime(2026, 11, 16, 12, 0, tzinfo=UTC)
SUN_LATE = datetime(2026, 11, 15, 23, 59, 30, tzinfo=UTC)

MOCK_CSV_PATH = Path(__file__).parent / "data" / "sked-test.csv"
MOCK_CSV_LEN = 13
MOCK_CSV_VALID_ROW = 10
MOCK_DATA_STATION_NAMES = ["Radio Prague", "BBC", "Voice of America",
                           "Voice of Korea", "WWV Colorado", "Test Irregular",
                           "Voice of Nigeria", "Radio Last Sunday",
                           "Partial Season", "BBC"]

def make_station(
        frequency: float = 1000,
        station: str = "BBC",
        start: time = time(hour=0, minute=0, second=0),
        end: time = time(hour=23, minute=59, second=59),
        regularity: Literal["irregular", "Last7"] | list[int] = EVERY_DAY,
        language: list[str] | None = None,
) -> StationData:
    return StationData(frequency=frequency, start_time=start, end_time=end,
                       regularity=regularity, station=station, language=language)


MODE = Literal["Path","None","Error"]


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
