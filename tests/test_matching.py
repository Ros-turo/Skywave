import pytest
from datetime import datetime, time, timezone

from skywave.eibi.matching import match_station_name, match_language, is_on_air
from skywave.eibi.model import StationData
from tests.conftest import make_station

MON_NOON = datetime(2026, 11, 16, 12, 0, tzinfo=timezone.utc)
SUN_LATE = datetime(2026, 11, 15, 23, 59, 30, tzinfo=timezone.utc)


@pytest.fixture
def station_BBC() -> StationData:
    return StationData(frequency=1000, start_time=time(12, 00), end_time=time(15, 00), station="BBC",
                       regularity="irregular", language=["English"])

@pytest.mark.parametrize(
    "matching_name, expected_value",
    [
        ("BBC", True),
        ("bbc", True),
        ("not_bbc", False),
        ("", True),
        ("bc", True)
    ])
def test_match_station_name(station_BBC: StationData, matching_name: str, expected_value: bool) -> None:
    asserting_value = match_station_name(station_BBC, matching_name)
    assert asserting_value == expected_value

@pytest.mark.parametrize(
    "matching_language, expected_value",
    [
        ("en", True),
        ("En", True),
        ("English", True),
        ("english", True),
        (" ", False),
        ("france", False)
    ]
)
@pytest.mark.parametrize(
    "station",
    [
        make_station(language=["English"]),
        make_station(language=["Ukraine","English"]),
    ],
    ids=["one_value_list", "two_value_list"]
)
def test_match_language_with_language_list(
        station: StationData,
        matching_language: str,
        expected_value: bool
) -> None:
    asserting_value = match_language(station, matching_language)
    assert asserting_value == expected_value

@pytest.mark.parametrize(
    "matching_language, expected_value",
    [
        ("en", False),
        ("En", False),
        ("English", False),
        ("english", False),
        (" ", False),
        ("france", False)
    ]
)
@pytest.mark.parametrize(
    "station",
    [
        make_station(language=None),
        make_station(language=[]),
    ],
    ids=["None_value", "empty_list"]
)
def test_match_language_with_station_without_language(
        matching_language:str,
        expected_value: bool,
        station: StationData
) -> None:
    asserting_value = match_language(station, matching_language)
    assert asserting_value == expected_value

#TODO: is_on_air -  reg_Last7
@pytest.mark.parametrize(
    "station, now, expected",
    [
        (make_station(start=time(11, 00),end= time(15, 00)),MON_NOON,True),
        (make_station(start=time(11, 00),end= time(12, 00)),MON_NOON,True),
        (make_station(start=time(11, 00),end= time(15, 00), regularity=[1]),MON_NOON,False),
        (make_station(start=time(23,59), end=time(15, 00),regularity=[6]),MON_NOON, True),
        (make_station(start=time(23,59), end=time(11, 00),regularity=[6]),MON_NOON,False),
        (make_station(start=time(00,00), end=time(23, 59),regularity=[0]),MON_NOON,True),
        (make_station(start=time(23, 59),end= time(15, 0),regularity=[6]), SUN_LATE, True),
        (make_station(start=time(23, 59),end= time(15, 0),regularity=[0]), MON_NOON, False),
        (make_station(start=time(0, 0), end=time(23, 59,59),regularity=[6]), SUN_LATE, True),
        (make_station(start=time(11,00), end=time(15,00),regularity="irregular"),MON_NOON, True),
        (make_station(start=time(11,00), end=time(11,30),regularity="irregular"),MON_NOON, False),
        (make_station(start=time(12,30), end=time(15,00),regularity="irregular"),MON_NOON, False),
        (make_station(start=time(23,59,59), end=time(23,59,58),regularity="irregular"),MON_NOON, True),
        (make_station(start=time(23,59), end=time(11,00),regularity="irregular"),MON_NOON, False),
        (make_station(start=time(23,59), end=time(11,30),regularity="irregular"),SUN_LATE, True),
    ],
    ids=["every_day_in_time", "every_day_in_end_time_bound", "not_monday_in_right_time",
         "sunday_with_bridging_in_right_time", "sunday_with_bridging_after_end_time", "all_monday",
         "start_time_moonlight", "bridging_before_start_time", "day_bound_moonlight",
         "irregular_not_bridging_in_right_time", "irregular_not_bridging_before_start_time",
         "irregular_not_bridging_after_end_time", "irregular_bridging_all_day", "irregular_bridging_after_end_time",
         "irregular_start_time_minut_before_moonlight"]

)
def test_is_on_air(station: StationData, now: datetime, expected:bool) -> None:
    assert is_on_air(station, now) == expected