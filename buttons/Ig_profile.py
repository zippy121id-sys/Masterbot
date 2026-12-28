#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 IG PROFILE — Button module (edit IG API here)
# ══════════════════════════════════════════════════════════════════════════════
import re, requests

button_id = "igprofile"
display_name = "IG Profile"
feature_key = "igprofile"
handles_state_value = "ig_profile"

# ─── API CONFIG ───
IG_API_URL = "https://api.chocodata.com/api/v1/instagram/profile"
IG_API_KEY = "cd_live_jQv7YNm8GqhijMS0q-lfIgP6G0J8xqBX"

def clean(v, d="—"):
    if v is None: return d
    s = str(v).strip()
    return s if s else d

def fetch_ig_profile(username):
    try:
        r = requests.get(IG_API_URL, params={"api_key": IG_API_KEY, "username": username}, timeout=60)
        if r.status_code != 200: return None
        d = r.json()
        return d if d and d.get("username") else None
    except Exception: return None

def fmt_profile(username, p):
    if not p: return f"📸 <b>INSTAGRAM</b>\n  ⚠️ <i>@{username} not found</i>"
    u = clean(p.get("username", username)); name = clean(p.get("full_name"))
    bio = clean(p.get("biography")); posts = clean(p.get("posts_count"), "0")
    foll = clean(p.get("follower_count"), "0"); fwing = clean(p.get("following_count"), "0")
    ver = "Yes" if p.get("is_verified") else "No"
    priv = "Yes" if p.get("is_private") else "No"
    bio_short = bio[:50] + "…" if len(bio) > 50 else bio
    return (f"📸 <b>INSTAGRAM</b>\n\n👤 <b>@{u}</b>   🏷️ <b>{name}</b>\n"
            f"🔗 instagram.com/{u}\n💬 {bio_short}\n\n"
            f"🖼️ <b>Posts</b> {posts}   👥 <b>Followers</b> {foll}   "
            f"➡️ <b>Following</b> {fwing}\n\n"
            f"✅ <b>Verified</b> {ver}   🔒 <b>Private</b> {priv}")

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data): return callback_data == "igprofile"
def handles_state(state): return state == handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    st = ctx.load_states(); st[str(uid)] = handles_state_value; ctx.save_states(st)
    ctx.bot.edit_message_text("📸 <b>IG Profile</b>\nSend username:",
        call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    if not msg.text:
        return ctx.bot.reply_to(msg, "❌ Send text username.", reply_markup=ctx.back_kb())
    uname = msg.text.lstrip("@").strip()
    if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", uname):
        return ctx.bot.reply_to(msg, "❌ Invalid username.", reply_markup=ctx.back_kb())
    if not ctx.use_credit(uid, "igprofile", 1):
        return ctx.bot.reply_to(msg, "⚠️ Limit reached.", reply_markup=ctx.back_kb())
    m = ctx.bot.reply_to(msg, f"⏳ Fetching @{uname} ...")
    p = fetch_ig_profile(uname)
    try:
        ctx.bot.edit_message_text(fmt_profile(uname, p), msg.chat.id, m.message_id,
                                  reply_markup=ctx.back_kb())
    except Exception:
        ctx.bot.send_message(msg.chat.id, fmt_profile(uname, p), reply_markup=ctx.back_kb())
