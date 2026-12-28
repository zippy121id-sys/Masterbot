#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ══════════════════════════════════════════════════════════════════════════════
# 📦 BUTTONS/__INIT__.PY — Auto-load all button modules
# ══════════════════════════════════════════════════════════════════════════════
import importlib, os, pkgutil

# List of button module names (order doesn't matter)
BUTTON_MODULES = [
    "send_reset",
    "bypass_secure",
    "hi2_checker",
    "ig_profile",
    "encrypt",
    "decrypt",
    "fileprotect",
    "use_referral",
    "use_coupon",
    "my_reflink",
    "mystats",
    "help",
    "admin",
]

def get_all_buttons():
    """Import and return list of button modules."""
    modules = []
    for name in BUTTON_MODULES:
        try:
            mod = importlib.import_module(f"buttons.{name}")
            modules.append(mod)
        except Exception as e:
            print(f"[buttons] failed to load {name}: {e}")
    return modules

def get_handler_for_state(state):
    """Find button module handling a specific state."""
    for mod in get_all_buttons():
        if hasattr(mod, "handles_state") and mod.handles_state(state):
            return mod
    return None
