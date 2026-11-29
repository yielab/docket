BASE_MINUTES = 45
EXTENSION_MINUTES = 20
MAX_EXTENSIONS = 3


def hold_minutes(extensions: int) -> int:
    return BASE_MINUTES + min(extensions, MAX_EXTENSIONS) * EXTENSION_MINUTES
