from homeassistant.core import HomeAssistant

from custom_components.aoe2.const import DOMAIN
from custom_components.aoe2.ha._ledger_store import LedgerStore
from custom_components.aoe2.logic import MatchLedger
from tests.builders import TYPICAL_START
from tests.json_values import get_at

ENTRY_ID = "entry"
PROFILE_ID = 1
STORAGE_KEY = f"{DOMAIN}.{ENTRY_ID}.recorded_matches"


async def test_load_finds_nothing_for_new_entry(hass: HomeAssistant):
    # When
    loaded = await LedgerStore(hass, ENTRY_ID).async_load()

    # Then
    assert loaded is None


async def test_saved_ledger_survives_reload(hass: HomeAssistant):
    # Given
    ledger = MatchLedger(PROFILE_ID, TYPICAL_START)
    await LedgerStore(hass, ENTRY_ID).async_save(ledger)

    # When
    loaded = await LedgerStore(hass, ENTRY_ID).async_load()

    # Then
    assert loaded == ledger


async def test_ledger_with_nothing_announced_survives_reload(hass: HomeAssistant):
    # Given
    ledger = MatchLedger(PROFILE_ID)
    await LedgerStore(hass, ENTRY_ID).async_save(ledger)

    # When
    loaded = await LedgerStore(hass, ENTRY_ID).async_load()

    # Then
    assert loaded == ledger


async def test_saved_format_is_unchanged(hass: HomeAssistant, hass_storage: dict[str, object]):
    # When
    await LedgerStore(hass, ENTRY_ID).async_save(MatchLedger(PROFILE_ID, TYPICAL_START))

    # Then
    assert get_at(hass_storage, STORAGE_KEY, "data") == {
        "latest_announced_match_start": "2026-10-01T18:00:00Z",
        "profile_id": PROFILE_ID,
    }


async def test_remove_deletes_saved_ledger(hass: HomeAssistant, hass_storage: dict[str, object]):
    # Given
    store = LedgerStore(hass, ENTRY_ID)
    await store.async_save(MatchLedger(PROFILE_ID, TYPICAL_START))

    # When
    await store.async_remove()

    # Then
    assert STORAGE_KEY not in hass_storage
