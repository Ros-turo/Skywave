import os
from pathlib import Path
from typing import Protocol

import requests
from requests import ConnectionError, HTTPError

from skywave.path_worker import get_new_postfix
from skywave.settings import settings


#TODO: timeout on http request
class EibiAPIActualizeCSV(Protocol):

    def actualize_csv_files(self) -> Path | None: ...


class EibiAPI:

    def actualize_csv_files(self) -> Path | None:
        original_postfix = settings.SKED_POSTFIX
        old_postfix = original_postfix
        parent = settings.path.LOCAL_DIR
        while True:
            next_postfix = get_new_postfix(old_postfix)
            if not self.attempt_download_new_season_file(next_postfix, parent):
                settings.SKED_POSTFIX = old_postfix
                break
            else:
                old_postfix = next_postfix
                settings.path.ACTUAL_CSV = settings.path.LOCAL_DIR / old_postfix
        return settings.path.ACTUAL_CSV if original_postfix != settings.SKED_POSTFIX else None

    def attempt_download_new_season_file(self, next_postfix: str, parent: Path) -> bool:
        try:
            settings.SKED_POSTFIX = next_postfix
            self.fetch_sked_file_and_write_to_csv_(parent / next_postfix)
        except HTTPError:
            return self.check_archive_url()
        except ConnectionError:
            return False
        else:
            # TODO: overit ze soubor je parsovatelny a cely
            return True

    def fetch_sked_file_and_write_to_csv_(self,  path: Path) -> None:
        station_data = fetch_url(settings.EIBI_CSV_URL)
        with open(path, "w", encoding='latin-1') as f:
            f.write(station_data)

    @staticmethod
    def check_archive_url() -> bool:
        try:
            fetch_url(settings.EIBI_CSV_ARCHIVE_URL)
        except HTTPError:
            return False
        else:
            return True

    def setup_readme_file(self, path: Path) -> None:
        if not os.path.exists(path):
            self.write_readme(path)

    def write_readme(self, path: Path) -> None:
        data = fetch_url(settings.EIBI_README_URL)
        with open(path, "w", encoding="utf-8") as f:
            f.write(data)

    @staticmethod
    def bytes_to_str(data: bytes) -> str:
        return data.decode("latin-1")

def fetch_url(url: str) -> str:
    response = requests.get(url)
    response.raise_for_status()
    return response.text

def station_stream_url(frequency: float) -> str:
    return f"{settings.STREAM_SITE_URL}?tune={frequency}am"



