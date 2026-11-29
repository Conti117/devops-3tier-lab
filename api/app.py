from flask import Flask, jsonify, redirect, url_for
import redis, socket, shutil, time, os

app = Flask(__name__)
r = redis.Redis(host='redis', port=6379, decode_responses=True)
START_TIME = time.time()

def get_sys_metrics():
    load1, load5, load15 = os.getloadavg()
    cpu_cores = os.cpu_count() or 1
    cpu_pct = round(min((load1 / cpu_cores) * 100, 100.0), 1)
    mem_total = mem_avail = 1
    with open('/proc/meminfo') as f:
        for line in f:
            if line.startswith('MemTotal:'):
                mem_total = int(line.split()[1]) * 1024
            elif line.startswith('MemAvailable:'):
                mem_avail = int(line.split()[1]) * 1024
    mem_used = mem_total - mem_avail
    mem_pct = round((mem_used / mem_total) * 100, 1)
    disk = shutil.disk_usage('/')
    disk_pct = round((disk.used / disk.total) * 100, 1)
    return cpu_pct, load1, cpu_cores, mem_pct, mem_used, mem_total, disk_pct, disk.free, disk.total

@app.route('/')
def index():
    hits = r.incr('hits')
    return f"""
    <html><head><meta charset="UTF-8"><title>Maks 3-Tier DevOps</title></head>
    <body style="background:#0b0f19;color:#00ffcc;font-family:monospace;text-align:center;padding-top:8%;">
      <h1>🚀 MAKS 3-TIER CLUSTER: v3.2 ONLINE</h1>
      <h2>Счётчик запросов из Redis: <span style="color:#ff66cc;">{hits}</span></h2>
      <p>Обработано контейнером: <b>{socket.gethostname()}</b></p>
      <p style="color:#8899aa;">Стек: Client -> Tuna HTTPS -> Nginx WAF (5r/s) -> Flask API -> Redis DB</p>
      <div style="margin-top:25px;">
        <span style="border:1px solid #00ffcc;padding:6px 14px;border-radius:6px;font-size:13px;">
          🛡️ РЕЖИМ: PUBLIC GUEST (READ-ONLY)
        </span>
      </div>
      <p style="margin-top:30px;font-size:13px;">
        <a href="/health" style="color:#66aaff;margin-right:15px;">[Healthcheck JSON]</a>
        <a href="/admin" style="color:#ffaa00;">[🎛️ DevOps Control Center]</a>
      </p>
    </body></html>
    """

@app.route('/health')
def health():
    try:
        r.ping()
        return jsonify(
            status="healthy",
            version="v3.2",
            service="maks-api",
            redis="connected",
            uptime_sec=int(time.time() - START_TIME),
            container=socket.gethostname()
        ), 200
    except Exception as e:
        return jsonify(status="unhealthy", error=str(e)), 503

@app.route('/admin')
def admin_panel():
    hits = r.get('hits') or 0
    r_info = r.info()
    used_mem = r_info.get('used_memory_human', 'N/A')
    r_clients = r_info.get('connected_clients', 1)
    r_uptime = r_info.get('uptime_in_seconds', 0)

    cpu_pct, load1, cpu_cores, mem_pct, mem_used, mem_total, disk_pct, disk_free, disk_total = get_sys_metrics()
    api_uptime = int(time.time() - START_TIME)

    return f"""
    <html>
    <head>
      <meta charset="UTF-8">
      <meta http-equiv="refresh" content="5">
      <title>DevOps Control Center | Maks Cluster</title>
      <style>
        body {{ background:#090d16; color:#e2e8f0; font-family:monospace; margin:0; padding:25px; }}
        .header {{ display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:15px; margin-bottom:25px; }}
        .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap:18px; margin-bottom:25px; }}
        .card {{ background:#111827; border:1px solid #1f2937; border-radius:10px; padding:18px; }}
        .card h3 {{ margin:0 0 12px 0; color:#38bdf8; font-size:15px; }}
        .val {{ font-size:24px; font-weight:bold; color:#00ffcc; }}
        .sub {{ font-size:12px; color:#94a3b8; margin-top:6px; }}
        .bar-bg {{ background:#1e293b; height:8px; border-radius:4px; margin-top:10px; overflow:hidden; }}
        .bar-fill {{ background:linear-gradient(90deg, #00ffcc, #38bdf8); height:100%; }}
        .btn {{ border:none; padding:11px 18px; border-radius:6px; font-family:monospace; font-size:13px; cursor:pointer; font-weight:bold; margin-right:10px; }}
        .btn-red {{ background:#e11d48; color:white; }}
        .btn-green {{ background:#059669; color:white; }}
        .badge {{ background:#064e3b; color:#34d399; padding:4px 10px; border-radius:12px; font-size:12px; }}
        table {{ width:100%; border-collapse:collapse; margin-top:10px; font-size:13px; }}
        th, td {{ text-align:left; padding:10px; border-bottom:1px solid #1e293b; }}
        th {{ color:#94a3b8; }}
      </style>
    </head>
    <body>
      <div class="header">
        <div>
          <h1 style="margin:0;color:#00ffcc;">🎛️ MAKS DEVOPS CONTROL CENTER <span style="font-size:14px;color:#fbbf24;">v3.2</span></h1>
          <div class="sub">Автообновление каждые 5 сек • Защищено HTTP Basic Auth</div>
        </div>
        <div><span class="badge">● CLUSTER HEALTHY</span></div>
      </div>

      <div class="grid">
        <div class="card">
          <h3>⚡ ЗАГРУЗКА CPU</h3>
          <div class="val">{cpu_pct}%</div>
          <div class="bar-bg"><div class="bar-fill" style="width:{cpu_pct}%;"></div></div>
          <div class="sub">Load Avg (1m): {round(load1, 2)} • Ядер: {cpu_cores}</div>
        </div>

        <div class="card">
          <h3>🧠 ОПЕРАТИВНАЯ ПАМЯТЬ (RAM)</h3>
          <div class="val">{mem_pct}%</div>
          <div class="bar-bg"><div class="bar-fill" style="width:{mem_pct}%;"></div></div>
          <div class="sub">{round(mem_used / 1024**3, 2)} ГБ / {round(mem_total / 1024**3, 2)} ГБ</div>
        </div>

        <div class="card">
          <h3>💾 ДИСКОВОЕ ПРОСТРАНСТВО (/)</h3>
          <div class="val">{disk_pct}%</div>
          <div class="bar-bg"><div class="bar-fill" style="width:{disk_pct}%;"></div></div>
          <div class="sub">Свободно: {round(disk_free / 1024**3, 1)} ГБ из {round(disk_total / 1024**3, 1)} ГБ</div>
        </div>

        <div class="card">
          <h3>🗄️ REDIS DATA TIER</h3>
          <div class="val" style="color:#ff66cc;">{hits} <span style="font-size:14px;color:#94a3b8;">хитов</span></div>
          <div class="sub">Память: {used_mem} • Клиентов: {r_clients} • Аптайм: {r_uptime}с</div>
        </div>
      </div>

      <div class="card" style="margin-bottom:25px;">
        <h3>🐳 УЗЛЫ КЛАСТЕРА (3-TIER ARCHITECTURE)</h3>
        <table>
          <tr><th>Сервис</th><th>Контейнер</th><th>Роль / Порт</th><th>Статус</th></tr>
          <tr><td><b>Web Edge</b></td><td>maks-web</td><td>Nginx Reverse Proxy + WAF (:80)</td><td><span class="badge">ONLINE</span></td></tr>
          <tr><td><b>App Logic</b></td><td>{socket.gethostname()}</td><td>Python Flask API (:5000) • Аптайм {api_uptime}с</td><td><span class="badge">ONLINE</span></td></tr>
          <tr><td><b>Data Store</b></td><td>maks-redis</td><td>Redis In-Memory DB (:6379)</td><td><span class="badge">ONLINE</span></td></tr>
        </table>
      </div>

      <div class="card">
        <h3>🛠️ УПРАВЛЕНИЕ КЛАСТЕРОМ</h3>
        <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">
          <form action="/admin/backup" method="post" style="margin:0;">
            <button type="submit" class="btn btn-green">💾 Сделать снимок Redis (BGSAVE)</button>
          </form>
          <form action="/admin/reset" method="post" style="margin:0;">
            <button type="submit" class="btn btn-red">♻️ Сбросить счётчик хитов (RESET)</button>
          </form>
          <a href="/health" target="_blank" style="color:#38bdf8;padding:11px 15px;text-decoration:none;">📊 Открыть JSON Healthcheck</a>
          <a href="/" style="color:#00ffcc;padding:11px 15px;text-decoration:none;">← На публичную витрину</a>
        </div>
      </div>
    </body>
    </html>
    """

@app.route('/admin/reset', methods=['POST'])
def admin_reset():
    r.set('hits', 0)
    return redirect(url_for('admin_panel'))

@app.route('/admin/backup', methods=['POST'])
def admin_backup():
    try:
        r.bgsave()
    except Exception:
        pass
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
