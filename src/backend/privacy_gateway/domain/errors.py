import json


class PrivacyError(ValueError):
    pass


def strict_json(raw: str | bytes, *, code: str = "INVALID_INPUT") -> object:
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise PrivacyError(code) from None
