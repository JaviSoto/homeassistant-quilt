"""Exercise Quilt temperatures against the selected real Home Assistant runtime."""

import asyncio
import logging
import math
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import HVACMode
from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM


class CaptureWarnings(logging.Handler):
    """Keep Quilt's compatibility warnings visible to the smoke check."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


warnings = CaptureWarnings()
logging.getLogger("custom_components.quilt").addHandler(warnings)

from custom_components.quilt.climate import QuiltSpaceClimate
from custom_components.quilt.proto_wire import (
    decode_message,
    fixed32_to_float,
    get_first,
)
from custom_components.quilt.quilt_parse import (
    QuiltSpace,
    QuiltSpaceControls,
    QuiltSpaceHeader,
    QuiltSpaceSettings,
    QuiltSpaceState,
)


def make_climate(units, mode: int = 3) -> tuple[QuiltSpaceClimate, SimpleNamespace]:
    """Use fixed room data and an API boundary that never contacts Quilt."""
    space = QuiltSpace(
        header=QuiltSpaceHeader("room", None, None, "system"),
        relationships_parent_space_id="root",
        settings=QuiltSpaceSettings("Office", "UTC"),
        controls=QuiltSpaceControls(mode, 20.0, 24.0, 19.0, None, 0, None, None),
        state=QuiltSpaceState(None, 20.0, 21.0, 3, None),
    )
    coordinator = SimpleNamespace(
        hass=SimpleNamespace(config=SimpleNamespace(units=units)),
        data=SimpleNamespace(
            hds=SimpleNamespace(
                spaces={"room": space},
                comfort_settings_by_space={"room": []},
                indoor_units_by_space={},
            )
        ),
        async_request_refresh=AsyncMock(),
    )
    api = SimpleNamespace(async_update_space=AsyncMock())
    climate = QuiltSpaceClimate(
        coordinator=coordinator,
        api=api,
        system_id="system",
        space_id="room",
        space_name="Office",
    )
    climate.hass = coordinator.hass
    return climate, api


async def exercise_climate() -> None:
    """Read Celsius/Fahrenheit states and automatic heat/cool ranges."""
    for units, current, target, low, high in (
        (METRIC_SYSTEM, 21.0, 20.0, 19.0, 24.0),
        (US_CUSTOMARY_SYSTEM, 70.0, 68.0, 66.0, 75.0),
    ):
        climate, _ = make_climate(units)
        state = climate.state_attributes
        if hasattr(ClimateEntity, "native_temperature_unit"):
            assert state["temperature_unit"] == units.temperature_unit
        assert state["current_temperature"] == current
        assert state["temperature"] == target
        assert state["target_temp_low"] == low
        assert state["target_temp_high"] == high

        climate, _ = make_climate(units, mode=4)
        assert climate.hvac_mode is HVACMode.HEAT_COOL
        assert climate.state_attributes["temperature"] is None
        assert climate.state_attributes["target_temp_low"] == low
        assert climate.state_attributes["target_temp_high"] == high

    # Service calls arrive in the entity's native unit, which Quilt keeps equal
    # to the configured HA unit. Encoded requests must still contain Celsius.
    for units, arguments, expected_heat, expected_cool in (
        (METRIC_SYSTEM, {"temperature": 22.0}, 22.0, 22.0),
        (US_CUSTOMARY_SYSTEM, {"temperature": 72.0}, 200.0 / 9, 200.0 / 9),
        (
            METRIC_SYSTEM,
            {"target_temp_low": 19.0, "target_temp_high": 24.0},
            19.0,
            24.0,
        ),
        (
            US_CUSTOMARY_SYSTEM,
            {"target_temp_low": 68.0, "target_temp_high": 77.0},
            20.0,
            25.0,
        ),
    ):
        climate, api = make_climate(units)
        await climate.async_set_temperature(**arguments)
        payload = api.async_update_space.call_args.kwargs["space_message"]
        controls_field = get_first(decode_message(payload), number=4, wire_type=2)
        assert controls_field is not None
        controls = decode_message(controls_field.value)
        for number, expected in ((5, expected_heat), (4, expected_cool)):
            field = get_first(controls, number=number, wire_type=5)
            assert field is not None
            assert math.isclose(fixed32_to_float(field.value), expected, abs_tol=1e-5)

    assert not warnings.messages, warnings.messages


if __name__ == "__main__":
    asyncio.run(exercise_climate())
