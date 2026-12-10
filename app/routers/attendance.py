
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Attendance, Child, GroupStaff
from app.schemas import (
    AttendanceBatch,
    AttendanceOut,
    AttendanceSummaryResponse
)
from app.security import get_current_user, require_roles


router = APIRouter(
    prefix="/api/attendance",
    tags=["Відвідуваність"]
)


@router.get("", response_model=list[AttendanceOut])
def get_attendance(
    day: date,
    group_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    query = db.query(Attendance).join(
        Child, Attendance.child_id == Child.id
    ).filter(Attendance.day == day)

    if group_id is not None:
        query = query.filter(Child.group_id == group_id)

    return query.order_by(
        Child.last_name,
        Child.first_name
    ).all()


@router.post(
    "",
    response_model=list[AttendanceOut],
    dependencies=[
        Depends(require_roles("адміністратор", "вихователь"))
    ]
)
def mark_attendance(
    batch: AttendanceBatch,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    child_ids = [m.child_id for m in batch.marks]

    if len(child_ids) != len(set(child_ids)):
        raise HTTPException(
            status_code=422,
            detail="Дублювання відміток"
        )

    if user.role == "вихователь":
        allowed = db.query(Child.id).join(
            GroupStaff,
            Child.group_id == GroupStaff.group_id
        ).filter(
            GroupStaff.staff_id == user.staff_id,
            Child.id.in_(child_ids)
        ).all()

        allowed_ids = {row[0] for row in allowed}

        if not set(child_ids).issubset(allowed_ids):
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

    rows = [
        {
            "child_id": m.child_id,
            "day": batch.day,
            "status": m.status,
            "note": m.note
        }
        for m in batch.marks
    ]

    stmt = insert(Attendance).values(rows)

    stmt = stmt.on_conflict_do_update(
        index_elements=["child_id", "day"],
        set_={
            "status": stmt.excluded.status,
            "note": stmt.excluded.note
        },
    ).returning(Attendance)

    result = db.scalars(stmt).all()
    db.commit()

    return result


@router.get(
    "/summary",
    response_model=list[AttendanceSummaryResponse]
)
def get_attendance_summary(
    period: date,
    child_id: int | None = None,
    group_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    period = period.replace(day=1)

    sql = """
        SELECT v.*
        FROM v_monthly_attendance v
        JOIN children c ON c.id = v.child_id
        WHERE v.period = :period
    """

    params = {"period": period}

    if child_id is not None:
        sql += " AND v.child_id = :child_id"
        params["child_id"] = child_id

    if group_id is not None:
        sql += " AND c.group_id = :group_id"
        params["group_id"] = group_id

    sql += " ORDER BY v.child_id"

    return db.execute(
        text(sql), params
    ).mappings().all()
