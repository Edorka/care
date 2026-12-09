from uuid import UUID

from pydantic import BaseModel, Field


class ClinicCreate(BaseModel):
    name: str = Field(max_length=120)
    brand_color: str


class ClinicUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    brand_color: str | None = None


class ClinicOut(BaseModel):
    id: UUID
    name: str
    brand_color: str


class LocalCreate(BaseModel):
    name: str = Field(max_length=120)
    telephone: str
    address: str | None = Field(default=None, max_length=200)


class LocalUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    telephone: str | None = None
    address: str | None = Field(default=None, max_length=200)


class LocalOut(BaseModel):
    id: UUID
    clinic_id: UUID
    name: str
    telephone: str
    address: str | None = None


class OwnerCreate(BaseModel):
    name: str = Field(max_length=120)
    surname: str = Field(max_length=120)
    email: str = Field(max_length=320)
    password: str


class ClinicRegister(BaseModel):
    clinic: ClinicCreate
    local: LocalCreate
    owner: OwnerCreate


class RegistrationOut(BaseModel):
    clinic_id: UUID
    local_id: UUID
    owner_id: UUID


class LoginIn(BaseModel):
    email: str = Field(max_length=320)
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
