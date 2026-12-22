from datetime import datetime, timedelta, timezone

from app.models import AuthOTP
from app.security import hash_otp
from tests.conftest import auth_header, signup


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert "platforms_by_category" in body
    assert body["platforms_by_category"]["medicine"] == ["pharmeasy", "1mg", "apollo", "amazon", "google"]
    assert body["platforms_by_category"]["dress"] == ["myntra", "ajio", "amazon", "flipkart", "google"]
    assert body["platforms_by_category"]["grocery"] == ["zepto", "blinkit", "swiggy", "amazon", "flipkart", "google"]


def test_signup_login_me_profile(client):
    token, user = signup(client)
    assert user["email"] == "alice@example.com"
    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["name"] == "Alice"
    assert me.json()["theme_preference"] == "aurora"
    assert me.json()["default_location"] == "Chennai, India"

    patched = client.patch("/api/auth/profile", headers=auth_header(token), json={
        "name": "Alice R", "theme_preference": "midnight", "default_location": "Bengaluru, India",
    })
    assert patched.status_code == 200
    assert patched.json()["name"] == "Alice R"
    assert patched.json()["theme_preference"] == "midnight"

    login = client.post("/api/auth/login", json={"email": "Alice@Example.com", "password": "Password123"})
    assert login.status_code == 200
    assert login.json()["access_token"]

    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    assert bad.status_code == 401

    dup = client.post("/api/auth/signup", json={"email": "alice@example.com", "password": "Password123"})
    assert dup.status_code == 409


def test_protected_routes_require_auth(client):
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/shortlist").status_code == 401
    assert client.post("/api/analyze", json={"query": "laptop", "delivery_location": "Chennai",
                                             "skip_clarification": True}).status_code == 401


def test_change_password(client):
    token, _ = signup(client)
    bad = client.post("/api/auth/password/change", headers=auth_header(token), json={
        "current_password": "nope-nope", "new_password": "NewPassword1",
    })
    assert bad.status_code == 400
    short = client.post("/api/auth/password/change", headers=auth_header(token), json={
        "current_password": "Password123", "new_password": "short",
    })
    assert short.status_code == 422
    ok = client.post("/api/auth/password/change", headers=auth_header(token), json={
        "current_password": "Password123", "new_password": "NewPassword1",
    })
    assert ok.status_code == 200
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "NewPassword1"}).status_code == 200


def test_forgot_reset_password_otp_flows(client, db):
    signup(client)
    forgot = client.post("/api/auth/password/forgot", json={"email": "alice@example.com"})
    assert forgot.status_code == 200
    code = forgot.json()["dev_otp"]
    assert code and len(code) == 6

    wrong = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": "000000", "new_password": "ResetPass1",
    })
    assert wrong.status_code == 400

    ok = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": code, "new_password": "ResetPass1",
    })
    assert ok.status_code == 200
    reused = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": code, "new_password": "ResetPass2",
    })
    assert reused.status_code == 400
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "ResetPass1"}).status_code == 200


def test_reset_otp_expired_and_lockout(client, db):
    signup(client)
    forgot = client.post("/api/auth/password/forgot", json={"email": "alice@example.com"})
    code = forgot.json()["dev_otp"]

    row = db.query(AuthOTP).filter(AuthOTP.purpose == "password_reset").order_by(AuthOTP.id.desc()).first()
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    expired = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": code, "new_password": "ResetPass1",
    })
    assert expired.status_code == 400
    assert "expired" in expired.json()["detail"].lower()

    forgot = client.post("/api/auth/password/forgot", json={"email": "alice@example.com"})
    for i in range(5):
        res = client.post("/api/auth/password/reset", json={
            "email": "alice@example.com", "code": "111111", "new_password": "ResetPass1",
        })
        assert res.status_code in (400, 429)
    locked = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": forgot.json()["dev_otp"], "new_password": "ResetPass1",
    })
    assert locked.status_code == 429


def test_recovery_email_and_gmail_2fa(client):
    token, _ = signup(client)
    headers = auth_header(token)
    enable_too_soon = client.post("/api/auth/2fa/enable", headers=headers)
    assert enable_too_soon.status_code == 400

    start = client.post("/api/auth/recovery-email/start", headers=headers, json={"recovery_email": "alice.recover@gmail.com"})
    assert start.status_code == 200
    code = start.json()["dev_otp"]
    bad = client.post("/api/auth/recovery-email/verify", headers=headers, json={"code": "000000"})
    assert bad.status_code == 400
    verify = client.post("/api/auth/recovery-email/verify", headers=headers, json={"code": code})
    assert verify.status_code == 200

    enabled = client.post("/api/auth/2fa/enable", headers=headers)
    assert enabled.status_code == 200
    status = client.get("/api/auth/security", headers=headers).json()
    assert status["two_factor_enabled"] is True
    assert status["recovery_email_verified"] is True
    assert "smtp_configured" in status

    login = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Password123"})
    assert login.status_code == 200
    body = login.json()
    assert body["requires_2fa"] is True
    assert body["challenge_token"]
    assert "access_token" not in body
    otp = body["dev_otp"]

    resend_fast = client.post("/api/auth/login/resend-2fa", json={"challenge_token": body["challenge_token"]})
    assert resend_fast.status_code == 429

    bad_otp = client.post("/api/auth/login/verify-2fa", json={"challenge_token": body["challenge_token"], "code": "000000"})
    assert bad_otp.status_code == 400
    verified = client.post("/api/auth/login/verify-2fa", json={"challenge_token": body["challenge_token"], "code": otp})
    assert verified.status_code == 200
    token2 = verified.json()["access_token"]

    disabled = client.post("/api/auth/2fa/disable", headers=auth_header(token2), json={"current_password": "Password123"})
    assert disabled.status_code == 200
    login2 = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Password123"})
    assert login2.json().get("access_token")


def test_smtp_missing_returns_503_when_otp_not_exposed(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_dev_expose_otp", False)
    monkeypatch.setattr(settings, "smtp_host", "")
    monkeypatch.setattr(settings, "smtp_user", "")
    monkeypatch.setattr(settings, "smtp_password", "")
    signup(client)
    res = client.post("/api/auth/password/forgot", json={"email": "alice@example.com"})
    assert res.status_code == 503
    assert "SMTP" in res.json()["detail"] or "Email" in res.json()["detail"]


def test_mocked_gmail_smtp(client, monkeypatch):
    from app.config import settings
    sent = []

    def fake_send(to_email, subject, body, code, purpose):
        sent.append({"to": to_email, "subject": subject, "code": code, "purpose": purpose})

    monkeypatch.setattr(settings, "auth_dev_expose_otp", False)
    monkeypatch.setattr(settings, "smtp_host", "smtp.gmail.com")
    monkeypatch.setattr(settings, "smtp_user", "noreply@reviewlens.app")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    monkeypatch.setattr("app.emailer.send_impl", fake_send)

    signup(client)
    res = client.post("/api/auth/password/forgot", json={"email": "alice@example.com"})
    assert res.status_code == 200
    assert "dev_otp" not in res.json()
    assert sent and sent[0]["purpose"] == "password_reset"
    assert sent[0]["to"] == "alice@example.com"
    reset = client.post("/api/auth/password/reset", json={
        "email": "alice@example.com", "code": sent[0]["code"], "new_password": "MockReset1",
    })
    assert reset.status_code == 200


def test_history_and_shortlist_are_per_user(client):
    token_a, _ = signup(client, "a@example.com", "Password123", "Ann")
    token_b, _ = signup(client, "b@example.com", "Password123", "Ben")
    ha, hb = auth_header(token_a), auth_header(token_b)

    analyzed = client.post("/api/analyze", headers=ha, json={
        "query": "samsung galaxy phone 128gb", "delivery_location": "Chennai", "skip_clarification": True,
    })
    assert analyzed.status_code == 200, analyzed.text
    run_id = analyzed.json()["run_id"]
    assert analyzed.json()["status"] == "complete"

    hist_a = client.get("/api/history", headers=ha).json()
    hist_b = client.get("/api/history", headers=hb).json()
    assert any(r["id"] == run_id for r in hist_a)
    assert hist_b == []

    assert client.get(f"/api/history/{run_id}", headers=hb).status_code == 404
    assert client.get(f"/api/export/{run_id}", headers=hb).status_code == 404
    assert client.delete(f"/api/history/{run_id}", headers=hb).status_code == 404
    detail = client.get(f"/api/history/{run_id}", headers=ha)
    assert detail.status_code == 200
    export = client.get(f"/api/export/{run_id}", headers=ha)
    assert export.status_code == 200
    assert "text/csv" in export.headers.get("content-type", "")

    listing = analyzed.json()["listings"][0]
    created = client.post("/api/shortlist", headers=ha, json={
        "title": listing["title"], "platform": listing["platform"], "price": listing["price"],
        "rating": listing["rating"], "reviews_count": listing["review_count"], "url": listing["url"],
        "category": listing["category"], "source": listing["source"], "notes": "watch price",
    })
    assert created.status_code == 200
    item_id = created.json()["id"]
    assert client.get("/api/shortlist", headers=hb).json() == []
    assert client.patch(f"/api/shortlist/{item_id}", headers=hb, json={"notes": "hack"}).status_code == 404
    assert client.delete(f"/api/shortlist/{item_id}", headers=hb).status_code == 404
    patched = client.patch(f"/api/shortlist/{item_id}", headers=ha, json={"target_price": 19999, "notes": "sale"})
    assert patched.status_code == 200
    assert patched.json()["notes"] == "sale"
    assert client.delete(f"/api/history/{run_id}", headers=ha).status_code == 200
    assert client.get("/api/history", headers=ha).json() == []


def test_seed_demo_user(client, db, monkeypatch):
    from app.config import settings
    from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed_if_needed

    seed_if_needed(db)
    login = client.post("/api/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert login.status_code == 200
    token = login.json()["access_token"]
    hist = client.get("/api/history", headers=auth_header(token)).json()
    short = client.get("/api/shortlist", headers=auth_header(token)).json()
    assert len(hist) >= 2
    assert len(short) >= 3
    me = client.get("/api/auth/me", headers=auth_header(token)).json()
    assert me["two_factor_enabled"] is False
