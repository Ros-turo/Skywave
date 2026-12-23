class InvalidURL(Exception):

    def __init__(self, url: str) -> None:
        super().__init__(f"Invalid URL: {url}")

class NotWeekdayPeriodError(Exception):
    pass

class ParsingError(Exception):
    pass


class InvalidParsingValueError(ParsingError):

    def __init__(self, value: str, msg: str) -> None:
        super().__init__(f"During parsing occurred error: {msg}; Value: {value}")
