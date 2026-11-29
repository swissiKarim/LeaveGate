"""LeaveGate FastAPI application entry point."""
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth.rbac import (
    ADMIN_TOKEN,
    RBACMiddleware,
    Role,
    UserSession,
    require_role,
)
from app.database import get_db, init_db
from app.services.leave_service import (
    BusinessRuleError,
    InvalidTransitionError,
    ValidationError,
    apply_transition,
    audit_log,
    count_workdays,
    validate_new_leave_request,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Auto-create / migrate database tables on startup."""
    init_db()
    yield


app = FastAPI(
    title="LeaveGate",
    description="Abwesenheitsverwaltung für Mitarbeitende",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(RBACMiddleware)

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class EmployeeCreate(BaseModel):
    name: str
    email: str
    team: str
    remaining_days: int = 20


class EmployeePatch(BaseModel):
    name: str | None = None
    email: str | None = None
    team: str | None = None
    remaining_days: int | None = None


class EmployeeOut(BaseModel):
    id: int
    name: str
    email: str
    team: str
    remaining_days: int

    model_config = {"from_attributes": True}


class LeaveRequestCreate(BaseModel):
    employee_id: int
    type: str
    start_date: date
    end_date: date
    reason: str | None = None
    # days is computed by the domain service; client value is ignored
    days: int | None = None


class LeaveRequestOut(BaseModel):
    id: int
    employee_id: int
    type: str
    start_date: date
    end_date: date
    days: int
    reason: str | None
    status: str

    model_config = {"from_attributes": True}


class StatusTransitionIn(BaseModel):
    status: str


# ---------------------------------------------------------------------------
# Unified error helpers
# ---------------------------------------------------------------------------

def _error_response(status_code: int, error: str, detail: str | None = None) -> JSONResponse:
    body: dict = {"error": error}
    if detail is not None:
        body["detail"] = detail
    return JSONResponse(status_code=status_code, content=body)


# ---------------------------------------------------------------------------
# Exception handlers — unified JSON for all 4xx / 5xx
# ---------------------------------------------------------------------------

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = str(exc.detail) if exc.detail else None
    # For 404 always expose detail so AC-1 / SC-1 can assert body.detail exists
    if exc.status_code == 404:
        error_msg = "Not found"
        detail = detail or "The requested resource was not found"
    elif exc.status_code == 409:
        error_msg = detail or "Conflict"
        detail = None  # already in error
    elif exc.status_code == 422:
        error_msg = detail or "Unprocessable entity"
        detail = None
    elif exc.status_code == 500:
        error_msg = "Internal server error"
        detail = None
    else:
        error_msg = detail or f"HTTP {exc.status_code}"
        detail = None
    return _error_response(exc.status_code, error_msg, detail)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    detail = "; ".join(
        f"{' -> '.join(str(loc) for loc in e['loc'])}: {e['msg']}"
        for e in errors
    )
    return _error_response(422, "Validation error", detail)


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return _error_response(500, "Internal server error", str(exc))


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", tags=["ops"])
async def health() -> dict:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Auth – placeholder admin login (no external IdP in release 1)
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    role: str


#: Placeholder credential store – replace with real IdP in future releases.
_PLACEHOLDER_CREDENTIALS: dict[str, tuple[str, str, str]] = {
    # username -> (password, token, role)
    "admin": ("admin", ADMIN_TOKEN, Role.admin),
    "user":  ("user",  "user-placeholder-token", Role.user),
}


@app.post("/api/auth/login", response_model=LoginResponse, tags=["auth"])
async def login(payload: LoginRequest) -> LoginResponse:
    """Placeholder login endpoint.

    Returns a bearer token for the given credentials.  No external IdP is
    used in release 1; credentials and tokens are static placeholders.
    """
    entry = _PLACEHOLDER_CREDENTIALS.get(payload.username)
    if entry is None or entry[0] != payload.password:
        raise HTTPException(status_code=403, detail="Invalid credentials")
    _, token, role = entry
    return LoginResponse(token=token, role=role)


# ---------------------------------------------------------------------------
# Protected admin probe endpoint (confirms admin role has full access)
# ---------------------------------------------------------------------------

@app.get("/api/admin/ping", tags=["auth"])
async def admin_ping(
    user: UserSession = Depends(require_role(Role.admin)),  # noqa: B008
) -> dict:
    """Lightweight endpoint that confirms admin access.  Returns 200 for admin
    tokens and 403 for missing/insufficient credentials."""
    return {"ok": True, "role": user.role}


# ---------------------------------------------------------------------------
# Dashboard UI
# ---------------------------------------------------------------------------

def _get_dashboard_kpis(db: Session) -> dict:
    """Compute KPI values server-side from the database."""
    from datetime import date as _date

    from app.models import Employee, LeaveRequest

    today = _date.today()
    year = today.year
    month = today.month

    # Offene Anträge: status in (submitted)
    open_requests = db.query(LeaveRequest).filter(
        LeaveRequest.status == "submitted"
    ).count()

    # Im Monat genehmigte Anträge
    approved_month = db.query(LeaveRequest).filter(
        LeaveRequest.status == "approved",
        LeaveRequest.start_date >= _date(year, month, 1),
        LeaveRequest.start_date <= today,
    ).count()

    # Im Monat abgelehnte Anträge
    rejected_month = db.query(LeaveRequest).filter(
        LeaveRequest.status == "rejected",
        LeaveRequest.start_date >= _date(year, month, 1),
        LeaveRequest.start_date <= today,
    ).count()

    # Mitarbeitende mit weniger als 5 Resturlaubstagen
    low_remaining_days = db.query(Employee).filter(
        Employee.remaining_days < 5
    ).count()

    # Anträge nach Typ für das Balkendiagramm
    types = ["vacation", "homeoffice", "sick"]
    by_type = {}
    for t in types:
        by_type[t] = db.query(LeaveRequest).filter(LeaveRequest.type == t).count()

    return {
        "open_requests": open_requests,
        "approved_month": approved_month,
        "rejected_month": rejected_month,
        "low_remaining_days": low_remaining_days,
        "by_type": by_type,
    }


@app.get("/", response_class=HTMLResponse, tags=["ui"])
@app.get("/dashboard", response_class=HTMLResponse, tags=["ui"])
def dashboard(request: Request, db: Session = Depends(get_db)):  # noqa: B008
    kpis = _get_dashboard_kpis(db)
    # Compute SVG bar heights (max 80px, min 4px when count > 0)
    max_count = max(kpis["by_type"].values(), default=1) or 1
    bar_heights = {
        t: max(4, int(80 * c / max_count)) if c > 0 else 0
        for t, c in kpis["by_type"].items()
    }
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "page": "dashboard",
            "kpis": kpis,
            "bar_heights": bar_heights,
        },
    )


# ---------------------------------------------------------------------------
# Employees UI
# ---------------------------------------------------------------------------

@app.get("/employees", response_class=HTMLResponse, tags=["ui"])
def employees_list(
    request: Request,
    q: str | None = None,
    team: str | None = None,
    sort: str | None = None,
    page: int = 1,
    db: Session = Depends(get_db),  # noqa: B008
):
    from app.models import Employee

    query = db.query(Employee)
    if q:
        like = f"%{q}%"
        query = query.filter(
            Employee.name.ilike(like) | Employee.email.ilike(like)
        )
    if team:
        query = query.filter(Employee.team == team)
    if sort:
        col = sort.lstrip("-")
        col_attr = getattr(Employee, col, None)
        if col_attr is not None:
            query = query.order_by(col_attr.desc() if sort.startswith("-") else col_attr)
    page_size = 20
    offset = (max(page, 1) - 1) * page_size
    employees = query.offset(offset).limit(page_size).all()
    # Distinct teams for filter dropdown
    all_teams = [row[0] for row in db.query(Employee.team).distinct().order_by(Employee.team).all()]
    return templates.TemplateResponse(
        request,
        "employees/list.html",
        {
            "page": "employees",
            "employees": employees,
            "q": q or "",
            "team": team or "",
            "sort": sort or "",
            "current_page": page,
            "all_teams": all_teams,
        },
    )


@app.get("/employees/new", response_class=HTMLResponse, tags=["ui"])
def employee_new_form(request: Request):
    return templates.TemplateResponse(
        request,
        "employees/new.html",
        {"page": "employees"},
    )


@app.get("/employees/{emp_id}", response_class=HTMLResponse, tags=["ui"])
def employee_detail(emp_id: int, request: Request, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee
    emp = db.get(Employee, emp_id)
    if emp is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return templates.TemplateResponse(
        request,
        "employees/detail.html",
        {"page": "employees", "emp": emp},
    )


@app.get("/employees/{emp_id}/edit", response_class=HTMLResponse, tags=["ui"])
def employee_edit_form(emp_id: int, request: Request, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee
    emp = db.get(Employee, emp_id)
    if emp is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return templates.TemplateResponse(
        request,
        "employees/edit.html",
        {"page": "employees", "emp": emp},
    )


# ---------------------------------------------------------------------------
# Employees API
# ---------------------------------------------------------------------------

@app.get("/api/employees", tags=["employees"])
def list_employees(
    q: str | None = None,
    team: str | None = None,
    sort: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),  # noqa: B008
):
    from app.models import Employee

    query = db.query(Employee)
    if q:
        like = f"%{q}%"
        query = query.filter(
            Employee.name.ilike(like) | Employee.email.ilike(like)
        )
    if team:
        query = query.filter(Employee.team == team)
    if sort:
        col = sort.lstrip("-")
        col_attr = getattr(Employee, col, None)
        if col_attr is not None:
            query = query.order_by(col_attr.desc() if sort.startswith("-") else col_attr)
    offset = (max(page, 1) - 1) * page_size
    items = query.offset(offset).limit(page_size).all()
    return {"items": [EmployeeOut.model_validate(e) for e in items]}


@app.post("/api/employees", status_code=201, response_model=EmployeeOut, tags=["employees"])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee
    emp = Employee(**payload.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    audit_log("create", "employee", emp.id, name=emp.name, email=emp.email)
    return emp


@app.get("/api/employees/{emp_id}", response_model=EmployeeOut, tags=["employees"])
def get_employee(emp_id: int, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee
    emp = db.get(Employee, emp_id)
    if emp is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp


@app.patch("/api/employees/{emp_id}", response_model=EmployeeOut, tags=["employees"])
def patch_employee(emp_id: int, payload: EmployeePatch, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee
    emp = db.get(Employee, emp_id)
    if emp is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if v is not None:
            setattr(emp, k, v)
    db.commit()
    db.refresh(emp)
    audit_log("update", "employee", emp.id, fields=list(updates.keys()))
    return emp


# ---------------------------------------------------------------------------
# Leave Requests UI
# ---------------------------------------------------------------------------

@app.get("/leave-requests", response_class=HTMLResponse, tags=["ui"])
def leave_requests_list(
    request: Request,
    q: str | None = None,
    status: str | None = None,
    type: str | None = None,
    employee_id: int | None = None,
    sort: str | None = None,
    page: int = 1,
    db: Session = Depends(get_db),  # noqa: B008
):
    from app.models import Employee, LeaveRequest

    page_size = 20
    query = db.query(LeaveRequest)
    if q:
        like = f"%{q}%"
        query = query.filter(LeaveRequest.reason.ilike(like))
    if status:
        query = query.filter(LeaveRequest.status == status)
    if type:
        query = query.filter(LeaveRequest.type == type)
    if employee_id is not None:
        query = query.filter(LeaveRequest.employee_id == employee_id)
    if sort:
        col = sort.lstrip("-")
        col_attr = getattr(LeaveRequest, col, None)
        if col_attr is not None:
            query = query.order_by(col_attr.desc() if sort.startswith("-") else col_attr)
    total = query.count()
    offset = (max(page, 1) - 1) * page_size
    leave_requests = query.offset(offset).limit(page_size).all()

    # Build employee lookup for display
    emp_ids = {lr.employee_id for lr in leave_requests}
    employees_map = {}
    if emp_ids:
        emps = db.query(Employee).filter(Employee.id.in_(emp_ids)).all()
        employees_map = {e.id: e for e in emps}

    return templates.TemplateResponse(
        request,
        "leave_requests/list.html",
        {
            "page": "leave-requests",
            "leave_requests": leave_requests,
            "employees_map": employees_map,
            "q": q or "",
            "status": status or "",
            "type": type or "",
            "employee_id": employee_id or "",
            "sort": sort or "",
            "current_page": page,
            "total": total,
            "page_size": page_size,
        },
    )


@app.get("/leave-requests/{lr_id}", response_class=HTMLResponse, tags=["ui"])
def leave_request_detail(lr_id: int, request: Request, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee, LeaveRequest

    lr = db.get(LeaveRequest, lr_id)
    if lr is None:
        raise HTTPException(status_code=404, detail="Leave request not found")
    emp = db.get(Employee, lr.employee_id)
    return templates.TemplateResponse(
        request,
        "leave_requests/detail.html",
        {"page": "leave-requests", "lr": lr, "emp": emp},
    )


# ---------------------------------------------------------------------------
# Leave Requests API
# ---------------------------------------------------------------------------

class LeaveRequestPatch(BaseModel):
    type: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    reason: str | None = None


@app.get("/api/leave-requests", tags=["leave-requests"])
def list_leave_requests(
    q: str | None = None,
    status: str | None = None,
    type: str | None = None,
    employee_id: int | None = None,
    sort: str | None = None,
    page: int = 1,
    db: Session = Depends(get_db),  # noqa: B008
):
    from app.models import LeaveRequest

    page_size = 20
    query = db.query(LeaveRequest)
    if q:
        like = f"%{q}%"
        query = query.filter(LeaveRequest.reason.ilike(like))
    if status:
        query = query.filter(LeaveRequest.status == status)
    if type:
        query = query.filter(LeaveRequest.type == type)
    if employee_id is not None:
        query = query.filter(LeaveRequest.employee_id == employee_id)
    if sort:
        col = sort.lstrip("-")
        col_attr = getattr(LeaveRequest, col, None)
        if col_attr is not None:
            query = query.order_by(col_attr.desc() if sort.startswith("-") else col_attr)
    total = query.count()
    offset = (max(page, 1) - 1) * page_size
    items = query.offset(offset).limit(page_size).all()
    return {
        "items": [LeaveRequestOut.model_validate(lr) for lr in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@app.post(
    "/api/leave-requests",
    status_code=200,
    response_model=LeaveRequestOut,
    tags=["leave-requests"],
)
def create_leave_request(payload: LeaveRequestCreate, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import Employee, LeaveRequest

    emp = db.get(Employee, payload.employee_id)
    if emp is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    # AC-2: compute workdays; return 422 for invalid ranges
    try:
        computed_days = count_workdays(payload.start_date, payload.end_date)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # AC-3 & AC-4: business rule checks
    try:
        validate_new_leave_request(
            db=db,
            employee_id=payload.employee_id,
            leave_type=payload.type,
            start=payload.start_date,
            end=payload.end_date,
            days=computed_days,
        )
    except BusinessRuleError as exc:
        return JSONResponse(status_code=409, content={"error": str(exc)})

    lr = LeaveRequest(
        employee_id=payload.employee_id,
        type=payload.type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        days=computed_days,
        reason=payload.reason,
        status="draft",
    )
    db.add(lr)
    db.commit()
    db.refresh(lr)
    audit_log("create", "leave_request", lr.id, employee_id=lr.employee_id, type=lr.type)
    return lr


@app.get(
    "/api/leave-requests/{lr_id}",
    response_model=LeaveRequestOut,
    tags=["leave-requests"],
)
def get_leave_request(lr_id: int, db: Session = Depends(get_db)):  # noqa: B008
    from app.models import LeaveRequest
    lr = db.get(LeaveRequest, lr_id)
    if lr is None:
        raise HTTPException(status_code=404, detail="Leave request not found")
    return lr


@app.patch(
    "/api/leave-requests/{lr_id}",
    response_model=LeaveRequestOut,
    tags=["leave-requests"],
)
def patch_leave_request(
    lr_id: int,
    payload: LeaveRequestPatch,
    db: Session = Depends(get_db),  # noqa: B008
):
    """Update editable fields of a draft leave request (AC-4)."""
    from app.models import LeaveRequest

    lr = db.get(LeaveRequest, lr_id)
    if lr is None:
        raise HTTPException(status_code=404, detail="Leave request not found")
    if lr.status != "draft":
        return JSONResponse(
            status_code=409,
            content={"error": f"Only draft requests may be edited (current status: '{lr.status}')."},
        )
    updates = payload.model_dump(exclude_unset=True)
    # Recompute days if dates change
    new_start = updates.get("start_date", lr.start_date)
    new_end = updates.get("end_date", lr.end_date)
    if "start_date" in updates or "end_date" in updates:
        try:
            updates["days"] = count_workdays(new_start, new_end)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    for k, v in updates.items():
        setattr(lr, k, v)
    db.commit()
    db.refresh(lr)
    audit_log("update", "leave_request", lr.id, fields=list(updates.keys()))
    return lr


@app.post(
    "/api/leave-requests/{lr_id}/status",
    response_model=LeaveRequestOut,
    tags=["leave-requests"],
)
def transition_leave_request_status(
    lr_id: int,
    payload: StatusTransitionIn,
    db: Session = Depends(get_db),  # noqa: B008
):
    """Apply a status transition to a leave request (AC-1)."""
    from app.models import LeaveRequest

    lr = db.get(LeaveRequest, lr_id)
    if lr is None:
        raise HTTPException(status_code=404, detail="Leave request not found")

    old_status = lr.status
    try:
        new_status = apply_transition(lr.status, payload.status)
    except InvalidTransitionError as exc:
        return JSONResponse(status_code=409, content={"error": str(exc)})

    lr.status = new_status
    db.commit()
    db.refresh(lr)
    audit_log("status_transition", "leave_request", lr.id, from_status=old_status, to_status=new_status)
    return lr


@app.delete(
    "/api/leave-requests/{lr_id}",
    status_code=200,
    tags=["leave-requests"],
)
def delete_leave_request(lr_id: int, db: Session = Depends(get_db)):  # noqa: B008
    """Only draft requests may be deleted (AC-5)."""
    from app.models import LeaveRequest

    lr = db.get(LeaveRequest, lr_id)
    if lr is None:
        raise HTTPException(status_code=404, detail="Leave request not found")
    if lr.status != "draft":
        return JSONResponse(
            status_code=409,
            content={"error": f"Only draft requests may be deleted (current status: '{lr.status}')."},
        )
    db.delete(lr)
    db.commit()
    audit_log("delete", "leave_request", lr_id)
    return {"deleted": True, "id": lr_id}


# ---------------------------------------------------------------------------
# Seed endpoint – ensures employee id=1 exists (used by UI scenarios)
# ---------------------------------------------------------------------------

@app.post("/api/seed/employee", tags=["demo"])
def seed_employee(db: Session = Depends(get_db)):  # noqa: B008
    """Idempotently create a default employee with id=1 for UI test scenarios."""
    from app.models import Employee

    emp = db.get(Employee, 1)
    if emp is None:
        emp = Employee(name="Test User", email="test@example.com", team="QA", remaining_days=30)
        db.add(emp)
        db.commit()
        db.refresh(emp)
    return {"id": emp.id, "name": emp.name, "remaining_days": emp.remaining_days}


# ---------------------------------------------------------------------------
# Demo endpoints used only by scenario / unit tests
# ---------------------------------------------------------------------------

@app.get("/api/demo/not-found", tags=["demo"])
async def demo_not_found():
    raise HTTPException(status_code=404, detail="Demo resource not found")


@app.post("/api/demo/conflict", tags=["demo"])
async def demo_conflict():
    raise HTTPException(status_code=409, detail="Demo conflict: resource already exists")


@app.post("/api/demo/validate", tags=["demo"])
async def demo_validate(payload: dict):
    # Triggers RequestValidationError when body is wrong type; here we
    # manually raise 422 via HTTPException so SC-2 can target /api/demo/validate-strict
    raise HTTPException(status_code=422, detail="Validation failed")
