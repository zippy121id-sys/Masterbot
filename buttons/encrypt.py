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
        temp_dir = tempfile.mkdtemp
