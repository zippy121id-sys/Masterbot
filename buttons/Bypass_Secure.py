#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 BYPASS SECURE — Button module (edit IG password reset API here)
# ══════════════════════════════════════════════════════════════════════════════
import re, time
import requests

button_id = "bypass"
display_name = "Bypass Secure"
feature_key = "bypass"
handles_state_value = ["await_reset_link", "await_new_password"]

# ─── API CONFIG ───
IG_UA_RESET = ("Instagram 275.0.0.27.98 Android (33/13; 480dpi; 1080x2400; "
               "samsung; SM-G991B; o1s; exynos2100; en_US; 458229237)")
IG_APP_ID = "567067343352427"
IG_APP_ID_WEB = "936619743392459"
IG_UA_WEB = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")

RESET_URL_RE = re.compile(r"uidb36=([A-Za-z0-9\-_]+).*?token=([A-Za-z0-9\-_:]+)",
                          re.IGNORECASE)

def parse_reset_link(text):
    m = RESET_URL_RE.search(text)
    if not m: return None
    return {"uidb36": m.group(1), "token": m.group(2)}

# ══════════════════════════════════════════════════════════════════════════════
# 🔓 API FUNCTION — reset_or_bypass()
# ══════════════════════════════════════════════════════════════════════════════
def reset_or_bypass(uidb36, token, otp=None, new_password=None):
    api_headers = {"User-Agent": IG_UA_RESET,
                   "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                   "X-IG-App-ID": IG_APP_ID, "Accept-Language": "en-US"}
    mobile_data = {"uidb36": uidb36, "token": token, "source": "one_click_login_email"}
    if otp: mobile_data["verification_code"] = otp
    if new_password: mobile_data["password"] = new_password
    try:
        r = requests.post("https://i.instagram.com/api/v1/accounts/password_reset/",
                          headers=api_headers, data=mobile_data, timeout=20)
        if r.status_code == 200: return {"ok": True, "status": "success"}
    except Exception: pass

    reset_url = (f"https://www.instagram.com/accounts/password/reset/confirm/"
                 f"?uidb36={uidb36}&token={token}&s=password_reset_email")
    session = requests.Session()
    headers = {"User-Agent": IG_UA_WEB, "Accept": "text/html,*/*;q=0.8",
               "Accept-Language": "en-US,en;q=0.9"}
    try:
        session.get(reset_url, headers=headers, timeout=25)
        csrftoken = session.cookies.get("csrftoken")
    except Exception:
        return {"ok": False, "status": "net", "error": "Network Error"}
    if not csrftoken:
        return {"ok": False, "status": "no_csrf", "error": "Instagram blocked this IP."}

    api_headers = {"User-Agent": IG_UA_WEB,
                   "Content-Type": "application/x-www-form-urlencoded",
                   "X-CSRFToken": csrftoken, "X-Instagram-AJAX": "1",
                   "X-IG-App-ID": IG_APP_ID_WEB,
                   "Origin": "https://www.instagram.com", "Referer": reset_url}
    post_data = {"token": token, "uidb36": uidb36,
                 "s": "password_reset_email", "trust_device": "true"}
    if otp is not None: post_data["verification_code"] = otp
    if new_password is not None:
        post_data["enc_password"] = f"#PWD_INSTAGRAM_BROWSER:0:{int(time.time())}:{new_password}"
        post_data["password"] = new_password
    try:
        rr = session.post("https://www.instagram.com/api/v1/web/accounts/password/reset/",
                          headers=api_headers, data=post_data, timeout=25)
    except Exception as e:
        return {"ok": False, "status": "net", "error": str(e)[:80]}
    try:
        j = rr.json()
        if j.get("status") == "ok" or j.get("message") == "Password updated":
            return {"ok": True, "status": "success"}
        msg = j.get("message", "").lower()
        if "code" in msg or "verification" in msg:
            return {"ok": False, "status": "need_otp" if otp is None else "wrong_otp",
                    "error": "Invalid code"}
        if "password" in msg:
            return {"ok": False, "status": "need_password" if new_password is None else "weak_pass",
                    "error": "Password rejected"}
        if "expired" in msg: return {"ok": False, "status": "expired", "error": "Link expired"}
        if "locked" in msg: return {"ok": False, "status": "locked", "error": "Account locked"}
        return {"ok": False, "status": "fail", "error": msg}
    except ValueError:
        if rr.status_code in (200, 302): return {"ok": True, "status": "success"}
        return {"ok": False, "status": "fail", "error": "Invalid response"}

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 BUTTON HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data):
    return callback_data in ("bypass",)

def handles_state(state):
    return state in handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    st = ctx.load_states(); st[str(uid)] = "await_reset_link"; ctx.save_states(st)
    ctx.bot.edit_message_text(
        "<b>🛡 Bypass Secure</b>\nPaste reset link:",
        call.message.chat.id, call.message.message_id,
        reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    st = ctx.load_states()

    if state == "await_reset_link":
        if not msg.text: return
        parsed = parse_reset_link(msg.text)
        if not parsed:
            return ctx.bot.reply_to(msg, "❌ Invalid reset link.", reply_markup=ctx.back_kb())
        if not ctx.use_credit(uid, "bypass", 1):
            st.pop(str(uid), None); ctx.save_states(st)
            return ctx.bot.reply_to(msg, "⚠️ Bypass limit reached.",
                                    reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
        st[str(uid)] = "await_new_password"
        st[f"ctx_{uid}"] = parsed
        ctx.save_states(st)
        ctx.bot.reply_to(msg,
            "✅ <b>Reset link parsed!</b>\n\n<b>Step 2:</b> Send New Password (min 8 chars).",
            reply_markup=ctx.back_kb())
        return

    if state == "await_new_password":
        c = st.get(f"ctx_{uid}")
        if not c:
            st.pop(str(uid), None); ctx.save_states(st)
            return ctx.bot.reply_to(msg, "❌ Session expired.", reply_markup=ctx.back_kb())
        if not msg.text: return
        text = msg.text.strip()
        if text.isdigit() and len(text) == 6:
            sm = ctx.bot.send_message(msg.chat.id, "⏳ <b>Verifying Code...</b>")
            result = reset_or_bypass(c["uidb36"], c["token"], otp=text)
            if result["ok"]:
                st.pop(str(uid), None); st.pop(f"ctx_{uid}", None); ctx.save_states(st)
                try:
                    ctx.bot.edit_message_text("✅ <b>VERIFIED!</b>",
                        msg.chat.id, sm.message_id,
                        reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
                except Exception: pass
            elif result["status"] == "need_password":
                c["otp"] = text; st[f"ctx_{uid}"] = c; ctx.save_states(st)
                ctx.bot.edit_message_text("✅ <b>Code Verified!</b>\n\nSend New Password.",
                    msg.chat.id, sm.message_id, reply_markup=ctx.back_kb())
            elif result["status"] == "wrong_otp":
                ctx.bot.edit_message_text("❌ <b>Invalid Code!</b>",
                    msg.chat.id, sm.message_id, reply_markup=ctx.back_kb())
            else:
                ctx.bot.edit_message_text(f"❌ <b>Failed:</b> {result.get('error')}",
                    msg.chat.id, sm.message_id,
                    reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
            return
        if len(text) >= 8:
            if not c.get("otp"):
                return ctx.bot.reply_to(msg,
                    "⚠️ <b>OTP required!</b>\n\nSend 6-digit code first.",
                    reply_markup=ctx.back_kb())
            try: text.encode("ascii")
            except UnicodeEncodeError:
                return ctx.bot.reply_to(msg, "❌ Password must be ASCII printable.")
            try: ctx.bot.delete_message(msg.chat.id, msg.message_id)
            except Exception: pass
            sm = ctx.bot.send_message(msg.chat.id, "⏳ <b>Processing Reset...</b>")
            result = reset_or_bypass(c["uidb36"], c["token"],
                                     otp=c.get("otp"), new_password=text)
            if result["ok"]:
                st.pop(str(uid), None); st.pop(f"ctx_{uid}", None); ctx.save_states(st)
                ctx.bot.edit_message_text("✅ <b>PASSWORD RESET SUCCESSFUL!</b>",
                    msg.chat.id, sm.message_id,
                    reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
            else:
                ctx.bot.edit_message_text(f"❌ <b>FAILED:</b> {result.get('error')}",
                    msg.chat.id, sm.message_id,
                    reply_markup=ctx.main_panel_kb(ctx.is_admin(uid)))
            return
        return ctx.bot.reply_to(msg,
            "❌ <b>Invalid Input!</b> 6-digit code or ≥8-char password.")
