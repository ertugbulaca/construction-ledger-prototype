from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.seed import ensure_seed_data


SAMPLE_PDF = Path(__file__).parent / "fixtures" / "sample_statement.pdf"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_panel.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))

    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _fk_on(dbapi_connection, _):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    seed_db = TestingSessionLocal()
    try:
        ensure_seed_data(seed_db)
    finally:
        seed_db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()


def _login_admin(client: TestClient):
    res = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert res.status_code == 200, res.text
    assert settings.COOKIE_NAME in res.cookies
    return res


def test_unauthorized_endpoints_return_401(client: TestClient):
    protected_requests = [
        ("GET", "/api/auth/me"),
        ("GET", "/api/sites"),
        ("POST", "/api/sites"),
        ("GET", "/api/sites/1/apartments"),
        ("GET", "/api/sites/1/transactions"),
        ("POST", "/api/sites/1/transactions"),
        ("GET", "/api/sites/1/statements"),
        ("GET", "/api/sites/1/customers"),
        ("GET", "/api/sites/1/audit-logs"),
        ("GET", "/api/users"),
    ]
    for method, url in protected_requests:
        resp = client.request(method, url)
        assert resp.status_code == 401, f"{method} {url} should return 401, got {resp.status_code}"

    bad_login = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": "wrong-password"},
    )
    assert bad_login.status_code == 401


def test_seed_duplicate_detection_and_isolated_site_pdf_import(client: TestClient):
    _login_admin(client)

    sites_resp = client.get("/api/sites")
    assert sites_resp.status_code == 200
    sites = sites_resp.json()
    assert len(sites) == 2
    site_a = next(s for s in sites if "Şantiye A" in s["name"])
    assert site_a["summary"]["total_transactions"] == 8
    assert site_a["summary"]["total_apartments"] == 10
    assert abs(site_a["summary"]["net_balance"] - 414249.50) < 0.01

    # Uploading sample PDF to seeded Site A detects 8/8 duplicates
    pdf_bytes = SAMPLE_PDF.read_bytes()
    dup_preview = client.post(
        f"/api/sites/{site_a['id']}/statements/preview",
        files={"file": ("sample_statement.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup_preview.status_code == 200, dup_preview.text
    dup_data = dup_preview.json()
    assert dup_data["parsed_count"] == 8
    assert dup_data["duplicate_count"] == 8
    assert dup_data["new_count"] == 0

    assert client.delete(f"/api/sites/{site_a['id']}/statements/{dup_data['statement_id']}").status_code == 200

    # Create a brand new isolated site and import the synthetic PDF
    new_site_resp = client.post(
        "/api/sites",
        json={
            "name": "Örnek Şantiye C",
            "location": "İzmir",
            "manager_name": "Mehmet Usta",
            "parcel_info": "Ada 305 / Parsel 2",
            "start_date": "2026-12-01",
        },
    )
    assert new_site_resp.status_code == 201, new_site_resp.text
    new_site_id = new_site_resp.json()["id"]

    prev_resp = client.post(
        f"/api/sites/{new_site_id}/statements/preview",
        files={"file": ("sample_statement.pdf", pdf_bytes, "application/pdf")},
    )
    assert prev_resp.status_code == 200, prev_resp.text
    preview = prev_resp.json()
    assert preview["parsed_count"] == 8
    assert preview["duplicate_count"] == 0
    assert preview["new_count"] == 8

    # Still 0 transactions before explicit commit
    assert len(client.get(f"/api/sites/{new_site_id}/transactions").json()) == 0

    commit_rows = [
        {
            "row_index": row["row_index"],
            "tx_date": row["tx_date"],
            "counterparty": row["counterparty"],
            "description": row["description"],
            "raw_description": row["raw_description"],
            "category": row["category"],
            "direction": row["direction"],
            "amount": row["amount"],
            "apartment_no": row["apartment_no"],
            "dedup_hash": row["dedup_hash"],
        }
        for row in preview["rows"]
    ]
    commit_resp = client.post(
        f"/api/sites/{new_site_id}/statements/{preview['statement_id']}/commit",
        json={"rows": commit_rows},
    )
    assert commit_resp.status_code == 200, commit_resp.text
    commit_data = commit_resp.json()
    assert commit_data["imported_count"] == 8
    assert commit_data["skipped_duplicates"] == 0

    site_after = client.get(f"/api/sites/{new_site_id}").json()
    assert site_after["summary"]["total_transactions"] == 8
    assert abs(site_after["summary"]["total_in"] - 850500.00) < 0.01
    assert abs(site_after["summary"]["total_out"] - 436250.50) < 0.01
    assert abs(site_after["summary"]["net_balance"] - 414249.50) < 0.01

    dl_resp = client.get(f"/api/sites/{new_site_id}/statements/{preview['statement_id']}/download")
    assert dl_resp.status_code == 200
    assert dl_resp.content == pdf_bytes

    # Re-upload same PDF -> 8/8 duplicates blocked
    re_prev = client.post(
        f"/api/sites/{new_site_id}/statements/preview",
        files={"file": ("sample_statement.pdf", pdf_bytes, "application/pdf")},
    ).json()
    assert re_prev["duplicate_count"] == 8
    re_commit = client.post(
        f"/api/sites/{new_site_id}/statements/{re_prev['statement_id']}/commit",
        json={"rows": commit_rows},
    ).json()
    assert re_commit["imported_count"] == 0
    assert re_commit["skipped_duplicates"] == 8


def test_crud_deletions_and_rbac_permissions(client: TestClient):
    _login_admin(client)

    site = client.post("/api/sites", json={"name": "Test Silme Şantiyesi"}).json()
    sid = site["id"]

    apt = client.post(
        f"/api/sites/{sid}/apartments",
        json={"floor": "1. Kat", "no": 10, "unit_type": "2+1", "facade": "Ön", "status": "Satılık", "total_price": 2000000},
    ).json()
    assert apt["no"] == 10

    tx = client.post(
        f"/api/sites/{sid}/transactions",
        json={
            "tx_date": "09.12.2026",
            "direction": "in",
            "amount": 150000,
            "counterparty": "Ahmet Yılmaz",
            "category": "Para Transferi",
            "apartment_no": 10,
            "description": "Peşinat",
        },
    ).json()

    apts_after_pay = client.get(f"/api/sites/{sid}/apartments").json()
    assert abs(apts_after_pay[0]["paid_amount"] - 150000.0) < 0.01

    assert client.delete(f"/api/sites/{sid}/transactions/{tx['id']}").status_code == 200
    apts_after_del = client.get(f"/api/sites/{sid}/apartments").json()
    assert abs(apts_after_del[0]["paid_amount"] - 0.0) < 0.01

    assert client.delete(f"/api/sites/{sid}/apartments/{apt['id']}").status_code == 200
    assert client.delete(f"/api/sites/{sid}").status_code == 200
    assert client.get(f"/api/sites/{sid}").status_code == 404

    new_user = client.post(
        "/api/users",
        json={
            "name": "Satış Uzmanı",
            "email": "satis@buildledger.example",
            "password": "StrongPassword123",
            "role": "Satış Temsilcisi",
            "permissions": {
                "viewPrices": True,
                "addExpense": False,
                "viewBankBalance": False,
                "manageUsers": False,
                "editApartments": False,
            },
        },
    )
    assert new_user.status_code == 201
    uid = new_user.json()["id"]

    assert client.delete("/api/users/1").status_code == 400

    client.post("/api/auth/logout")
    assert client.get("/api/sites").status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": "satis@buildledger.example", "password": "StrongPassword123"},
    ).status_code == 200
    assert client.post("/api/sites", json={"name": "Yetkisiz Şantiye"}).status_code == 403
    assert client.delete(f"/api/users/{uid}").status_code == 403

    _login_admin(client)
    assert client.delete(f"/api/users/{uid}").status_code == 200
