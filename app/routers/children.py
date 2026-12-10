
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Child, Parent, ChildParent, GroupStaff
from app.schemas import (
    ChildCreate,
    ChildUpdate,
    ChildResponse as ChildOut,
    ChildParentCreate
)
from app.security import get_current_user, require_roles


router = APIRouter(
    prefix="/api/children",
    tags=["Діти"]
)


def get_allowed_groups(db, user):
    rows = db.query(GroupStaff.group_id).filter(
        GroupStaff.staff_id == user.staff_id
    ).all()

    return [row[0] for row in rows]


@router.get("", response_model=list[ChildOut])
def get_children(
    group_id: int | None = Query(
        None,
        description="Ідентифікатор групи"
    ),
    search: str | None = Query(
        None,
        description="Пошук за прізвищем, ім'ям або по батькові"
    ),
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    query = db.query(Child).filter(
        Child.leave_date.is_(None)
    )

    if user.role == "вихователь":
        allowed_groups = get_allowed_groups(db, user)

        if group_id is not None and group_id not in allowed_groups:
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

        query = query.filter(
            Child.group_id.in_(allowed_groups)
        )

    if group_id is not None:
        query = query.filter(Child.group_id == group_id)

    if search:
        pattern = f"%{search}%"

        query = query.filter(
            or_(
                Child.last_name.ilike(pattern),
                Child.first_name.ilike(pattern),
                Child.patronymic.ilike(pattern)
            )
        )

    return query.order_by(
        Child.last_name,
        Child.first_name
    ).all()


@router.get("/{id}", response_model=ChildOut)
def get_child(
    id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    child = db.get(Child, id)

    if child is None:
        raise HTTPException(
            status_code=404,
            detail="Дитину не знайдено"
        )

    if user.role == "вихователь":
        allowed_groups = get_allowed_groups(db, user)

        if child.group_id not in allowed_groups:
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

    return child


@router.post(
    "",
    response_model=ChildOut,
    status_code=201,
    dependencies=[Depends(require_roles("адміністратор"))]
)
def create_child(
    data: ChildCreate,
    db: Session = Depends(get_db)
):
    child = Child(**data.model_dump())
    db.add(child)
    db.commit()  # тригер children_check_group перевіряє місткість і вік
    db.refresh(child)

    return child


@router.patch(
    "/{id}",
    response_model=ChildOut,
    dependencies=[Depends(require_roles("адміністратор"))]
)
def update_child(
    id: int,
    data: ChildUpdate,
    db: Session = Depends(get_db)
):
    child = db.get(Child, id)

    if child is None:
        raise HTTPException(
            status_code=404,
            detail="Дитину не знайдено"
        )

    for field, value in data.model_dump(
        exclude_unset=True
    ).items():
        setattr(child, field, value)

    db.commit()
    db.refresh(child)

    return child


@router.post(
    "/{id}/parents",
    status_code=201,
    dependencies=[Depends(require_roles("адміністратор"))]
)
def add_child_parent(
    id: int,
    data: ChildParentCreate,
    db: Session = Depends(get_db)
):
    child = db.get(Child, id)
    parent = db.get(Parent, data.parent_id)

    if child is None:
        raise HTTPException(
            status_code=404,
            detail="Дитину не знайдено"
        )

    if parent is None:
        raise HTTPException(
            status_code=404,
            detail="Батьків не знайдено"
        )

    link = ChildParent(
        child_id=id,
        parent_id=data.parent_id,
        relation=data.relation
    )

    db.add(link)
    db.commit()

    return {
        "child_id": id,
        "parent_id": data.parent_id,
        "relation": data.relation
    }
