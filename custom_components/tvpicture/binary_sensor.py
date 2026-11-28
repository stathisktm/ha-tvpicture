"""On while an external Picture Mode change is in charge (a film/HDR stream, an app, the physical
remote) — see const.py "External-change override". set_mode with respect_override=true does
nothing while this is on; it turns off when the TV's app changes, the TV turns off, after
OVERRIDE_MAX_S, after an explicit set_mode, or via the clear_override action."""

from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_MEDIA_PLAYER, DOMAIN
from .coordinator import PictureModeStream
from .sensor import _device_info


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    stream: PictureModeStream = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TvPictureOverrideSensor(entry, stream)])


class TvPictureOverrideSensor(BinarySensorEntity):
    _attr_icon = "mdi:movie-open-cog"
    _attr_has_entity_name = True
    _attr_translation_key = "override"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, stream: PictureModeStream) -> None:
        self._stream = stream
        self._attr_unique_id = f"{entry.entry_id}_override"
        self._attr_device_info = _device_info(entry, entry.data[CONF_MEDIA_PLAYER])
        self._remove_listener = None

    @property
    def is_on(self) -> bool:
        return self._stream.override_active

    @property
    def extra_state_attributes(self) -> dict:
        s = self._stream
        since = datetime.fromtimestamp(s.override_since, timezone.utc).isoformat() if s.override_since else None
        return {"since": since, "reason": s.override_reason, "raw_mode": s.raw_mode, "ended_by": s.override_ended_by}

    async def async_added_to_hass(self) -> None:
        self._remove_listener = self._stream.add_listener(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        if self._remove_listener is not None:
            self._remove_listener()
