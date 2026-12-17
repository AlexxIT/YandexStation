"""Air fryer support for devices.capabilities.cooking.

Temperature and duration are fields of one cooking operation. A custom program
starts with start_custom_program. A preset starts with start_program. Both go
to /operations, not /actions.
"""

from homeassistant.components.button import ButtonEntity
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.components.switch import SwitchEntity
from homeassistant.const import UnitOfTemperature, UnitOfTime

from .entity import YandexEntity, extract_instance

COOKING_TYPES = ("devices.types.cooking.grill.aero",)

COOKING_CAPABILITY = "devices.capabilities.cooking"
ON_OFF_CAPABILITY = "devices.capabilities.on_off"
TOGGLE_CAPABILITY = "devices.capabilities.toggle"

START_PROGRAM = "capabilities.cooking.operations.start_program"
START_CUSTOM = "capabilities.cooking.operations.start_custom_program"
UPDATE_PROGRAM = "capabilities.cooking.operations.update_current_program"
INTERRUPT = "capabilities.cooking.operations.interrupt_current_program"
SET_STATUS = "capabilities.cooking.operations.set_status"

_CONTROLLERS: dict[str, "CookingController"] = {}


def cooking_capability(device: dict) -> dict | None:
    for item in device.get("capabilities") or []:
        if item.get("type") == COOKING_CAPABILITY:
            return item
    return None


def _has_capability(device: dict, type_: str, instance: str | None = None) -> bool:
    for item in device.get("capabilities") or []:
        if item.get("type") != type_:
            continue
        if instance is None or extract_instance(item) == instance:
            return True
    return False


def supported_operations(device: dict) -> set[str] | None:
    capability = cooking_capability(device)
    if not capability:
        return None
    meta = capability.get("meta") or {}
    if "supported_operations" not in meta:
        return None
    return {
        operation.get("type")
        for operation in meta.get("supported_operations") or []
        if operation.get("type")
    }


def has_operation(device: dict, operation_type: str) -> bool:
    if cooking_capability(device) is None:
        return False
    operations = supported_operations(device)
    if operations is None:
        return True
    return operation_type in operations


def snap(value, low, high, step):
    step = step or 1
    if value is None:
        value = low
    value = min(max(value, low), high)
    steps = round((value - low) / step)
    snapped = low + steps * step
    snapped = min(max(snapped, low), high)
    if isinstance(snapped, float) and abs(snapped - round(snapped)) < 1e-6:
        return int(round(snapped))
    return snapped


def _limits(range_: dict) -> tuple:
    return (
        range_.get("min", 0),
        range_.get("max", 0),
        range_.get("precision") or 1,
    )


def _minute_limits(range_: dict) -> tuple:
    low, high, step = _limits(range_)
    return low / 60, high / 60, step / 60


class CookingController:
    """Setpoints shared by the temperature, duration and start entities."""

    def __init__(self):
        self.temperature = None
        self.duration_min = None
        self.mode = None
        self.status = "idle"
        self.remaining_seconds = None
        self.presets = []
        self.modes = []
        self.statuses = ["idle", "running", "paused"]
        self.temperature_range = {"min": 30, "max": 200, "precision": 5}
        self.duration_range = {"min": 60, "max": 36000, "precision": 60}

    def apply_parameters(self, params: dict):
        self.presets = params.get("cooking_program_presets") or []
        self.modes = [preset["mode"] for preset in self.presets if preset.get("mode")]
        if params.get("temperature_range"):
            self.temperature_range = params["temperature_range"]
        if params.get("program_duration_range"):
            self.duration_range = params["program_duration_range"]
        if params.get("available_statuses"):
            self.statuses = list(params["available_statuses"])
        if self.temperature is None:
            self.temperature = self.default_temperature()
        if self.duration_min is None:
            self.duration_min = self.default_duration_min()

    def apply_state(self, value):
        if not isinstance(value, dict):
            return
        status = value.get("status")
        if isinstance(status, str):
            self.status = status
        if "remaining_time" in value:
            remaining = value.get("remaining_time")
            self.remaining_seconds = (
                remaining if isinstance(remaining, (int, float)) else None
            )
        program = value.get("current_program") if "current_program" in value else None
        if not isinstance(program, dict):
            # Keep the last temperature, duration and mode. An idle device
            # reports current_program: null.
            return
        mode = program.get("mode")
        self.mode = mode if isinstance(mode, str) else None
        if isinstance(program.get("temperature"), (int, float)):
            self.temperature = program["temperature"]
        if isinstance(program.get("duration"), (int, float)):
            self.duration_min = program["duration"] / 60

    def active_preset(self) -> dict | None:
        if not self.mode:
            return None
        for preset in self.presets:
            if preset.get("mode") == self.mode:
                return preset
        return None

    def temperature_limits(self) -> tuple:
        # Preset limits apply only while that program is running. Idle staging
        # uses the custom-program range, so a drying preset does not block 180 °C.
        if self.status in ("running", "paused"):
            preset = self.active_preset()
            if preset and preset.get("temperature_range"):
                return _limits(preset["temperature_range"])
        return _limits(self.temperature_range)

    def duration_limits_min(self) -> tuple:
        if self.status in ("running", "paused"):
            preset = self.active_preset()
            if preset and preset.get("duration_range"):
                return _minute_limits(preset["duration_range"])
        return _minute_limits(self.duration_range)

    def default_temperature(self):
        low, high, step = _limits(self.temperature_range)
        preferred = 180 if low <= 180 <= high else low
        return snap(preferred, low, high, step)

    def default_duration_min(self):
        low, high, step = _minute_limits(self.duration_range)
        preferred = 15 if low <= 15 <= high else low
        return snap(preferred, low, high, step)

    def select_mode(self, mode: str):
        self.mode = mode
        preset = self.active_preset()
        if not preset:
            return
        if isinstance(preset.get("default_temperature"), (int, float)):
            self.temperature = preset["default_temperature"]
        if isinstance(preset.get("default_duration"), (int, float)):
            self.duration_min = preset["default_duration"] / 60

    def custom_payload(self) -> dict:
        low, high, step = _limits(self.temperature_range)
        self.temperature = snap(self.temperature, low, high, step)
        low, high, step = _minute_limits(self.duration_range)
        self.duration_min = snap(self.duration_min, low, high, step)
        return {
            "temperature": self.temperature,
            "duration": int(self.duration_min * 60),
        }

    def update_payload(self) -> dict:
        low, high, step = self.temperature_limits()
        self.temperature = snap(self.temperature, low, high, step)
        low, high, step = self.duration_limits_min()
        self.duration_min = snap(self.duration_min, low, high, step)
        return {
            "temperature": self.temperature,
            "duration": int(self.duration_min * 60),
        }

    @property
    def remaining_min(self):
        if self.remaining_seconds is None:
            return None
        minutes = self.remaining_seconds / 60
        if minutes == int(minutes):
            return int(minutes)
        return minutes

    @property
    def program_active(self) -> bool:
        return self.status in ("running", "paused")


def get_controller(device: dict) -> CookingController:
    controller = _CONTROLLERS.get(device["id"])
    if controller is None:
        controller = CookingController()
        _CONTROLLERS[device["id"]] = controller
    return controller


def clear_controllers():
    _CONTROLLERS.clear()


class YandexCookingEntity(YandexEntity):
    suffix = ""
    name_suffix = ""

    def __init__(self, quasar, device: dict):
        self.cooking = get_controller(device)
        super().__init__(quasar, device)
        if self.name_suffix:
            self._attr_name += " " + self.name_suffix
        if self.suffix:
            self._attr_unique_id += " " + self.suffix

    def internal_init(self, capabilities: dict, properties: dict):
        if item := capabilities.get("cooking"):
            self.cooking.apply_parameters(item)
        self.on_cooking_init()

    def internal_update(self, capabilities: dict, properties: dict):
        if "cooking" in capabilities:
            self.cooking.apply_state(capabilities["cooking"])
        self.on_cooking_update(capabilities)

    def on_cooking_init(self):
        pass

    def on_cooking_update(self, capabilities: dict):
        pass

    def _write_state(self):
        if self.hass and self.entity_id:
            self._async_write_ha_state()


class YandexCookingPowerSwitch(SwitchEntity, YandexCookingEntity):
    suffix = "on"
    _attr_icon = "mdi:power"

    def on_cooking_update(self, capabilities: dict):
        if "on" in capabilities:
            self._attr_is_on = bool(capabilities["on"])

    async def async_turn_on(self, **kwargs):
        await self.device_action("on", True)

    async def async_turn_off(self, **kwargs):
        await self.device_action("on", False)


class YandexCookingBacklightSwitch(SwitchEntity, YandexCookingEntity):
    suffix = "backlight"
    name_suffix = "подсветка"
    _attr_icon = "mdi:lightbulb"

    def on_cooking_update(self, capabilities: dict):
        if "backlight" in capabilities:
            self._attr_is_on = bool(capabilities["backlight"])

    async def async_turn_on(self, **kwargs):
        await self.device_action("backlight", True)

    async def async_turn_off(self, **kwargs):
        await self.device_action("backlight", False)


class YandexCookingPauseSwitch(SwitchEntity, YandexCookingEntity):
    suffix = "pause"
    name_suffix = "пауза"
    _attr_icon = "mdi:pause"

    def on_cooking_update(self, capabilities: dict):
        self._attr_is_on = self.cooking.status == "paused"

    async def async_turn_on(self, **kwargs):
        await self.device_operation(SET_STATUS, {"status": "paused"})

    async def async_turn_off(self, **kwargs):
        await self.device_operation(SET_STATUS, {"status": "running"})


class _CookingNumber(NumberEntity, YandexCookingEntity):
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1

    def on_cooking_init(self):
        self._sync()

    def on_cooking_update(self, capabilities: dict):
        self._sync()

    def _sync(self):
        raise NotImplementedError


class YandexCookingTemperatureNumber(_CookingNumber):
    suffix = "temperature"
    name_suffix = "температура"
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def _sync(self):
        low, high, step = self.cooking.temperature_limits()
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_step = step
        self._attr_native_value = self.cooking.temperature

    async def async_set_native_value(self, value: float) -> None:
        low, high, step = self.cooking.temperature_limits()
        self.cooking.temperature = snap(value, low, high, step)
        self._attr_native_value = self.cooking.temperature
        if self.cooking.program_active:
            await self.device_operation(UPDATE_PROGRAM, self.cooking.update_payload())
        else:
            self._write_state()


class YandexCookingDurationNumber(_CookingNumber):
    suffix = "duration"
    name_suffix = "время"
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_icon = "mdi:timer-outline"

    def _sync(self):
        low, high, step = self.cooking.duration_limits_min()
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_step = step
        self._attr_native_value = self.cooking.duration_min

    async def async_set_native_value(self, value: float) -> None:
        low, high, step = self.cooking.duration_limits_min()
        self.cooking.duration_min = snap(value, low, high, step)
        self._attr_native_value = self.cooking.duration_min
        if self.cooking.program_active:
            await self.device_operation(UPDATE_PROGRAM, self.cooking.update_payload())
        else:
            self._write_state()


class YandexCookingModeSelect(SelectEntity, YandexCookingEntity):
    suffix = "program"
    name_suffix = "режим"
    _attr_icon = "mdi:format-list-bulleted"
    _attr_translation_key = "cooking_program"
    _attr_current_option = None

    def on_cooking_init(self):
        self._sync()

    def on_cooking_update(self, capabilities: dict):
        self._sync()

    def _sync(self):
        self._attr_options = list(self.cooking.modes)
        mode = self.cooking.mode
        self._attr_current_option = mode if mode in self.cooking.modes else None

    async def async_select_option(self, option: str) -> None:
        # Payload is the mode code only. Temperature and duration stay on the
        # device preset until a capture shows that start_program expects them.
        self.cooking.select_mode(option)
        self._attr_current_option = option
        self._write_state()
        await self.device_operation(START_PROGRAM, {"mode": option})


class YandexCookingStartButton(ButtonEntity, YandexCookingEntity):
    suffix = "start"
    name_suffix = "старт"
    _attr_icon = "mdi:play"

    async def async_press(self) -> None:
        self.cooking.mode = None
        await self.device_operation(START_CUSTOM, self.cooking.custom_payload())


class YandexCookingStopButton(ButtonEntity, YandexCookingEntity):
    suffix = "stop"
    name_suffix = "стоп"
    _attr_icon = "mdi:stop"

    async def async_press(self) -> None:
        await self.device_operation(INTERRUPT)


class YandexCookingStatusSensor(SensorEntity, YandexCookingEntity):
    suffix = "status"
    name_suffix = "статус"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_translation_key = "cooking_status"
    _attr_icon = "mdi:chef-hat"

    def on_cooking_init(self):
        self._sync()

    def on_cooking_update(self, capabilities: dict):
        self._sync()

    def _sync(self):
        options = list(self.cooking.statuses)
        if self.cooking.status and self.cooking.status not in options:
            options.append(self.cooking.status)
        self._attr_options = options
        self._attr_native_value = self.cooking.status


class YandexCookingRemainingSensor(SensorEntity, YandexCookingEntity):
    suffix = "remaining"
    name_suffix = "осталось"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def on_cooking_init(self):
        self._sync()

    def on_cooking_update(self, capabilities: dict):
        self._sync()

    def _sync(self):
        self._attr_native_value = self.cooking.remaining_min


def cooking_switches(quasar, device: dict) -> list:
    if cooking_capability(device) is None:
        return []
    entities = []
    if _has_capability(device, ON_OFF_CAPABILITY):
        entities.append(YandexCookingPowerSwitch(quasar, device))
    if _has_capability(device, TOGGLE_CAPABILITY, "backlight"):
        entities.append(YandexCookingBacklightSwitch(quasar, device))
    if has_operation(device, SET_STATUS):
        entities.append(YandexCookingPauseSwitch(quasar, device))
    return entities


def cooking_numbers(quasar, device: dict) -> list:
    if cooking_capability(device) is None:
        return []
    return [
        YandexCookingTemperatureNumber(quasar, device),
        YandexCookingDurationNumber(quasar, device),
    ]


def cooking_selects(quasar, device: dict) -> list:
    capability = cooking_capability(device)
    if capability is None or not has_operation(device, START_PROGRAM):
        return []
    presets = (capability.get("parameters") or {}).get("cooking_program_presets") or []
    if not presets:
        return []
    return [YandexCookingModeSelect(quasar, device)]


def cooking_buttons(quasar, device: dict) -> list:
    if cooking_capability(device) is None:
        return []
    entities = []
    if has_operation(device, START_CUSTOM):
        entities.append(YandexCookingStartButton(quasar, device))
    if has_operation(device, INTERRUPT):
        entities.append(YandexCookingStopButton(quasar, device))
    return entities


def cooking_sensors(quasar, device: dict) -> list:
    if cooking_capability(device) is None:
        return []
    return [
        YandexCookingStatusSensor(quasar, device),
        YandexCookingRemainingSensor(quasar, device),
    ]
