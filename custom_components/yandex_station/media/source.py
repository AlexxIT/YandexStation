from yarl import URL


def encode_media_source(query: dict) -> str:
    """Convert message param as URL query and all other params as hex path."""
    if "message" in query:
        message = query.pop("message")
        return f"{encode_media_source(query)}?message={message}"
    return URL.build(query=query).query_string.encode().hex()


def decode_media_source(media_id: str) -> dict:
    url = URL(media_id)
    try:
        url = URL(f"?{bytes.fromhex(url.name).decode()}&{url.query_string}")
    except Exception:
        pass
    query = dict(url.query)
    query.pop("", None)  # remove empty key in new python versions
    return query
