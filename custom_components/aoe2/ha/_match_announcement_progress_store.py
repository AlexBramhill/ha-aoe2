from typing import final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util.json import JsonObjectType, json_loads_object
from pydantic import TypeAdapter

from custom_components.aoe2.const import DOMAIN
from custom_components.aoe2.logic import MatchAnnouncementProgress

STORAGE_VERSION = 1
_PROGRESS_ADAPTER = TypeAdapter(MatchAnnouncementProgress)


@final
class MatchAnnouncementProgressStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = Store[JsonObjectType](hass, STORAGE_VERSION, get_storage_key(entry_id))

    async def async_load(self) -> MatchAnnouncementProgress | None:
        stored_progress = await self._store.async_load()
        if stored_progress is None:
            return None
        return _to_match_announcement_progress(stored_progress)

    async def async_save(self, progress: MatchAnnouncementProgress) -> None:
        await self._store.async_save(_to_stored_progress(progress))

    async def async_remove(self) -> None:
        await self._store.async_remove()


def get_storage_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}.announcement_progress"


def _to_match_announcement_progress(
    stored_progress: JsonObjectType,
) -> MatchAnnouncementProgress:
    return _PROGRESS_ADAPTER.validate_python(stored_progress)


def _to_stored_progress(progress: MatchAnnouncementProgress) -> JsonObjectType:
    return json_loads_object(_PROGRESS_ADAPTER.dump_json(progress))
