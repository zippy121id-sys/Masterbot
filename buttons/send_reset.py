#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 SEND RESET — Button module (edit IG email API here)
# ══════════════════════════════════════════════════════════════════════════════
import os, re, time, uuid, base64, secrets, datetime
import requests

# ══════════════════════════════════════════════════════════════════════════════
# ⚙️ BUTTON METADATA
# ══════════════════════════════════════════════════════════════════════════════
button_id = "check"
display_name = "Send Reset"
feature_key = "check"
handles_state_value = "await_email"

# ─── API CONFIG (edit here to change API) ───
IG_UA_ANDROID = ("Instagram 370.1.0.43.96 Android (34/14; 450dpi; 1080x2207; "
                 "samsung; SM-A235F; a23; qcom; en_IN; 704872281)")
IG_APP_ID = "567067343352427"
IG_API_URL = "https://i.instagram.com/api/v1/bloks/async_action/com.bloks.www.caa.ar.search.async/"
IG_BLOKS_VERSION = "5e47baf35c5a270b44c8906c8b99063564b30ef69779f3dee0b828bee2e4ef5b"

EMAIL_RE = re.compile(
    r"^(?=.{1,254}$)(?=.{1,64}@)[A-Za-z0-9._%+\-]+"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$")

def valid_email(e): return bool(EMAIL_RE.match(e.strip()))

# ══════════════════════════════════════════════════════════════════════════════
# 🔍 API FUNCTION — check_email_ig(email)
# ══════════════════════════════════════════════════════════════════════════════
def check_email_ig(email):
    dev_id, fam_id = str(uuid.uuid4()), str(uuid.uuid4())
    android, qe_id = "android-" + secrets.token_hex(8), str(uuid.uuid4())
    ts = str(int(time.time()))
    tz_off = datetime.datetime.now().astimezone().utcoffset()
    tz = str(int(tz_off.total_seconds())) if tz_off else "0"

    params = ('{"client_input_params":{"aac":"{\\"aac_init_timestamp\\":' + ts +
              ',\\"aacjid\\":\\"' + str(uuid.uuid4()) + '\\",\\"aaccs\\":\\"' +
              secrets.token_urlsafe(32) + '\\"}","search_query":"' + email +
              '","ig_android_qe_device_id":"' + qe_id +
              '","search_screen_type":"email_or_username","accounts_list":[],'
              '"fetched_email_list":[]},"server_params":{"event_request_id":"' +
              str(uuid.uuid4()) + '","device_id":"' + android +
              '","login_surface":"login_home","waterfall_id":"' +
              str(uuid.uuid4()) + '","family_device_id":"' + fam_id +
              '","qe_device_id":"' + qe_id + '"}}')

    data = {
        "params": params,
        "bk_client_context": '{"bloks_version":"' + IG_BLOKS_VERSION + '","styles_id":"instagram"}',
        "bloks_versioning_id": IG_BLOKS_VERSION,
    }
    headers = {
        "User-Agent": IG_UA_ANDROID,
        "accept-language": "en-IN, en-US",
        "x-bloks-version-id": IG_BLOKS_VERSION,
        "x-fb-friendly-name": "IgApi: bloks/async_action/com.bloks.www.caa.ar.search.async/",
        "x-ig-android-id": android,
        "x-ig-app-id": IG_APP_ID,
        "x-ig-app-locale": "en_IN",
        "x-ig-client-endpoint": "com.bloks.www.caa.ar.search",
        "x-ig-device-id": dev_id,
        "x-ig-family-device-id": fam_id,
        "x-ig-timezone-offset": tz,
        "x-mid": base64.urlsafe_b64encode(secrets.token_bytes(18)).decode().rstrip("="),
        "x-pigeon-rawclienttime": ts,
        "x-pigeon-session-id": f"UFS-{uuid.uuid4()}-0",
    }
    try:
        t0 = time.time()
        r = requests.post(IG_API_URL, data=data, headers=headers, timeout=25)
        ms = int((time.time() - t0) * 1000)
        if r.status_code == 429:
            return {"ok": False, "status": "rate", "ms": ms, "error": "Rate limited"}
        if r.status_code != 200:
            return {"ok": False, "status": "http", "ms": ms, "error": f"HTTP {r.status_code}"}
        if email.lower() in r.text.lower():
            return {"ok": True, "status": "registered", "ms": ms, "error": None}
        return {"ok": True, "status": "notfound", "ms": ms, "error": None}
    except requests.RequestException as e:
        return {"ok": False, "status": "req", "ms": 0, "error": str(e)[:80]}

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 BUTTON HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data):
    """Return True if this button handles the given callback_data."""
    return callback_data in ("check",)

def handles_state(state):
    """Return True if this module handles the given state."""
    return state == handles_state_value

def handle_button(call, ctx):
    """Called when button is clicked."""
    uid = call.from_user.id
    st = ctx.load_states(); st[str(uid)] = handles_state_value; ctx.save_states(st)
    ctx.bot.edit_message_text(
        "✉️ <b>Send Reset</b>\n\nSend me an email address.",
        call.message.chat.id, call.message.message_id,
        reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    """Called when user sends text/document in this state."""
    uid = msg.from_user.id
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    if not msg.text:
        return ctx.bot.reply_to(msg, "❌ Send an email address.",
                                reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
    if not valid_email(msg.text):
        return ctx.bot.reply_to(msg, "❌ Invalid email format.",
                                reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
    if not ctx.use_credit(uid, "check", 1):
        return ctx.bot.reply_to(msg, "⚠️ Check limit reached.",
                                reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
    ctx.bot.reply_to(msg, f"🔎 Checking <code>{msg.text}</code> …")
    res = check_email_ig(msg.text)
    if not res["ok"]:
        return ctx.bot.send_message(msg.chat.id,
            f"⚠️ <b>ERROR</b>\n\n📧 <code>{msg.text}</code>\n⚠️ {res['error'] or res['status']}",
            reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
    if res["status"] == "registered":
        ctx.bot.send_message(msg.chat.id,
            f"✅ <b>REGISTERED</b>\n\n📧 <code>{msg.text}</code>\n⏱ {res['ms']}ms",
            reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
    else:
        ctx.bot.send_message(msg.chat.id,
            f"❌ <b>NOT FOUND</b>\n\n📧 <code>{msg.text}</code>\n⏱ {res['ms']}ms",
            reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
