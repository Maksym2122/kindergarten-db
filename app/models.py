
from sqlalchemy import (
    Column, Integer, SmallInteger, BigInteger,
    String, Date, DateTime, Boolean, Numeric,
    ForeignKey, CHAR, func
)
from sqlalchemy.orm import relationship

from app.database import Base


class AgeCategory(Base):
    __tablename__ = "age_categories"

    id = Column(SmallInteger, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    min_age = Column(SmallInteger, nullable=False)
    max_age = Column(SmallInteger, nullable=False)


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    age_category_id = Column(
        SmallInteger, ForeignKey("age_categories.id"),
        nullable=False
    )
    room = Column(String(10), nullable=False)
    capacity = Column(SmallInteger, nullable=False)

    age_category = relationship("AgeCategory")
    children = relationship("Child", back_populates="group")


class Position(Base):
    __tablename__ = "positions"

    id = Column(SmallInteger, primary_key=True)
    title = Column(String(80), nullable=False, unique=True)
    base_salary = Column(Numeric(10, 2), nullable=False)


class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True)
    last_name = Column(String(50), nullable=False)
    first_name = Column(String(50), nullable=False)
    patronymic = Column(String(50))
    position_id = Column(
        SmallInteger, ForeignKey("positions.id"),
        nullable=False
    )
    phone = Column(String(20))
    email = Column(String(100))
    hire_date = Column(Date, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    position = relationship("Position")


class GroupStaff(Base):
    __tablename__ = "group_staff"

    group_id = Column(
        Integer, ForeignKey("groups.id", ondelete="CASCADE"),
        primary_key=True
    )
    staff_id = Column(
        Integer, ForeignKey("staff.id", ondelete="CASCADE"),
        primary_key=True
    )
    role = Column(String(30), nullable=False)

    group = relationship("Group")
    staff = relationship("Staff")


class Child(Base):
    __tablename__ = "children"

    id = Column(Integer, primary_key=True)
    last_name = Column(String(50), nullable=False)
    first_name = Column(String(50), nullable=False)
    patronymic = Column(String(50))
    birth_date = Column(Date, nullable=False)
    gender = Column(CHAR(1), nullable=False)
    group_id = Column(
        Integer, ForeignKey("groups.id", ondelete="SET NULL")
    )
    enrollment_date = Column(
        Date, nullable=False, server_default=func.current_date()
    )
    leave_date = Column(Date)
    address = Column(String(200))

    group = relationship("Group", back_populates="children")
    parents = relationship("ChildParent", back_populates="child")


class Parent(Base):
    __tablename__ = "parents"

    id = Column(Integer, primary_key=True)
    last_name = Column(String(50), nullable=False)
    first_name = Column(String(50), nullable=False)
    patronymic = Column(String(50))
    phone = Column(String(20), nullable=False, unique=True)
    email = Column(String(100))
    workplace = Column(String(150))


class ChildParent(Base):
    __tablename__ = "child_parent"

    child_id = Column(
        Integer, ForeignKey("children.id", ondelete="CASCADE"),
        primary_key=True
    )
    parent_id = Column(
        Integer, ForeignKey("parents.id", ondelete="CASCADE"),
        primary_key=True
    )
    relation = Column(String(20), nullable=False)

    child = relationship("Child", back_populates="parents")
    parent = relationship("Parent")


class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(BigInteger, primary_key=True)
    child_id = Column(
        Integer, ForeignKey("children.id", ondelete="CASCADE"),
        nullable=False
    )
    day = Column(Date, nullable=False)
    status = Column(String(12), nullable=False)
    note = Column(String(200))

    child = relationship("Child")


class MealRate(Base):
    __tablename__ = "meal_rates"

    id = Column(Integer, primary_key=True)
    age_category_id = Column(
        SmallInteger, ForeignKey("age_categories.id"),
        nullable=False
    )
    daily_rate = Column(Numeric(8, 2), nullable=False)
    valid_from = Column(Date, nullable=False)

    age_category = relationship("AgeCategory")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    child_id = Column(
        Integer, ForeignKey("children.id", ondelete="CASCADE"),
        nullable=False
    )
    period = Column(Date, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    paid_at = Column(
        DateTime, nullable=False, server_default=func.now()
    )
    method = Column(String(20), nullable=False)

    child = relationship("Child")


class AppUser(Base):
    __tablename__ = "app_users"

    id = Column(Integer, primary_key=True)
    login = Column(String(50), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)
    staff_id = Column(
        Integer, ForeignKey("staff.id", ondelete="SET NULL")
    )
    created_at = Column(
        DateTime, nullable=False, server_default=func.now()
    )

    staff = relationship("Staff")
