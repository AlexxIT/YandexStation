"""Encode length-delimited Protobuf fields for station directives."""


def append_varint(data, value):
    while value >= 0x80:
        data.append((value & 0x7F) | 0x80)
        value >>= 7
    data.append(value)


def dumps(fields):
    data = bytearray()

    for tag, value in fields.items():
        raw = value.encode()
        append_varint(data, (tag << 3) | 2)
        append_varint(data, len(raw))
        data.extend(raw)

    return bytes(data)
