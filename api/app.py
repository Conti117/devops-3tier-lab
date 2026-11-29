from flask import Flask, request, session, redirect, render_template_string
import os, redis, time

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fallback_dev_secret_key_change_me")

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "")
r = redis.Redis(host='redis', port=6379, decode_responses=True, socket_connect_timeout=2)

def is_local():
    return request.host.startswith(("192.168.", "127.0.0.1"))

LOGIN_HTML = """
<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Control Center — Вход</title>
<style>
  body{background:radial-gradient(circle at top,#1e293b,#090d16);color:#f8fafc;font-family:'Segoe UI',system-ui,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}
  .box{background:rgba(17,24,39,.9);backdrop-filter:blur(12px);padding:36px;border-radius:16px;border:1px solid #334155;box-shadow:0 20px 50px rgba(0,0,0,.6);width:330px}
  h2{margin:0 0 8px;font-size:20px;color:#38bdf8;letter-spacing:.5px}
  p.sub{margin:0 0 20px;font-size:13px;color:#94a3b8}
  input{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box;font-size:14px}
  input:focus{outline:none;border-color:#38bdf8}
  button{width:100%;padding:12px;margin-top:12px;background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff;border:none;border-radius:8px;font-weight:700;cursor:pointer;font-size:14px}
  button:hover{opacity:.92}
  .err{background:rgba(239,68,68,.15);border:1px solid #ef4444;color:#fca5a5;padding:10px;border-radius:8px;font-size:13px;margin-bottom:12px}
</style></head>
<body><form class="box" method="post">
  <h2>🔐 CONTROL CENTER v3.3</h2>
  <p class="sub">Zero-Trust контур управления кластером</p>
  {% if err %}<div class="err">{{err}}</div>{% endif %}
  <input name="u" placeholder="Логин администратора" required autocomplete="off">
  <input name="p" type="password" placeholder="Секретный пароль" required>
  <button type="submit">Авторизоваться →</button>
</form></body></html>
"""

@app.route('/')
def index():
    t0 = time.time()
    try:
        hits = r.incr('hits')
        ping_ms = round((time.time() - t0) * 1000, 2)
        db_status = f"ONLINE ({ping_ms} ms)"
        badge_color = "#10b981"
    except Exception:
        hits = "N/A"
        db_status = "OFFLINE"
        badge_color = "#ef4444"
    admin_btn = '<a href="/admin" style="display:inline-block;margin-top:18px;color:#38bdf8;text-decoration:none;border:1px solid #38bdf8;background:rgba(56,189,248,.1);padding:10px 18px;border-radius:8px;font-weight:600">🎛️ Открыть Control Center</a>' if is_local() else ''
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Maks 3-Tier Cluster</title>
    <style>body{{background:radial-gradient(circle at top,#111827,#050811);color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}}
    .card{{max-width:620px;width:90%;background:rgba(17,24,39,.85);padding:34px;border-radius:16px;border:1px solid #1f2937;box-shadow:0 20px 50px rgba(0,0,0,.5)}}
    .pill{{display:inline-block;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;background:rgba(16,185,129,.15);color:{badge_color};border:1px solid {badge_color}}}</style></head>
    <body><div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0;color:#f8fafc">🚀 MAKS 3-TIER CLUSTER</h2><span class="pill">v3.3 ONLINE</span></div>
      <p style="color:#94a3b8;margin-top:8px">Nginx WAF → Python Flask API → Redis In-Memory DB</p><hr style="border-color:#1f2937;margin:20px 0">
      <p>⚡ <b>Backend API:</b> <span style="color:#10b981">HEALTHY</span></p>
      <p>💾 <b>Redis Storage:</b> <span style="color:{badge_color}">{db_status}</span></p>
      <p>📈 <b>Всего визитов (Redis Counter):</b> <span style="font-size:20px;color:#38bdf8;font-weight:700">{hits}</span></p>
      {admin_btn}
    </div></body></html>"""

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
            msg = f"✅ Снимок Redis BGSAVE успешно создан ({time.strftime('%H:%M:%S')})"
        elif act == 'flush_hits':
            r.set('hits', 0)
            msg = "✅ Счётчик визитов сброшен в 0"
    try:
        load = open('/proc/loadavg').read().split()[:3]
        mem = {l.split(':'): int(l.split()) for l in open('/proc/meminfo') if ':' in l}
        ram_used = round((mem['MemTotal'] - mem['MemAvailable']) / 1024, 1)
        ram_total = round(mem['MemTotal'] / 1024, 1)
        ram_pct = min(100, round((ram_used / ram_total) * 100)) if ram_total else 0
        t0 = time.time()
        keys = r.dbsize()
        ping_ms = round((time.time() - t0) * 1000, 2)
        last_save = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r.lastsave()))
    except Exception as e:
        load, ram_used, ram_total, ram_pct, keys, ping_ms, last_save = ["err"], 0, 0, 0, "err", 0, str(e)

    alert_box = f'<div style="background:rgba(16,185,129,.15);border:1px solid #10b981;color:#6ee7b7;padding:12px 16px;border-radius:10px;margin-bottom:18px;font-weight:600">{msg}</div>' if msg else ''
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta http-equiv="refresh" content="15"><title>Control Center v3.3</title>
    <style>
      body{{background:radial-gradient(circle at top,#0f172a,#050811);color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif;padding:30px;margin:0}}
      .wrap{{max-width:820px;margin:auto}}
      .top{{display:flex;justify-content:space-between;align-items:center;background:rgba(17,24,39,.9);padding:20px 26px;border-radius:16px;border:1px solid #1f2937;margin-bottom:20px}}
      .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin-bottom:20px}}
      .tile{{background:rgba(17,24,39,.85);padding:20px;border-radius:14px;border:1px solid #1f2937}}
      .lbl{{font-size:12px;color:#94a3b8;text-transform:uppercase;letter-spacing:.6px}}
      .val{{font-size:22px;font-weight:700;color:#38bdf8;margin-top:6px}}
      .bar{{height:8px;background:#1e293b;border-radius:999px;overflow:hidden;margin-top:10px}}
      .fill{{height:100%;background:linear-gradient(90deg,#38bdf8,#2563eb);width:{ram_pct}%}}
      .actions{{background:rgba(17,24,39,.85);padding:22px 26px;border-radius:16px;border:1px solid #1f2937;display:flex;flex-wrap:wrap;gap:12px;align-items:center}}
      .btn{{padding:10px 18px;border-radius:8px;border:none;cursor:pointer;font-weight:700;font-size:13px;text-decoration:none;display:inline-flex;align-items:center;gap:6px}}
      .btn-blue{{background:linear-gradient(135deg,#2563eb,#0284c7);color:#fff}}
      .btn-red{{background:rgba(239,68,68,.18);border:1px solid #ef4444;color:#fca5a5}}
      .btn-ghost{{background:#1e293b;color:#cbd5e1;border:1px solid #334155}}
    </style></head>
    <body><div class="wrap">
      <div class="top">
        <div><h2 style="margin:0;color:#f8fafc">🎛️ DEVOPS CONTROL CENTER <span style="color:#38bdf8">v3.3</span></h2>
        <span style="font-size:12px;color:#64748b">Локальный защищённый контур • Автообновление 15с</span></div>
        <div style="display:flex;gap:10px">
          <a href="/" class="btn btn-ghost">🏠 На главную</a>
          <form method="post" action="/admin/logout" style="margin:0"><button class="btn btn-red">🚪 Выйти</button></form>
        </div>
      </div>
      {alert_box}
      <div class="grid">
        <div class="tile"><div class="lbl">📊 Нагрузка CPU (1 / 5 / 15 мин)</div><div class="val">{' / '.join(load)}</div></div>
        <div class="tile"><div class="lbl">🧠 Оперативная память ({ram_pct}%)</div><div class="val">{ram_used} / {ram_total} MB</div><div class="bar"><div class="fill"></div></div></div>
        <div class="tile"><div class="lbl">💾 Redis DB ({ping_ms} ms)</div><div class="val">{keys} ключей</div><div style="font-size:12px;color:#64748b;margin-top:6px">RDB: {last_save}</div></div>
      </div>
      <div class="actions">
        <form method="post" style="margin:0"><input type="hidden" name="act" value="bgsave"><button class="btn btn-blue">💾 Сделать снимок Redis (BGSAVE)</button></form>
        <form method="post" style="margin:0"><input type="hidden" name="act" value="flush_hits"><button class="btn btn-red">🧹 Сбросить счётчик визитов</button></form>
      </div>
    </div></body></html>"""

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
