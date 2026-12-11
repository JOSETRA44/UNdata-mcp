"""Typed errors raised by the UNdata client and services.

Callers (CLI, MCP tools) catch ``UNdataError`` and show its message. Each
subclass names *who* failed so the user gets the right advice: a bad query,
a failure on the UNdata side, or a network problem on ours. An empty result is
never an error: the client returns empty data for it (SDMX ``404
NoRecordsFound``).
"""


class UNdataError(Exception):
    """Base class for every error this package raises on purpose."""


class UNdataAPIError(UNdataError):
    """UNdata answered with an HTTP error status."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class UNdataNotFoundError(UNdataAPIError):
    """UNdata answered 404 for something other than "no observations".

    Typically an unknown dataflow id. Distinct from an empty result, which is
    not an error.
    """


class UNdataServerError(UNdataAPIError):
    """UNdata returned a 5xx status: the failure is on the server side.

    This is *not* "no data". A valid query can fail this way while UNdata has
    an outage, so the message must not blame the user's input.
    """


class UNdataTimeoutError(UNdataAPIError):
    """The request kept timing out after all retries."""


class UNdataConnectionError(UNdataError):
    """The request could not reach UNdata (DNS, refused connection, TLS...)."""
