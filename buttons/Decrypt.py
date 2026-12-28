#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🔘 DECRYPT — Button module (Master Decoder v6 — 18 decoders)
# ══════════════════════════════════════════════════════════════════════════════
import os, re, ast, zlib, base64, marshal, hashlib, tempfile, shutil
import subprocess, sys, types, zipfile

button_id = "decrypt_auto"
display_name = "🔓 Decrypt"
feature_key = "decrypt"
handles_state_value = "dec_await_file"

MAX_LAYERS = 50
ZLIB_HDR2 = {0x01, 0x5E, 0x9C, 0xDA}
GZIP_HDR = b"\x1f\x8b"

# ─── Utility functions ───
def _is_zlib_header(bs): return len(bs) >= 2 and bs[0] == 0x78 and bs[1] in ZLIB_HDR2
def _is_gzip_header(bs): return len(bs) >= 2 and bs[:2] == GZIP_HDR

def _looks_like_python(s):
    if not s or len(s) < 20: return False
    markers = ("import ","from ","def ","class ","print(",
               "exec(","eval(","if __name__","async def ","lambda ")
    return any(m in s for m in markers)

def _is_still_encrypted(s):
    if not s or len(s) < 20: return False
    wrappers = ("exec(marshal.loads","exec(zlib.decompress",
                "base64.b64decode(","b85decode(","b32decode(",
                "marshal.loads(","_ = lambda __ :","bytes.fromhex(")
    return any(w in s for w in wrappers)

def _is_printable_text(s):
    if not s or len(s) < 10: return False
    sample = s[:500]
    p = sum(1 for c in sample if c.isprintable() or c in "\n\r\t")
    return p / max(len(sample), 1) > 0.85

def _score_output(s):
    if not s: return -100
    score = 0
    if _looks_like_python(s): score += 50
    if "def " in s: score += 10
    if "import " in s: score += 10
    if "class " in s: score += 10
    if len(s) > 100: score += 5
    if len(set(s)) < 20: score -= 30
    return score

def _try_decompress(data):
    if not data: return None
    for wbits in (15, -15, 31, 47):
        try: return zlib.decompress(data, wbits)
        except Exception: continue
    try:
        import lzma; return lzma.decompress(data)
    except Exception: pass
    try:
        import bz2; return bz2.decompress(data)
    except Exception: pass
    return None

def _cascade_from_bytes(data, depth=0):
    if depth > 6 or not data or len(data) < 8: return None
    if _is_zlib_header(data) or _is_gzip_header(data):
        dec = _try_decompress(data)
        if dec:
            try:
                s = dec.decode("utf-8")
                if _looks_like_python(s): return s
            except UnicodeDecodeError: pass
            nested = _cascade_from_bytes(dec, depth + 1)
            if nested: return nested
            try:
                s = dec.decode("utf-8", errors="ignore")
                if _is_printable_text(s): return s
            except Exception: pass
            return dec
    try:
        s = data.decode("utf-8")
        if _looks_like_python(s): return s
    except UnicodeDecodeError: pass
    for cand in (data.decode("latin1", errors="ignore"),
                 data.decode("latin1", errors="ignore")[::-1]):
        cand_clean = re.sub(r"\s+", "", cand)
        padded = cand_clean + "=" * ((4 - len(cand_clean) % 4) % 4)
        for fn in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                dec = fn(padded, validate=False)
                if len(dec) < 4: continue
                out = _cascade_from_bytes(dec, depth + 1)
                if out: return out
            except Exception: pass
    try:
        b85 = base64.b85decode(data)
        out = _cascade_from_bytes(b85, depth + 1)
        if out: return out
    except Exception: pass
    try:
        s32 = re.sub(rb"\s+", b"", data).upper()
        s32 += b"=" * ((8 - len(s32) % 8) % 8)
        b32 = base64.b32decode(s32)
        out = _cascade_from_bytes(b32, depth + 1)
        if out: return out
    except Exception: pass
    return None

def _marshal_to_source(code_obj):
    if not isinstance(code_obj, types.CodeType): return None
    try:
        import dis, io
        buf = io.StringIO()
        dis.dis(code_obj, file=buf)
        return ("# ⚠️ Marshal code object — source recover করা যায়নি\n"
                "# Disassembly:\n" + buf.getvalue())
    except Exception as e:
        return f"# Marshal (disasm failed: {e})"

# ─── Binary detection ───
def detect_binary_obfuscation(data):
    if isinstance(data, str):
        data = data.encode("utf-8", errors="ignore")
    if data[:4] == b"\x7fELF": return "ELF binary (Cython/.so)"
    if data[:2] == b"MZ": return "PE binary"
    if b"PyInit_" in data or b"cython" in data.lower(): return "Cython module"
    if data[:4] in (b"\x55\x0d\x0d\x0a",b"\x61\x0d\x0d\x0a",b"\x6f\x0d\x0d\x0a",
                    b"\x3b\x0d\x0d\x0a",b"\x4f\x0d\x0d\x0a"):
        return "Pyc bytecode — uncompyle6 required"
    return None

def is_pyarmor(content):
    return any(m in content for m in (
        "__pyarmor__","pyarmor_runtime","from pyarmor_runtime",
        "__armor_enter__","__armor_exit__"))

def try_decompile_pyc(pyc_bytes):
    try:
        tmp = tempfile.mktemp(suffix=".pyc")
        with open(tmp, "wb") as f: f.write(pyc_bytes)
        result = subprocess.run([sys.executable, "-m", "uncompyle6", tmp],
                                capture_output=True, text=True, timeout=30)
        os.remove(tmp)
        if result.returncode == 0 and result.stdout:
            return result.stdout
    except Exception: pass
    return None

# ─── Individual decoders ───
def decode_own_encrypt(content):
    m = re.search(
        r"exec\s*\(\s*marshal\.loads\s*\(\s*zlib\.decompress\s*\(\s*"
        r"base64\.b64decode\s*\(\s*['\"]([^'\"]+)['\"]\s*\)\s*\)\s*\)\s*\)",
        content, re.DOTALL)
    if m:
        try:
            raw = zlib.decompress(base64.b64decode(m.group(1)))
            src = _marshal_to_source(marshal.loads(raw))
            if src: return src
        except Exception: pass
    m = re.search(
        r"exec\s*\(\s*zlib\.decompress\s*\(\s*"
        r"base64\.b64decode\s*\(\s*['\"]([^'\"]+)['\"]\s*\)\s*\)\s*\)",
        content, re.DOTALL)
    if m:
        try:
            return zlib.decompress(base64.b64decode(m.group(1))).decode("utf-8")
        except Exception: pass
    return None

def decode_base64_lam(content):
    try:
        m = re.search(
            r'_ = lambda __ : __import__\(\s*[\'"]base64[\'"]\s*\)\.b64decode\s*\(__\[::-1\]\)\s*;\s*'
            r'exec\s*\(\s*\(\s*_\s*\)\s*\(\s*([^)]+)\s*\)\s*\)',
            content, re.DOTALL)
        if m:
            enc = ast.literal_eval(m.group(1))
            raw = base64.b64decode(enc[::-1])
            for dec in (lambda b: zlib.decompress(b), lambda b: b):
                try:
                    data = dec(raw)
                    try: return data.decode("utf-8")
                    except UnicodeDecodeError:
                        src = _marshal_to_source(marshal.loads(data))
                        if src: return src
                except Exception: continue
    except Exception: pass
    return None

def decode_zlib_b64(content):
    try:
        for m in re.finditer(
            r"zlib\.decompress\s*\(\s*base64\.b64decode\s*\(\s*b?['\"]([^'\"]+)['\"]\s*\)\s*\)",
            content, re.DOTALL):
            try:
                raw = zlib.decompress(base64.b64decode(m.group(1)))
                try: return raw.decode("utf-8")
                except UnicodeDecodeError:
                    src = _marshal_to_source(marshal.loads(raw))
                    if src: return src
            except Exception: continue
    except Exception: pass
    return None

def decode_new_enc(content):
    try:
        m = re.search(r'ℭ\s*=\s*"([^"]+)"', content)
        if not m: return None
        current = m.group(1)
        lm = re.search(r'LAYERS\s*=\s*(\d+)', content)
        layers = int(lm.group(1)) if lm else 1
        for _ in range(layers):
            parts = re.findall(r'❲([a-fA-F0-9]{2})❳', current)
            if not parts: return None
            try: current = zlib.decompress(bytes.fromhex("".join(parts)))
            except Exception: current = bytes.fromhex("".join(parts))
        if isinstance(current, bytes):
            try: return current.decode("utf-8")
            except UnicodeDecodeError:
                src = _marshal_to_source(marshal.loads(current))
                if src: return src
                return current.decode("utf-8", errors="ignore")
        return current
    except Exception: pass
    return None

def decode_ninjapy(content):
    try:
        m = re.search(r"A='\.ninjapy'.*?C='([A-Za-z0-9+/=]+)'", content, re.DOTALL)
        if not m: m = re.search(r"C='([A-Za-z0-9+/=]{40,})'", content)
        if m:
            dec = base64.b64decode(m.group(1))
            if dec[:2] == b"PK":
                td = tempfile.mkdtemp()
                try:
                    zp = os.path.join(td, "t.zip")
                    with open(zp, "wb") as zf: zf.write(dec)
                    with zipfile.ZipFile(zp, "r") as zf: zf.extractall(td)
                    pys = [f for f in os.listdir(td) if f.endswith(".py") or f.endswith(".pyc")]
                    if pys:
                        with open(os.path.join(td, pys[0]), "rb") as pf: raw = pf.read()
                        if pys[0].endswith(".pyc"):
                            src = _marshal_to_source(marshal.loads(raw[16:]))
                            if src: return src
                        return raw.decode("utf-8", errors="ignore")
                finally:
                    try: shutil.rmtree(td)
                    except Exception: pass
            return dec.decode("utf-8", errors="ignore")
    except Exception: pass
    return None

def decode_base85(content):
    try:
        for m in re.finditer(r"b85decode\s*\(\s*b?['\"]([^'\"]+)['\"]\s*\)", content):
            try:
                raw = base64.b85decode(m.group(1).encode())
                try: return raw.decode("utf-8")
                except UnicodeDecodeError:
                    out = _cascade_from_bytes(raw)
                    if out: return out
            except Exception: continue
    except Exception: pass
    return None

def decode_base32(content):
    try:
        for m in re.finditer(r"b32decode\s*\(\s*b?['\"]([A-Za-z2-7=]+)['\"]", content):
            s = m.group(1).upper() + "=" * ((8 - len(m.group(1)) % 8) % 8)
            try:
                raw = base64.b32decode(s)
                try: return raw.decode("utf-8")
                except UnicodeDecodeError:
                    out = _cascade_from_bytes(raw)
                    if out: return out
            except Exception: continue
    except Exception: pass
    return None

def decode_chr_chain(content):
    try:
        if content.count("chr(") < 10: return None
        nums = re.findall(r"chr\s*\(\s*(\d+)\s*\)", content)
        if len(nums) < 10: return None
        s = "".join(chr(int(n)) for n in nums)
        if _looks_like_python(s) or len(s) > 40: return s
    except Exception: pass
    return None

def decode_hex_escape(content):
    try:
        if content.count("\\x") < 10: return None
        b = content.encode().decode("unicode_escape")
        if _looks_like_python(b): return b
    except Exception: pass
    return None

def decode_bit_shift_array(content):
    try:
        shifts = re.findall(r"\(\(\s*(\d+)\s*<<\s*\d+\s*\)\s*>>\s*\d+\s*\)", content)
        if len(shifts) >= 15:
            nums = [int(n) & 0xFF for n in shifts]
            s = "".join(chr(n) for n in nums if 32 <= n < 127)
            if len(s) > 20 and _looks_like_python(s): return s
        m = re.search(r"__payload_arr__\s*=\s*\[(.*?)\]", content, re.DOTALL)
        if m:
            raw_nums = re.findall(r"(\d+)", m.group(1))
            if len(raw_nums) > 20:
                s = "".join(chr(int(n) & 0xFF) for n in raw_nums)
                if _looks_like_python(s): return s
                s_rev = s[::-1]
                if _looks_like_python(s_rev): return s_rev
    except Exception: pass
    return None

def ast_deobfuscate(code):
    try: tree = ast.parse(code)
    except SyntaxError: return None
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Name): func_name = node.func.id
            elif isinstance(node.func, ast.Attribute): func_name = node.func.attr
            if func_name in ("exec", "eval") and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    found.append(arg0.value)
    if found: return found[0]
    return None

def decode_generic_b64(content):
    try:
        for m in re.finditer(r"b64decode\s*\(\s*b?['\"]([^'\"]{40,})['\"]", content):
            for cand in (m.group(1), m.group(1)[::-1]):
                p = cand + "=" * ((4 - len(cand) % 4) % 4)
                try:
                    dec = base64.b64decode(p, validate=False)
                    out = _cascade_from_bytes(dec)
                    if out: return out
                except Exception: pass
        for b in re.findall(r"([a-zA-Z0-9+/=]{100,})", content):
            if b.startswith(("eNo", "eJ")):
                try:
                    raw = base64.b64decode(b)
                    if raw[:1] == b"\x78":
                        d = zlib.decompress(raw).decode("utf-8", errors="replace")
                        if _looks_like_python(d) or len(d) > 50: return d
                except Exception: pass
    except Exception: pass
    return None

DECODERS = [
    ("own_encrypt", decode_own_encrypt),
    ("base64_lam", decode_base64_lam),
    ("zlib_b64", decode_zlib_b64),
    ("new_enc", decode_new_enc),
    ("ninjapy", decode_ninjapy),
    ("base85", decode_base85),
    ("base32", decode_base32),
    ("chr_chain", decode_chr_chain),
    ("hex_escape", decode_hex_escape),
    ("bit_shift", decode_bit_shift_array),
    ("ast", ast_deobfuscate),
    ("generic_b64", decode_generic_b64),
]

def decode_auto(content):
    candidates = []
    for name, fn in DECODERS:
        try:
            res = fn(content)
            if res is None: continue
            if isinstance(res, bytes): res = res.decode("utf-8", errors="ignore")
            if isinstance(res, str) and len(res) > 5:
                candidates.append((_score_output(res), name, res))
        except Exception: continue
    if candidates:
        candidates.sort(reverse=True, key=lambda x: x[0])
        return candidates[0][2], candidates[0][1]
    return None, None

def auto_decrypt(content):
    if not isinstance(content, str): return content, []
    bin_warn = detect_binary_obfuscation(content)
    if bin_warn and not _looks_like_python(content):
        return content, [("binary_warn", content, bin_warn)]
    pyarmor = is_pyarmor(content)
    layers = [("original", content, None)]
    current = content
    seen = {hashlib.sha256(current.encode("utf-8", errors="ignore")).hexdigest()}
    for i in range(MAX_LAYERS):
        if not current or len(current) < 10: break
        if _looks_like_python(current) and not _is_still_encrypted(current) and i > 0:
            break
        if current.startswith("# ⚠️ Marshal code object"): break
        decoded, method = decode_auto(current)
        if not decoded: break
        if isinstance(decoded, bytes): decoded = decoded.decode("utf-8", errors="ignore")
        if not isinstance(decoded, str): break
        h = hashlib.sha256(decoded.encode("utf-8", errors="ignore")).hexdigest()
        if h in seen: break
        seen.add(h)
        layers.append((f"layer{i+1}:{method}", decoded, None))
        current = decoded
    if pyarmor:
        layers.append(("pyarmor_warn", current, "PyArmor detected"))
    return current, layers

def format_report(layers, orig_size, final_size):
    r = "🔓 <b>DECRYPTION REPORT</b>\n\n"
    r += f"📥 Original: <code>{orig_size}</code> bytes\n"
    r += f"📤 Final: <code>{final_size}</code> bytes\n"
    r += f"🔢 Layers: <b>{len(layers) - 1}</b>\n\n"
    if len(layers) > 1:
        r += "<b>Layer breakdown:</b>\n"
        for i, (name, data, warn) in enumerate(layers):
            if i == 0: continue
            sz = len(data) if isinstance(data, (str, bytes)) else 0
            r += f"  {i}. <code>{name}</code> → {sz} bytes\n"
            if warn: r += f"     ⚠️ {warn}\n"
    return r

def send_decrypt_result(msg, ctx, content, filename, caption=None, extra_report=None):
    try:
        if extra_report: ctx.bot.send_message(msg.chat.id, extra_report)
        if caption: ctx.bot.send_message(msg.chat.id, caption)
        if len(content) < 1500:
            esc = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            ctx.bot.send_message(msg.chat.id,
                f"📄 <b>{filename}</b>\n\n<pre>{esc}</pre>",
                disable_web_page_preview=True)
        td = tempfile.mkdtemp()
        tn = filename.replace(".py", ".txt") if filename.endswith(".py") else filename + ".txt"
        tf = os.path.join(td, tn)
        with open(tf, "w", encoding="utf-8") as f: f.write(content)
        with open(tf, "rb") as f:
            ctx.bot.send_document(msg.chat.id, f,
                caption=f"📄 <code>{tn}</code> ({len(content)} bytes)\n"
                        f"<i>Save → rename .txt → .py</i>")
        shutil.rmtree(td)
    except Exception as e:
        ctx.log_exc("send_decrypt_result:")
        ctx.bot.send_message(msg.chat.id, f"❌ Send failed: {str(e)[:200]}")

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 HANDLERS
# ══════════════════════════════════════════════════════════════════════════════
def matches(callback_data): return callback_data == "decrypt_auto"
def handles_state(state): return state == handles_state_value

def handle_button(call, ctx):
    uid = call.from_user.id
    if not ctx.is_admin(uid) and ctx.get_remaining(uid, "decrypt") <= 0:
        return ctx.bot.answer_callback_query(call.id,
            "⚠️ Decrypt limit reached!", show_alert=True)
    st = ctx.load_states(); st[str(uid)] = handles_state_value; ctx.save_states(st)
    ctx.bot.edit_message_text(
        "🔓 <b>AUTO DECRYPT v6</b>\n\n"
        "Send encrypted .py or .pyc file.\n\n"
        "• 50 layers recursion\n• AST deobfuscator\n"
        "• .pyc decompile (uncompyle6)\n"
        "• 18 decoders parallel scoring\n\n"
        "Output: .txt file (Telegram open-friendly)",
        call.message.chat.id, call.message.message_id, reply_markup=ctx.back_kb())

def handle_input(msg, ctx, state):
    uid = msg.from_user.id
    if not msg.document or not (msg.document.file_name.endswith(".py")
                                or msg.document.file_name.endswith(".pyc")
                                or msg.document.file_name.endswith(".txt")):
        return ctx.bot.reply_to(msg, "❌ Send .py/.pyc/.txt file.", reply_markup=ctx.back_kb())
    if not ctx.use_credit(uid, "decrypt", 1):
        st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
        return ctx.bot.reply_to(msg, "⚠️ Decrypt limit reached.", reply_markup=ctx.back_kb())
    st = ctx.load_states(); st.pop(str(uid), None); ctx.save_states(st)
    ctx.bot.reply_to(msg, "⏳ Auto-decrypting (master mode)... please wait.")

    def job():
        try:
            fi = ctx.bot.get_file(msg.document.file_id)
            data = ctx.bot.download_file(fi.file_path)
            if msg.document.file_name.endswith(".pyc"):
                decomp = try_decompile_pyc(data)
                if decomp:
                    send_decrypt_result(msg, ctx, decomp, "decompiled.py",
                                        "✅ .pyc → .py (uncompyle6)")
                    s = ctx.load_stats(); s["decrypt"] = s.get("decrypt",0)+1; ctx.save_stats(s)
                    return
                else:
                    ctx.bot.send_message(msg.chat.id,
                        "⚠️ uncompyle6 install নেই — raw decode try করছি...")
            bin_warn = detect_binary_obfuscation(data)
            if bin_warn:
                return ctx.bot.send_message(msg.chat.id,
                    f"⚠️ <b>Binary Detected</b>\n\n{bin_warn}\n\n"
                    f"এটা machine code — Python এ decode অসম্ভব।")
            try:
                content = data.decode("utf-8")
            except UnicodeDecodeError:
                return ctx.bot.send_message(msg.chat.id,
                    "⚠️ <b>Binary File</b>\n\n"
                    "এটা pure text না — binary/marshal/pyc file।")
            decoded, layers = auto_decrypt(content)
            for lbl, d, warn in layers:
                if lbl == "binary_warn":
                    return ctx.bot.send_message(msg.chat.id,
                        f"⚠️ <b>Binary Detected</b>\n\n{warn}")
            if not decoded or decoded == content:
                if _looks_like_python(content):
                    return send_decrypt_result(msg, ctx, content, "already_plain.py",
                                               "ℹ️ File already plain Python")
                return ctx.bot.send_message(msg.chat.id,
                    "❌ Could not decrypt.\nUnknown obfuscation format.")
            report = format_report(layers, len(content), len(decoded))
            send_decrypt_result(msg, ctx, decoded, "decoded.py", None, report)
            s = ctx.load_stats(); s["decrypt"] = s.get("decrypt",0)+1; ctx.save_stats(s)
        except Exception as e:
            ctx.log_exc("decrypt job:")
            ctx.bot.send_message(msg.chat.id, f"❌ Decrypt failed: {str(e)[:200]}")
    ctx.executor.submit(job)
