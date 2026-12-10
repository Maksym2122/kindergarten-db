
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Авторизація

class LoginRequest(BaseModel):
    login: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    login: str
    role: str
    staff_id: int | None


# Діти

class ChildCreate(BaseModel):
    last_name: str = Field(min_length=2, max_length=50)
    first_name: str = Field(min_length=2, max_length=50)
    patronymic: str | None = Field(default=None, max_length=50)
    birth_date: date
    gender: Literal["ч", "ж"]
    group_id: int | None = None
    enrollment_date: date = Field(default_factory=date.today)
    address: str | None = Field(default=None, max_length=200)

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError(
                "Некоректна дата народження"
            )

        if value <= date(2015, 1, 1):
            raise ValueError(
                "Некоректна дата народження"
            )

        return value


class ChildUpdate(BaseModel):
    last_name: str | None = Field(
        default=None, min_length=2, max_length=50
    )
    first_name: str | None = Field(
        default=None, min_length=2, max_length=50
    )
    patronymic: str | None = Field(default=None, max_length=50)
    group_id: int | None = None
    leave_date: date | None = None
    address: str | None = Field(default=None, max_length=200)


class ChildResponse(ChildCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    leave_date: date | None = None


# Батьки

class ParentCreate(BaseModel):
    last_name: str = Field(min_length=1, max_length=50)
    first_name: str = Field(min_length=1, max_length=50)
    patronymic: str | None = Field(default=None, max_length=50)
    phone: str = Field(min_length=1, max_length=20)
    email: str | None = Field(default=None, max_length=100)
    workplace: str | None = Field(default=None, max_length=150)


class ParentResponse(ParentCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ChildParentCreate(BaseModel):
    parent_id: int
    relation: str = Field(min_length=1, max_length=20)


# Групи

class GroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    age_category_id: int
    room: str
    capacity: int


class GroupOccupancyResponse(BaseModel):
    id: int
    group_name: str
    age_category: str
    room: str
    capacity: int
    children_count: int
    free_places: int


# Працівники

class StaffResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_name: str
    first_name: str
    patronymic: str | None
    position_id: int
    phone: str | None
    email: str | None
    hire_date: date
    is_active: bool


# Відвідуваність

class AttendanceCreate(BaseModel):
    child_id: int
    day: date
    status: Literal["присутній", "хворіє", "відсутній"]
    note: str | None = Field(default=None, max_length=200)


class AttendanceResponse(AttendanceCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class AttendanceSummaryResponse(BaseModel):
    child_id: int
    period: date
    present_days: int
    sick_days: int
    absent_days: int
    total_days: int


class AttendanceMark(BaseModel):
    child_id: int
    status: Literal["присутній", "хворіє", "відсутній"]
    note: str | None = Field(default=None, max_length=200)


class AttendanceBatch(BaseModel):
    day: date
    marks: list[AttendanceMark] = Field(min_length=1)


AttendanceOut = AttendanceResponse


# Оплати

class PaymentCreate(BaseModel):
    child_id: int
    period: date
    amount: Decimal = Field(
        gt=0, max_digits=10, decimal_places=2
    )
    method: str = Field(min_length=1, max_length=20)

    @field_validator("period")
    @classmethod
    def normalize_period(cls, value: date) -> date:
        return value.replace(day=1)
class PaymentResponse(PaymentCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    paid_at: datetime


class FeeResponse(BaseModel):
    child_id: int
    period: date
    amount: Decimal


class DebtResponse(BaseModel):
    child_id: int
    child_name: str
    group_name: str
    accrued: Decimal
    paid: Decimal
    debt: Decimal
