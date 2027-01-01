# Исследование API Яндекс Умного дома

## 1. API

Quasar: `https://iot.quasar.yandex.ru/m/`. IoT: `https://api.iot.yandex.net/v1.0/`.

| Источник | Метод | Путь |
| --- | --- | --- |
| Q v1 | GET | user/devices |
| Q v3 | GET | v3/user/devices |
| Q flat | GET | v3/user/devices/flat |
| Q device | GET | user/devices/{id} |
| IoT list | GET | user/info |
| IoT device | GET | devices/{id} |

Объекты устройства в Quasar v3 и flat полностью совпадают.

| Характеристика | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| Поля верхнего уровня | 10 | 16 | 16 | 18 | 13 | 13 |
| Capabilities | 25 | 25 | 25 | 14 | 14 | 14 |
| Properties | 1 | 1 | 1 | 1 | 1 | 1 |
| Capabilities с meta | 4 | 0 | 0 | 0 | 4 | 0 |
| Версия прошивки | — | ✓ | ✓ | — | — | — |

## 2. Поля устройства

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `aliases` | — | — | — | — | ✓ | ✓ |
| `capabilities` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `created` | — | ✓ | ✓ | — | — | — |
| `device_info` | — | — | — | — | ✓ | — |
| `external_id` | — | ✓ | ✓ | ✓ | ✓ | ✓ |
| `favorite` | — | — | — | ✓ | — | — |
| `groups` | ✓ | — | — | ✓ | ✓ | ✓ |
| `household_id` | — | — | — | — | ✓ | — |
| `icon_url` | ✓ | ✓ | ✓ | ✓ | — | — |
| `id` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `item_type` | ✓ | ✓ | ✓ | — | — | — |
| `name` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `names` | — | — | — | ✓ | — | — |
| `original_type` | — | ✓ | ✓ | — | — | — |
| `parameters` | — | ✓ | ✓ | — | — | — |
| `properties` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `quasar_info` | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| `request_id` | — | — | — | ✓ | — | ✓ |
| `room` | — | — | — | ✓ | ✓ | ✓ |
| `room_name` | — | ✓ | ✓ | — | — | — |
| `scenario_templates` | — | — | — | ✓ | — | — |
| `skill_id` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `state` | — | ✓ | ✓ | ✓ | — | ✓ |
| `status` | — | — | — | ✓ | — | ✓ |
| `status_info` | — | ✓ | ✓ | ✓ | — | — |
| `type` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Информация о модели и прошивке

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `manufacturer` | — | ✓ | ✓ | — | ✓ | — |
| `model` | — | ✓ | ✓ | — | ✓ | — |
| `sw_version` | — | ✓ | ✓ | — | — | — |

В Quasar v3 и flat информация находится в `parameters.device_info`:

```json
{
  "manufacturer": "Yandex Services AG",
  "model": "YNDX-0004",
  "sw_version": "1.380.4.18.4961794949.20261217"
}
```

В IoT list информация находится в `device_info` и содержит только `manufacturer` и `model`. Версия прошивки (`sw_version`) доступна только в Quasar v3 и flat.

### Информация о колонке (`quasar_info`)

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `device_id` | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| `platform` | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| `color` | ✓ | ✓ | ✓ | ✓ | — | — |
| `device_color` | — | — | — | — | ✓ | — |
| `multiroom_available` | ✓ | ✓ | ✓ | ✓ | — | — |
| `multistep_scenarios_available` | ✓ | ✓ | ✓ | ✓ | — | — |
| `device_discovery_methods` | ✓ | ✓ | ✓ | ✓ | — | — |
| `device_setup_methods` | ✓ | ✓ | ✓ | ✓ | — | — |

Quasar возвращает `color: "undefined"`, IoT list — `device_color: "A"`.

### Доступность устройства

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `state` | — | online | online | online | — | online |
| `status_info.status` | — | online | online | online | — | — |
| `status_info.reportable` | — | true | true | true | — | — |
| `status_info.updated` | — | ✓ | ✓ | ✓ | — | — |
| `status_info.changed` | — | ✓ | ✓ | ✓ | — | — |
| `status` (статус запроса) | — | — | — | ok | — | ok |

`updated` и `changed` — Unix timestamp (`float`). В детальном ответе Quasar значение `updated` отличается от списка, а `changed` совпадает.

### Дополнительные поля

- `parameters.device_pin_info.status`: `absent`, только Q v3 и Q flat.
- `scenario_templates`: 15 шаблонов, только Q device.

## 3. Capabilities

| Instance | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `alarm` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `assistant_response_style` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `audio_player` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `builtin_buttons` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `gesture_recognition` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `intonation_spotter` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `kids_pro` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `localization` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `phone_calls` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `phrase_action` | ✓ | ✓ | ✓ | — | — | — |
| `text_action` | ✓ | ✓ | ✓ | — | — | — |
| `alice_show` | ✓ | ✓ | ✓ | — | — | — |
| `collection` | ✓ | ✓ | ✓ | — | — | — |
| `music_play` | ✓ | ✓ | ✓ | — | — | — |
| `news` | ✓ | ✓ | ✓ | — | — | — |
| `sound_play` | ✓ | ✓ | ✓ | — | — | — |
| `stop_everything` | ✓ | ✓ | ✓ | — | — | — |
| `tts` | ✓ | ✓ | ✓ | — | — | — |
| `volume` | ✓ | ✓ | ✓ | — | — | — |
| `weather` | ✓ | ✓ | ✓ | — | — | — |
| `do_not_disturb` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `stereo_pair` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `voice_activity_detector` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `voice_enrollment` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `wifi` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Метаданные capabilities:

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `last_updated` | ✓ | — | — | — | ✓ | ✓ |
| `meta` | ✓ | — | — | — | ✓ | — |
| `parameters` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `reportable` | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| `retrievable` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `state` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `state_changed_at` | ✓ | — | — | — | ✓ | — |
| `type` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Для всех совпадающих capabilities параметры `parameters` идентичны. Значение `retrievable` во всех ответах — `false`. Поля `last_updated` и `state_changed_at` представлены Unix timestamp (`float`), если присутствуют. Порядок capabilities и ключей JSON может отличаться между API.

### Специальные операции

| Instance | supported_operations.type |
| --- | --- |
| `assistant_response_style` | `capabilities.assistant_response_style.set_state` |
| `builtin_buttons` | `capabilities.builtin_buttons.set_blocked` |
| `gesture_recognition` | `capabilities.gesture_recognition.set_enabled` |
| `kids_pro` | `capabilities.kids_pro.set_state` |

`meta` доступно в Q v1 и IoT list. Для `intonation_spotter` операция не объявлена.

### Расхождения состояний

| Поле | Q v1 | Q v3 | Q flat | Q device | IoT list | IoT device |
| --- | --- | --- | --- | --- | --- | --- |
| `gesture_recognition.active` | true | false | false | true | true | true |
| `gesture_recognition.configured` | false | true | true | false | false | false |
| `voice_activity_detector.enabled` | false | true | true | false | false | false |
| `do_not_disturb.is_do_not_disturb_enabled` | false | true | true | false | false | false |
| `do_not_disturb.features.allow_incoming_calls` | — | false | false | — | — | — |
| `do_not_disturb.start_time` | "23:00:00+0300" | "" | "" | "23:00:00+0300" | "23:00:00+0300" | "23:00:00+0300" |
| `do_not_disturb.end_time` | "09:00:00+0300" | "" | "" | "09:00:00+0300" | "09:00:00+0300" | "09:00:00+0300" |
| `builtin_buttons.blocked` | false | false | false | false | false | false |
| `intonation_spotter.enabled` | false | false | false | false | false | false |

### Состояния команд колонок

| Instance | Q v1 | Q v3 / Q flat (`state.value`) |
| --- | --- | --- |
| `volume` | `null` | `{"value": 3}` |
| `sound_play` | `null` | `{"sound": "chainsaw-1", "sound_name": "Бензопила"}` |
| `tts` | `null` | `{"text": "", "whisper": false, "lang": ""}` |
| `stop_everything` | `null` | `{}` |
| `weather` | `null` | `{}` |
| `alice_show` | `null` | `{}` |
| `collection` | `null` | `{"id": "", "name": ""}` |
| `news` | `null` | `{"topic": "index", "play_in_background": true, "topic_name": "Главное"}` |
| `music_play` | `null` | `{"play_in_background": true}` |

Эти capabilities отсутствуют в Q device и обоих IoT API. Не установлено, отражает ли `state.value` текущее состояние или сохранённые параметры команды.

## 4. Properties

Во всех ответах присутствует `devices.properties.event` / `voice_activity`.

| Событие | Quasar | IoT |
| --- | --- | --- |
| `speech_finished` | ✓ | ✓ |
| `no_speech_within_5m` | ✓ | — |
| `no_speech_within_10m` | ✓ | — |
| `no_speech_within_30m` | ✓ | — |
| `speech_finished_multiple` | ✓ | — |

### Метаданные properties

| Поле | Quasar (все) | IoT list | IoT device |
| --- | --- | --- | --- |
| `reportable` | true | true | — |
| `retrievable` | false | false | false |
| `parameters.name` | ✓ | — | — |
| `parameters.events[].name` | ✓ | — | — |
| `parameters.events[].can_be_deferred` | ✓ | — | — |
| `last_updated` | ISO 8601 (строка) | `0.0` | `0.0` |
| `state` | `null` | `null` | `null` |

`can_be_deferred: true` присутствует только у события `speech_finished` в Quasar.
