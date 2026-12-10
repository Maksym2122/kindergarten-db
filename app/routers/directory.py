
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Group, AgeCategory, Parent,
    Staff, Position, MealRate
)
from app.schemas import (
    GroupResponse,
    GroupOccupancyResponse,
    ParentCreate,
    ParentResponse,
    StaffResponse
)
from app.security import get_current_user, require_roles


router = APIRouter(prefix="/api")


# Групи

@router.get(
    "/groups",
    response_model=list[GroupResponse],
    tags=["Групи"]
)
def get_groups(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return db.query(Group).order_by(Group.id).all()


@router.get(
    "/groups/occupancy",
    response_model=list[GroupOccupancyResponse],
    tags=["Групи"]
)
def get_group_occupancy(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    result = db.execute(text("""
        SELECT *
        FROM v_group_occupancy
        ORDER BY id
    """))

    return result.mappings().all()


# Батьки

@router.get(
    "/parents",
    response_model=list[ParentResponse],
    tags=["Батьки"]
)
def get_parents(
    db: Session = Depends(get_db),
    user=Depends(require_roles("адміністратор"))
):
    return db.query(Parent).order_by(
        Parent.last_name,
        Parent.first_name
    ).all()


@router.post(
    "/parents",
    response_model=ParentResponse,
    status_code=201,
    tags=["Батьки"],
    dependencies=[Depends(require_roles("адміністратор"))]
)
def create_parent(
    data: ParentCreate,
    db: Session = Depends(get_db)
):
    parent = Parent(**data.model_dump())

    db.add(parent)
    db.commit()
    db.refresh(parent)

    return parent


# Працівники

@router.get(
    "/staff",
    response_model=list[StaffResponse],
    tags=["Працівники"]
)
def get_staff(
    db: Session = Depends(get_db),
    user=Depends(
        require_roles("адміністратор", "бухгалтер")
    )
):
    return db.query(Staff).order_by(
        Staff.last_name,
        Staff.first_name
    ).all()


# Довідники

@router.get(
    "/age-categories",
    tags=["Довідники"]
)
def get_age_categories(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return db.query(AgeCategory).order_by(
        AgeCategory.id
    ).all()


@router.get(
    "/positions",
    tags=["Довідники"]
)
def get_positions(
    db: Session = Depends(get_db),
    user=Depends(
        require_roles("адміністратор", "бухгалтер")
    )
):
    return db.query(Position).order_by(
        Position.id
    ).all()


@router.get(
    "/meal-rates",
    tags=["Довідники"]
)
def get_meal_rates(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return db.query(MealRate).order_by(
        MealRate.age_category_id,
        MealRate.valid_from
    ).all()
