from datetime import datetime
from typing import ClassVar, Self, final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util.json import JsonObjectType
from pydantic import BaseModel, ConfigDict

from custom_components.aoe2.const import DOMAIN
from custom_components.aoe2.logic import MatchLedger

STORAGE_VERSION = 1


class _StoredLedger(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
    latest_announced_match_start: datetime | None
    profile_id: int

    @classmethod
    def from_ledger(cls, ledger: MatchLedger) -> Self:
        return cls(
            latest_announced_match_start=ledger.latest_announced_match_start,
            profile_id=ledger.profile_id,
        )

    @classmethod
    def from_json_object(cls, json_object: JsonObjectType) -> Self:
        return cls.model_validate(json_object)

    def get_ledger(self) -> MatchLedger:
        return MatchLedger(
            profile_id=self.profile_id,
            latest_announced_match_start=self.latest_announced_match_start,
        )

    def get_json_object(self) -> JsonObjectType:
        return self.model_dump(mode="json")


@final
class LedgerStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = Store[JsonObjectType](
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.recorded_matches"
        )

    async def async_load(self) -> MatchLedger | None:
        raw_stored_ledger = await self._store.async_load()
        if raw_stored_ledger is None:
            return None
        return _StoredLedger.from_json_object(raw_stored_ledger).get_ledger()

    async def async_save(self, ledger: MatchLedger) -> None:
        stored_ledger = _StoredLedger.from_ledger(ledger)
        await self._store.async_save(stored_ledger.get_json_object())

    async def async_remove(self) -> None:
        await self._store.async_remove()
