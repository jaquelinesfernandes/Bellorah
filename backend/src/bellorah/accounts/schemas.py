from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, Field(min_length=10, max_length=128)]


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("fuso horário desconhecido")
    return value


CompanyPhone = Annotated[str, StringConstraints(pattern=r"^\+?\d{10,15}$")]
Timezone = Annotated[str, AfterValidator(_known_timezone)]


class CompanyIn(BaseModel):
    name: Text
    phone: CompanyPhone
    address: Text
    timezone: Timezone


class Forgot(BaseModel):
    email: Email


class Reset(BaseModel):
    token: Annotated[str, Field(min_length=20, max_length=100)]
    password: Password


class Register(BaseModel):
    company_name: Text
    phone: CompanyPhone
    address: Text
    timezone: Timezone = "America/Sao_Paulo"
    email: Email
    password: Password


class Login(BaseModel):
    email: Email
    password: Annotated[str, Field(max_length=128)]


class User(BaseModel):
    id: UUID
    email: str
    role: Literal["owner", "professional"]
    professional_id: UUID | None = None


class InviteIn(BaseModel):
    email: Email


class Access(BaseModel):
    email: str | None


class Company(BaseModel):
    id: UUID
    name: str
    phone: str
    address: str
    timezone: str
