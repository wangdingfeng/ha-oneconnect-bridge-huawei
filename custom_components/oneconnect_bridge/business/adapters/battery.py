"""Battery service adapter for Home Assistant sensor entities."""

from __future__ import annotations

from ..models import ServiceRef


class BatteryServiceAdapter:
    service_id = "battery"

    def validate_service(self, service: ServiceRef) -> None:
        if service.service_type != "battery":
            raise ValueError("battery requires st: battery")
        if dict(service.contract):
            raise ValueError("battery does not accept contract options")

    def validate_entities(self, entity_ids: tuple[str, ...]) -> None:
        if len(entity_ids) != 1 or not entity_ids[0].startswith("sensor."):
            raise ValueError("battery requires exactly one sensor entity")

    async def read_state(self, hass, service: ServiceRef, entity_ids: tuple[str, ...]) -> dict[str, object]:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        state = hass.states.get(entity_ids[0])
        if state is None:
            return {}
        try:
            value = float(state.state)
        except (TypeError, ValueError):
            return {}
        if not 0 <= value <= 100:
            return {}
        return {"battery": round(value)}

    async def apply_command(self, hass, service: ServiceRef, entity_ids: tuple[str, ...], payload: dict[str, object]) -> None:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        # Battery reporting is read-only.


ADAPTER = BatteryServiceAdapter()
