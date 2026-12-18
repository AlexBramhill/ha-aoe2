from datetime import timedelta

from custom_components.aoe2.logic import (
    RECENT_MATCH_COUNT,
    MatchAnnouncementProgress,
    get_newly_finished_matches,
)
from custom_components.aoe2.models import Match, PlayerData
from tests.builders import TYPICAL_START, MatchBuilder, ProfileBuilder

PLAYER = ProfileBuilder().build().expected
OTHER_PROFILE_ID = PLAYER.profile_id + 1
OLDER_MATCH_START = TYPICAL_START
NEWER_MATCH_START = TYPICAL_START + timedelta(hours=1)
OLDER_MATCH = MatchBuilder().with_match_id(1).with_start(OLDER_MATCH_START).build()
NEWER_MATCH = MatchBuilder().with_match_id(2).with_start(NEWER_MATCH_START).build()
CURRENT_MATCH = (
    MatchBuilder()
    .with_match_id(3)
    .with_start(TYPICAL_START + timedelta(hours=2))
    .unfinished()
    .build()
)

NEWEST_FIRST = PlayerData(
    profile=PLAYER, unsorted_matches=[CURRENT_MATCH, NEWER_MATCH, OLDER_MATCH]
)


def test_new_player_marks_finished_matches_announced_without_announcing_them():
    # When
    newly_finished, progress = get_newly_finished_matches(NEWEST_FIRST, progress=None)

    # Then
    assert progress == MatchAnnouncementProgress(PLAYER.profile_id, NEWER_MATCH_START)
    assert newly_finished == []


def test_new_player_with_no_matches_still_gets_progress():
    # Given
    data = PlayerData(profile=PLAYER, unsorted_matches=[])

    # When
    _, progress = get_newly_finished_matches(data, progress=None)

    # Then
    assert progress == MatchAnnouncementProgress(PLAYER.profile_id)


def test_newly_finished_matches_are_announced_oldest_first():
    # Given
    saved = MatchAnnouncementProgress(PLAYER.profile_id)

    # When
    newly_finished, progress = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == [OLDER_MATCH, NEWER_MATCH]
    assert progress == MatchAnnouncementProgress(PLAYER.profile_id, NEWER_MATCH_START)


def test_already_announced_and_unfinished_matches_are_not_announced():
    # Given
    saved = MatchAnnouncementProgress(PLAYER.profile_id, NEWER_MATCH_START)

    # When
    newly_finished, progress = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == []
    assert progress == saved


def test_only_matches_after_the_latest_announced_match_are_announced():
    # Given
    saved = MatchAnnouncementProgress(PLAYER.profile_id, OLDER_MATCH_START)

    # When
    newly_finished, progress = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == [NEWER_MATCH]
    assert progress == MatchAnnouncementProgress(PLAYER.profile_id, NEWER_MATCH_START)


def test_progress_for_another_player_is_replaced_without_announcing():
    # Given
    saved = MatchAnnouncementProgress(OTHER_PROFILE_ID, TYPICAL_START - timedelta(days=1))

    # When
    newly_finished, progress = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert progress == MatchAnnouncementProgress(PLAYER.profile_id, NEWER_MATCH_START)
    assert newly_finished == []


def test_old_match_sliding_back_into_the_recent_page_is_not_announced():
    # Given
    newer_page = PlayerData(
        profile=PLAYER, unsorted_matches=get_page_of_matches_starting_at_hour(1)
    )
    page_with_older_match = PlayerData(
        profile=PLAYER, unsorted_matches=get_page_of_matches_starting_at_hour(0)
    )
    _, progress = get_newly_finished_matches(newer_page, progress=None)

    # When
    newly_finished, _ = get_newly_finished_matches(page_with_older_match, progress)

    # Then
    assert newly_finished == []


def test_a_full_page_of_recent_matches_is_not_announced_again():
    # Given
    full_page = PlayerData(profile=PLAYER, unsorted_matches=get_page_of_matches_starting_at_hour(0))
    _, progress = get_newly_finished_matches(full_page, progress=None)

    # When
    newly_finished, _ = get_newly_finished_matches(full_page, progress)

    # Then
    assert newly_finished == []


def get_page_of_matches_starting_at_hour(first_hour: int) -> list[Match]:
    return [
        MatchBuilder().with_match_id(hour).with_start(TYPICAL_START + timedelta(hours=hour)).build()
        for hour in range(first_hour, first_hour + RECENT_MATCH_COUNT)
    ]
