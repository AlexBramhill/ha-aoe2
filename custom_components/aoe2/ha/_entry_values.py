from typing import Self

from homeassistant.config_entries import ConfigEntry

from custom_components.aoe2.api import ClientName
from custom_components.aoe2.const import (
    DEFAULT_CLIENT,
    MIN_IN_MATCH_UPDATE_MINUTES,
    MIN_UPDATE_MINUTES,
)
from custom_components.aoe2.ha._stored_model import StoredModel


class EntryData(StoredModel):
    profile_id: int
    client: ClientName = DEFAULT_CLIENT

    @classmethod
    def from_entry(cls, entry: ConfigEntry) -> Self:
        return cls.model_validate(entry.data)


class EntryOptions(StoredModel):
    update_minutes: int = MIN_UPDATE_MINUTES
    in_match_update_minutes: int = MIN_IN_MATCH_UPDATE_MINUTES

    @classmethod
    def from_entry(cls, entry: ConfigEntry) -> Self:
        return cls.model_validate(entry.options)
