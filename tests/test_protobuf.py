from custom_components.yandex_station.core import protobuf


def test_dumps():
    assert protobuf.dumps({1: "abc"}) == b"\x0a\x03abc"
    assert protobuf.dumps({1: "я"}) == b"\x0a\x02\xd1\x8f"


def test_dumps_long_string():
    value = "я" * 64
    assert protobuf.dumps({1: value}) == b"\x0a\x80\x01" + value.encode()
