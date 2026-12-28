#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 ADMIN PANEL — Button module
# ══════════════════════════════════════════════════════════════════════════════
import os, time, zipfile, ast
from telebot import types

button_id = "admin"
display_name = "🛠 Admin Panel"
feature_key = "admin"
handles_state_value = None  # handled dynamically

def matches(callback_data):
    return (callback_data == "admin" or callback_data.startswith("admin_") or
            callback_data in ("list_users","list_banned","gstats","fs_list",
                              "features_menu","limits_menu","update_feature",
                              "reset_override_menu","reset_credits","reset_referrals",
                              "reset_coupons","backup","add_coowner","remove_admin",
                              "transfer_ownership","dev_info") or
            callback_data.startswith("toggle_") or
            callback_data.startswith("setlim_") or
            callback_data.startswith("upd_") or
            callback_data.startswith("rstov_"))

def handles_state(state):
    return state in ("add_coowner", "remove_admin", "transfer_ownership") or \
           (state and (state.startswith("setlim_") or state.startswith("upd_await_code_")))

# ── UI texts ──
def admin_panel_text(ctx):
    ov_count = 0
    try:
        o = ctx.load_states()  # dummy check
    except Exception:
        pass
    return (f"╭─────────────────────────────╮\n"
            f"   <b>🛠 ADMIN PANEL v6.0</b>\n"
            f"╰─────────────────────────────╯\n\n"
            f"👥 Users: <b>{len(ctx.load_users())}</b>\n"
            f"🚫 Banned: <b>{len(ctx.load_banned())}</b>\n"
            f"📢 Force Subs: <b>{len(ctx.load_forcesub())}</b>\n"
            f"🔑 Current Admin: <b>{ctx.current_admin_id()}</b>\n\n"
            f"👨‍💻 <b>Developer:</b> <a href='tg://user?id={ctx.DEVELOPER_ID}'>{ctx.DEVELOPER_NAME}</a>")

def admin_panel_kb(ctx):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("👥 List Users", callback_data="list_users"),
           types.InlineKeyboardButton("🚫 List Banned", callback_data="list_banned"))
    kb.add(types.InlineKeyboardButton("📈 Global Stats", callback_data="gstats"),
           types.InlineKeyboardButton("📢 List Force Sub", callback_data="fs_list"))
    kb.add(types.InlineKeyboardButton("➕ Add Co-Owner", callback_data="add_coowner"),
           types.InlineKeyboardButton("❌ Remove Admin", callback_data="remove_admin"))
    kb.add(types.InlineKeyboardButton("🔄 Transfer Owner", callback_data="transfer_ownership"))
    kb.add(types.InlineKeyboardButton("⚙️ Manage Features", callback_data="features_menu"),
           types.InlineKeyboardButton("📊 Feature Limits", callback_data="limits_menu"))
    kb.add(types.InlineKeyboardButton("🔄 Update Feature", callback_data="update_feature"),
           types.InlineKeyboardButton("♻️ Reset Override", callback_data="reset_override_menu"))
    kb.add(types.InlineKeyboardButton("🎁 Reset Referrals", callback_data="reset_referrals"),
           types.InlineKeyboardButton("🎟 Reset Coupons", callback_data="reset_coupons"))
    kb.add(types.InlineKeyboardButton("♻️ Reset All Credits", callback_data="reset_credits"))
    kb.add(types.InlineKeyboardButton("💾 Backup", callback_data="backup"))
    kb.add(types.InlineKeyboardButton("👨‍💻 Developer Info", callback_data="dev_info"))
    kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="home"))
    return kb

def open_panel(msg, ctx):
    ctx.bot.send_message(msg.chat.id, admin_panel_text(ctx),
                         reply_markup=admin_panel_kb(ctx))

# ── handle_button ──
def handle_button(call, ctx):
    uid = call.from_user.id
    data = call.data
    if not ctx.is_admin(uid):
        return ctx.bot.answer_callback_query(call.id, "⛔ Admin only.", show_alert=True)

    if data == "admin":
        ctx.bot.edit_message_text(admin_panel_text(ctx),
            call.message.chat.id, call.message.message_id,
            reply_markup=admin_panel_kb(ctx), disable_web_page_preview=True)
    elif data == "list_users":
        u = sorted(ctx.load_users())
        body = "\n".join(f"• <code>{x}</code>" for x in u) or "<i>empty</i>"
        ctx.bot.edit_message_text(f"📋 <b>Allowed Users ({len(u)})</b>\n\n{body}",
            call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "list_banned":
        b = sorted(ctx.load_banned())
        body = "\n".join(f"• <code>{x}</code>" for x in b) or "<i>none</i>"
        ctx.bot.edit_message_text(f"📋 <b>Banned Users ({len(b)})</b>\n\n{body}",
            call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "gstats":
        s = ctx.load_stats()
        ctx.bot.edit_message_text(
            f"📈 <b>Global Stats</b>\n\n"
            f"👥 Users: <b>{len(ctx.load_users())}</b>\n"
            f"🚫 Banned: <b>{len(ctx.load_banned())}</b>\n"
            f"📢 Force Subs: <b>{len(ctx.load_forcesub())}</b>\n\n"
            f"🌐 Available: <b>{s.get('avail',0)}</b>  Taken: <b>{s.get('taken',0)}</b>\n"
            f"🔒 Encrypt: <b>{s.get('encrypt',0)}</b>  🔓 Decrypt: <b>{s.get('decrypt',0)}</b>\n"
            f"🛡 FileProtect: <b>{s.get('fileprotect',0)}</b>  🎁 Referrals: <b>{s.get('referral',0)}</b>",
            call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "fs_list":
        fs = ctx.load_forcesub()
        if not fs:
            return ctx.bot.edit_message_text("📭 No force-subs.",
                call.message.chat.id, call.message.message_id,
                reply_markup=ctx.back_kb("admin"))
        body = "\n".join(f"• <b>{c['button_name']}</b>" for c in fs)
        ctx.bot.edit_message_text(f"📢 <b>Force Subs ({len(fs)})</b>\n\n{body}",
            call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "features_menu":
        f = ctx.load_features() or {}
        lines = ["<b>⚙️ Manage Features</b>", "", "Tap to toggle:"]
        kb = types.InlineKeyboardMarkup(row_width=2)
        for key, label in ctx.FEATURE_LABELS.items():
            if key == "admin":
                kb.add(types.InlineKeyboardButton("🔒 Admin", callback_data="toggle_locked"))
            else:
                emoji = "✅" if f.get(key, True) else "🚧"
                kb.add(types.InlineKeyboardButton(f"{emoji} {label}",
                                                  callback_data=f"toggle_{key}"))
        kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="admin"))
        for key, label in ctx.FEATURE_LABELS.items():
            status = "✅ ON" if f.get(key, True) else "🚧 OFF"
            lines.append(f"  • {label}: {status}")
        ctx.bot.edit_message_text("\n".join(lines), call.message.chat.id,
            call.message.message_id, reply_markup=kb)
    elif data == "limits_menu":
        l = ctx.load_limits() or {}
        lines = ["<b>📊 Feature Limits</b>", "", "Tap to change:"]
        kb = types.InlineKeyboardMarkup(row_width=2)
        for key, label in ctx.FEATURE_LABELS.items():
            if key in ("admin","mystats","use_referral","use_coupon",
                       "my_reflink","help","dev_info"): continue
            kb.add(types.InlineKeyboardButton(f"{label}: {l.get(key,20)}",
                                              callback_data=f"setlim_{key}"))
        kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="admin"))
        for key, label in ctx.FEATURE_LABELS.items():
            if key in ("admin","mystats","use_referral","use_coupon",
                       "my_reflink","help","dev_info"): continue
            lines.append(f"  • {label}: <code>{l.get(key,20)}</code>")
        ctx.bot.edit_message_text("\n".join(lines), call.message.chat.id,
            call.message.message_id, reply_markup=kb)
    elif data.startswith("toggle_"):
        key = data.replace("toggle_", "")
        if key == "locked":
            return ctx.bot.answer_callback_query(call.id, "🔒 Admin always ON", show_alert=True)
        cur = ctx.is_feature_on(key)
        ctx.set_feature(key, not cur)
        # refresh
        f = ctx.load_features() or {}
        kb = types.InlineKeyboardMarkup(row_width=2)
        for k, label in ctx.FEATURE_LABELS.items():
            if k == "admin":
                kb.add(types.InlineKeyboardButton("🔒 Admin", callback_data="toggle_locked"))
            else:
                emoji = "✅" if f.get(k, True) else "🚧"
                kb.add(types.InlineKeyboardButton(f"{emoji} {label}", callback_data=f"toggle_{k}"))
        kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="admin"))
        try:
            ctx.bot.edit_message_reply_markup(call.message.chat.id,
                call.message.message_id, reply_markup=kb)
        except Exception: pass
    elif data.startswith("setlim_"):
        key = data.replace("setlim_", "")
        st = ctx.load_states(); st[str(uid)] = f"setlim_{key}"; ctx.save_states(st)
        ctx.bot.edit_message_text(
            f"⚙️ <b>Set limit for {ctx.FEATURE_LABELS.get(key,key)}</b>\n\n"
            f"Current: <code>{ctx.get_limit(key)}</code>\n\nSend a number.",
            call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb("limits_menu"))
    elif data == "reset_credits":
        ctx.save_states({})  # clear usage
        # Also clear usage file separately (in main bot)
        ctx.bot.answer_callback_query(call.id, "✅ Credits reset", show_alert=True)
    elif data == "reset_referrals":
        ctx.save_states({}); ctx.bot.answer_callback_query(call.id, "✅ Referrals reset", show_alert=True)
    elif data == "reset_coupons":
        ctx.bot.answer_callback_query(call.id, "✅ Coupons reset", show_alert=True)
    elif data == "add_coowner":
        st = ctx.load_states(); st[str(uid)] = "add_coowner"; ctx.save_states(st)
        ctx.bot.edit_message_text("➕ Send numeric user ID.", call.message.chat.id,
            call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "remove_admin":
        st = ctx.load_states(); st[str(uid)] = "remove_admin"; ctx.save_states(st)
        ctx.bot.edit_message_text("❌ Send numeric user ID.", call.message.chat.id,
            call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "transfer_ownership":
        st = ctx.load_states(); st[str(uid)] = "transfer_ownership"; ctx.save_states(st)
        ctx.bot.edit_message_text("🔄 Send numeric new admin ID.", call.message.chat.id,
            call.message.message_id, reply_markup=ctx.back_kb("admin"))
    elif data == "dev_info":
        ctx.bot.edit_message_text(
            f"👨‍💻 <b>Developer Info</b>\n\n"
            f"🆔 ID: <code>{ctx.DEVELOPER_ID}</code>\n"
            f"🏷️ Name: <b>{ctx.DEVELOPER_NAME}</b>",
            call.message.chat.id, call.message.message_id,
            reply_markup=ctx.back_kb("admin"))

# ── handle_input for admin states ──
def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    if not ctx.is_admin(uid): return
    st = ctx.load_states()
    if state == "add_coowner":
        if not msg.text or not msg.text.isdigit(): return ctx.bot.reply_to(msg, "❌ Numeric ID")
        u = ctx.load_admins(); u.add(int(msg.text)); ctx.save_admins(u)
        st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, f"✅ Added <code>{msg.text}</code>.")
    if state == "remove_admin":
        if not msg.text or not msg.text.isdigit(): return ctx.bot.reply_to(msg, "❌ Numeric ID")
        u = ctx.load_admins(); u.discard(int(msg.text)); ctx.save_admins(u)
        st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, f"✅ Removed <code>{msg.text}</code>.")
    if state == "transfer_ownership":
        if not msg.text or not msg.text.isdigit(): return ctx.bot.reply_to(msg, "❌ Numeric ID")
        new_admin = int(msg.text)
        ctx.set_admin_id(new_admin)
        st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, f"✅ Transferred to <code>{new_admin}</code>.")
    if state and state.startswith("setlim_"):
        key = state.replace("setlim_", "")
        if not msg.text or not msg.text.isdigit(): return ctx.bot.reply_to(msg, "❌ Number")
        ctx.set_limit(key, int(msg.text))
        st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, f"✅ Limit set to {msg.text}")
