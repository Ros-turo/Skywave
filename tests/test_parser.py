import re
from datetime import time

import pytest
from pytest_mock import MockerFixture

import skywave.eibi.parser as module_parser
from skywave.eibi.model import StationData
from skywave.eibi.parser import (
    LANGUAGE_CODES,
    EibiParser,
    Weekday,
    get_frequency,
    get_language,
    get_regularity,
    get_station,
    get_time,
    sked_csv_to_lines,
)
from skywave.exceptions import (
    InvalidParsingValueError,
    NotWeekdayPeriodError,
    ParsingError,
)
from tests.helpers import MOCK_CSV_LEN, MOCK_CSV_PATH, make_station


def test_language_codes_return_values() -> None:
    
    assert LANGUAGE_CODES["E"] == "English"
    assert LANGUAGE_CODES["F"] == "French"


@pytest.fixture
def parser() -> EibiParser:
    return EibiParser()


@pytest.mark.parametrize(
    "mock_days, expected_value",
    [
        pytest.param("", [0,1,2,3,4,5,6], id="Not value"),
        pytest.param("Mo-Fr", [0,1,2,3,4], id="day-day interval"),
        pytest.param("Fr-Mo", [4,5,6,0], id="day-day bridging interval"),
        pytest.param('Th', [3], id="one day"),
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
        pytest.param("Wa", "irregular", id="invalid string"),
    ]
)
def test_get_regularity(
        mock_days:str,
        expected_value: list[int] | str,
) -> None:
    regularity = get_regularity(mock_days)

    assert regularity == expected_value

@pytest.mark.parametrize(
    "invalid_digit",
    [
        pytest.param("8", id="over 7"),
        pytest.param("128", id="start with valid value"),
        pytest.param("0", id="zero"),
    ],
)
def test_get_regularity_invalid_digit(invalid_digit: str) -> None:
    with pytest.raises(NotWeekdayPeriodError, match=re.escape(f'Weekday("{invalid_digit}")')):
        get_regularity(invalid_digit)

@pytest.mark.parametrize(
    "invalid_number",
    [
        pytest.param("-1", id="negative number"),
    ]
)
def test_get_regularity_negative_number(
    invalid_number: str
) -> None:
    asserting_value = get_regularity(invalid_number)
    assert asserting_value == "irregular"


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


def make_csv(
    frequency: str = "6055",
    time_row: str = "0600-0700",
    regularity: str = "1",
    itu: str = "CZE",
    station: str = "Radio Prague",
    language: str = "CZ",
    target_area: str = "Eu",
    transmitter: str = "Lit",
    persistent: str = "1",
    start_date: str = "",
    end_date: str = "",
) -> list[str]:
    return [frequency, time_row, regularity, itu, station, language, target_area, transmitter, persistent, start_date, end_date]


def test_make_csv_by_default_valid(
    parser: EibiParser
) -> None:
    assert parser.parse_row(make_csv()) == make_station(frequency=6055, start=time(6,00), end=time(7,00), regularity=[0], station="Radio Prague",language=["Czech"])

@pytest.mark.parametrize(
    "invalid_row",
    [
        pytest.param([], id="empty row"),
        pytest.param(make_csv(frequency="abc"), id='InvalidParsingValueError, freq'),
        pytest.param(make_csv(time_row="abc"), id="InvalidParsingValueError, time"),
        pytest.param(make_csv(regularity="8"), id="NotWeekdayPeriodError, regul"),
    ]
)
def test_parser_parse_file_skip_invalid_row(
    parser: EibiParser,
    invalid_row: list[str],
) -> None:
    mock_list_of_rows = [
        ['6055', '0600-0700', '', 'CZE', 'Radio Prague', 'CZ', 'Eu', 'Lit', '1', '', ''],
        invalid_row,
        ['9410', '0500-0700', '', 'G', 'BBC', 'E', 'Eu', 'Wof', '1', '', ''],
    ]
    broadcast = parser.parse(mock_list_of_rows)
    
    assert broadcast.broadcast_list == [
        make_station(
                frequency=6055, station="Radio Prague", start=time(6,00),
                end=time(7,00), language=["Czech"]),
        make_station(
                frequency=9410, station="BBC", start=time(5,00), end=time(7,00),
                language=["English"]),
    ]


@pytest.mark.parametrize(
    "input_value, output_value",
    [
        pytest.param("1234", 1234.0, id="int string"),
        pytest.param("55.5", 55.5, id="float with 1 digit after comma"),
        pytest.param("23.45", 23.45, id="float with 2 digits after comma"),
        pytest.param("10", 10, id="smallest frequency"),
        pytest.param("30_000", 30_000, id="largest frequecny"),
    ]
)
def test_get_frequency_valid_value(
        input_value: str,
        output_value: float
) -> None:
    asserting_value = get_frequency(input_value)
    assert asserting_value == output_value


@pytest.mark.parametrize(
    "invalid_value",
    [
        pytest.param("9.99", id="less than 10"),
        pytest.param("0", id="zero"),
        pytest.param("-100", id="negative"),
        pytest.param("30_001", id="more than 30_000"),
    ]
)
def test_get_frequency_invalid_range(
    invalid_value: str,
) -> None:
    with pytest.raises(InvalidParsingValueError, match="Frequency should be in range 10-30000"):
        get_frequency(invalid_value)


@pytest.mark.parametrize(
    "invalid_value",
    [
        pytest.param("abc", id="literals"),
        pytest.param("", id="empty string"),
    ]
)
def test_get_frequency_not_digit_string(
        invalid_value: str,
) -> None:
    with pytest.raises(InvalidParsingValueError, match=f"Frequency should be a real number; Value: {invalid_value}"):
        get_frequency(invalid_value)


def test_get_station_empty_raw() -> None:
    asserting_value = get_station("")
    assert asserting_value == ""

@pytest.mark.parametrize(
    "raw_lng, expected_result",
    [
        pytest.param("", None, id='empty string'),
        pytest.param("   ", None, id="few space"),
        pytest.param("invalid", None, id="one invalid value"),
        pytest.param("invalid,F", ["French"], id="invalid,valid"),
        pytest.param("E",["English"], id="English"),
        pytest.param(" E  ", ["English"], id="stripping space"),
        pytest.param("e", None, id="not equal small and large"),
        pytest.param("C-D, E", ["Chin-Daai", "English"], id="language with dash"),
        pytest.param("D,F", ["German", "French"], id="2 valid values"),
        pytest.param(" F , D ", ["French", "German"], id="2 values with spaces"),
        pytest.param("E,,D", ["English", "German"], id="not value between commas"),
        pytest.param("-CW", ["Morse Station"], id="value with dash"),
        pytest.param("-CW,-MX", ["Morse Station", "Music"], id="2 value with dash"),
        pytest.param("-CW, E", ["Morse Station", "English"], id="Combination dash value and language"),
        pytest.param("E,E", ["English"], id="duplicated value"),
    ]
)
def test_get_language(
    raw_lng: str,
    expected_result: list[str] | None,
) -> None:
    asserting_value = get_language(raw_lng)
    assert asserting_value == expected_result


def test_get_language_not_called_json_convertor(
    mocker: MockerFixture,
) -> None:
    spy = mocker.spy(module_parser, "language_json_to_dict")

    assert get_language("E") == ["English"]
    assert get_language("F") == ["French"]

    spy.assert_not_called()
    
@pytest.mark.parametrize(
    "mock_time, expected_tuple",
    [
        pytest.param("1200-1300", (time(12,00), time(13, 00)), id="default"),
        pytest.param("0735-1000", (time(7, 35), time(10, 00)), id="with minutes"),
        pytest.param("0000-1200", (time(0,0), time(12,00)), id="start in 0000"),
        pytest.param("1200-0000", (time(12,00), time(00,00)), id="end in 0000"),
        pytest.param("1200-2400", (time(12,00), time(23,59,59)), id="end in 2400"),
        pytest.param("2400-1200", (time(0,0), time(12,00)), id="start in 2400"),
        pytest.param("1200-0900", (time(12,00), time(9,00)), id="day bridging"),
        pytest.param("1400-1400", (time(14,00), time(14,00)), id="start=end"),

    ]
)
def test_get_time_valid_value(
        mock_time:str,
        expected_tuple: tuple[time, time],
) -> None:
    returned_tuple = get_time(mock_time)

    assert returned_tuple == expected_tuple


@pytest.mark.parametrize(
   "invalid_value",
    [
        pytest.param("", id="empty string"),
        pytest.param("1260-1200", id="minutes >59"),
        pytest.param("1200-2401",id="24 dont take minutes"),
        pytest.param("1200-2500", id="hours > 24"),
        pytest.param("1200 2300", id="hasnt separetor '-'"),
        pytest.param("abcd-abac", id="non digit value"),
    ]
)
def test_get_time_ivalid_value(invalid_value: str) -> None:
    with pytest.raises(InvalidParsingValueError):
        get_time(invalid_value)
        

def test_get_weekday_int_valid_values() -> None:
    string_days = ["Mo","Tu","We","Th","Fr","Sa","Su"]
    expected_value = [0,1,2,3,4,5,6]
    asserting_value = [Weekday.get_weekday_int(day) for day in string_days]

    assert asserting_value == expected_value


def test_get_weekday_int_invalid_value_raise_error() -> None:
    day = "Ma"
    with pytest.raises(NotWeekdayPeriodError, match=re.escape(f'Weekday("{day}")')):
        Weekday.get_weekday_int(day)
