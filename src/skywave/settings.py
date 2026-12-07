from pathlib import Path

from platformdirs import user_data_path


class DataPath():

    HERE = Path(__file__).resolve().parent
    LANGUAGE_CODES = HERE / "eibi" / "data" / "language_codes.json"
    EIBI_README_FILE = HERE / "eibi_readme.txt"
    GUI_THEME = HERE / "ui" / "theme.qss"
    STARTED_CSV = HERE / "eibi" / "data" /"started.csv"
    ACTUAL_CSV: Path | None = None

    @property
    def LOCAL_DIR(self) -> Path:
        return user_data_path(appname=settings.APPNAME, ensure_exists=True)




class Settings():

    STREAM_SITE_URL:str = 'http://websdr.ewi.utwente.nl:8901/' #'http://websdr.ewi.utwente.nl:8901/?tune=1234am'
    SHORT_WAVE_URL:str = 'https://www.short-wave.info/index.php'
    EIBI_URL: str = 'http://www.eibispace.de/dx/'
    EIBI_ARCHIVE_URL: str = 'http://www.eibispace.de/archive/'
    SKED_POSTFIX: str = "sked-b20.csv"
    EIBI_README_URL: str = 'http://www.eibispace.de/dx/README.TXT'
    APPNAME: str = 'skywave'

    path = DataPath()

    README_CODE_INDENT: int = 3

    @property
    def EIBI_CSV_URL(self) -> str:
        return self.EIBI_URL + self.SKED_POSTFIX

    @property
    def EIBI_CSV_ARCHIVE_URL(self) -> str:
        return self.EIBI_ARCHIVE_URL + self.SKED_POSTFIX



settings = Settings()