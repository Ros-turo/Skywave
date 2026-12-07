import os
from pathlib import Path

from skywave.exceptions import ParsingError

CSV_PREFIX = "sked-"
CSV_SUFFIX = ".csv"


def get_local_csv_files(path: Path) -> list[str]:
    local_dir_files = os.listdir(path)
    local_csv_files = [file for file in local_dir_files if file.startswith(CSV_PREFIX) and file.endswith(CSV_SUFFIX)]
    if local_csv_files:
        return local_csv_files
    else:
        raise FileNotFoundError(f"No CSV files found in {path}")


def get_sorted_csv_files(csv_files: list[str]) -> list[str]:
    postfix_season = [get_season_from_filename(file) for file in csv_files]
    sorted_season = sorted(postfix_season, key=lambda x: (x[1:], x[0]), reverse=True)
    return [get_filename_from_season(season) for season in sorted_season]

def get_season_from_filename(csv_file: str) -> str:
    return csv_file.lstrip(CSV_PREFIX).rstrip(CSV_SUFFIX)

def get_filename_from_season(season: str) -> str:
    return CSV_PREFIX + season + CSV_SUFFIX


def get_new_postfix(csv_file: str) -> str:
    old_season = get_season_from_filename(csv_file)
    next_season = rotate_season(old_season)
    return get_filename_from_season(next_season)

def rotate_season(season: str) -> str:
    if season[0] == "a":
        new_season = season.replace("a", "b")
    elif season[0] == "b":
        year = season[1:]
        new_year = int(year) + 1
        new_season = f"a{new_year}"
    else:
        raise ParsingError(f"Invalid season - {season}")
    return new_season

def remove_old_csv_files_and_return_newest_one(csv_files: list[str], parent: Path) -> str:
    newest_csv, *old_csv = get_sorted_csv_files(csv_files)
    for file in old_csv:
        os.remove(parent / file)
    return newest_csv
