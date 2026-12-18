from datetime import timedelta

from homeassistant.core import HomeAssistant

from custom_components.aoe2.ha._match_announcement_progress_store import get_storage_key
from custom_components.aoe2.ha._match_tracker import MatchTracker
from custom_components.aoe2.models import PlayerData
from tests.builders import TYPICAL_START, MatchBuilder, ProfileBuilder

ENTRY_ID = "entry"
STORAGE_KEY = get_storage_key(ENTRY_ID)
PLAYER = ProfileBuilder().build().expected
FIRST_MATCH = MatchBuilder().with_match_id(1).build()
NEXT_MATCH = MatchBuilder().with_match_id(2).with_start(TYPICAL_START + timedelta(hours=1)).build()

BEFORE_NEXT_MATCH = PlayerData(profile=PLAYER, unsorted_matches=[FIRST_MATCH])
AFTER_NEXT_MATCH = PlayerData(profile=PLAYER, unsorted_matches=[NEXT_MATCH, FIRST_MATCH])


async def loaded_tracker(hass: HomeAssistant) -> MatchTracker:
    tracker = MatchTracker(hass, ENTRY_ID)
    await tracker.async_load()
    return tracker


async def test_matches_finished_before_tracking_started_are_not_returned(hass: HomeAssistant):
    # Given
    tracker = await loaded_tracker(hass)

    # When
    recorded_matches = await tracker.async_record_newly_finished_matches_as_announced(
        BEFORE_NEXT_MATCH
    )

    # Then
    assert recorded_matches == []


async def test_newly_finished_match_is_returned_only_once(hass: HomeAssistant):
    # Given
    tracker = await loaded_tracker(hass)
    _ = await tracker.async_record_newly_finished_matches_as_announced(BEFORE_NEXT_MATCH)

    # When
    first_recorded_matches = await tracker.async_record_newly_finished_matches_as_announced(
        AFTER_NEXT_MATCH
    )
    second_recorded_matches = await tracker.async_record_newly_finished_matches_as_announced(
        AFTER_NEXT_MATCH
    )

    # Then
    assert first_recorded_matches == [NEXT_MATCH]
    assert second_recorded_matches == []


async def test_returned_match_is_not_returned_again_after_restart(hass: HomeAssistant):
    # Given
    before_restart = await loaded_tracker(hass)
    _ = await before_restart.async_record_newly_finished_matches_as_announced(BEFORE_NEXT_MATCH)
    _ = await before_restart.async_record_newly_finished_matches_as_announced(AFTER_NEXT_MATCH)

    # When
    after_restart = await loaded_tracker(hass)
    recorded_matches = await after_restart.async_record_newly_finished_matches_as_announced(
        AFTER_NEXT_MATCH
    )

    # Then
    assert recorded_matches == []


async def test_match_that_finished_while_stopped_is_returned_after_restart(hass: HomeAssistant):
    # Given
    before_restart = await loaded_tracker(hass)
    _ = await before_restart.async_record_newly_finished_matches_as_announced(BEFORE_NEXT_MATCH)

    # When
    after_restart = await loaded_tracker(hass)
    recorded_matches = await after_restart.async_record_newly_finished_matches_as_announced(
        AFTER_NEXT_MATCH
    )

    # Then
    assert recorded_matches == [NEXT_MATCH]


async def test_remove_deletes_saved_progress(hass: HomeAssistant, hass_storage: dict[str, object]):
    # Given
    tracker = await loaded_tracker(hass)
    _ = await tracker.async_record_newly_finished_matches_as_announced(BEFORE_NEXT_MATCH)
    assert STORAGE_KEY in hass_storage

    # When
    await tracker.async_remove()

    # Then
    assert STORAGE_KEY not in hass_storage
