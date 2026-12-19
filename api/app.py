import hmac
import os
import secrets
import shutil
import socket
import time
from functools import wraps

import redis
from flask import Flask, jsonify, redirect, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

# ==========================================
# 1. CONFIG & SECURITY HARDENING
# ==========================================
APP_VERSION = "v3.3"
START_TIME = time.monotonic()

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

redis_client = redis.Redis(
    host=os.environ.get("REDIS_HOST", "redis"),
    port=int(os.environ.get("REDIS_PORT", 6379)),
    password=os.environ.get("REDIS_PASSWORD"),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)

ALLOWED_ADMIN_PREFIXES = ("192.168.", "127.0.0.1", "10.", "172.")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin").strip().lower()
ADMIN_PASS = os.environ.get("ADMIN_PASS", "").strip()


def is_trusted_network() -> bool:
    client_ip = request.remote_addr or ""
    return client_ip.startswith(ALLOWED_ADMIN_PREFIXES)


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not is_trusted_network():
            return "Forbidden", 403
        if not session.get("auth_v3"):
            return redirect("/admin/login")
        return view_func(*args, **kwargs)
    return wrapped


# ==========================================
# 2. METRICS & SYSTEM TELEMETRY
# ==========================================
def get_metrics() -> tuple:
    load_1m, _, _ = os.getloadavg()
    cores = os.cpu_count() or 1
    cpu_pct = round(min((load_1m / cores) * 100, 100.0), 1)

    mem_total = mem_avail = 1
    with open("/proc/meminfo", "r", encoding="utf-8") as f:
        found = 0
        for line in f:
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1]) * 1024
                found += 1
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1]) * 1024
                found += 1
            if found == 2:
                break

    mem_used = mem_total - mem_avail
    mem_pct = round((mem_used / mem_total) * 100, 1)

    disk = shutil.disk_usage("/")
    disk_pct = round((disk.used / disk.total) * 100, 1)

    gb = 1024 ** 3
    return (
        cpu_pct,
        round(load_1m, 2),
        cores,
        mem_pct,
        round(mem_used / gb, 2),
        round(mem_total / gb, 2),
        round(disk.free / gb, 1),
        round(disk.total / gb, 1),
        disk_pct,
    )


# ==========================================
# 3. SINGLE-FILE EMBEDDED TEMPLATES (PRECOMPILED)
# ==========================================
TPL_INDEX = app.jinja_env.from_string("""<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Maks DevOps</title>
  <style>
    body { background:#0b0f19; color:#00ffcc; font-family:monospace; text-align:center; padding:10% 15px; margin:0; }
    .badge { border:1px solid #00ffcc; padding:6px 12px; border-radius:6px; display:inline-block; margin:20px 0; }
    a { text-decoration:none; margin:0 15px; }
  </style>
</head>
<body>
  <h1>🚀 MAKS 3-TIER CLUSTER: {{ version }} ONLINE</h1>
  <h2>Счётчик из Redis: <span style="color:#ff66cc;">{{ hits }}</span></h2>
  <p>Узел: <b>{{ hostname }}</b></p>
  <div class="badge">🛡️ PUBLIC GUEST (READ-ONLY)</div>
  <p>
    <a href="/health" style="color:#66aaff;">[Healthcheck]</a>
    <a href="/admin" style="color:#ffaa00;">[Control Center]</a>
  </p>
</body>
</html>""")

TPL_LOGIN = app.jinja_env.from_string("""<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Login</title>
  <style>
    body { background:#090d16; color:#fff; font-family:monospace; display:flex; justify-content:center; align-items:center; min-height:100vh; margin:0; padding:15px; }
    .card { background:#111827; border:1px solid #1f2937; border-radius:12px; padding:25px; width:100%; max-width:320px; text-align:center; }
    input { width:100%; box-sizing:border-box; padding:12px; margin-bottom:12px; border-radius:6px; border:1px solid #334155; background:#0f172a; color:#fff; font-size:15px; }
    button { width:100%; padding:12px; border-radius:6px; border:none; background:#00ffcc; color:#090d16; font-weight:bold; cursor:pointer; font-size:15px; }
  </style>
</head>
<body>
  <form method="post" class="card">
    <h2 style="color:#00ffcc; margin-top:0;">🛡️ ADMIN LOGIN</h2>
    {% if err %}<p style="color:#ff4d6d;">❌ {{ err }}</p>{% endif %}
    <input name="u" placeholder="Логин" autocapitalize="none" required>
    <input name="p" type="password" placeholder="Пароль" required>
    <button type="submit">Войти</button>
  </form>
</body>
</html>""")

TPL_ADMIN = app.jinja_env.from_string("""<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Control Center</title>
  <style>
    body { background:#090d16; color:#e2e8f0; font-family:monospace; margin:0; padding:20px; }
    .wrap { max-width:720px; margin:0 auto; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:15px; margin:20px 0; }
    .box { background:#111827; border:1px solid #1f2937; border-radius:10px; padding:16px; }
    .val { font-size:22px; color:#00ffcc; font-weight:bold; margin:8px 0; }
    .btn { padding:10px 16px; border-radius:6px; border:none; font-family:monospace; font-weight:bold; cursor:pointer; margin-right:10px; }
    .btn-warn { background:#ff4d6d; color:#fff; }
    .btn-sec { background:#334155; color:#fff; text-decoration:none; display:inline-block; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1 style="color:#ffaa00;">⚙️ CONTROL CENTER ({{ version }})</h1>
    <p>Узел: <b>{{ hostname }}</b> | Uptime: <b>{{ uptime }}s</b> | Redis Hits: <b style="color:#ff66cc;">{{ hits }}</b></p>
    <div class="grid">
      <div class="box"><div>CPU LOAD</div><div class="val">{{ m[0] }}%</div><div>LA: {{ m[1] }} ({{ m[2] }} cores)</div></div>
      <div class="box"><div>MEMORY</div><div class="val">{{ m[3] }}%</div><div>{{ m[4] }} / {{ m[5] }} GB</div></div>
      <div class="box"><div>DISK (/)</div><div class="val">{{ m[8] }}%</div><div>Free: {{ m[6] }} / {{ m[7] }} GB</div></div>
    </div>
    <form method="post" action="/admin/reset" style="display:inline;">
      <input type="hidden" name="csrf" value="{{ csrf }}">
      <button type="submit" class="btn btn-warn">🔄 Сбросить счётчик Redis</button>
    </form>
    <form method="post" action="/admin/logout" style="display:inline;">
      <input type="hidden" name="csrf" value="{{ csrf }}">
      <button type="submit" class="btn btn-sec">🚪 Выйти</button>
    </form>
    <a href="/" class="btn btn-sec">🏠 На главную</a>
  </div>
</body>
</html>""")


# ==========================================
# 4. ROUTES
# ==========================================
@app.route("/")
def index():
    try:
        hits = redis_client.incr("hits")
    except redis.RedisError:
        hits = "N/A"
    return TPL_INDEX.render(version=APP_VERSION, hits=hits, hostname=socket.gethostname())


@app.route("/health")
def health():
    uptime = int(time.monotonic() - START_TIME)
    try:
        redis_client.ping()
        return jsonify(status="healthy", version=APP_VERSION, redis="connected", uptime=uptime), 200
    except redis.RedisError as exc:
        return jsonify(status="degraded", version=APP_VERSION, redis="disconnected", error=str(exc), uptime=uptime), 503


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if not is_trusted_network():
        return "Forbidden", 403

    err = ""
    if request.method == "POST":
        u_in = request.form.get("u", "").strip().lower()
        p_in = request.form.get("p", "").strip()

        user_ok = hmac.compare_digest(u_in, ADMIN_USER)
        pass_ok = bool(ADMIN_PASS) and hmac.compare_digest(p_in, ADMIN_PASS)

        if user_ok and pass_ok:
            session.clear()
            session["auth_v3"] = True
            session["csrf"] = secrets.token_hex(16)
            return redirect("/admin")

        err = "Неверный логин или пароль"

    return TPL_LOGIN.render(err=err)


@app.route("/admin")
@login_required
def admin_panel():
    try:
        hits = redis_client.get("hits") or 0
    except redis.RedisError:
        hits = "N/A"
    return TPL_ADMIN.render(
        version=APP_VERSION,
        hostname=socket.gethostname(),
        uptime=int(time.monotonic() - START_TIME),
        hits=hits,
        m=get_metrics(),
        csrf=session.get("csrf", ""),
    )


@app.route("/admin/reset", methods=["POST"])
@login_required
def admin_reset():
    if not hmac.compare_digest(request.form.get("csrf", ""), session.get("csrf", "")):
        return "Invalid CSRF token", 403
    try:
        redis_client.set("hits", 0)
    except redis.RedisError:
        pass
    return redirect("/admin")


@app.route("/admin/logout", methods=["POST"])
@login_required
def admin_logout():
    if not hmac.compare_digest(request.form.get("csrf", ""), session.get("csrf", "")):
        return "Invalid CSRF token", 403
    session.clear()
    return redirect("/")
