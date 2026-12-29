import base64
import pickle


def restore(cookie_jar, cookie: str):
    # https://github.com/aio-libs/aiohttp/issues/7216
    _cookies = cookie_jar._cookies
    try:
        raw = base64.b64decode(cookie)
        cookie_jar._cookies = pickle.loads(raw)
        # same as CookieJar._do_expiration()
        cookie_jar.clear(lambda x: False)
    except:
        cookie_jar._cookies = _cookies


def serialize(cookie_jar):
    raw = pickle.dumps(
        getattr(cookie_jar, "_cookies"), pickle.HIGHEST_PROTOCOL
    )
    return base64.b64encode(raw).decode()
