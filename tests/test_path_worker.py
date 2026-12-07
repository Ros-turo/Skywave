import pytest
from itertools import product
from pathlib import Path

from skywave.exceptions import ParsingError
from skywave.path_worker import get_local_csv_files, remove_old_csv_files_and_return_newest_one, \
    remove_old_csv_files_and_return_newest_one, get_sorted_csv_files, get_season_from_filename, \
    get_filename_from_season, rotate_season, get_new_postfix


@pytest.fixture
def csv_files_list() -> list[str]:
    csv_product = list(product(("a", "b"), ("20", "21", "22","23","24","25","26")))
    return [f"sked-{"".join(season)}.csv" for season in csv_product]


def write_empty_files(files_list: list[str], dir: Path) -> None:
    for file in files_list:
        path = dir / file
        path.touch()

def test_get_season_from_filename(csv_files_list: list[str]) -> None:
    asserting_value = [get_season_from_filename(filename) for filename in csv_files_list]

    for index, file in enumerate(csv_files_list):
        assert asserting_value[index] == file.lstrip("sked-").rstrip(".csv")

def test_get_filename_from_season(csv_files_list: list[str]) -> None:
    season_list = [file.lstrip("sked-").rstrip(".csv") for file in csv_files_list]

    asserting_value = [get_filename_from_season(season) for season in season_list]
    for index, file in enumerate(asserting_value):
        assert file == csv_files_list[index]

def test_get_local_csv_files(tmp_path: Path, csv_files_list: list[str]) -> None:
    write_empty_files(csv_files_list, tmp_path)

    asserting_value = get_local_csv_files(tmp_path)

    for file in asserting_value.copy():
        assert file in csv_files_list
        asserting_value.remove(file)
    assert len(asserting_value) == 0

def test_get_local_csv_files_with_garbage_file(
        csv_files_list: list[str],
        tmp_path: Path,
) -> None:
    write_empty_files(csv_files_list, tmp_path)
    garbage_path = tmp_path / "garbage_file"
    garbage_path.touch()

    asserting_value = get_local_csv_files(tmp_path)
    assert "garbage_file" not in asserting_value

#TODO: test get_local_csv_files raise FileNotFoundError


def test_sorting_csv_files(csv_files_list: list[str]) -> None:
    sorted_csv_files_list = get_sorted_csv_files(csv_files_list)
    sorted_season = [get_season_from_filename(filename) for filename in sorted_csv_files_list]
    previous_file = sorted_season[0]
    for file in sorted_season[1:]:
        prev_s, prev_y = previous_file[:1], previous_file[1:]
        curr_s, curr_y = file[:1], file[1:]
        match prev_s:
            case "a":
                assert curr_s == "b"
            case "b":
                assert curr_s == "a"
        assert prev_y >= curr_y
        previous_file = file


def test_remove_old_csv_files_and_return_newest_one(
        tmp_path: Path,
        csv_files_list: list[str],
) -> None:
    write_empty_files(csv_files_list, tmp_path)
    newest_file, *_ = get_sorted_csv_files(csv_files_list)
    returning_value = remove_old_csv_files_and_return_newest_one(csv_files_list, tmp_path)

    tmp_dir = get_local_csv_files(tmp_path)
    assert len(tmp_dir) == 1
    assert newest_file == tmp_dir[0]
    assert returning_value == newest_file

@pytest.mark.parametrize(
    "season, expected_value",
    [
        ("a20", "b20"),
        ("b20", "a21"),
    ]
)
def test_rotate_season(season: str, expected_value: str) -> None:
    asserting_value = rotate_season(season)
    assert asserting_value == expected_value

def test_rotate_season_parsing_error() -> None:
    with pytest.raises(ParsingError):
        rotate_season("1")

@pytest.mark.parametrize(
    "old_csv_files, expected_value",
    [
        ("sked-a20.csv", "sked-b20.csv"),
        ("sked-b20.csv", "sked-a21.csv"),
    ]
)
def test_get_new_postfix(old_csv_files: str, expected_value: str) -> None:
    asserting_value = get_new_postfix(old_csv_files)

    assert asserting_value == expected_value

def test_get_new_postfix_reraise_parsing_error() -> None:
    with pytest.raises(ParsingError):
        get_new_postfix("sked-1.csv")
