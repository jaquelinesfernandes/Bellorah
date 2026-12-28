from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, StringConstraints

from bellorah.accounts.schemas import Text
from bellorah.phone import local_phone, normalize_phone

Phone = Annotated[str, StringConstraints(pattern=r"^\+\d{10,15}$"), AfterValidator(normalize_phone)]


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


class Waiting(BaseModel):
    customer_name: str
    customer_phone: str
    service_id: UUID
    professional_id: UUID | None
    date_from: date
    date_to: date


class Recovered(BaseModel):
    filled: int
    recovered_cents: int


class Erase(BaseModel):
    phone: Annotated[str, StringConstraints(max_length=25), AfterValidator(local_phone)]


class Erased(BaseModel):
    found: bool
    cancelled: int


class Summary(BaseModel):
    booked: int
    done: int
    no_show: int
    cancelled: int
    done_cents: int
    booked_cents: int
    occupancy: float | None
    filled: int
    recovered_cents: int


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
    deposit: Literal["pending", "paid", "expired"] | None = None
    confirmed: bool = False
