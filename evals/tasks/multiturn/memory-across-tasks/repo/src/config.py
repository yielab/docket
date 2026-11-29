REGION = "unset"
RETRIES = 3


def endpoint(service: str) -> str:
    return f"https://{service}.{REGION}.notifier.example"
