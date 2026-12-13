"""Whitelisted Narwal command-topic to Home Assistant service bridge.

The adapter never publishes arbitrary MQTT. A mapping explicitly allowlists
topic names and the HA service/entity each topic may invoke.
"""

from __future__ import annotations

from ..models import ServiceRef


class NarwalCommandServiceAdapter:
    service_id = "narwalCmd"

    def validate_service(self, service: ServiceRef) -> None:
        if service.service_type != "narwalCmd":
            raise ValueError("narwalCmd requires st: narwalCmd")
        unknown = set(dict(service.contract)) - {"topics"}
        if unknown:
            raise ValueError("narwalCmd has unsupported contract keys: " + ", ".join(sorted(unknown)))
        _topics(service)

    def validate_entities(self, entity_ids: tuple[str, ...]) -> None:
        if not entity_ids or any(not isinstance(item, str) or "." not in item for item in entity_ids):
            raise ValueError("narwalCmd requires one or more valid HA entities")

    def validate_binding(self, service: ServiceRef, entity_ids: tuple[str, ...]) -> None:
        for topic, (index, domain, action, extra) in _topics(service).items():
            if index >= len(entity_ids):
                raise ValueError(f"narwalCmd topic {topic} references missing entity index {index}")
            entity_domain = entity_ids[index].partition(".")[0]
            expected_entity_domain = "vacuum" if domain == "narwal_r" else domain
            if entity_domain != expected_entity_domain:
                raise ValueError(f"narwalCmd topic {topic} expects a {domain} entity at index {index}")
            if domain == "button" and action != "press":
                raise ValueError(f"narwalCmd topic {topic} must use button.press")
            if extra.get("option_values") is not None and (domain != "select" or action != "select_option"):
                raise ValueError(f"narwalCmd topic {topic} option_values require select.select_option")

    async def read_state(self, hass, service: ServiceRef, entity_ids: tuple[str, ...]) -> dict[str, object]:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        return {}

    async def apply_command(self, hass, service: ServiceRef, entity_ids: tuple[str, ...], payload: dict[str, object]) -> None:
        self.validate_service(service)
        self.validate_entities(entity_ids)
        topic = payload.get("topic", payload.get("cmd", payload.get("command")))
        if topic is None and isinstance(payload.get("data"), dict):
            topic = payload["data"].get("topic", payload["data"].get("cmd"))
        if not isinstance(topic, str):
            value = payload.get("narwalCmd")
            topic = value.get("topic") if isinstance(value, dict) else value
        if not isinstance(topic, str):
            return
        target = _topics(service).get(topic)
        if target is None:
            return
        index, domain, action, extra = target
        if index >= len(entity_ids):
            return
        entity_id = entity_ids[index]
        expected_entity_domain = "vacuum" if domain == "narwal_r" else domain
        if entity_id.partition(".")[0] != expected_entity_domain:
            return
        data = {"entity_id": entity_id}
        option_values = extra.get("option_values")
        if option_values is not None:
            raw_value = payload.get("value", payload.get("level"))
            if raw_value is None and isinstance(payload.get("data"), dict):
                raw_value = payload["data"].get("value", payload["data"].get("level"))
            if isinstance(raw_value, (dict, list, set)):
                return
            option = option_values.get(str(raw_value), option_values.get(raw_value))
            if option is None and isinstance(raw_value, str) and raw_value.lstrip("-").isdigit():
                option = option_values.get(int(raw_value))
            if not isinstance(option, str):
                return
            data["option"] = option
        else:
            for key, value in extra.items():
                if isinstance(value, str) and value.startswith("$payload."):
                    value = _payload_path(payload, value.removeprefix("$payload."))
                    if value is None:
                        return
                data[key] = value
        await hass.services.async_call(domain, action, data, blocking=True)


def _topics(service: ServiceRef) -> dict[str, tuple[int, str, str, dict[str, object]]]:
    raw = service.contract_value("topics", {})
    if not isinstance(raw, dict):
        raise ValueError("narwalCmd contract topics must be a mapping")
    result: dict[str, tuple[int, str, str, dict[str, object]]] = {}
    for topic, route in raw.items():
        if not isinstance(topic, str) or not topic:
            raise ValueError("narwalCmd topic names must be non-empty text")
        if not isinstance(route, (list, tuple)) or len(route) not in (3, 4):
            raise ValueError("narwalCmd routes must be [entity_index, domain, service, optional_data]")
        index, domain, action = route[:3]
        extra = route[3] if len(route) == 4 else {}
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise ValueError("narwalCmd route entity_index must be a non-negative integer")
        if not isinstance(domain, str) or not domain or not isinstance(action, str) or not action:
            raise ValueError("narwalCmd route domain and service must be non-empty text")
        if not isinstance(extra, dict) or any(not isinstance(key, str) for key in extra):
            raise ValueError("narwalCmd optional service data must be a mapping")
        option_values = extra.get("option_values")
        if option_values is not None and (
            not isinstance(option_values, dict)
            or any(not isinstance(option, str) for option in option_values.values())
        ):
            raise ValueError("narwalCmd option_values must map input values to options")
        result[topic] = (index, domain, action, extra)
    return result


ADAPTER = NarwalCommandServiceAdapter()


def _payload_path(payload: dict[str, object], path: str) -> object | None:
    parts = path.split(".")
    for source in (payload, payload.get("data")):
        value: object = source
        for part in parts:
            if not isinstance(value, dict) or part not in value:
                break
            value = value[part]
        else:
            return value
    return None
