"""Trigger platform — expose timer transitions as target-based triggers.

The legacy `device_trigger.py` platform stays in place so existing
automations keep resolving, but HA 2026.7's automation editor no longer
renders device triggers: its picker only surfaces `trigger.py` platforms.
These triggers restore editor discoverability.

Detection stays on the controller's bus events rather than diffing entity
state. A timer can be extended twice in a row, which an attribute-based
trigger would miss — `EntityTargetStateTriggerBase.is_valid_transition`
requires the tracked value to actually change.
"""

from typing import Any, ClassVar, cast, override

import voluptuous as vol
from homeassistant.const import CONF_OPTIONS, CONF_TARGET
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.target import (
    TargetSelection,
    async_extract_referenced_entity_ids,
)
from homeassistant.helpers.trigger import (
    Trigger,
    TriggerActionRunner,
    TriggerConfig,
    TriggerNotTriggeredReporter,
)
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, EVENT_CANCELED, EVENT_EXTENDED, EVENT_FINISHED, EVENT_STARTED

_TRIGGER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_TARGET): cv.TARGET_FIELDS,
        vol.Required(CONF_OPTIONS, default={}): {},
    }
)


class _TimerEventTrigger(Trigger):  # type: ignore[misc]  # HA Trigger is Any without stubs
    """Fire when the targeted timers emit this trigger's bus event."""

    _event_type: ClassVar[str]

    @override
    @classmethod
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate config."""
        return cast(ConfigType, _TRIGGER_SCHEMA(config))

    def __init__(self, hass: HomeAssistant, config: TriggerConfig) -> None:
        """Initialise the trigger with its resolved target."""
        super().__init__(hass, config)
        assert config.target is not None
        self._target = config.target

    def _targeted_entry_ids(self) -> dict[str, str]:
        """Map each targeted config entry to one of its entity ids.

        Resolved per event rather than cached at attach time so devices and
        entities added to a targeted area or label are picked up without
        re-attaching the trigger.
        """
        selected = async_extract_referenced_entity_ids(
            self._hass, TargetSelection(self._target)
        )
        registry = er.async_get(self._hass)
        entry_ids: dict[str, str] = {}
        for entity_id in selected.referenced | selected.indirectly_referenced:
            entity = registry.async_get(entity_id)
            if entity is None or entity.platform != DOMAIN:
                continue
            if entity.config_entry_id is not None:
                entry_ids.setdefault(entity.config_entry_id, entity_id)
        return entry_ids

    @override
    async def async_attach_runner(
        self,
        run_action: TriggerActionRunner,
        did_not_trigger: TriggerNotTriggeredReporter | None = None,
    ) -> CALLBACK_TYPE:
        """Attach the trigger to an action runner."""

        @callback  # type: ignore[untyped-decorator]  # HA's @callback is untyped when stubs are absent
        def handle_event(event: Event[dict[str, Any]]) -> None:
            entry_id = event.data.get("config_entry_id")
            if entry_id is None:
                return
            targeted = self._targeted_entry_ids()
            if entry_id not in targeted:
                return

            payload = {
                key: value
                for key, value in event.data.items()
                if key != "config_entry_id"
            }
            run_action(
                {"entity_id": targeted[entry_id], **payload},
                f"{self._event_type} for {payload.get('instance_name', entry_id)}",
                event.context,
            )

        return self._hass.bus.async_listen(self._event_type, handle_event)


class TimerStartedTrigger(_TimerEventTrigger):
    """Fire when a timer starts counting from idle."""

    _event_type = EVENT_STARTED


class TimerExtendedTrigger(_TimerEventTrigger):
    """Fire when a running timer's finish time is pushed out."""

    _event_type = EVENT_EXTENDED


class TimerCanceledTrigger(_TimerEventTrigger):
    """Fire when a running timer is canceled before reaching zero."""

    _event_type = EVENT_CANCELED


class TimerFinishedTrigger(_TimerEventTrigger):
    """Fire when a timer reaches zero."""

    _event_type = EVENT_FINISHED


TRIGGERS: dict[str, type[Trigger]] = {
    "started": TimerStartedTrigger,
    "extended": TimerExtendedTrigger,
    "canceled": TimerCanceledTrigger,
    "finished": TimerFinishedTrigger,
}


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type[Trigger]]:
    """Return the triggers for extendable timers."""
    return TRIGGERS
