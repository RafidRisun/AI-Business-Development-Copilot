from typing import Annotated, Self
from urllib.parse import urlsplit
from uuid import UUID

import idna
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)


Label = Annotated[
    str, StringConstraints(min_length=1, max_length=100, pattern=r"^[^\x00-\x1F]+$")
]
Labels = Annotated[list[Label], Field(max_length=20)]


class Profile(Contract):
    regions: Labels = []
    industries: Labels = []
    service: Label | None = None
    buyer_role: Label | None = None
    use_cases: Labels = []
    required_domains: Labels = []
    required_technologies: Labels = []

    @model_validator(mode="after")
    def distinct(self) -> Self:
        for values in (
            self.regions,
            self.industries,
            self.use_cases,
            self.required_domains,
            self.required_technologies,
        ):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate label")
        return self


class Target(Profile):
    id: UUID
    version: int
    rubric: str
    weights: list[int]


class Website(Contract):
    website: str = Field(min_length=1, max_length=2048)

    @field_validator("website")
    @classmethod
    def canonical(cls, value: str) -> str:
        if "\\" in value or any(c.isspace() or ord(c) < 32 for c in value):
            raise ValueError("Invalid website")
        url = urlsplit(value if "://" in value else "https://" + value)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or url.port == 0
            or url.netloc.endswith(":")
        ):
            raise ValueError("Invalid website")
        host = (
            idna.encode(url.hostname, uts46=True, std3_rules=True)
            .decode()
            .removesuffix(".")
            .removeprefix("www.")
        )
        if "." not in host or host.rsplit(".", 1)[1].isdigit():
            raise ValueError("Expected a company domain")
        return host
