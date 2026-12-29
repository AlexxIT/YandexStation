import asyncio
import json
import logging
import time
import uuid
from typing import Optional

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_glagol")


def _handle_response(glagol, data: dict):
    request_id = data.get("requestId")
    future = glagol.waiters.get(request_id)
    if future is None or future.done():
        return

    result = {"status": data["status"]}

    if vinsResponse := data.get("vinsResponse"):
        try:
            # payload only in yandex module
            if payload := vinsResponse.get("payload"):
                response = payload["response"]
            else:
                response = vinsResponse["response"]

            if card := response.get("card"):
                result.update(card)
            elif cards := response.get("cards"):
                result.update(cards[0])
            elif is_streaming := response.get("is_streaming"):
                result["is_streaming"] = is_streaming
            elif output_speech := response.get("output_speech"):
                result.update(output_speech)

        except Exception as e:
            _LOGGER.debug(f"Response error: {e}")

    future.set_result(result)


async def ping(glagol, command="ping"):
    # _LOGGER.debug("ping")
    try:
        await glagol.ws.send_json(
            {
                "conversationToken": glagol.device_token,
                "id": str(uuid.uuid4()),
                "payload": {"command": command},
                "sentTime": int(round(time.time() * 1000)),
            }
        )
    except Exception:
        pass


async def send(glagol, payload: dict) -> Optional[dict]:
    _LOGGER.debug(f"{glagol.name} => local | {payload}")

    request_id = str(uuid.uuid4())
    future = glagol.loop.create_future()
    glagol.waiters[request_id] = future

    try:
        await glagol.ws.send_json(
            {
                "conversationToken": glagol.device_token,
                "id": request_id,
                "payload": payload,
                "sentTime": int(round(time.time() * 1000)),
            }
        )

        # limit future wait time
        result = await asyncio.wait_for(future, 5)

        glagol.next_ping_ts = time.time() + 0.5

        return result

    except asyncio.TimeoutError as e:
        return {"error": repr(e)}

    except Exception as e:
        _LOGGER.error(f"{glagol.name} => local | {repr(e)}")
        return {"error": repr(e)}

    finally:
        glagol.waiters.pop(request_id, None)
        if not future.done():
            future.cancel()


async def reset_session(glagol):
    payload = {
        "command": "serverAction",
        "serverActionEventPayload": {
            "type": "server_action",
            "name": "on_reset_session",
        },
    }
    await glagol.send(payload)


def debug_msg(glagol, data: dict):
    data.pop("id")
    data.pop("sentTime")
    data["state"].pop("timeSinceLastVoiceActivity")
    if player := data["state"].get("playerState"):
        player.pop("progress")

    if data == glagol.prev_msg:
        return

    for k in sorted(data.keys()):
        if glagol.prev_msg and k in glagol.prev_msg and data[k] == glagol.prev_msg[k]:
            continue
        glagol.debug(f"{k}: {data[k]}")

    if vins := data.get("vinsResponse"):
        with open(f"{time.time()}.json", "w") as f:
            json.dump(vins, f, ensure_ascii=False, indent=2)

    glagol.prev_msg = data


def debug(data: bytes):
    data: dict = json.loads(data)
    if experiments := data.get("experiments"):
        data["experiments"] = len(experiments)
    if extra := data.get("extra"):
        data["extra"] = {k: len(v) for k, v in extra.items()}
    if features := data.get("supported_features"):
        data["supported_features"] = len(features)
    _LOGGER.debug(json.dumps(data, ensure_ascii=False))
