from typing import final

from homeassistant.core import HomeAssistant

from custom_components.aoe2.ha._match_announcement_progress_store import (
    MatchAnnouncementProgressStore,
)
from custom_components.aoe2.logic import MatchAnnouncementProgress, get_newly_finished_matches
from custom_components.aoe2.models import Match, PlayerData


@final
class MatchTracker:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = MatchAnnouncementProgressStore(hass, entry_id)
        self._progress: MatchAnnouncementProgress | None = None

    async def async_load(self) -> None:
        self._progress = await self._store.async_load()

    async def async_record_newly_finished_matches_as_announced(
        self, data: PlayerData
    ) -> list[Match]:
        newly_finished, progress = get_newly_finished_matches(data, self._progress)
        if progress != self._progress:
            await self._store.async_save(progress)
        self._progress = progress
        return newly_finished

    async def async_remove(self) -> None:
        await self._store.async_remove()
