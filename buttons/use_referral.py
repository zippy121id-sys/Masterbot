#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 USE REFERRAL — Button module
# ══════════════════════════════════════════════════════════════════════════════
button_id = "use_referral"
display_name = "🎁 Referral Claim"
feature_key = "use_referral"
handles_state_value = None

def matches(callback_data): return callback_data == "use_referral"
def handles_state(state): return False

def handle_button(call, ctx):
    uid = call.from_user.id
    ref = ctx.get_referral_credit(uid)
    if ref <= 0:
        return ctx.bot.answer_callback_query(call.id, "❌ No referral credit", show_alert=True)
    take = ctx.consume_referral_credit(uid, 10)
    if take > 0:
        ctx.bot.answer_callback_query(call.id,
            f"✅ +{take} credits claimed!", show_alert=True)

def handle_input(msg, ctx, state):
    pass
