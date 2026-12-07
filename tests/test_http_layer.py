from skywave.eibi.http_layer import EibiAPI, station_stream_url
from skywave.settings import settings


def test_init_eibi_api_instance() -> None:
    api = EibiAPI()
    assert isinstance(api, EibiAPI)

def test_station_stream_url() -> None:
    frequency = 1000
    url = station_stream_url(frequency)
    assert url == f'{settings.STREAM_SITE_URL}?tune={frequency}am'



