ALARM_HEADERS = {
    "accept": "application/json",
    "origin": "https://yandex.ru",
    "x-ya-app-type": "iot-app",
    "x-ya-application": '{"app_id":"unknown","uuid":"unknown","lang":"ru"}',
}


async def get_alarms(session, device: dict):
    r = await session.post(
        "https://rpc.alice.yandex.ru/gproxy/get_alarms",
        json={"device_ids": [device["quasar_info"]["device_id"]]},
        headers=ALARM_HEADERS,
    )
    resp = await r.json()
    return resp["alarms"]


async def create_alarm(session, device: dict, alarm: dict) -> bool:
    alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
    async with await session.post(
        "https://rpc.alice.yandex.ru/gproxy/create_alarm",
        json={"alarm": alarm, "device_type": device["type"]},
        headers=ALARM_HEADERS,
    ) as resp:
        return resp.ok


async def change_alarm(session, device: dict, alarm: dict) -> bool:
    alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
    async with await session.post(
        "https://rpc.alice.yandex.ru/gproxy/change_alarm",
        json={"alarm": alarm, "device_type": device["type"]},
        headers=ALARM_HEADERS,
    ) as resp:
        return resp.ok


async def cancel_alarms(session, device: dict, alarm_id: str) -> bool:
    async with await session.post(
        "https://rpc.alice.yandex.ru/gproxy/cancel_alarms",
        json={
            "device_alarm_ids": [
                {
                    "alarm_id": alarm_id,
                    "device_id": device["quasar_info"]["device_id"],
                }
            ],
        },
        headers=ALARM_HEADERS,
    ) as resp:
        return resp.ok
