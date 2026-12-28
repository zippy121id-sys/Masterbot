#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 FILE PROTECT — Button module (edit packer here)
# ══════════════════════════════════════════════════════════════════════════════
import os, zlib, base64, marshal, hashlib, random, string, tempfile, shutil

button_id = "fileprotect"
display_name = "🛡 File Protect"
feature_key = "fileprotect"
handles_state_value = "fileprotect_await_file"

def _random_name(length=8):
    first = random.choice(string.ascii_lowercase + "_")
    rest = "".join(random.choice(string.ascii_lowercase + string.digits + "_")
                   for _ in range(length - 1))
    return first + rest

def _xor_bytes(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

def _split_key_hex(key_hex):
    n = len(key_hex)
    return key_hex[:n//3], key_hex[n//3:2*n//3][::-1], key_hex[2*n//3:][::-1]

def _junk_lines():
    lines = []
    for _ in range(random.randint(2, 4)):
        a, b = _random_name(), _random_name()
        op = random.choice(["+","-","*","^"])
        lines.append(f"{a} = {random.randint(100,999)} {op} {random.randint(1,50)}; "
                     f"{b} = [{a}] * {random.randint(1,3)}")
    return lines

def protect_pure_python(input_path, out_dir):
    with open(input_path, "r", encoding="utf-8") as f:
        source_code = f.read()
    code_obj = compile(source_code, "<protected>", "exec", optimize=2)
    raw = marshal.dumps(code_obj)
    key1 = bytes(random.randint(1, 255) for _ in range(16))
    key2 = bytes(random.randint(1, 255) for _ in range(16))
    stage1 = _xor_bytes(raw, key1)
    stage2 = _xor_bytes(stage1, key2)
    compressed = zlib.compress(stage2, level=9)
    integrity_hash = hashlib.sha256(compressed).hexdigest()
    payload = base64.b85encode(compressed).decode("ascii")
    n_chunks = 4
    chunk_len = (len(payload) + n_chunks - 1) // n_chunks
    chunks = [payload[i:i+chunk_len] for i in range(0, len(payload), chunk_len)]
    k1_p1, k1_p2, k1_p3 = _split_key_hex(key1.hex())
    k2_p1, k2_p2, k2_p3 = _split_key_hex(key2.hex())
    names = {n: _random_name() for n in [
        "k1p1","k1p2","k1p3","k2p1","k2p2","k2p3","key1","key2",
        "hash_expect","hash_got","compressed","stage2","stage1","raw","out",
    ] + [f"chunk{i}" for i in range(n_chunks)]}
    setup_lines = [
        f"{names['k1p1']} = {k1_p1!r}", f"{names['k1p2']} = {k1_p2!r}[::-1]",
        f"{names['k1p3']} = {k1_p3!r}[::-1]", f"{names['k2p1']} = {k2_p1!r}",
        f"{names['k2p2']} = {k2_p2!r}[::-1]", f"{names['k2p3']} = {k2_p3!r}[::-1]",
    ]
    chunk_lines = [f"{names[f'chunk{i}']} = {chunks[i]!r}" for i in range(n_chunks)]
    all_lines = setup_lines + chunk_lines + _junk_lines()
    random.shuffle(all_lines)
    body = "\n".join(all_lines)
    parts_join = "+".join(names[f'chunk{i}'] for i in range(n_chunks))
    reconstruct = f'''{names['key1']} = bytes.fromhex({names['k1p1']} + {names['k1p2']} + {names['k1p3']})
{names['key2']} = bytes.fromhex({names['k2p1']} + {names['k2p2']} + {names['k2p3']})
{names['compressed']} = _b64.b85decode({parts_join})
{names['hash_got']} = _hl.sha256({names['compressed']}).hexdigest()
{names['hash_expect']} = {integrity_hash!r}
if {names['hash_got']} != {names['hash_expect']}:
    raise RuntimeError("File tampered.")
{names['stage2']} = zlib.decompress({names['compressed']})
{names['stage1']} = bytes(_b ^ {names['key2']}[_i % len({names['key2']})] for _i, _b in enumerate({names['stage2']}))
{names['raw']} = bytes(_b ^ {names['key1']}[_i % len({names['key1']})] for _i, _b in enumerate({names['stage1']}))
exec(marshal.loads({names['raw']}))
'''
    loader_code = (
        "# Protected file - pure python packer v6\n"
        "import marshal, zlib, base64 as _b64, hashlib as _hl\n"
        "import sys as _sys, os as _os\n"
        "if _sys.gettrace() is not None:\n"
        "    raise RuntimeError('Debugger detected')\n"
        "if _os.environ.get('PYTHONBREAKPOINT'):\n"
        "    raise RuntimeError('Breakpoint detected')\n"
        "if hasattr(_sys, 'getprofile') and _sys.getprofile() is not None:\n"
        "    raise RuntimeError('Profiler detected')\n"
        f"{body}\n{reconstruct}")
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    out_path = os.path.join(out_dir, f"{base_name}_protected.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(loader_code)
    return out_path

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data): return callback_data == "fileprotect"
def handles_state(state): return state == handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    if not ctx.is_admin(uid) and ctx.get_remaining(uid, "fileprotect") <= 0:
        return ctx.bot.answer_callback_query(call.id,
            "⚠️ File Protect limit reached!", show_alert=True)
    st = ctx.load_states(); st[str(uid)] = handles_state_value; ctx.save_states(st)
    ctx.bot.edit_message_text(
        "🛡 <b>File Protect</b>\n\nSend a .py file — bot will pack it.",
        call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    if not msg.document or not msg.document.file_name.endswith(".py"):
        return ctx.bot.reply_to(msg, "❌ Send a .py file.", reply_markup=ctx.back_kb())
    if not ctx.use_credit(uid, "fileprotect", 1):
        st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, "⚠️ File Protect limit reached.",
                                reply_markup=ctx.back_kb())
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    ctx.bot.reply_to(msg, "⏳ Protecting... please wait.")

    def job():
        try:
            fi = ctx.bot.get_file(msg.document.file_id)
            data = ctx.bot.download_file(fi.file_path)
            tmp = tempfile.mkdtemp()
            inp = os.path.join(tmp, msg.document.file_name)
            with open(inp, "wb") as f: f.write(data)
            out_dir = os.path.join(tmp, "out"); os.makedirs(out_dir, exist_ok=True)
            out_path = protect_pure_python(inp, out_dir)
            with open(out_path, "rb") as f:
                ctx.bot.send_document(msg.chat.id, f, caption="✅ Protected! Run this file.")
            shutil.rmtree(tmp)
            s = ctx.load_stats(); s["fileprotect"] = s.get("fileprotect",0)+1; ctx.save_stats(s)
        except SyntaxError as e:
            ctx.bot.send_message(msg.chat.id, f"❌ Syntax error:\n{e}")
        except Exception as e:
            ctx.log_exc("fileprotect job:")
            ctx.bot.send_message(msg.chat.id, f"❌ Error: {str(e)[:200]}")
    ctx.executor.submit(job)
