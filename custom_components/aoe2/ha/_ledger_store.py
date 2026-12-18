from typing import final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util.json import JsonObjectType, json_loads_object
from pydantic import TypeAdapter

from custom_components.aoe2.const import DOMAIN
from custom_components.aoe2.logic import MatchLedger

STORAGE_VERSION = 1
_LEDGER_ADAPTER = TypeAdapter(MatchLedger)


@final
class LedgerStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store = Store[JsonObjectType](
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.recorded_matches"
        )

    async def async_load(self) -> MatchLedger | None:
        stored_ledger = await self._store.async_load()
        if stored_ledger is None:
            return None
        return _to_match_ledger(stored_ledger)

    async def async_save(self, ledger: MatchLedger) -> None:
        await self._store.async_save(_to_stored_ledger(ledger))

    async def async_remove(self) -> None:
        await self._store.async_remove()


def _to_match_ledger(stored_ledger: JsonObjectType) -> MatchLedger:
    return _LEDGER_ADAPTER.validate_python(stored_ledger)


def _to_stored_ledger(ledger: MatchLedger) -> JsonObjectType:
    return json_loads_object(_LEDGER_ADAPTER.dump_json(ledger))
