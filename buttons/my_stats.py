#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 MY STATS — Button module
# ══════════════════════════════════════════════════════════════════════════════
button_id = "mystats"
display_name = "📊 My Stats"
feature_key = "mystats"
handles_state_value = None

def matches(callback_data): return callback_data == "mystats"
def handles_state(state): return False

def handle_button(call, ctx):
    uid = call.from_user.id
    lines = ["📊 <b>Your Stats</b>", f"🆔 <code>{uid}</code>",
             f"🔑 Role: <b>{'ADMIN' if ctx.is_admin(uid) else 'USER'}</b>", ""]
    for key in ("check","hi2","igprofile","bypass","encrypt","decrypt","fileprotect"):
        lbl = ctx.FEATURE_LABELS.get(key, key)
        if not ctx.is_feature_on(key):
            lines.append(f"  • {lbl}: 🚧 <b>Off</b>"); continue
        rem = ctx.get_remaining(uid, key); lim = ctx.get_limit(key)
        lines.append(f"  • {lbl}: <code>{rem}/{lim}</code>")
    lines += ["", f"🎁 Referral: <b>{ctx.get_referral_credit(uid)}</b>   "
                  f"🎟 Coupon: <b>{ctx.get_coupon_credit(uid)}</b>"]
    ctx.bot.edit_message_text("\n".join(lines), call.message.chat.id,
                              call.message.message_id, reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    pass
