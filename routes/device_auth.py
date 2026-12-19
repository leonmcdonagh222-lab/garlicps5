"""Save Garage device sign-in and public API compatibility for Josiah Saves."""

import secrets
import time

from quart import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from auth import (
    _is_rate_limited,
    _real_client_ip,
    _record_attempt,
    check_password,
)
from models import get_db

device_auth_bp = Blueprint("device_auth", __name__)

CODE_TTL = 600
POLL_INTERVAL = 3
USER_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_device_code_attempts = {}


def _client_error(message, status):
    return jsonify({"error": message}), status


def _new_user_code():
    chars = "".join(secrets.choice(USER_CODE_ALPHABET) for _ in range(8))
    return chars[:4] + "-" + chars[4:]


def _normalize_user_code(value):
    return "".join(c for c in str(value or "").upper() if c.isalnum())


def _rate_limited_device_code(ip):
    now = time.time()
    attempts = _device_code_attempts.get(ip, [])
    attempts = [t for t in attempts if now - t < 3600]
    _device_code_attempts[ip] = attempts
    return len(attempts) >= 60


async def _code_row(code):
    normalized = _normalize_user_code(code)
    formatted = (
        normalized[:4] + "-" + normalized[4:] if len(normalized) == 8 else normalized
    )
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM device_codes WHERE user_code IN (?, ?)",
            (code, formatted),
        )
        return await cursor.fetchone()
    finally:
        await db.close()


@device_auth_bp.route("/api/v1/device/code", methods=["POST"])
async def device_code():
    ip = _real_client_ip()
    if _rate_limited_device_code(ip):
        return jsonify({"error": "rate_limited"}), 429, {"Retry-After": "60"}
    _device_code_attempts.setdefault(ip, []).append(time.time())

    data = await request.get_json(silent=True)
    if not isinstance(data, dict):
        data = dict(await request.form)
    name = str(data.get("name") or "Save Garage")[:64]
    name = "".join(c for c in name if c.isprintable()).strip() or "Save Garage"

    now = int(time.time())
    device_code_value = secrets.token_urlsafe(32)
    user_code = _new_user_code()
    installation_id = "sg-" + secrets.token_hex(12)
    verification_uri = url_for("device_auth.device_page", _external=True)

    db = await get_db()
    try:
        await db.execute(
            "UPDATE device_codes SET status = 'expired' "
            "WHERE status = 'pending' AND expires_at <= ?",
            (now,),
        )
        for _ in range(8):
            try:
                await db.execute(
                    "INSERT INTO device_codes "
                    "(device_code, user_code, name, status, installation_id, expires_at) "
                    "VALUES (?, ?, ?, 'pending', ?, ?)",
                    (
                        device_code_value,
                        user_code,
                        name,
                        installation_id,
                        now + CODE_TTL,
                    ),
                )
                break
            except Exception:
                user_code = _new_user_code()
        else:
            return _client_error("could not create code", 500)
        await db.commit()
    finally:
        await db.close()

    return jsonify(
        {
            "device_code": device_code_value,
            "user_code": user_code,
            "verification_uri": verification_uri,
            "verification_uri_complete": verification_uri + "?code=" + user_code,
            "expires_in": CODE_TTL,
            "interval": POLL_INTERVAL,
        }
    )


@device_auth_bp.route("/api/v1/device/token", methods=["POST"])
async def device_token():
    data = await request.get_json(silent=True)
    if not isinstance(data, dict):
        data = dict(await request.form)
    device_code_value = str(data.get("device_code") or "")
    if not device_code_value:
        return _client_error("invalid_grant", 400)

    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM device_codes WHERE device_code = ?",
            (device_code_value,),
        )
        row = await cursor.fetchone()
        if not row:
            return _client_error("invalid_grant", 400)

        if row["status"] == "authorized":
            cursor = await db.execute(
                "SELECT username FROM users WHERE id = ?", (row["user_id"],)
            )
            user = await cursor.fetchone()
            return jsonify(
                {
                    "status": "authorized",
                    "worker_key": row["worker_key"],
                    "installation_id": row["installation_id"],
                    "username": user["username"] if user else "",
                    "supporter": False,
                    "supporter_until": None,
                }
            )

        if row["status"] == "denied":
            return _client_error("access_denied", 403)

        if row["status"] == "pending" and row["expires_at"] <= int(time.time()):
            await db.execute(
                "UPDATE device_codes SET status = 'expired' WHERE id = ?",
                (row["id"],),
            )
            await db.commit()
            row = None
            return _client_error("expired_token", 410)

        if row["status"] != "pending":
            return _client_error("expired_token", 410)
        return _client_error("authorization_pending", 202)
    finally:
        await db.close()


@device_auth_bp.route("/device", methods=["GET", "POST"])
async def device_page():
    code = request.args.get("code", "").strip()
    if request.method == "POST":
        form = await request.form
        action = form.get("action", "")
        entered = [v.strip() for v in form.getlist("code") if v and v.strip()] if hasattr(form, "getlist") else []
        code = (entered[0] if entered else form.get("code", code)).strip()
        normalized = _normalize_user_code(code)

        if action == "login":
            username = form.get("username", "").strip()
            password = form.get("password", "")
            ip = _real_client_ip()
            if _is_rate_limited(ip):
                await flash("Too many login attempts. Please try again later.", "error")
            else:
                db = await get_db()
                try:
                    cursor = await db.execute(
                        "SELECT id, password_hash, is_admin, banned FROM users "
                        "WHERE username = ?",
                        (username,),
                    )
                    row = await cursor.fetchone()
                finally:
                    await db.close()
                if row and check_password(password, row["password_hash"]) and not row["banned"]:
                    session["user_id"] = row["id"]
                    session["username"] = username
                    session["is_admin"] = bool(row["is_admin"])
                    row = None
                    db = await get_db()
                    try:
                        await db.execute(
                            "UPDATE device_codes SET status = 'pending' "
                            "WHERE status = 'expired' AND expires_at > ?",
                            (int(time.time()),),
                        )
                        await db.commit()
                    except Exception:
                        pass
                    finally:
                        await db.close()
                else:
                    _record_attempt(ip)
                    await flash("Invalid username or password.", "error")
                    return await render_template(
                        "device.html", code=code, state="login", code_row=None
                    )
            if not normalized:
                return await render_template(
                    "device.html", code=code, state="login", code_row=None
                )

        if not session.get("user_id"):
            return await render_template(
                "device.html", code=code, state="login", code_row=None
            )

        if not normalized:
            await flash("Enter the code shown in Save Garage.", "error")
            return await render_template(
                "device.html", code=code, state="approve", code_row=None
            )

        row = await _code_row(normalized)
        if not row:
            await flash("That code is not valid. Check the code in Save Garage and try again.", "error")
            return await render_template(
                "device.html", code=code, state="approve", code_row=None
            )

        if row["status"] == "pending" and row["expires_at"] <= int(time.time()):
            db = await get_db()
            try:
                await db.execute(
                    "UPDATE device_codes SET status = 'expired' WHERE id = ?",
                    (row["id"],),
                )
                await db.commit()
            finally:
                await db.close()
            await flash("That code has expired. Start sign-in again in Save Garage.", "error")
            return await render_template(
                "device.html", code=code, state="approve", code_row=None
            )

        if row["status"] != "pending":
            await flash("That code was already used. Start sign-in again in Save Garage.", "error")
            return await render_template(
                "device.html", code=code, state="approve", code_row=None
            )

        if action == "deny":
            db = await get_db()
            try:
                await db.execute(
                    "UPDATE device_codes SET status = 'denied', user_id = ?, approved_at = CURRENT_TIMESTAMP "
                    "WHERE id = ? AND status = 'pending'",
                    (session["user_id"], row["id"]),
                )
                await db.commit()
            finally:
                await db.close()
            await flash("Sign-in request denied.", "success")
            return await render_template(
                "device.html", code="", state="denied", code_row=None
            )

        if action == "approve":
            worker_key = secrets.token_urlsafe(32)
            key_name = ("Save Garage: " + (row["name"] or "Save Garage"))[:64]
            db = await get_db()
            try:
                cursor = await db.execute(
                    "UPDATE device_codes SET status = 'authorized', user_id = ?, worker_key = ?, "
                    "approved_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'pending'",
                    (session["user_id"], worker_key, row["id"]),
                )
                if cursor.rowcount == 0:
                    await db.rollback()
                    await flash("That code was already used. Start sign-in again in Save Garage.", "error")
                    return await render_template(
                        "device.html", code=code, state="approve", code_row=None
                    )
                await db.execute(
                    "INSERT INTO worker_keys "
                    "(user_id, key, name, is_active, api_enabled, ppr_derive_enabled) "
                    "VALUES (?, ?, ?, 1, 1, 1)",
                    (session["user_id"], worker_key, key_name),
                )
                await db.commit()
            finally:
                await db.close()
            return await render_template(
                "device.html", code="", state="success", code_row=None
            )

        return await render_template(
            "device.html", code=row["user_code"], state="approve", code_row=row
        )

    # GET
    normalized = _normalize_user_code(code)
    if session.get("user_id") and normalized:
        row = await _code_row(normalized)
        if row:
            if row["status"] == "pending" and row["expires_at"] <= int(time.time()):
                return await render_template(
                    "device.html",
                    code=row["user_code"],
                    state="approve",
                    code_row=None,
                    expired=True,
                )
            if row["status"] == "pending":
                return await render_template(
                    "device.html",
                    code=row["user_code"],
                    state="approve",
                    code_row=row,
                )
            return await render_template(
                "device.html", code="", state="used", code_row=None
            )
    if code:
        row = await _code_row(normalized)
        if row and row["status"] == "pending":
            if not session.get("user_id"):
                return await render_template(
                    "device.html",
                    code=row["user_code"],
                    state="login",
                    code_row=row,
                )
            return await render_template(
                "device.html",
                code=row["user_code"],
                state="approve",
                code_row=row,
            )
    return await render_template(
        "device.html",
        code=code,
        state="approve" if session.get("user_id") else "login",
        code_row=None,
    )
