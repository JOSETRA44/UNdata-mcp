class UNdataError(Exception):
    pass


class UNdataAPIError(UNdataError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class UNdataNotFoundError(UNdataAPIError):
    pass


class UNdataTimeoutError(UNdataAPIError):
    pass
