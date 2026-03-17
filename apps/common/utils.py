def parse_positive_int(value, default=1, minimum=1, strict=False):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    if parsed < minimum:
        return default if strict else minimum
    return parsed

def parse_confirmare(value, default=None):
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    normalized = str(value).strip().lower()
    if not normalized:
        return default
    truthy = {"da", "true", "1", "on", "y", "yes"}
    falsy = {"nu", "false", "0", "off", "n", "no"}
    if normalized in truthy:
        return True
    if normalized in falsy:
        return False
    return default