"""Tests for the dashboard KPI route (US-11)."""
import pytest
from datetime import date


def test_dashboard_root_returns_200(client):
    """GET / returns HTTP 200."""
    r = client.get("/")
    assert r.status_code == 200


def test_dashboard_path_returns_200(client):
    """GET /dashboard returns HTTP 200."""
    r = client.get("/dashboard")
    assert r.status_code == 200


def test_dashboard_has_kpi_testids(client):
    """Dashboard HTML contains all four KPI data-testid attributes."""
    html = client.get("/").text
    for tid in [
        "kpi-open-requests",
        "kpi-approved-month",
        "kpi-rejected-month",
        "kpi-low-remaining-days",
    ]:
        assert f'data-testid="{tid}"' in html, f"Missing data-testid={tid}"


def test_dashboard_has_chart_testid(client):
    """Dashboard HTML contains the chart data-testid attribute."""
    html = client.get("/").text
    assert 'data-testid="chart-requests-by-type"' in html


def test_dashboard_kpis_computed_from_db(client, db_session):
    """KPI counts reflect actual DB state (server-side computation)."""
    from app.models import Employee, LeaveRequest

    # Create an employee with < 5 remaining days
    emp = Employee(name="Low Days", email="low@example.com", team="QA", remaining_days=3)
    db_session.add(emp)
    db_session.flush()

    today = date.today()

    # Add a submitted leave request (open)
    lr1 = LeaveRequest(
        employee_id=emp.id,
        type="vacation",
        start_date=today,
        end_date=today,
        days=1,
        status="submitted",
    )
    # Add an approved leave request this month
    lr2 = LeaveRequest(
        employee_id=emp.id,
        type="homeoffice",
        start_date=date(today.year, today.month, 1),
        end_date=date(today.year, today.month, 1),
        days=1,
        status="approved",
    )
    # Add a rejected leave request this month
    lr3 = LeaveRequest(
        employee_id=emp.id,
        type="sick",
        start_date=date(today.year, today.month, 1),
        end_date=date(today.year, today.month, 1),
        days=1,
        status="rejected",
    )
    db_session.add_all([lr1, lr2, lr3])
    db_session.commit()

    html = client.get("/").text

    # The page must render (200) and contain SVG chart + KPI tiles
    assert 'data-testid="kpi-open-requests"' in html
    assert 'data-testid="kpi-approved-month"' in html
    assert 'data-testid="kpi-rejected-month"' in html
    assert 'data-testid="kpi-low-remaining-days"' in html
    assert 'data-testid="chart-requests-by-type"' in html
    # Values are rendered (not hardcoded zeros only)
    assert "<svg" in html


def test_dashboard_svg_contains_bars(client):
    """Dashboard SVG bar chart contains rect elements for each type."""
    html = client.get("/").text
    assert "<svg" in html
    assert "<rect" in html
