from flask import Flask, jsonify, redirect, url_for, request, session
import redis, socket, shutil, time, os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "maks-devops-ultra-secret-2026")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
r = redis.Redis(host='redis', port=6379, decode_responses=True)
START_TIME = time.time()

def get_metrics():
    l1, _, _ = os.getloadavg()
    cores = os.cpu_count() or 1
    cpu = round(min((l1 / cores) * 100, 100.0), 1)
    mt = ma = 1
    for line in open('/proc/meminfo'):
        if line.startswith('MemTotal:'): mt = int(line.split()[1]) * 1024
        elif line.startswith('MemAvailable:'): ma = int(line.split()[1]) * 1024
    mpct = round(((mt - ma) / mt) * 100, 1)
    d = shutil.disk_usage('/')
    dpct = round((d.used / d.total) * 100, 1)
    return cpu, l1, cores, mpct, round((mt-ma)/1024**3, 2), round(mt/1024**3, 2), dpct, round(d.free/1024**3, 1), round(d.total/1024**3, 1)

@app.route('/')
def index():
    hits = r.incr('hits')
    return f"""<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Maks DevOps</title></head>
    <body style="background:#0b0f19;color:#00ffcc;font-family:monospace;text-align:center;padding:10% 15px;">
      <h1>🚀 MAKS 3-TIER CLUSTER: v3.3 ONLINE</h1>
      <h2>Счётчик из Redis: <span style="color:#ff66cc;">{hits}</span></h2>
      <p>Узел: <b>{socket.gethostname()}</b></p>
      <div style="margin:20px 0;"><span style="border:1px solid #00ffcc;padding:6px 12px;border-radius:6px;">🛡️ PUBLIC GUEST (READ-ONLY)</span></div>
      <p><a href="/health" style="color:#66aaff;margin-right:15px;">[Healthcheck]</a><a href="/admin" style="color:#ffaa00;margin-left:15px;">[🎛️ Control Center]</a></p>
    </body></html>"""

@app.route('/health')
def health():
    r.ping()
    return jsonify(status="healthy", version="v3.3", redis="connected", uptime=int(time.time()-START_TIME))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if not request.host.startswith(("192.168.", "127.0.0.1")): return "Forbidden", 403
    err = ""
    if request.method == 'POST':
        u_in = request.form.get('u', '').strip().lower()
        p_in = request.form.get('p', '').strip()
        u_env = os.environ.get('ADMIN_USER', 'admin').strip().lower()
        p_env = os.environ.get('ADMIN_PASS', '').strip()
        if p_env and u_in == u_env and p_in == p_env:
            session.clear()
            session['auth_v3'] = True
            return redirect('/admin')
        err = "<p style='color:#ff4d6d;'>❌ Неверный логин или пароль</p>"
    return f"""<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Login</title></head>
    <body style="background:#090d16;color:#fff;font-family:monospace;display:flex;justify-content:center;align-items:center;min-height:100vh;margin:0;padding:15px;">
      <form method="post" style="background:#111827;border:1px solid #1f2937;border-radius:12px;padding:25px;width:100%;max-width:320px;text-align:center;">
        <h2 style="color:#00ffcc;margin-top:0;">🔐 ADMIN LOGIN</h2>{err}
        <input name="u" placeholder="Логин" autocapitalize="none" required style="width:100%;box-sizing:border-box;padding:12px;margin-bottom:12px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:15px;">
        <input name="p" type="password" placeholder="Пароль" required style="width:100%;box-sizing:border-box;padding:12px;margin-bottom:16px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:15px;">
        <button type="submit" style="width:100%;padding:12px;border:none;border-radius:6px;background:#00ffcc;color:#000;font-weight:bold;font-size:15px;">Войти →</button>
      </form>
    </body></html>"""

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect('/')

@app.route('/admin')
def admin_panel():
    if not request.host.startswith(("192.168.", "127.0.0.1")): return "Forbidden", 403
    if not session.get('auth_v3'): return redirect('/admin/login')
    hits = r.get('hits') or 0
    ri = r.info()
    cpu, l1, cores, mpct, mu, mt, dpct, df, dt = get_metrics()
    return f"""<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="15"><title>Control Center</title>
    <style>body{{background:#090d16;color:#e2e8f0;font-family:monospace;padding:16px;margin:0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:18px 0}}.card{{background:#111827;border:1px solid #1f2937;border-radius:10px;padding:15px}}.val{{font-size:22px;font-weight:bold;color:#00ffcc}}.sub{{font-size:12px;color:#94a3b8;margin-top:5px}}.btn{{width:100%;padding:12px;border:none;border-radius:6px;font-family:monospace;font-weight:bold;margin-bottom:10px;cursor:pointer}}</style></head>
    <body>
      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;">
        <b style="color:#00ffcc;font-size:16px;">🎛️ CONTROL CENTER v3.3</b>
        <a href="/admin/logout" style="color:#f87171;text-decoration:none;">[Выйти]</a>
      </div>
      <div class="grid">
        <div class="card"><div>⚡ CPU</div><div class="val">{cpu}%</div><div class="sub">Load: {round(l1,2)} • Ядер: {cores}</div></div>
        <div class="card"><div>🧠 RAM</div><div class="val">{mpct}%</div><div class="sub">{mu} / {mt} ГБ</div></div>
        <div class="card"><div>💾 ДИСК</div><div class="val">{dpct}%</div><div class="sub">Свободно {df} / {dt} ГБ</div></div>
        <div class="card"><div>🗄️ REDIS</div><div class="val" style="color:#ff66cc;">{hits} хитов</div><div class="sub">Память: {ri.get('used_memory_human')} • Аптайм: {ri.get('uptime_in_seconds')}с</div></div>
      </div>
      <div class="card">
        <form action="/admin/backup" method="post"><button class="btn" style="background:#059669;color:#fff;">💾 Сделать снимок Redis (BGSAVE)</button></form>
        <form action="/admin/reset" method="post"><button class="btn" style="background:#e11d48;color:#fff;">♻️ Сбросить счётчик хитов</button></form>
        <div style="text-align:center;margin-top:8px;"><a href="/" style="color:#00ffcc;">← На главную витрину</a></div>
      </div>
    </body></html>"""

@app.route('/admin/reset', methods=['POST'])
def admin_reset():
    if session.get('auth_v3'): r.set('hits', 0)
    return redirect('/admin')

@app.route('/admin/backup', methods=['POST'])
def admin_backup():
    if session.get('auth_v3'): r.bgsave()
    return redirect('/admin')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
