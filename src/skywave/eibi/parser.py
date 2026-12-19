import csv
import json
from collections.abc import Sequence
from datetime import time
import os
from abc import ABC, abstractmethod
from enum import Enum
from pathlib import Path
from typing import List, cast, Literal, TextIO

from skywave.exceptions import NotWeekdayPeriodError
from skywave.eibi.model import Broadcast, StationData, EVERY_DAY
from skywave.settings import settings

#TODO: column 9 in .csv with value 8 is inactive broadcast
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
            return cast(int, getattr(Weekday, day_of_week).value)
        except AttributeError:
            raise NotWeekdayPeriodError(day_of_week)


class Parser(ABC):

    def __init__(self, fn: Path):
        self.fn = self._is_file_exists(fn)

    def _is_file_exists(self, fn: Path) -> Path:
        if os.path.isfile(fn):
            return fn
        raise FileNotFoundError(fn)

    @abstractmethod
    def parse_file(self) -> Broadcast: ...

    @abstractmethod
    def parse_row(self, row: List[str]) -> StationData: ...

    @abstractmethod
    def get_time(self, time_row: str) -> tuple[time, time]: ...

    @abstractmethod
    def get_station(self, station_row: str) -> str: ...

    @abstractmethod
    def get_language(self, lng:str) -> List[str] | None: ...

    @abstractmethod
    def get_frequency(self, frequency_row: str) -> float | int: ...

    @abstractmethod
    def get_regularity(self, days_row: str) -> List[int] | str: ...


class EibiParser(Parser):

    def parse_file(self) -> Broadcast:
        broadcast = Broadcast()
        with open(self.fn, encoding='latin-1') as file:
            reader = csv.reader(file, delimiter=';')
            reader.__next__()
            for row in reader:
                station_data = self.parse_row(row)
                broadcast.append_station(station_data)

        return broadcast

    def parse_row(self, row: List[str]) -> StationData:
        frequency = self.get_frequency(row[0])
        start_time, end_time = self.get_time(row[1])
        regularity = self.get_regularity(row[2])
        language = self.get_language(row[5])
        station = self.get_station(row[4])
        return StationData(
            frequency=frequency,
            station=station,
            start_time=start_time,
            end_time=end_time,
            regularity=regularity,
            language=language
        )

    def get_time(self, time_row: str) -> tuple[time, time]:
        start_time_str, end_time_str = time_row.split('-')

        start_time = time(int(start_time_str[:2]), int(start_time_str[2:]))

        if end_time_str == "2400":
            end_time = time(23,59,59)
        else:
            end_time = time(int(end_time_str[:2]), int(end_time_str[2:]))

        return start_time, end_time

    def get_station(self, station_row: str) -> str:
        return station_row

    def get_frequency(self, frequency_row: str) -> float | int:
        return float(frequency_row)

    def get_language(self, lng: str) -> List[str] | None:
        if not lng:
            return None

        language_codes = language_json_to_dict(settings.path.LANGUAGE_CODES)
        language_array = lng.split(",")
        language_result = []
        for language_code in language_array:
            language = language_codes.get(language_code, None)
            if language:
                language_result.append(language)
        return language_result

    def get_regularity(self, days_row: str) -> List[int] |  Literal["irregular"] | Literal["Last7"]:
        #dayday - 4pismena 2dny
        #Last7 - posledni nedele, today + weekday of 1fs in month(except Sunday, -1) = 28

        if not days_row:
            return EVERY_DAY

        if days_row == "Last7":
            return "Last7"

        if len(days_row) == 2:
            try:
                weekday = self.get_weekday_int_from_string_abb(days_row)
                return [weekday]
            except NotWeekdayPeriodError:
                return "irregular"

        if len(days_row) == 4:
            days = [days_row[:2], days_row[2:]]
            try:
                weekdays = [self.get_weekday_int_from_string_abb(day) for day in days]
                return sorted(weekdays)
            except NotWeekdayPeriodError:
                return "irregular"

        if len(days_row) == 5:
            period = days_row.split("-")
            if len(period) == 2:
                try:
                    weekdays = [self.get_weekday_int_from_string_abb(day) for day in period]
                    return [day for day in range(weekdays[0], weekdays[1] + 1)]
                except NotWeekdayPeriodError:
                    return "irregular"


        return "irregular"

    @staticmethod
    def get_weekday_int_from_string_abb(days_row: str) -> int:
        return Weekday.get_weekday_int(days_row)


class LanguageCodesParser:

    def parse(self, lines: list[str] | TextIO) -> None:
        raw_data = self.raw_language_code_data(lines)
        clear_data = self.language_code_data_cleaner(raw_data)
        self.write_language_code_data_to_json(clear_data)


    def raw_language_code_data(self, lines: list[str] | TextIO) -> list[str]:
        append_zone = False
        raw_language_data = []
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