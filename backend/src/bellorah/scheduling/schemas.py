from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, StringConstraints

from bellorah.accounts.schemas import Text

Phone = Annotated[str, StringConstraints(pattern=r"^\+\d{10,15}$")]


class Book(BaseModel):
    service_id: UUID
    professional_id: UUID
    starts_at: AwareDatetime
    customer_name: Text
    customer_phone: Phone


class Reschedule(BaseModel):
    professional_id: UUID
    starts_at: AwareDatetime


class SetStatus(BaseModel):
    status: Literal["done", "no_show"]


class Appointment(BaseModel):
    id: UUID
    professional_id: UUID
    service_id: UUID
    customer_name: str
    customer_phone: str
    starts_at: datetime
    ends_at: datetime
    price_cents: int
    status: Literal["booked", "done", "no_show", "cancelled"]
