class InvalidURL(Exception):

    def __init__(self, url: str) -> None:
        super().__init__(f"Invalid URL: {url}")


class ParsingError(Exception):
    pass


class NotWeekdayPeriodError(ParsingError):
    def __init__(self, day: str) -> None:
        super().__init__(f'Weekday("{day}") don`t exist')


class InvalidParsingValueError(ParsingError):

    def __init__(self, value: str, msg: str) -> None:
        super().__init__(f"During parsing occurred error: {msg}; Value: {value}")
