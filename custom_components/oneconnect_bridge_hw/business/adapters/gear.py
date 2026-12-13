"""Gear service adapter for select entities such as Narwal suction level."""

from __future__ import annotations

from ..models import ServiceRef


class GearServiceAdapter:
    service_id = "gear"

    def validate_service(self, service: ServiceRef) -> None:
        if service.service_type != "gear":
            raise ValueError("gear requires st: gear")
        unknown = set(dict(service.contract)) - {"option_values", "off_gear"}
        if unknown:
            raise ValueError("gear has unsupported contract keys: " + ", ".join(sorted(unknown)))
        values = _values(service)
        off = service.contract_value("off_gear")
        if off is not None and (isinstance(off, bool) or not isinstance(off, int)):
            raise ValueError("gear contract off_gear must be an integer")
        if off in values.values():
            raise ValueError("gear off_gear must not duplicate an option value")

    def validate_entities(self, entity_ids: tuple[str, ...]) -> None:
        if len(entity_ids) != 1 or not entity_ids[0].startswith("select."):
            raise ValueError("gear requires exactly one select entity")

    async def read_state(self, hass, service: ServiceRef, entity_ids: tuple[str, ...]) -> dict[str, object]:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        state = hass.states.get(entity_ids[0])
        value = _values(service).get(state.state) if state else None
        return {} if value is None else {"gear": value}

    async def apply_command(self, hass, service: ServiceRef, entity_ids: tuple[str, ...], payload: dict[str, object]) -> None:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        raw = payload.get("gear")
        if isinstance(raw, bool) or not isinstance(raw, int):
            return
        if raw == service.contract_value("off_gear"):
            # A select entity has no off option; this value is a protocol sentinel.
            return
        options = {value: name for name, value in _values(service).items()}
        option = options.get(raw)
        if option is None:
            return
        state = hass.states.get(entity_ids[0])
        allowed = state.attributes.get("options") if state else None
        if isinstance(allowed, list) and allowed and option not in allowed:
            return
        await hass.services.async_call(
            "select", "select_option",
            {"entity_id": entity_ids[0], "option": option}, blocking=True,
        )


def _values(service: ServiceRef) -> dict[str, int]:
    raw = service.contract_value("option_values")
    if not isinstance(raw, dict) or not raw:
        raise ValueError("gear contract option_values must be a non-empty mapping")
    result: dict[str, int] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not name or isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("gear option_values must map option names to integers")
        result[name] = value
    if len(set(result.values())) != len(result):
        raise ValueError("gear option_values values must be unique")
    return result


ADAPTER = GearServiceAdapter()
