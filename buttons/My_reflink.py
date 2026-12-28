#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 MY REFLINK — Button module
# ══════════════════════════════════════════════════════════════════════════════
button_id = "my_reflink"
display_name = "🔗 My Referral Link"
feature_key = "my_reflink"
handles_state_value = None

def matches(callback_data): return callback_data == "my_reflink"
def handles_state(state): return False

def handle_button(call, ctx):
    uid = call.from_user.id
    me = ctx.bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{uid}"
    ctx.bot.send_message(call.message.chat.id,
        f"🔗 <b>Your Referral Link</b>\n\n<code>{link}</code>\n\n"
        f"Share — earn <b>+10</b> per new user!")

def handle_input(msg, ctx, state):
    pass
