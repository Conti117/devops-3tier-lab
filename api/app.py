from flask import Flask, request, session, redirect, render_template_string
import os, redis, subprocess, time

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fallback_dev_secret_key_change_me")

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "")
r = redis.Redis(host='redis', port=6379, decode_responses=True, socket_connect_timeout=2)

def is_local():
    return request.host.startswith(("192.168.", "127.0.0.1"))

LOGIN_HTML = """
<!doctype html><html><head><meta charset="utf-8"><title>Admin Login</title>
<style>body{background:#0f172a;color:#f8fafc;font-family:sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}
form{background:#1e293b;padding:30px;border-radius:12px;border:1px solid #334155;width:300px}
input{width:100%;padding:10px;margin:10px 0;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff;box-sizing:border-box}
button{width:100%;padding:10px;background:#3b82f6;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer}</style></head>
<body><form method="post"><h3>🔐 CONTROL CENTER LOGIN</h3>
{% if err %}<p style="color:#f87171">{{err}}</p>{% endif %}
<input name="u" placeholder="Логин" required autocomplete="off">
<input name="p" type="password" placeholder="Пароль" required>
<button type="submit">Войти</button></form></body></html>
"""

@app.route('/')
def index():
    try:
        hits = r.incr('hits')
        db_status = "ONLINE"
    except Exception:
        hits = "N/A"
        db_status = "OFFLINE"
    admin_btn = '<a href="/admin" style="color:#38bdf8;text-decoration:none;border:1px solid #38bdf8;padding:6px 12px;border-radius:6px">🎛️ Control Center</a>' if is_local() else ''
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Maks 3-Tier Cluster</title>
    <style>body{{background:#0b0f19;color:#e2e8f0;font-family:monospace;padding:40px}}.box{{max-width:650px;margin:auto;background:#111827;padding:30px;border-radius:12px;border:1px solid #1f2937}}</style></head>
    <body><div class="box"><h2>🚀 MAKS 3-TIER CLUSTER: v3.3 ONLINE</h2>
    <p>Backend API: <b>OK</b> | Redis DB: <b>{db_status}</b> | Visits: <b>{hits}</b></p><br>{admin_btn}</div></body></html>"""

@app.route('/health')
def health():
    return {"status": "healthy"}, 200

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if not is_local(): return "Forbidden", 403
    err = ""
    if request.method == 'POST':
        if ADMIN_PASS and request.form.get('u') == ADMIN_USER and request.form.get('p') == ADMIN_PASS:
            session.clear()
            session['auth_v3'] = True
            return redirect('/admin')
        err = "Неверный логин или пароль"
    return render_template_string(LOGIN_HTML, err=err)

@app.route('/admin/logout', methods=['POST'])
def admin_logout():
    session.clear()
    return redirect('/admin/login')

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not is_local(): return "Forbidden", 403
    if not session.get('auth_v3'): return redirect('/admin/login')
    msg = ""
    if request.method == 'POST':
        act = request.form.get('act')
        if act == 'bgsave':
            r.bgsave()
            msg = f"✅ Снимок Redis BGSAVE запущен ({time.strftime('%H:%M:%S')})"
        elif act == 'flush_hits':
            r.set('hits', 0)
            msg = "✅ Счётчик визитов сброшен в 0"
    try:
        load = open('/proc/loadavg').read().split()[:3]
        mem = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo') if ':' in l}
        ram_used = round((mem['MemTotal'] - mem['MemAvailable']) / 1024, 1)
        ram_total = round(mem['MemTotal'] / 1024, 1)
        keys = r.dbsize()
        last_save = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r.lastsave()))
    except Exception as e:
        load, ram_used, ram_total, keys, last_save = ["err"], 0, 0, "err", str(e)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15"><title>Control Center v3.3</title>
    <style>body{{background:#090d16;color:#e2e8f0;font-family:monospace;padding:30px}}.card{{max-width:720px;margin:auto;background:#111827;padding:25px;border-radius:12px;border:1px solid #374151}}
    button{{padding:10px 16px;border-radius:6px;border:none;cursor:pointer;font-weight:bold;margin-right:10px}}.btn-blue{{background:#2563eb;color:#fff}}.btn-red{{background:#dc2626;color:#fff}}</style></head>
    <body><div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><h2>🎛️ DEVOPS CONTROL CENTER v3.3</h2>
    <form method="post" action="/admin/logout" style="margin:0"><button class="btn-red">🚪 Выйти</button></form></div>
    <p style="color:#4ade80">{msg}</p>
    <p>📊 CPU Load (1/5/15m): <b>{' / '.join(load)}</b></p>
    <p>🧠 RAM Usage: <b>{ram_used} MB / {ram_total} MB</b></p>
    <p>💾 Redis Keys: <b>{keys}</b> | Last RDB Save: <b>{last_save}</b></p><hr style="border-color:#1f2937"><br>
    <form method="post" style="display:inline"><input type="hidden" name="act" value="bgsave"><button class="btn-blue">💾 Снимок Redis (BGSAVE)</button></form>
    <form method="post" style="display:inline"><input type="hidden" name="act" value="flush_hits"><button class="btn-red">🧹 Сбросить счётчик</button></form>
    </div></body></html>"""

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
