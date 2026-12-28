#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 HELP — Button module
# ══════════════════════════════════════════════════════════════════════════════
button_id = "help"
display_name = "ℹ️ Help"
feature_key = "help"
handles_state_value = None

def matches(callback_data): return callback_data == "help"
def handles_state(state): return False

def handle_button(call, ctx):
    text = ("ℹ️ <b>Help</b>\n\nUse the buttons. Referral: share link, earn +10.\n"
            "Coupon: redeem for +5.")
    ctx.bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    pass
