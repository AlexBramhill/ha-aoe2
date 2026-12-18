import asyncio
from collections.abc import Callable
from dataclasses import asdict
from datetime import timedelta
from typing import final, override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.update_coordinator import TimestampDataUpdateCoordinator, UpdateFailed

from custom_components.aoe2.api import AoeClient, AoeClientError, AoeClientRetryableError
from custom_components.aoe2.const import (
    DOMAIN,
    EVENT_MATCH_FINISHED,
    LOGGER,
)
from custom_components.aoe2.ha._entry_values import EntryData, EntryOptions
from custom_components.aoe2.ha._match_tracker import MatchTracker
from custom_components.aoe2.logic import RECENT_MATCH_COUNT, MatchFinishedEvent, UpdateIntervals
from custom_components.aoe2.models import Match, PlayerData

type MatchFinishedListener = Callable[[MatchFinishedEvent], None]


@final
class Aoe2Coordinator(TimestampDataUpdateCoordinator[PlayerData]):
    config_entry: ConfigEntry[Aoe2Coordinator]

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry[Aoe2Coordinator], client: AoeClient
    ) -> None:
        self._update_intervals = get_update_intervals(entry)
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=self._update_intervals.usual,
        )
        self._client = client
        self._profile_id = EntryData.from_entry(entry).profile_id
        self._match_tracker = MatchTracker(hass, entry.entry_id)
        self._matches_to_announce: list[Match] = []
        self._match_finished_listeners: list[MatchFinishedListener] = []

    @property
    def profile_id(self) -> int:
        return self._profile_id

    @property
    def client(self) -> AoeClient:
        return self._client

    @callback
    def async_add_match_finished_listener(self, listener: MatchFinishedListener) -> CALLBACK_TYPE:
        self._match_finished_listeners.append(listener)

        @callback
        def remove_listener() -> None:
            self._match_finished_listeners.remove(listener)

        return remove_listener

    @override
    async def _async_setup(self) -> None:
        await self._match_tracker.async_load()

    @override
    async def _async_update_data(self) -> PlayerData:
        latest_player_data = await self._fetch_player_data()
        newly_finished_matches = (
            await self._match_tracker.async_record_newly_finished_matches_as_announced(
                latest_player_data
            )
        )
        self._matches_to_announce.extend(newly_finished_matches)
        self.update_interval = self._update_intervals.get_interval_for(latest_player_data)
        return latest_player_data

    @callback
    @override
    def async_update_listeners(self) -> None:
        """Announce after entities update, so automations see the new ratings."""
        super().async_update_listeners()
        self._announce_newly_finished_matches()

    @callback
    def _announce_newly_finished_matches(self) -> None:
        for match in self._matches_to_announce:
            event = MatchFinishedEvent.from_match(match, self.data.get_own_player_in(match))
            for listener in self._match_finished_listeners:
                listener(event)
            self.hass.bus.async_fire(EVENT_MATCH_FINISHED, asdict(event))
        self._matches_to_announce = []

    async def _fetch_player_data(self) -> PlayerData:
        try:
            profile, matches = await asyncio.gather(
                self._client.get_profile(self._profile_id),
                self._client.get_recent_matches(self._profile_id, RECENT_MATCH_COUNT),
            )
        except AoeClientRetryableError as error:
            raise UpdateFailed(str(error), retry_after=error.retry_after) from error
        except AoeClientError as error:
            raise UpdateFailed(str(error)) from error
        return PlayerData(profile=profile, unsorted_matches=matches)


def get_update_intervals(entry: ConfigEntry) -> UpdateIntervals:
    options = EntryOptions.from_entry(entry)
    return UpdateIntervals(
        usual=timedelta(minutes=options.update_minutes),
        in_match=timedelta(minutes=options.in_match_update_minutes),
    )
