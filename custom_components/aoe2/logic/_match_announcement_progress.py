from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self

from custom_components.aoe2.models import Match, PlayerData

RECENT_MATCH_COUNT = 5


@dataclass(frozen=True, slots=True)
class MatchAnnouncementProgress:
    profile_id: int
    latest_announced_match_start: datetime | None = None

    def has_announced_match(self, match: Match) -> bool:
        return (
            self.latest_announced_match_start is not None
            and match.started <= self.latest_announced_match_start
        )

    def get_progress_with_matches_marked_announced(self, matches: Iterable[Match]) -> Self:
        latest_match = max(matches, key=lambda match: match.started, default=None)
        if latest_match is None or self.has_announced_match(latest_match):
            return self
        return replace(self, latest_announced_match_start=latest_match.started)


def get_newly_finished_matches(
    data: PlayerData, progress: MatchAnnouncementProgress | None
) -> tuple[list[Match], MatchAnnouncementProgress]:
    profile_id = data.profile.profile_id
    finished_matches_oldest_first = list(reversed(data.get_finished_matches_newest_first()))

    if progress is None or progress.profile_id != profile_id:
        new_player_progress = MatchAnnouncementProgress(profile_id)
        return [], new_player_progress.get_progress_with_matches_marked_announced(
            finished_matches_oldest_first
        )

    newly_finished = [
        match for match in finished_matches_oldest_first if not progress.has_announced_match(match)
    ]
    return newly_finished, progress.get_progress_with_matches_marked_announced(newly_finished)
