import logging
import threading

_local = threading.local()


def set_current_request_id(request_id: str) -> None:
    _local.request_id = request_id


def get_current_request_id() -> str:
    return getattr(_local, "request_id", "-")


class RequestIDFilter(logging.Filter):
    """Inject the current HTTP request ID into log records."""

    def filter(self, record):
        record.request_id = get_current_request_id()
        return True
