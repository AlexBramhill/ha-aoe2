from datetime import timedelta

from custom_components.aoe2.logic import (
    RECENT_MATCH_COUNT,
    MatchLedger,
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
    newly_finished, ledger = get_newly_finished_matches(NEWEST_FIRST, match_ledger=None)

    # Then
    assert ledger == MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)
    assert newly_finished == []


def test_new_player_with_no_matches_still_gets_a_ledger():
    # Given
    data = PlayerData(profile=PLAYER, unsorted_matches=[])

    # When
    _, ledger = get_newly_finished_matches(data, match_ledger=None)

    # Then
    assert ledger == MatchLedger(PLAYER.profile_id)


def test_newly_finished_matches_are_announced_oldest_first():
    # Given
    saved = MatchLedger(PLAYER.profile_id)

    # When
    newly_finished, ledger = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == [OLDER_MATCH, NEWER_MATCH]
    assert ledger == MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)


def test_matches_up_to_the_watermark_are_not_announced_again():
    # Given
    saved = MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)

    # When
    newly_finished, ledger = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == []
    assert ledger == saved


def test_only_matches_after_the_watermark_are_announced():
    # Given
    saved = MatchLedger(PLAYER.profile_id, OLDER_MATCH_START)

    # When
    newly_finished, ledger = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert newly_finished == [NEWER_MATCH]
    assert ledger == MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)


def test_unfinished_match_does_not_move_the_watermark():
    # Given
    saved = MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)

    # When
    _, ledger = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert ledger.latest_announced_match_start == NEWER_MATCH_START


def test_ledger_for_another_player_is_replaced_without_announcing():
    # Given
    saved = MatchLedger(OTHER_PROFILE_ID, TYPICAL_START - timedelta(days=1))

    # When
    newly_finished, ledger = get_newly_finished_matches(NEWEST_FIRST, saved)

    # Then
    assert ledger == MatchLedger(PLAYER.profile_id, NEWER_MATCH_START)
    assert newly_finished == []


def test_old_match_sliding_back_into_the_recent_page_is_not_announced():
    # Given
    pages = [
        PlayerData(
            profile=PLAYER, unsorted_matches=get_page_of_matches_starting_at_hour(first_hour)
        )
        for first_hour in (1, 0)
    ]
    _, ledger = get_newly_finished_matches(pages[0], match_ledger=None)

    # When
    newly_finished, _ = get_newly_finished_matches(pages[1], ledger)

    # Then
    assert newly_finished == []


def test_a_full_page_of_recent_matches_is_not_announced_again():
    # Given
    full_page = PlayerData(profile=PLAYER, unsorted_matches=get_page_of_matches_starting_at_hour(0))
    _, ledger = get_newly_finished_matches(full_page, match_ledger=None)

    # When
    newly_finished, _ = get_newly_finished_matches(full_page, ledger)

    # Then
    assert newly_finished == []


def get_page_of_matches_starting_at_hour(first_hour: int) -> list[Match]:
    return [
        MatchBuilder().with_match_id(hour).with_start(TYPICAL_START + timedelta(hours=hour)).build()
        for hour in range(first_hour, first_hour + RECENT_MATCH_COUNT)
    ]
