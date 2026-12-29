from aiohttp import web


async def write_to_mjpeg_stream(response: web.StreamResponse, image: bytes) -> None:
    data = (
        b"--frameboundary\r\nContent-Type: image/jpeg\r\nContent-Length: "
        + str(len(image)).encode()
        + b"\r\n\r\n"
        + image
        + b"\r\n"
    )
    # two times - fix Chrome bug
    await response.write(data)
    await response.write(data)
