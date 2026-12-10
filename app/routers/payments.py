
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Child, Payment, GroupStaff
from app.schemas import (
    PaymentCreate,
    PaymentResponse,
    FeeResponse,
    DebtResponse
)
from app.security import get_current_user, require_roles


router = APIRouter(
    prefix="/api/payments",
    tags=["Оплати"]
)


@router.get(
    "/fee/{child_id}",
    response_model=FeeResponse
)
def get_monthly_fee(
    child_id: int,
    period: date,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    child = db.get(Child, child_id)

    if child is None:
        raise HTTPException(
            status_code=404,
            detail="Дитину не знайдено"
        )

    if user.role == "вихователь":
        allowed = db.query(GroupStaff).filter(
            GroupStaff.staff_id == user.staff_id,
            GroupStaff.group_id == child.group_id
        ).first()

        if allowed is None:
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

    period = period.replace(day=1)

    amount = db.execute(
        text("""
            SELECT fn_monthly_fee(:child_id, :period)
        """),
        {
            "child_id": child_id,
            "period": period
        }
    ).scalar_one()

    return {
        "child_id": child_id,
        "period": period,
        "amount": amount
    }


@router.get(
    "/debts",
    response_model=list[DebtResponse]
)
def get_debts(
    period: date,
    db: Session = Depends(get_db),
    user=Depends(
        require_roles("адміністратор", "бухгалтер")
    )
):
    period = period.replace(day=1)

    result = db.execute(
        text("""
            SELECT *
            FROM fn_debts(:period)
        """),
        {"period": period}
    )

    return result.mappings().all()


@router.get(
    "",
    response_model=list[PaymentResponse]
)
def get_payments(
    child_id: int | None = None,
    period: date | None = None,
    db: Session = Depends(get_db),
    user=Depends(
        require_roles("адміністратор", "бухгалтер")
    )
):
    query = db.query(Payment)

    if child_id is not None:
        query = query.filter(
            Payment.child_id == child_id
        )

    if period is not None:
        query = query.filter(
            Payment.period == period.replace(day=1)
        )

    return query.order_by(
        Payment.paid_at.desc(),
        Payment.id.desc()
    ).all()


@router.post(
    "",
    response_model=PaymentResponse,
    status_code=201,
    dependencies=[
        Depends(require_roles("адміністратор", "бухгалтер"))
    ]
)
def create_payment(
    data: PaymentCreate,
    db: Session = Depends(get_db)
):
    child = db.get(Child, data.child_id)

    if child is None:
        raise HTTPException(
            status_code=404,
            detail="Дитину не знайдено"
        )

    payment = Payment(**data.model_dump())

    db.add(payment)
    db.commit()
    db.refresh(payment)

    return payment
