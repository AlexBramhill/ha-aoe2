import pytest
from homeassistant.core import HomeAssistant

from custom_components.aoe2.ha._match_announcement_progress_store import (
    MatchAnnouncementProgressStore,
    get_storage_key,
)
from custom_components.aoe2.logic import MatchAnnouncementProgress
from tests.builders import TYPICAL_START
from tests.json_values import get_at

ENTRY_ID = "entry"
PROFILE_ID = 1
STORAGE_KEY = get_storage_key(ENTRY_ID)


async def test_load_finds_nothing_for_new_entry(hass: HomeAssistant):
    # When
    loaded = await MatchAnnouncementProgressStore(hass, ENTRY_ID).async_load()

    # Then
    assert loaded is None


@pytest.mark.parametrize(
    "progress",
    [MatchAnnouncementProgress(PROFILE_ID, TYPICAL_START), MatchAnnouncementProgress(PROFILE_ID)],
    ids=["announced", "nothing_announced"],
)
async def test_saved_progress_survives_reload(
    hass: HomeAssistant, progress: MatchAnnouncementProgress
):
    # Given
    await MatchAnnouncementProgressStore(hass, ENTRY_ID).async_save(progress)

    # When
    loaded = await MatchAnnouncementProgressStore(hass, ENTRY_ID).async_load()

    # Then
    assert loaded == progress


async def test_saved_format_is_unchanged(hass: HomeAssistant, hass_storage: dict[str, object]):
    # When
    await MatchAnnouncementProgressStore(hass, ENTRY_ID).async_save(
        MatchAnnouncementProgress(PROFILE_ID, TYPICAL_START)
    )

    # Then
    assert get_at(hass_storage, STORAGE_KEY, "data") == {
        "latest_announced_match_start": "2026-10-01T18:00:00Z",
        "profile_id": PROFILE_ID,
    }


async def test_saved_location_is_unchanged(hass: HomeAssistant, hass_storage: dict[str, object]):
    # When
    await MatchAnnouncementProgressStore(hass, ENTRY_ID).async_save(
        MatchAnnouncementProgress(PROFILE_ID, TYPICAL_START)
    )

    # Then
    assert "aoe2.entry.announcement_progress" in hass_storage


async def test_remove_deletes_saved_progress(hass: HomeAssistant, hass_storage: dict[str, object]):
    # Given
    store = MatchAnnouncementProgressStore(hass, ENTRY_ID)
    await store.async_save(MatchAnnouncementProgress(PROFILE_ID, TYPICAL_START))

    # When
    await store.async_remove()

    # Then
    assert STORAGE_KEY not in hass_storage
