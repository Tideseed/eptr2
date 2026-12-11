from datetime import datetime, timedelta


def format_date_epias_hour(date: str | datetime, transform: str | None = None):
    """
    Desired format "2023-01-01T00:00:00+03:00"
    """
    if isinstance(date, str):
        date = datetime.fromisoformat(date)

    date = date.strftime("%Y-%m-%dT00:00:00+03:00")

    return date


def preprocess_parameter(key, value):
    """Format and check one parameter value by its spec in :mod:`eptr2.mapping.request`."""
    from eptr2.mapping.request import PARAM_SPECS

    spec = PARAM_SPECS.get(key)
    if spec is None:
        return value

    if spec["type"] == "date":
        return format_date_epias_hour(value)

    if value is None and "default" in spec:
        value = spec["default"]

    if "enum" in spec and value not in spec["enum"]:
        raise Exception(f"{key} must be one of " + ", ".join(spec["enum"]) + ".")

    if spec["type"] == "array":
        if not isinstance(value, list):
            raise Exception(f"{key} must be a list of IDs")
        if len(value) > spec["max_items"]:
            raise Exception(f"{key} list cannot be longer than {spec['max_items']} items")
        value = [str(v) for v in value]

    return value
