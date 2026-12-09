"""Strip WOPI access tokens from access logs. Document bytes are never logged."""

from __future__ import annotations

import logging
import re

_TOKEN = re.compile(r"(access_token=)[^&\s\"]+", re.IGNORECASE)


class RedactAccessToken(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        request_line = getattr(record, "request_line", None)
        if isinstance(request_line, str):
            record.request_line = _TOKEN.sub(r"\1REDACTED", request_line)
        if isinstance(record.msg, str) and "access_token=" in record.msg:
            record.msg = _TOKEN.sub(r"\1REDACTED", record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                _TOKEN.sub(r"\1REDACTED", item) if isinstance(item, str) else item
                for item in record.args
            )
        return True


def install_log_redaction() -> None:
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(item, RedactAccessToken) for item in logger.filters):
        logger.addFilter(RedactAccessToken())
