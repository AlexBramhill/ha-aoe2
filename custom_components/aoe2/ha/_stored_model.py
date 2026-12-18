from typing import ClassVar

from homeassistant.util.json import JsonObjectType
from pydantic import BaseModel, ConfigDict


class StoredModel(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    def to_mapping(self) -> JsonObjectType:
        return self.model_dump(mode="json")
