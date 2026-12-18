from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self

from custom_components.aoe2.models import Match, PlayerData

RECENT_MATCH_COUNT = 5


@dataclass(frozen=True, slots=True)
class MatchLedger:
    profile_id: int
    latest_announced_match_start: datetime | None = None

    def has_announced_match(self, match: Match) -> bool:
        return self._has_announced_match_starting_at(match.started)

    def get_ledger_after_announcing(self, matches: Iterable[Match]) -> Self:
        latest_match_start = max((match.started for match in matches), default=None)
        if latest_match_start is None or self._has_announced_match_starting_at(latest_match_start):
            return self
        return replace(self, latest_announced_match_start=latest_match_start)

    def _has_announced_match_starting_at(self, match_start: datetime) -> bool:
        return (
            self.latest_announced_match_start is not None
            and match_start <= self.latest_announced_match_start
        )


def get_newly_finished_matches(
    data: PlayerData, match_ledger: MatchLedger | None
) -> tuple[list[Match], MatchLedger]:
    profile_id = data.profile.profile_id
    finished_matches_oldest_first = list(reversed(data.get_finished_matches_newest_first()))

    if match_ledger is None or match_ledger.profile_id != profile_id:
        return [], MatchLedger(profile_id).get_ledger_after_announcing(
            finished_matches_oldest_first
        )

    newly_finished = [
        match
        for match in finished_matches_oldest_first
        if not match_ledger.has_announced_match(match)
    ]
    return newly_finished, match_ledger.get_ledger_after_announcing(newly_finished)
