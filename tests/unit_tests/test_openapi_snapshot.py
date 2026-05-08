import re

_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


def _normalize_openapi(obj):
    """Normalize OpenAPI spec to handle non-deterministic ordering and dynamic data."""

    def _walk(item):
        if isinstance(item, dict):
            if "tags" in item and isinstance(item["tags"], list):
                item["tags"] = sorted(item["tags"])
            if "default" in item and isinstance(item["default"], str) and _TIMESTAMP_RE.match(item["default"]):
                item.pop("default")
            return {k: _walk(v) for k, v in item.items()}
        if isinstance(item, list):
            return [_walk(v) for v in item]
        return item

    return _walk(obj)


def test_openapi_unchanged(api_client, snapshot):
    spec = api_client.get("/openapi.json").json()
    spec = _normalize_openapi(spec)
    assert spec == snapshot
