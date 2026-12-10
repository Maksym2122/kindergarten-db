
from datetime import date

from fastapi import (
    APIRouter, Request, Depends, Form, HTTPException
)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppUser
from app.config import TOKEN_TTL_MINUTES
from app.security import (
    verify_password,
    create_access_token,
    get_current_user
)


router = APIRouter(include_in_schema=False)

templates = Jinja2Templates(directory="app/templates")


def page_user(request: Request, db: Session):
    try:
        return get_current_user(
            request=request,
            token=None,
            db=db
        )
    except HTTPException:
        return None


def get_groups(db, user=None):
    if user is not None and user.role == "вихователь":
        return db.execute(
            text("""
                SELECT g.id, g.name
                FROM groups g
                JOIN group_staff gs ON gs.group_id = g.id
                WHERE gs.staff_id = :staff_id
                ORDER BY g.id
            """),
            {"staff_id": user.staff_id}
        ).mappings().all()

    return db.execute(text("""
        SELECT id, name
        FROM groups
        ORDER BY id
    """)).mappings().all()


def last_attendance_day(db):
    return db.execute(text("""
        SELECT MAX(day) FROM attendance
    """)).scalar() or date.today()


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"user": None, "error": None}
    )


@router.post("/login")
def login_submit(
    request: Request,
    login: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(AppUser).filter(
        AppUser.login == login
    ).first()

    if not user or not verify_password(
        password, user.password_hash
    ):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "user": None,
                "error": "Невірний логін або пароль"
            },
            status_code=401
        )

    response = RedirectResponse("/", status_code=303)

    response.set_cookie(
        key="access_token",
        value=create_access_token(user),
        httponly=True,
        samesite="lax",
        max_age=TOKEN_TTL_MINUTES * 60
    )

    return response


@router.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("access_token")
    return response


@router.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    db: Session = Depends(get_db)
):
    user = page_user(request, db)

    if user is None:
        return RedirectResponse("/login", status_code=303)

    groups = db.execute(text("""
        SELECT *
        FROM v_group_occupancy
        ORDER BY id
    """)).mappings().all()

    day = last_attendance_day(db)

    stats = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (
                    WHERE status = 'присутній'
                ) AS present,
                COUNT(*) FILTER (
                    WHERE status = 'хворіє'
                ) AS sick
            FROM attendance
            WHERE day = :day
        """),
        {"day": day}
    ).mappings().one()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "active": "index",
            "groups": groups,
            "children_count": sum(
                g["children_count"] for g in groups
            ),
            "groups_count": len(groups),
            "free_places": sum(
                g["free_places"] for g in groups
            ),
            "present": stats["present"],
            "sick": stats["sick"],
            "day": day
        }
    )


@router.get("/children", response_class=HTMLResponse)
def children_page(
    request: Request,
    group_id: int = 0,
    search: str = "",
    db: Session = Depends(get_db)
):
    user = page_user(request, db)

    if user is None:
        return RedirectResponse("/login", status_code=303)

    groups = get_groups(db, user)

    sql = """
        SELECT *
        FROM v_children_full
        WHERE 1 = 1
    """

    params = {}

    if user.role == "вихователь":
        allowed_ids = {g["id"] for g in groups}

        if group_id and group_id not in allowed_ids:
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

        sql += """
            AND group_id IN (
                SELECT gs.group_id
                FROM group_staff gs
                WHERE gs.staff_id = :staff_id
            )
        """

        params["staff_id"] = user.staff_id

    if group_id:
        sql += " AND group_id = :group_id"
        params["group_id"] = group_id

    if search:
        sql += """
            AND (
                last_name ILIKE :search
                OR first_name ILIKE :search
            )
        """
        params["search"] = f"%{search}%"

    sql += " ORDER BY last_name, first_name"

    children = db.execute(
        text(sql), params
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="children.html",
        context={
            "user": user,
            "active": "children",
            "children": children,
            "groups": groups,
            "group_id": group_id,
            "search": search
        }
    )


@router.get("/attendance", response_class=HTMLResponse)
def attendance_page(
    request: Request,
    group_id: int = 0,
    day: date | None = None,
    db: Session = Depends(get_db)
):
    user = page_user(request, db)

    if user is None:
        return RedirectResponse("/login", status_code=303)

    groups = get_groups(db, user)

    allowed_ids = {g["id"] for g in groups}

    if user.role == "вихователь":
        if group_id and group_id not in allowed_ids:
            raise HTTPException(
                status_code=403,
                detail="Доступ лише до закріплених груп"
            )

    if group_id not in allowed_ids:
        group_id = groups[0]["id"] if groups else 0

    day = day or last_attendance_day(db)

    rows = db.execute(
        text("""
            SELECT
                c.id,
                c.last_name,
                c.first_name,
                a.status,
                a.note
            FROM children c
            LEFT JOIN attendance a
                ON a.child_id = c.id
                AND a.day = :day
            WHERE c.group_id = :group_id
                AND c.enrollment_date <= :day
                AND (
                    c.leave_date IS NULL
                    OR c.leave_date > :day
                )
            ORDER BY c.last_name, c.first_name
        """),
        {"group_id": group_id, "day": day}
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="attendance.html",
        context={
            "user": user,
            "active": "attendance",
            "groups": groups,
            "group_id": group_id,
            "day": day,
            "rows": rows,
            "can_edit": user.role in (
                "адміністратор", "вихователь"
            )
        }
    )


@router.get("/debts", response_class=HTMLResponse)
def debts_page(
    request: Request,
    period: date | None = None,
    db: Session = Depends(get_db)
):
    user = page_user(request, db)

    if user is None:
        return RedirectResponse("/login", status_code=303)

    if user.role not in ("адміністратор", "бухгалтер"):
        raise HTTPException(
            status_code=403,
            detail="Недостатньо прав доступу"
        )

    period = (
        period or last_attendance_day(db)
    ).replace(day=1)

    debts = db.execute(
        text("SELECT * FROM fn_debts(:period)"),
        {"period": period}
    ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="debts.html",
        context={
            "user": user,
            "active": "debts",
            "period": period,
            "debts": debts,
            "total_debt": sum(
                row["debt"] for row in debts
            )
        }
    )
