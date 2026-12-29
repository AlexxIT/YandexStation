import asyncio
import json
import logging
import time

from aiohttp import ClientConnectorError, ServerTimeoutError

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_glagol")


async def get_device_token(glagol):
    glagol.debug("Обновление токена устройства")

    payload = {
        "device_id": glagol.device["quasar_info"]["device_id"],
        "platform": glagol.device["quasar_info"]["platform"],
    }
    r = await glagol.session.get(
        "https://quasar.yandex.net/glagol/token", params=payload
    )
    # @dext0r: fix bug with wrong content-type
    resp = json.loads(await r.text())
    assert resp["status"] == "ok", resp

    return resp["token"]


async def start_or_restart(glagol):
    url = f"wss://{glagol.device['host']}:{glagol.device['port']}"
    async with glagol._connection_lock:
        if glagol.connect_task and not glagol.connect_task.done():
            if glagol.url == url:
                return

            glagol.debug("Обновление IP-адреса устройства")
            await glagol._stop_connection()

        glagol.url = url
        glagol.connect_task = asyncio.create_task(glagol._run_forever())


async def stop(glagol):
    glagol.debug("Останавливаем локальное подключение")
    async with glagol._connection_lock:
        await glagol._stop_connection()


async def _stop_connection(glagol):
    glagol.url = None
    if task := glagol.connect_task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        glagol.connect_task = None
        glagol.device_token = None


async def _run_forever(glagol):
    fails = 0
    try:
        while glagol.url:
            fails = await glagol._connect(fails)
            if fails is None:
                return

            # возвращаемся в облачный режим
            glagol.update_handler(None)

            if fails:
                # 0s, 30s, 60s, ... 5 min
                delay = 30 * min(fails - 1, 10)
                glagol.debug(f"Таймаут до следующего подключения {delay}")
                await asyncio.sleep(delay)
    except asyncio.CancelledError:
        glagol.update_handler(None)
        raise


async def _connect(glagol, fails: int) -> int | None:
    glagol.debug("Локальное подключение")

    fails += 1  # will be reset with first msg from station

    try:
        if not glagol.device_token:
            glagol.device_token = await glagol.get_device_token()

        glagol.ws = await glagol.session.ws_connect(glagol.url, heartbeat=55, ssl=False)
        await glagol.ping(command="softwareVersion")

        if glagol.device.get("ping") and (
            not glagol.keep_task or glagol.keep_task.done()
        ):
            glagol.keep_task = glagol.loop.create_task(glagol._keep_connection())

        async for msg in glagol.ws:
            # Большая станция в режиме idle шлёт статус раз в 5 секунд,
            # в режиме playing шлёт чаще раза в 1 секунду
            glagol.next_ping_ts = time.time() + 3

            if isinstance(msg.data, ServerTimeoutError):
                raise msg.data

            data = json.loads(msg.data)
            fails = 0  # any message - reset fails

            # debug(msg.data)

            glagol._handle_response(data)

            glagol.update_handler(data)

        # TODO: find better place
        glagol.device_token = None

    except (ClientConnectorError, ConnectionResetError, ServerTimeoutError) as e:
        glagol.debug(f"Ошибка подключения: {repr(e)}")

    except RuntimeError as e:
        if glagol.session.closed:
            glagol.debug(f"Останавливаем подключение: {repr(e)}")
            return None
        _LOGGER.error(f"{glagol.name} => local | {repr(e)}")

    except Exception as e:
        _LOGGER.error(f"{glagol.name} => local | {repr(e)}")

    finally:
        if glagol.keep_task:
            glagol.keep_task.cancel()
            await asyncio.gather(glagol.keep_task, return_exceptions=True)
            glagol.keep_task = None

        if glagol.ws:
            try:
                if not glagol.ws.closed:
                    await glagol.ws.close()
            except Exception as e:
                glagol.debug(f"Ошибка закрытия подключения: {repr(e)}")
            finally:
                glagol.ws = None

    return fails


async def _keep_connection(glagol):
    _LOGGER.debug("Start keep connection task")
    while not glagol.ws.closed:
        await asyncio.sleep(1)
        if time.time() > glagol.next_ping_ts:
            await glagol.ping()
