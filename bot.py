#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 🚀 BOT.PY — Masterbot v6.0 (Fixed for Python 3.13 + Buttons Modular)
# ══════════════════════════════════════════════════════════════════════════════
import os, sys, json, re, time, datetime, traceback, signal, socket
from threading import Lock
from concurrent.futures import ThreadPoolExecutor

import telebot
from telebot import types
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ══════════════════════════════════════════════════════════════════════════════
# ⚙️ CONFIG (Env-aware — works on Pydroid + Render/GitHub Actions)
# ══════════════════════════════════════════════════════════════════════════════
BOT_TOKEN      = os.getenv("BOT_TOKEN", "9211778141:AAHQfMLvmrmF0lV_dIyA9flYtNFxySuM2kU")
ADMIN_ID       = int(os.getenv("ADMIN_ID", "8635902333"))
DEVELOPER_ID   = int(os.getenv("DEVELOPER_ID", "8635902333"))
DEVELOPER_NAME = os.getenv("DEVELOPER_NAME", "Ayush")

# File paths
USERS_FILE            = "users.json"
ADMINS_FILE           = "admins.json"
BANNED_FILE           = "banned.json"
STATE_FILE            = "states.json"
STATS_FILE            = "stats.json"
CONFIG_FILE           = "config.json"
FORCESUB_FILE         = "forcesub.json"
REFERRAL_FILE         = "referrals.json"
COUPON_FILE           = "coupons.json"
REFERRAL_PENDING_FILE = "referral_pending.json"
FEATURES_FILE         = "features.json"
LIMITS_FILE           = "limits.json"
USAGE_FILE            = "usage.json"
OVERRIDES_FILE        = "feature_overrides.json"
LOG_FILE              = "bot.log"

RATE_LIMIT_PER_MIN = 8

# ══════════════════════════════════════════════════════════════════════════════
# 🧩 LOGGING & STORAGE
# ══════════════════════════════════════════════════════════════════════════════
_file_lock = Lock()
_cache = {}
_cache_time = {}
CACHE_TTL = 3.0

def log(msg, level="INFO"):
    line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [{level}] {msg}"
    with _file_lock:
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass
    if level in ("ERROR", "CRITICAL"):
        print(line)

def log_exc(prefix=""):
    log(f"{prefix} {traceback.format_exc()[:500]}", "ERROR")

def _load(path, default, use_cache=False):
    with _file_lock:
        if use_cache and path in _cache and time.time() - _cache_time.get(path, 0) < CACHE_TTL:
            return _cache[path]
        if not os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(default, f, indent=2)
            except Exception:
                pass
            return default
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return default
        if use_cache:
            _cache[path] = data
            _cache_time[path] = time.time()
        return data

def _save(path, obj, invalidate=True):
    with _file_lock:
        try:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(obj, f, indent=2)
            os.replace(tmp, path)
            if invalidate:
                _cache.pop(path, None)
                _cache_time.pop(path, None)
        except Exception as e:
            log(f"save fail {path}: {e}", "ERROR")

def load_users():        return set(_load(USERS_FILE, [ADMIN_ID]))
def save_users(s):       _save(USERS_FILE, sorted(s))
def load_admins():       return set(_load(ADMINS_FILE, []))
def save_admins(s):      _save(ADMINS_FILE, sorted(s))
def load_banned():       return set(_load(BANNED_FILE, []))
def save_banned(s):      _save(BANNED_FILE, sorted(s))
def load_states():       return _load(STATE_FILE, {})
def save_states(s):      _save(STATE_FILE, s)
def load_forcesub():     return _load(FORCESUB_FILE, [])
def save_forcesub(l):    _save(FORCESUB_FILE, l)
def load_referrals():    return _load(REFERRAL_FILE, {})
def save_referrals(r):   _save(REFERRAL_FILE, r)
def load_coupons():      return _load(COUPON_FILE, {})
def save_coupons(c):     _save(COUPON_FILE, c)
def load_ref_pending():  return _load(REFERRAL_PENDING_FILE, {})
def save_ref_pending(p): _save(REFERRAL_PENDING_FILE, p)
def load_features():     return _load(FEATURES_FILE, {}, use_cache=True)
def save_features(f):    _save(FEATURES_FILE, f)
def load_limits():       return _load(LIMITS_FILE, {}, use_cache=True)
def save_limits(l):      _save(LIMITS_FILE, l)
def load_usage():        return _load(USAGE_FILE, {})
def save_usage(u):       _save(USAGE_FILE, u)

def load_stats():
    s = _load(STATS_FILE, {})
    for k in ("avail","taken","err","check","referral","coupon",
              "encrypt","decrypt","fileprotect"):
        s.setdefault(k, 0)
    return s
def save_stats(s): _save(STATS_FILE, s)

def get_config():
    c = _load(CONFIG_FILE, {"admin_id": ADMIN_ID})
    if "admin_id" not in c: c["admin_id"] = ADMIN_ID
    return c
def save_config(c): _save(CONFIG_FILE, c)
def current_admin_id(): return int(get_config().get("admin_id", ADMIN_ID))
def set_admin_id(new_id): c = get_config(); c["admin_id"] = int(new_id); save_config(c)

if ADMIN_ID not in load_users():
    u = load_users(); u.add(ADMIN_ID); save_users(u)

# ══════════════════════════════════════════════════════════════════════════════
# 🔐 ACCESS & CREDITS
# ══════════════════════════════════════════════════════════════════════════════
def is_admin(uid):     return uid == current_admin_id() or uid in load_admins()
def is_developer(uid): return uid == DEVELOPER_ID
def is_banned(uid):    return uid in load_banned()
def is_allowed(uid):   return not is_banned(uid) and uid in load_users()

_user_requests = {}
_rl_lock = Lock()
def check_rate_limit(uid, max_per_min=RATE_LIMIT_PER_MIN):
    if is_admin(uid): return True
    now = time.time()
    with _rl_lock:
        times = _user_requests.get(uid, [])
        times = [t for t in times if now - t < 60]
        if len(times) >= max_per_min:
            return False
        times.append(now)
        _user_requests[uid] = times
    return True

def is_feature_on(key): return bool(load_features().get(key, True))
def set_feature(key, on):
    f = load_features(); f[key] = bool(on); save_features(f)

def get_limit(feature_key): return int(load_limits().get(feature_key, 20))
def set_limit(feature_key, value):
    l = load_limits(); l[feature_key] = int(value); save_limits(l)

def _today(): return datetime.datetime.now().strftime("%Y-%m-%d")

def _get_user_usage(uid):
    u = load_usage()
    rec = u.get(str(uid), {})
    if rec.get("date") != _today():
        rec = {"date": _today(), "counts": {}}
    return rec

def get_used(uid, feature_key):
    return int(_get_user_usage(uid).get("counts", {}).get(feature_key, 0))

def get_remaining(uid, feature_key):
    if is_admin(uid): return 9999
    return max(0, get_limit(feature_key) - get_used(uid, feature_key))

def use_credit(uid, feature_key, cost=1):
    if is_admin(uid): return True
    rec = _get_user_usage(uid)
    used = int(rec.get("counts", {}).get(feature_key, 0))
    lim = get_limit(feature_key)
    if used + cost > lim: return False
    rec.setdefault("counts", {})[feature_key] = used + cost
    u = load_usage(); u[str(uid)] = rec; save_usage(u)
    return True

def get_referral_credit(uid): return int(load_referrals().get(str(uid), 0))
def add_referral_credit(uid, amt=10):
    d = load_referrals(); d[str(uid)] = d.get(str(uid), 0) + amt; save_referrals(d)
def consume_referral_credit(uid, amt=10):
    d = load_referrals(); cur = d.get(str(uid), 0)
    if cur <= 0: return 0
    take = min(cur, amt); d[str(uid)] = cur - take; save_referrals(d)
    return take
def get_coupon_credit(uid): return int(load_coupons().get(str(uid), 0))
def add_coupon_credit(uid, amt=5):
    d = load_coupons(); d[str(uid)] = d.get(str(uid), 0) + amt; save_coupons(d)
def consume_coupon_credit(uid, amt=5):
    d = load_coupons(); cur = d.get(str(uid), 0)
    if cur <= 0: return 0
    take = min(cur, amt); d[str(uid)] = cur - take; save_coupons(d)
    return take

def register_referral(invitee_id, inviter_id):
    if invitee_id == inviter_id or not inviter_id: return False
    if is_admin(inviter_id): return False
    p = load_ref_pending()
    if str(invitee_id) in p: return False
    p[str(invitee_id)] = inviter_id
    save_ref_pending(p)
    add_referral_credit(inviter_id, 10)
    s = load_stats(); s["referral"] = s.get("referral", 0) + 1; save_stats(s)
    return True

# ══════════════════════════════════════════════════════════════════════════════
# 🌐 NETWORK + IP ROTATION
# ══════════════════════════════════════════════════════════════════════════════
def create_robust_session():
    session = requests.Session()
    retries = Retry(total=8, backoff_factor=1.5,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["GET", "POST"],
                    raise_on_status=False)
    adapter = HTTPAdapter(pool_connections=100, pool_maxsize=100, max_retries=retries)
    session.mount('https://', adapter); session.mount('http://', adapter)
    session.trust_env = False
    return session

_orig_get_req = telebot.apihelper._get_req_session
def _patched_get_req():
    sess = _orig_get_req()
    new_sess = create_robust_session()
    new_sess.cookies.update(sess.cookies)
    new_sess.headers.update(sess.headers)
    return new_sess
telebot.apihelper._get_req_session = _patched_get_req

TELEGRAM_IPS = [
    "91.108.56.130", "91.108.56.149", "91.108.56.161", "91.108.56.170",
    "149.154.167.220", "149.154.167.221", "149.154.175.50", "149.154.175.51",
]
_tg_ip_index = 0
_tg_ip_lock = Lock()
_orig_getaddrinfo = socket.getaddrinfo

def _custom_getaddrinfo(host, port, *args, **kwargs):
    if host == 'api.telegram.org':
        with _tg_ip_lock:
            global _tg_ip_index
            ip = TELEGRAM_IPS[_tg_ip_index % len(TELEGRAM_IPS)]
            _tg_ip_index += 1
        return _orig_getaddrinfo(ip, port, *args, **kwargs)
    return _orig_getaddrinfo(host, port, *args, **kwargs)

socket.getaddrinfo = _custom_getaddrinfo

# ══════════════════════════════════════════════════════════════════════════════
# 🤖 BOT INIT
# ══════════════════════════════════════════════════════════════════════════════
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
bot.session = create_robust_session()
executor = ThreadPoolExecutor(max_workers=4)
log("Bot v6.0 starting...", "INFO")

# ══════════════════════════════════════════════════════════════════════════════
# 🛡 FORCE-SUB
# ══════════════════════════════════════════════════════════════════════════════
def forcesub_check(uid):
    missing = []
    for ch in load_forcesub():
        try:
            m = bot.get_chat_member(ch["chat_id"], uid)
            if m.status in ("left", "kicked", "restricted"):
                missing.append(ch)
        except Exception:
            missing.append(ch)
    return missing

def forcesub_kb(missing):
    kb = types.InlineKeyboardMarkup(row_width=1)
    for ch in missing:
        label = ch.get("button_name", "Join Channel")
        url = ch.get("invite_link") or f"https://t.me/{ch.get('username','').lstrip('@')}"
        kb.add(types.InlineKeyboardButton(f"📢 {label}", url=url))
    kb.add(types.InlineKeyboardButton("✅ Verify", callback_data="verify_sub"))
    return kb

def forcesub_gate(msg_or_call):
    uid = msg_or_call.from_user.id
    if is_admin(uid): return True
    missing = forcesub_check(uid)
    if not missing: return True
    text = ("🔒 <b>Join Required</b>\n\n" +
            "\n".join(f"• <b>{c['button_name']}</b>" for c in missing) +
            "\n\nAfter joining, tap <b>✅ Verify</b>.")
    try:
        if hasattr(msg_or_call, "message") and msg_or_call.message:
            bot.send_message(uid, text, reply_markup=forcesub_kb(missing))
        else:
            bot.send_message(msg_or_call.chat.id, text, reply_markup=forcesub_kb(missing))
    except Exception:
        pass
    return False

# ══════════════════════════════════════════════════════════════════════════════
# 🎨 KEYBOARDS + TEXT
# ══════════════════════════════════════════════════════════════════════════════
FEATURE_LABELS = {
    "check": "Send Reset", "mystats": "My Stats", "hi2": "hi2 Checker",
    "igprofile": "IG Profile", "bypass": "Bypass Secure",
    "use_referral": "Referral Claim", "use_coupon": "Coupon Claim",
    "my_reflink": "My Referral Link", "encrypt": "🔒 Encrypt",
    "decrypt": "🔓 Decrypt", "fileprotect": "🛡 File Protect",
    "help": "Help", "admin": "Admin Panel", "dev_info": "Developer Info",
}

def feature_btn(label, cb, feature_key):
    if is_feature_on(feature_key):
        return types.InlineKeyboardButton(label, callback_data=cb)
    return types.InlineKeyboardButton(f"🚧 {label}", callback_data=cb)

def back_kb(target="home"):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data=target))
    return kb

def main_panel_kb(admin_user=False):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(feature_btn("Send Reset", "check", "check"),
           feature_btn("📊 My Stats", "mystats", "mystats"))
    kb.add(feature_btn("🌐 hi2 Checker", "hi2", "hi2"),
           feature_btn("📸 IG Profile", "igprofile", "igprofile"))
    kb.add(feature_btn("🛡 Bypass Secure", "bypass", "bypass"),
           feature_btn("🎁 Referral Claim", "use_referral", "use_referral"))
    kb.add(feature_btn("🎟 Coupon Claim", "use_coupon", "use_coupon"),
           feature_btn("🔗 My Referral Link", "my_reflink", "my_reflink"))
    kb.add(feature_btn("🔒 Encrypt", "encrypt_auto", "encrypt"),
           feature_btn("🔓 Decrypt", "decrypt_auto", "decrypt"))
    kb.add(feature_btn("🛡 File Protect", "fileprotect", "fileprotect"),
           feature_btn("ℹ️ Help", "help", "help"))
    if admin_user:
        kb.add(types.InlineKeyboardButton("🛠 Admin Panel", callback_data="admin"))
    return kb

def main_panel_text(user):
    role = "ADMIN" if is_admin(user.id) else "USER"
    lines = [
        "╭─────────────────────────────╮",
        "   <b>✦ Instagram Tools Bot v6.0 ✦</b>",
        "╰─────────────────────────────╯",
        "",
        f"👤 <b>Name:</b> {user.first_name}",
        f"🆔 <b>ID:</b> <code>{user.id}</code>",
        f"🔑 <b>Role:</b> <b>{role}</b>",
        "",
        "<b>📊 Daily Limits:</b>",
    ]
    for key in ("check","hi2","igprofile","bypass","encrypt","decrypt","fileprotect"):
        lbl = FEATURE_LABELS.get(key, key)
        if is_feature_on(key):
            if is_admin(user.id):
                lines.append(f"  • {lbl}: <b>Unlimited ♾️</b>")
            else:
                rem = get_remaining(user.id, key); lim = get_limit(key)
                lines.append(f"  • {lbl}: <code>{rem}/{lim}</code>")
        else:
            lines.append(f"  • {lbl}: 🚧 <b>Coming Soon</b>")
    lines += [
        "",
        f"🎁 <b>Referral:</b> <code>{get_referral_credit(user.id)}</code>   "
        f"🎟 <b>Coupon:</b> <code>{get_coupon_credit(user.id)}</code>",
        "",
        f"👨‍💻 <b>Developer:</b> <a href='tg://user?id={DEVELOPER_ID}'>{DEVELOPER_NAME}</a>",
    ]
    return "\n".join(lines)

# ══════════════════════════════════════════════════════════════════════════════
# 🧩 CONTEXT (passed to every button handler)
# ══════════════════════════════════════════════════════════════════════════════
class Context:
    def __init__(self):
        self.bot = bot
        self.executor = executor
        self.types = types
        self.is_admin = is_admin
        self.is_allowed = is_allowed
        self.is_banned = is_banned
        self.load_users = load_users
        self.save_users = save_users
        self.load_admins = load_admins
        self.save_admins = save_admins
        self.load_banned = load_banned
        self.save_banned = save_banned
        self.load_states = load_states
        self.save_states = save_states
        self.load_forcesub = load_forcesub
        self.save_forcesub = save_forcesub
        self.load_stats = load_stats
        self.save_stats = save_stats
        self.current_admin_id = current_admin_id
        self.set_admin_id = set_admin_id
        self.is_feature_on = is_feature_on
        self.set_feature = set_feature
        self.load_features = load_features
        self.load_limits = load_limits
        self.get_limit = get_limit
        self.set_limit = set_limit
        self.get_remaining = get_remaining
        self.use_credit = use_credit
        self.get_referral_credit = get_referral_credit
        self.add_referral_credit = add_referral_credit
        self.consume_referral_credit = consume_referral_credit
        self.get_coupon_credit = get_coupon_credit
        self.add_coupon_credit = add_coupon_credit
        self.consume_coupon_credit = consume_coupon_credit
        self.register_referral = register_referral
        self.main_panel_kb = main_panel_kb
        self.main_panel_text = main_panel_text
        self.back_kb = back_kb
        self.feature_btn = feature_btn
        self.FEATURE_LABELS = FEATURE_LABELS
        self.log = log
        self.log_exc = log_exc
        self.DEVELOPER_ID = DEVELOPER_ID
        self.DEVELOPER_NAME = DEVELOPER_NAME
        self.BOT_TOKEN = BOT_TOKEN

ctx = Context()

# ══════════════════════════════════════════════════════════════════════════════
# 📥 LOAD ALL BUTTONS
# ══════════════════════════════════════════════════════════════════════════════
ALL_BUTTONS = []
try:
    import buttons as buttons_pkg
    import pkgutil, importlib
    for _, modname, _ in pkgutil.iter_modules(buttons_pkg.__path__):
        if modname.startswith("__"): continue
        try:
            mod = importlib.import_module(f"buttons.{modname}")
            ALL_BUTTONS.append(mod)
            log(f"Loaded button: {modname}", "INFO")
        except Exception as e:
            log(f"Button load fail {modname}: {e}", "ERROR")
except Exception as e:
    log(f"Buttons package load fail: {e}", "ERROR")

log(f"Total {len(ALL_BUTTONS)} button modules loaded", "INFO")

# ══════════════════════════════════════════════════════════════════════════════
# 🔀 CALLBACK DISPATCHER
# ══════════════════════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: True)
def on_callback(call):
    uid = call.from_user.id
    if is_banned(uid):
        return bot.answer_callback_query(call.id, "🚫 You are banned.", show_alert=True)
    if uid not in load_users():
        return bot.answer_callback_query(call.id, "⚠️ Use /start first.", show_alert=True)

    data = call.data

    if data == "verify_sub":
        missing = forcesub_check(uid)
        if missing:
            return bot.answer_callback_query(call.id,
                "❌ Ekhono join koro nai! Age join koro, tarpor verify koro.",
                show_alert=True)
        try:
            bot.edit_message_text(main_panel_text(call.from_user),
                call.message.chat.id, call.message.message_id,
                reply_markup=main_panel_kb(is_admin(uid)),
                disable_web_page_preview=True)
        except Exception:
            pass
        return

    if not forcesub_gate(call): return

    if data == "home":
        st = load_states()
        for k in list(st.keys()):
            if k == str(uid) or k.startswith(f"ctx_{uid}"):
                st.pop(k, None)
        save_states(st)
        bot.edit_message_text(main_panel_text(call.from_user),
            call.message.chat.id, call.message.message_id,
            reply_markup=main_panel_kb(is_admin(uid)),
            disable_web_page_preview=True)
        return

    # Dispatch to button handlers
    for mod in ALL_BUTTONS:
        try:
            if hasattr(mod, "matches") and mod.matches(data):
                # Rate limit + feature check
                fkey = getattr(mod, "feature_key", None)
                if fkey and not is_admin(uid):
                    if not check_rate_limit(uid):
                        return bot.answer_callback_query(call.id,
                            "⚠️ Too many requests! Wait a minute.", show_alert=True)
                    if not is_feature_on(fkey):
                        return bot.answer_callback_query(call.id,
                            "🚧 Ei feature ekhon Coming Soon!", show_alert=True)
                try:
                    bot.answer_callback_query(call.id)
                except Exception:
                    pass
                if hasattr(mod, "handle_button"):
                    mod.handle_button(call, ctx)
                return
        except Exception as e:
            log_exc(f"button dispatch {getattr(mod, '__name__', '?')}:")
            bot.send_message(call.message.chat.id, f"❌ Error: {str(e)[:200]}")
            return

    bot.answer_callback_query(call.id, "❓ Unknown button", show_alert=True)

# ══════════════════════════════════════════════════════════════════════════════
# 📝 TEXT/DOCUMENT HANDLER
# ══════════════════════════════════════════════════════════════════════════════
@bot.message_handler(func=lambda m: True, content_types=["text", "document"])
def on_text(msg):
    if not is_allowed(msg.from_user.id): return
    if not forcesub_gate(msg): return
    uid = msg.from_user.id
    st = load_states()
    state = st.get(str(uid))

    if state:
        for mod in ALL_BUTTONS:
            try:
                if hasattr(mod, "handles_state") and mod.handles_state(state):
                    if hasattr(mod, "handle_input"):
                        mod.handle_input(msg, ctx, state)
                    return
            except Exception as e:
                log_exc(f"button input {getattr(mod, '__name__', '?')}:")
                bot.send_message(msg.chat.id, f"❌ Error: {str(e)[:200]}")
                return

    bot.reply_to(msg, "Use /start to open the menu.",
                 reply_markup=main_panel_kb(is_admin(uid)))

# ══════════════════════════════════════════════════════════════════════════════
# 🎯 COMMANDS
# ══════════════════════════════════════════════════════════════════════════════
@bot.message_handler(commands=["start"])
def cmd_start(msg):
    if not is_allowed(msg.from_user.id): return
    if not forcesub_gate(msg): return
    parts = msg.text.split()
    if len(parts) > 1 and parts[1].startswith("ref_"):
        try:
            inviter_id = int(parts[1].replace("ref_", ""))
            if register_referral(msg.from_user.id, inviter_id):
                try: bot.send_message(inviter_id, "🎉 New referral! <b>+10</b> credit added.")
                except Exception: pass
        except Exception: pass
    st = load_states(); st.pop(str(msg.from_user.id), None); save_states(st)
    if msg.from_user.id not in load_users():
        u = load_users(); u.add(msg.from_user.id); save_users(u)
    bot.send_message(msg.chat.id, main_panel_text(msg.from_user),
                     reply_markup=main_panel_kb(is_admin(msg.from_user.id)),
                     disable_web_page_preview=True)

@bot.message_handler(commands=["help"])
def cmd_help(msg):
    if not is_allowed(msg.from_user.id): return
    if not forcesub_gate(msg): return
    text = ("ℹ️ <b>Help</b>\n\n"
            "• <b>Send Reset</b> — email check + IG reset\n"
            "• <b>hi2 Checker</b> — single / bulk\n"
            "• <b>IG Profile</b> — fetch username info\n"
            "• <b>Bypass Secure</b> — reset link bypass\n"
            "• <b>🔒 Encrypt</b> — soft (source preserved)\n"
            "• <b>🔓 Decrypt</b> — master 50-layer + AST\n"
            "• <b>🛡 File Protect</b> — bytecode protection\n"
            "• <b>Referral</b> — share link, earn +10\n"
            "• <b>Coupon</b> — redeem for +5")
    bot.send_message(msg.chat.id, text,
                     reply_markup=main_panel_kb(is_admin(msg.from_user.id)),
                     disable_web_page_preview=True)

@bot.message_handler(commands=["cancel"])
def cmd_cancel(msg):
    st = load_states(); uid = str(msg.from_user.id)
    for k in list(st.keys()):
        if k == uid or k.startswith(f"ctx_{uid}"):
            st.pop(k, None)
    save_states(st)
    bot.reply_to(msg, "❌ Cancelled.",
                 reply_markup=main_panel_kb(is_admin(msg.from_user.id)))

@bot.message_handler(commands=["panel"])
def cmd_panel(msg):
    if not is_admin(msg.from_user.id): return
    for mod in ALL_BUTTONS:
        if getattr(mod, "button_id", "") == "admin":
            if hasattr(mod, "open_panel"):
                mod.open_panel(msg, ctx)
                return
    bot.send_message(msg.chat.id, "⚠️ Admin panel module not loaded.")

@bot.message_handler(commands=["ban"])
def cmd_ban(msg):
    if not is_admin(msg.from_user.id): return
    p = msg.text.split(maxsplit=1)
    if len(p) < 2 or not p[1].isdigit(): return bot.reply_to(msg, "Usage: /ban 123")
    uid = int(p[1])
    if uid == current_admin_id(): return bot.reply_to(msg, "⚠️ Cannot ban admin.")
    b = load_banned(); b.add(uid); save_banned(b)
    bot.reply_to(msg, f"🚫 Banned <code>{uid}</code>.")

@bot.message_handler(commands=["unban"])
def cmd_unban(msg):
    if not is_admin(msg.from_user.id): return
    p = msg.text.split(maxsplit=1)
    if len(p) < 2 or not p[1].isdigit(): return bot.reply_to(msg, "Usage: /unban 123")
    uid = int(p[1])
    b = load_banned(); b.discard(uid); save_banned(b)
    bot.reply_to(msg, f"✅ Unbanned <code>{uid}</code>.")

# ══════════════════════════════════════════════════════════════════════════════
# 🏁 RUN + SHUTDOWN
# ══════════════════════════════════════════════════════════════════════════════
def _shutdown(signum, frame):
    log(f"Signal {signum} — shutdown...", "INFO")
    try: bot.stop_polling()
    except Exception: pass
    executor.shutdown(wait=True, cancel_futures=True)
    log("Shutdown complete.", "INFO")
    sys.exit(0)

signal.signal(signal.SIGINT, _shutdown)
signal.signal(signal.SIGTERM, _shutdown)

if __name__ == "__main__":
    log("=== Bot v6.0 main loop ===", "INFO")
    retry_delay = 3
    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=25, skip_pending=True)
            retry_delay = 3
        except KeyboardInterrupt:
            log("Stopped.", "INFO"); break
        except Exception as e:
            err = str(e)
            log(f"Polling error: {err} — retry in {retry_delay}s", "ERROR")
            if "Connection reset" in err or "Connection aborted" in err:
                # No global declaration here — already module-level
                with _tg_ip_lock:
                    _tg_ip_index += 1
                log("Rotated Telegram IP", "WARN")
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, 60)
