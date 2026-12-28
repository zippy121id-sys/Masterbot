#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 USE COUPON — Button module
# ══════════════════════════════════════════════════════════════════════════════
button_id = "use_coupon"
display_name = "🎟 Coupon Claim"
feature_key = "use_coupon"
handles_state_value = None

def matches(callback_data): return callback_data == "use_coupon"
def handles_state(state): return False

def handle_button(call, ctx):
    uid = call.from_user.id
    cpn = ctx.get_coupon_credit(uid)
    if cpn <= 0:
        return ctx.bot.answer_callback_query(call.id, "❌ No coupon credit", show_alert=True)
    take = ctx.consume_coupon_credit(uid, 5)
    if take > 0:
        ctx.bot.answer_callback_query(call.id,
            f"✅ +{take} credits claimed!", show_alert=True)

def handle_input(msg, ctx, state):
    pass
