import csv
import os
from collections.abc import Generator
from datetime import time
from pathlib import Path

import pytest

from skywave.exceptions import ParsingError
from skywave.eibi.model import StationData
from skywave.eibi.parser import EibiParser, sked_csv_to_lines, Weekday, get_time, get_regularity 
from tests.helpers import MOCK_CSV_PATH, MOCK_CSV_LEN, make_station


@pytest.fixture
def parser() -> EibiParser:
    return EibiParser()


@pytest.mark.parametrize(
    argnames=["mock_time", "excepted_tuple"],
    argvalues=[
        ("1200-1300", (time(12,00), time(13, 00))),
        ("0730-1000", (time(7, 30), time(10, 00))),
        ("0000-2400", (time(0,0), time(23,59, 59)))
    ])
def test_eibi_parser_get_time(
        mock_time:str,
        excepted_tuple: tuple[time, time],
) -> None:
    returned_tuple = get_time(mock_time)

    assert returned_tuple == excepted_tuple


@pytest.mark.parametrize(
    "mock_days, expected_value",
    [
        pytest.param("", [0,1,2,3,4,5,6], id="Not value"),
        pytest.param("Mo-Fr", [0,1,2,3,4], id="day-day interval"),
        pytest.param("Fr-Mo", [4,5,6,0], id="day-day bridging interval"),
        pytest.param('Th', [3], id="one day"),
        pytest.param("Wa", "irregular", id="invalid string"),
        pytest.param("SaSu", [5,6], id="dayday sequence"),
        pytest.param("irr", "irregular", id="irregular"),
        pytest.param("harm", "irregular", id="harm"),
        pytest.param("Last7", "Last7", id="Last 7"),
        pytest.param("MF-15", "irregular", id="MF-15"),
        pytest.param("12", [0,1], id="int of 2"),
        pytest.param("7", [6], id="integer Sunday"),
        pytest.param("234", [1,2,3], id="int of 3"),
        pytest.param("3456", [2,3,4,5], id="int of 4"),
        pytest.param("12345", [0,1,2,3,4], id="int of 5"),
        pytest.param("123456", [0,1,2,3,4,5], id="int of 6"),
        pytest.param("1234567", [0,1,2,3,4,5,6], id="int of 7"),
    ]
)
def test_eibi_parser_get_regularity(
        mock_days:str,
        expected_value: list[int] | str,
) -> None:
    regularity = get_regularity(mock_days)

    assert regularity == expected_value


## TODO:tests na get_language

## TODO:tests na LanguageParser


def test_sked_csv_to_lines() -> None:
    csv_record = [station for station in sked_csv_to_lines(MOCK_CSV_PATH)]
    assert len(csv_record) == MOCK_CSV_LEN
    assert csv_record[0] == ['6055','0600-0700','','CZE','Radio Prague','CZ','Eu','Lit','1','','']



def sked_return_row(row_number: int) -> list[str]:
    current_line = 1
    rows_gen = sked_csv_to_lines(MOCK_CSV_PATH)
    row = next(rows_gen)
    while current_line < row_number:
        row = next(rows_gen)
        current_line += 1
    return row


@pytest.mark.parametrize(
    "row, expected_station",
    [
        pytest.param(
            sked_return_row(1),
            make_station(
                frequency=6055, station="Radio Prague", start=time(6,00),
                end=time(7,00), language=["Czech"])),
        pytest.param(
            sked_return_row(2),
            make_station(
                frequency=9410, station="BBC", start=time(5,00), end=time(7,00),
                language=["English"]
            )
        ),
        pytest.param(
            sked_return_row(3),
            make_station(
                frequency=11700, station="Voice of America", start=time(23,00), end=time(1,00),
                language=["English"],
            ),
            id="day bridging"
        ),
        pytest.param(
            sked_return_row(4),
            make_station(
                frequency=7255.5, station="Voice of Korea", start=time(12,00), end=time(12,30),
                language=["English"], regularity=[Weekday.Mo.value]
            ),
            id="float frequency"
        ),
        pytest.param(
            sked_return_row(6),
            make_station(
                frequency=13600, station="Test Irregular", start=time(9,00),end=time(10,00),
                language=["English"], regularity="irregular"
            ),
            id="irregular"
        ),
        pytest.param(
            sked_return_row(7),
            make_station(
                frequency=15120, station="Voice of Nigeria", start=time(18,00), end=time(19,00),
                language=["English"], regularity=[0,1,3,4,]
            ),
            id="list of weekday"
        ),
        pytest.param(
            sked_return_row(8),
            make_station(
                frequency=6070, station="Radio Last Sunday", start=time(10,00), end=time(11,00),
                language=["German"], regularity="Last7"
            ),
            id="Last 7"
        ),
        pytest.param(
            sked_return_row(9),
            None,
            id="Persistent 9"
        )
    ]
)
def test_parser_parse_row(
        parser: EibiParser,
        row: list[str],
        expected_station: StationData | None,
) -> None:
    station_data = parser.parse_row(row)
    assert station_data == expected_station


@pytest.mark.parametrize(
    "row",
    [
        pytest.param("", id="empty string"),
        pytest.param([], id="empty list"),
    ]
)
def test_parser_parse_row_invalid_row(
        parser: EibiParser,
        row: list[str],
) -> None: 
    with pytest.raises(ParsingError, match="Invalid row"):
        parser.parse_row(row)


def test_parser_parse_file(
        parser: EibiParser,
) -> None:
    mock_list_of_rows = [['6055', '0600-0700', '', 'CZE', 'Radio Prague', 'CZ', 'Eu', 'Lit', '1', '', ''],
                         ['9410', '0500-0700', '', 'G', 'BBC', 'E', 'Eu', 'Wof', '1', '', ''],]
    broadcast = parser.parse(mock_list_of_rows)
    assert broadcast.broadcast_list == [
        make_station(
                frequency=6055, station="Radio Prague", start=time(6,00),
                end=time(7,00), language=["Czech"]),
        make_station(
                frequency=9410, station="BBC", start=time(5,00), end=time(7,00),
                language=["English"]
            )]


def test_get_weekday_int() -> None:
    string_days = ["Mo","Tu","We","Th","Fr","Sa","Su"]
    expected_value = [0,1,2,3,4,5,6]
    asserting_value = [Weekday.get_weekday_int(day) for day in string_days]

    assert asserting_value == expected_value
