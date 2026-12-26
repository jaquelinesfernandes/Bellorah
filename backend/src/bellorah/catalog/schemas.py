from datetime import time
from itertools import pairwise
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, model_validator

from bellorah.accounts.schemas import Text


class ServiceIn(BaseModel):
    name: Text
    duration_minutes: Annotated[int, Field(ge=5, le=720)]
    price_cents: Annotated[int, Field(ge=0, le=10_000_000)]
    active: bool = True


class Service(ServiceIn):
    id: UUID


class ProfessionalIn(BaseModel):
    name: Text
    active: bool = True


class Professional(ProfessionalIn):
    id: UUID
    service_ids: list[UUID] = []


class Shift(BaseModel):
    weekday: Annotated[int, Field(ge=0, le=6, description="0 é segunda-feira")]
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def check_order(self) -> "Shift":
        if self.start_time.tzinfo or self.end_time.tzinfo:
            raise ValueError("a jornada usa o horário local, sem fuso")
        if self.end_time <= self.start_time:
            raise ValueError("o fim deve ser depois do início")
        return self


def _no_overlap(shifts: list[Shift]) -> list[Shift]:
    ordered = sorted(shifts, key=lambda s: (s.weekday, s.start_time))
    for first, second in pairwise(ordered):
        if first.weekday == second.weekday and second.start_time <= first.end_time:
            raise ValueError("turnos do mesmo dia não podem se sobrepor nem se encostar")
    return ordered


Shifts = Annotated[list[Shift], Field(max_length=50), AfterValidator(_no_overlap)]


class TimeOffIn(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def check_order(self) -> "TimeOffIn":
        if self.ends_at <= self.starts_at:
            raise ValueError("o fim deve ser depois do início")
        return self


class TimeOff(TimeOffIn):
    id: UUID
