#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 HI2 CHECKER — Button module (edit hi2.in API here)
# ══════════════════════════════════════════════════════════════════════════════
import re, requests

button_id = "hi2"
display_name = "hi2 Checker"
feature_key = "hi2"
handles_state_value = ["hi2_single", "hi2_bulk"]

# ─── API CONFIG ───
ALLOWED_DOMAINS = {"hi2.in", "telegmail.com"}
HI2_RECAPTCHA_KEY = "6LfEUPkgAAAAAKTgbMoewQkWBEQhO2VPL4QviKct"
HI2_RECAPTCHA_CO = "aHR0cHM6Ly9oaTIuaW46NDQz"
HI2_RECAPTCHA_V = "XrIDux0s7SoNe6_IHkjGC92W"
HI2_API_URL = "https://hi2.in/api/custom"
BULK_LIMIT = 1000

EMAIL_RE = re.compile(
    r"^(?=.{1,254}$)(?=.{1,64}@)[A-Za-z0-9._%+\-]+"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$")
def valid_email(e): return bool(EMAIL_RE.match(e.strip()))

def solve_recaptcha():
    try:
        anchor_url = (f"https://www.google.com/recaptcha/api2/anchor?ar=1"
                      f"&k={HI2_RECAPTCHA_KEY}&co={HI2_RECAPTCHA_CO}&hl=en"
                      f"&v={HI2_RECAPTCHA_V}&size=invisible")
        params = anchor_url.split('?', 1)[1]
        r = requests.get(f'https://www.google.com/recaptcha/enterprise/anchor?{params}', timeout=20)
        if 'recaptcha-token" value="' not in r.text: return None
        token = r.text.split('recaptcha-token" value="', 1)[1].split('"', 1)[0]
        payload = (f"v={HI2_RECAPTCHA_V}&reason=q&c={token}"
                   f"&k={HI2_RECAPTCHA_KEY}&co={HI2_RECAPTCHA_CO}&hl=en&size=invisible")
        headers = {"User-Agent": "Mozilla/5.0",
                   "Referer": f"https://www.google.com/recaptcha/enterprise/anchor?{params}",
                   "Content-Type": "application/x-www-form-urlencoded"}
        resp = requests.post('https://www.google.com/recaptcha/enterprise/reload',
                             data=payload, headers=headers, timeout=20)
        if 'resp","' not in resp.text: return None
        return resp.text.split('resp","', 1)[1].split('"', 1)[0]
    except Exception: return None

def check_hi2(email):
    if '@' not in email: return "BAD_EMAIL"
    prefix, domain = email.split("@", 1)
    domain = domain.lower().strip()
    if domain not in ALLOWED_DOMAINS: return "BAD_DOMAIN"
    solve = solve_recaptcha()
    if not solve: return "ERROR"
    try:
        r = requests.post(HI2_API_URL,
                          data={'domain': domain, 'prefix': prefix, 'recaptcha': solve},
                          headers={'User-Agent': "Mozilla/5.0",
                                   'Accept': "application/json, text/plain, */*",
                                   'authorization': "Basic bnVsbA=="},
                          timeout=20)
        body = (r.text or "").lower()
        if any(s in body for s in ("already taken","already exist","not available","duplicate")):
            return "TAKEN"
        if any(s in body for s in ("captcha","recaptcha","rate limit","too many","blocked")):
            return "ERROR"
        return "AVAILABLE"
    except Exception: return "ERROR"

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 BUTTON HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data):
    return callback_data in ("hi2", "hi2_single", "hi2_bulk")

def handles_state(state):
    return state in handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    data = call.data
    if data == "hi2":
        kb = ctx.types.InlineKeyboardMarkup(row_width=2)
        kb.add(ctx.types.InlineKeyboardButton("🔎 Single", callback_data="hi2_single"),
               ctx.types.InlineKeyboardButton("📦 Bulk", callback_data="hi2_bulk"))
        kb.add(ctx.types.InlineKeyboardButton("⬅️ Back", callback_data="home"))
        ctx.bot.edit_message_text("🌐 <b>HI2 CHECKER</b>\n\nSingle or Bulk?",
            call.message.chat.id, call.message.message_id, reply_markup=kb)
    elif data == "hi2_single":
        st = ctx.load_states(); st[str(uid)] = "hi2_single"; ctx.save_states(st)
        ctx.bot.edit_message_text("🔎 <b>SINGLE</b>\nSend email:",
            call.message.chat.id, call.message.message_id,
            reply_markup=ctx.back_kb("hi2"))
    elif data == "hi2_bulk":
        st = ctx.load_states(); st[str(uid)] = "hi2_bulk"; ctx.save_states(st)
        ctx.bot.edit_message_text(f"📦 <b>BULK</b> (max {BULK_LIMIT})",
            call.message.chat.id, call.message.message_id,
            reply_markup=ctx.back_kb("hi2"))

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    if not msg.text: return

    if state == "hi2_single":
        if not valid_email(msg.text):
            return ctx.bot.reply_to(msg, "❌ Invalid email.", reply_markup=ctx.back_kb("hi2"))
        if not ctx.use_credit(uid, "hi2", 1):
            return ctx.bot.reply_to(msg, "⚠️ hi2 limit reached.", reply_markup=ctx.back_kb("hi2"))
        m = ctx.bot.reply_to(msg, f"⏳ Checking <code>{msg.text}</code> ...")
        result = check_hi2(msg.text)
        s = ctx.load_stats()
        if result == "AVAILABLE": s["avail"] = s.get("avail",0)+1
        elif result == "TAKEN": s["taken"] = s.get("taken",0)+1
        else: s["err"] = s.get("err",0)+1
        ctx.save_stats(s)
        emo = {"AVAILABLE":"🟢 <b>AVAILABLE</b>","TAKEN":"🔴 <b>TAKEN</b>",
               "ERROR":"⚠️ <b>ERROR</b>","BAD_DOMAIN":"🚫 <b>BAD DOMAIN</b>",
               "BAD_EMAIL":"❌ <b>BAD EMAIL</b>"}
        out = f"<code>{msg.text}</code>  {emo.get(result,'⚠️')}"
        try:
            ctx.bot.edit_message_text(out, msg.chat.id, m.message_id, reply_markup=ctx.back_kb("hi2"))
        except Exception:
            ctx.bot.send_message(msg.chat.id, out, reply_markup=ctx.back_kb("hi2"))
        return

    if state == "hi2_bulk":
        emails, seen = [], set()
        for line in msg.text.splitlines():
            for e in re.split(r"[\s,;]+", line.strip().lower()):
                if not e or e in seen or not valid_email(e): continue
                seen.add(e); emails.append(e)
        if not emails:
            return ctx.bot.reply_to(msg, "❌ No valid emails.", reply_markup=ctx.back_kb("hi2"))
        emails = emails[:BULK_LIMIT]
        total = len(emails)
        for _ in range(total):
            if not ctx.use_credit(uid, "hi2", 1):
                return ctx.bot.reply_to(msg, f"⚠️ Bulk limit reached.",
                                        reply_markup=ctx.back_kb("hi2"))
        m = ctx.bot.reply_to(msg, f"📦 Checking <b>{total}</b> emails ...")
        lines = []
        s = ctx.load_stats()
        for i, email in enumerate(emails, 1):
            r = check_hi2(email)
            if r == "AVAILABLE":
                lines.append(f"<code>{email}</code>  🟢 <b>AVAILABLE</b>")
                s["avail"] = s.get("avail",0)+1
            elif r == "TAKEN":
                lines.append(f"<code>{email}</code>  🔴 <b>TAKEN</b>")
                s["taken"] = s.get("taken",0)+1
            else:
                lines.append(f"<code>{email}</code>  ⚠️ <b>{r}</b>")
                s["err"] = s.get("err",0)+1
            if i % 5 == 0 or i == total:
                try:
                    ctx.bot.edit_message_text(
                        f"📦 <b>BULK</b> {i}/{total}\n━━━━━━━━━━━━\n\n" + "\n".join(lines),
                        msg.chat.id, m.message_id)
                except Exception: pass
        ctx.save_stats(s)
        avail = sum(1 for l in lines if "🟢" in l)
        taken = sum(1 for l in lines if "🔴" in l)
        final = ("📦 <b>BULK RESULT</b>\n━━━━━━━━━━━━\n\n" + "\n".join(lines) +
                 f"\n\n🟢 <b>{avail}</b>   🔴 <b>{taken}</b>   ⚠️ <b>{total-avail-taken}</b>")
        try:
            ctx.bot.edit_message_text(final, msg.chat.id, m.message_id, reply_markup=ctx.back_kb("hi2"))
        except Exception:
            ctx.bot.send_message(msg.chat.id, final, reply_markup=ctx.back_kb("hi2"))
