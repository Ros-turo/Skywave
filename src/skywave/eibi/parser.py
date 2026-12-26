import csv
import json
import re
from collections.abc import Generator, Iterable, Sequence
from datetime import time
from enum import Enum
from pathlib import Path
from typing import Literal, Self, TextIO, cast

from skywave.eibi.model import EVERY_DAY, Broadcast, StationData
from skywave.exceptions import (
    InvalidParsingValueError,
    NotWeekdayPeriodError,
    ParsingError,
)
from skywave.settings import settings

SKIPPING_PERSISTENT_COLUMN = ["8", "98"]
class Weekday(Enum):
    Mo = 0
    Tu = 1
    We = 2
    Th = 3
    Fr = 4
    Sa = 5
    Su = 6

    @staticmethod
    def get_weekday_int(day_of_week: str) -> int:
        try:
            return Weekday[day_of_week].value
        except KeyError:
            raise NotWeekdayPeriodError(day_of_week)


class LanguageCodesParser:

    def parse(self, lines: list[str] | TextIO) -> None:
        raw_data = self.raw_language_code_data(lines)
        clear_data = self.language_code_data_cleaner(raw_data)
        self.write_language_code_data_to_json(clear_data)


    def raw_language_code_data(self, lines: list[str] | TextIO) -> list[str]:
        append_zone = False
        raw_language_data:list[str] = []
        for line in lines:
            if "-CW   Morse Station" in line:
                append_zone = True
            if "II) Country codes." in line:
                break
            if append_zone:
                raw_language_data.append(line)
        return raw_language_data

    def language_code_data_cleaner(self, raw_data: Sequence[str]) -> dict[str, str]:
        clear_data = {}
        for row in raw_data:
            if len(row) - len(row.lstrip(' ')) != settings.README_CODE_INDENT:
                continue
            row = row.rstrip()
            list_of_elements = row.rsplit("(")[0].rsplit(":")[0].rsplit("=")[0].rsplit("/")[0].split(" ")
            clear_rows = [el for el in list_of_elements if el and el != "program"]
            clear_data[clear_rows[0]] = " ".join(clear_rows[1:])
        return clear_data


    def write_language_code_data_to_json(self, data: dict[str, str]) -> None:
        with open(settings.path.LANGUAGE_CODES, 'w', encoding='utf-8') as json_file:
            json.dump(data, json_file, ensure_ascii=False, indent=2)

def language_json_to_dict(path: Path) -> dict[str, str]:
    with open(path, 'r', encoding='utf-8') as json_file:
        return cast(dict[str,str], json.load(json_file))


LANGUAGE_CODES = language_json_to_dict(settings.path.LANGUAGE_CODES)

def sked_csv_to_lines(path: Path) -> Generator[list[str], None, None]:
    with open(path, 'r', encoding='latin-1') as file:
        reader = csv.reader(file, delimiter=";")
        next(reader)
        yield from reader

class EibiParser:

    def parse(self, rows: Iterable[Sequence[str]]) -> Broadcast:
        broadcast = Broadcast()
        for row in rows:
            try:
                parsed_row = self.parse_row(row)
            except ParsingError:
                #TODO: logging
                continue
            if parsed_row:
                broadcast.append_station(parsed_row)
        return broadcast

    def parse_row(self, row: Sequence[str]) -> StationData | None:
        match row:
            case r_frequency, r_time_pair, r_regularity, _ , r_station, r_language, _, _, r_persistent, *_:
                if not is_persistent(r_persistent):
                    return None
                frequency = get_frequency(r_frequency)
                start_time_str, end_time_str = get_time(r_time_pair)
                regularity = get_regularity(r_regularity)
                station = get_station(r_station)
                language = get_language(r_language)
                return StationData(
                    frequency=frequency,
                    start_time=start_time_str,
                    end_time=end_time_str,
                    regularity=regularity,
                    station=station,
                    language=language,
                )

            case _:
                raise ParsingError("Invalid row")

def is_persistent(persistent: str) -> bool:
    return persistent not in SKIPPING_PERSISTENT_COLUMN

def get_time(time_row: str) -> tuple[time, time]:
    time_regex = r"(?:[01]\d|2[0-3])[0-5]\d|2400"
    time_row_regex = f"(?:{time_regex})-(?:{time_regex})"


    if not re.fullmatch(time_row_regex, time_row):
        raise InvalidParsingValueError(time_row, "Time should be a two 4-digit numbers, separated by '-'")


    start_time_str, end_time_str = time_row.split("-")
    
    start_time = time(int(start_time_str[:2]), int(start_time_str[2:])) if start_time_str != "2400" else time(0,0)

    end_time = time(int(end_time_str[:2]), int(end_time_str[2:])) if end_time_str != "2400" else time(23,59,59)

    return start_time, end_time


def get_frequency( frequency_row: str) -> float | int:
    try:
        frequency = float(frequency_row)
    except ValueError:
        raise InvalidParsingValueError(frequency_row, "Frequency should be a real number")
        
    if not (10 <= frequency <= 30_000) :
        raise InvalidParsingValueError(frequency_row, "Frequency should be in range 10-30000 kHz")

    return frequency


def get_station(station_row: str) -> str:
    return station_row


def get_language( lng: str) -> list[str] | None:
    if not lng:
        return None

    language_array = lng.split(",")
    language_result: list[str] = []
    for language_code in language_array:
        language = LANGUAGE_CODES.get(language_code.strip())
        if language and language not in language_result:
            language_result.append(language)
    return language_result or None


def get_regularity( days_row: str) -> Literal["irregular", "Last7"] | list[int]:
    # dayday - 4pismena 2dny
    # Last7 - posledni nedele, today + weekday of 1fs in month(except Sunday, -1) = 28

    if not days_row:
        return EVERY_DAY

    if days_row.isdigit():
        int_convert = [int(num) - 1 for num in days_row]
        for num in int_convert:
            if num not in EVERY_DAY:
                raise NotWeekdayPeriodError(days_row)
        return int_convert

    if days_row == "Last7":
        return "Last7"

    if len(days_row) == 2:
        try:
            weekday = Weekday.get_weekday_int(days_row)
            return [weekday]
        except NotWeekdayPeriodError:
            return "irregular"

    if len(days_row) == 4:
        days = [days_row[:2], days_row[2:]]
        try:
            weekdays = [Weekday.get_weekday_int(day) for day in days]
            return sorted(weekdays)
        except NotWeekdayPeriodError:
            pass

    if len(days_row) == 5:
        period = days_row.split("-")
        if len(period) == 2:
            try:
                start_day = Weekday.get_weekday_int(period[0])
                end_day = Weekday.get_weekday_int(period[1])
                
                if start_day > end_day:
                    return [day for day in range(start_day, Weekday.Su.value + 1)] + [day for day in range(Weekday.Mo.value, end_day + 1)]
                else:
                    return [day for day in range(start_day, end_day + 1)]
            except NotWeekdayPeriodError:
                return "irregular"


    return "irregular"
