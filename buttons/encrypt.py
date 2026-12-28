#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 ENCRYPT — Button module (edit encryption here)
# ══════════════════════════════════════════════════════════════════════════════
import os, zlib, base64, random, tempfile, shutil

button_id = "encrypt_auto"
display_name = "🔒 Encrypt"
feature_key = "encrypt"
handles_state_value = "enc_await_file"

ENCRYPT_REPEAT_MIN = 5
ENCRYPT_REPEAT_MAX = 10

def encrypt_soft(code, repeat=None):
    if repeat is None: repeat = random.randint(ENCRYPT_REPEAT_MIN, ENCRYPT_REPEAT_MAX)
    result = code
    for i in range(repeat):
        comp = zlib.compress(result.encode("utf-8"), level=9)
        b64 = base64.b64encode(comp).decode()
        result = (f"import zlib,base64\n"
                  f"exec(zlib.decompress(base64.b64decode('{b64}')))")
    return result, repeat

def send_file_result(msg, ctx, content, filename, caption):
    try:
        temp_dir = tempfile.mkdtemp()
        f_path = os.path.join(temp_dir, filename)
        with open(f_path, "w", encoding="utf-8") as f: f.write(content)
        with open(f_path, "rb") as f:
            ctx.bot.send_document(msg.chat.id, f, caption=caption)
        shutil.rmtree(temp_dir)
    except Exception as e:
        ctx.bot.send_message(msg.chat.id, f"❌ Send failed: {str(e)[:200]}")

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data): return callback_data == "encrypt_auto"
def handles_state(state): return state == handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    if not ctx.is_admin(uid) and ctx.get_remaining(uid, "encrypt") <= 0:
        return ctx.bot.answer_callback_query(call.id,
            "⚠️ Encrypt limit reached!", show_alert=True)
    st = ctx.load_states(); st[str(uid)] = handles_state_value; ctx.save_states(st)
    ctx.bot.edit_message_text(
        "🔒 <b>AUTO ENCRYPT (Soft)</b>\n\n"
        "Just send a .py file.\n"
        "Chain: zlib → base64 (5-10 layers)\n"
        "✓ Source preserved — decrypt possible",
        call.message.chat.id, call.message.message_id,
        reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    if not msg.document or not msg.document.file_name.endswith(".py"):
        return ctx.bot.reply_to(msg, "❌ Send a .py file.", reply_markup=ctx.back_kb())
    if not ctx.use_credit(uid, "encrypt", 1):
        st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, "⚠️ Encrypt limit reached.", reply_markup=ctx.back_kb())
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    ctx.bot.reply_to(msg, "⏳ Auto-encrypting (soft)... please wait.")

    def job():
        try:
            fi = ctx.bot.get_file(msg.document.file_id)
            data = ctx.bot.download_file(fi.file_path)
            src = data.decode("utf-8", errors="ignore")
            result, repeat = encrypt_soft(src)
            send_file_result(msg, ctx, result, f"encrypted_{repeat}x.py",
                f"✅ Encrypted ({repeat} layers)\nChain: zlib → base64")
            s = ctx.load_stats(); s["encrypt"] = s.get("encrypt",0)+1; ctx.save_stats(s)
        except Exception as e:
            ctx.log_exc("encrypt job:")
            ctx.bot.send_message(msg.chat.id, f"❌ Encrypt failed: {str(e)[:200]}")
    ctx.executor.submit(job)
