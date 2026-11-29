from flask import Flask, jsonify, redirect, url_for
import redis, socket

app = Flask(__name__)
r = redis.Redis(host='redis', port=6379, decode_responses=True)

@app.route('/')
def index():
    hits = r.incr('hits')
    return f"""
    <html><head><meta charset="UTF-8"><title>Maks 3-Tier DevOps</title></head>
    <body style="background:#0b0f19;color:#00ffcc;font-family:monospace;text-align:center;padding-top:8%;">
      <h1>🚀 MAKS 3-TIER CLUSTER: v3.1 ONLINE</h1>
      <h2>Счётчик запросов из Redis: <span style="color:#ff66cc;">{hits}</span></h2>
      <p>Обработано контейнером: <b>{socket.gethostname()}</b></p>
      <p style="color:#8899aa;">Стек: Client -> Nginx Reverse Proxy (Rate-Limited) -> Python Flask -> Redis DB</p>
      <div style="margin-top:25px;">
        <span style="border:1px solid #00ffcc;padding:6px 14px;border-radius:6px;font-size:13px;">
          🛡️ РЕЖИМ: PUBLIC GUEST (READ-ONLY)
        </span>
      </div>
      <p style="margin-top:30px;font-size:13px;">
        <a href="/health" style="color:#66aaff;margin-right:15px;">[Healthcheck JSON]</a>
        <a href="/admin" style="color:#ffaa00;">[🔒 Admin Panel]</a>
      </p>
    </body></html>
    """

@app.route('/health')
def health():
    try:
        r.ping()
        return jsonify(status="healthy", service="maks-api", redis="connected", container=socket.gethostname()), 200
    except Exception as e:
        return jsonify(status="unhealthy", error=str(e)), 503

@app.route('/admin')
def admin_panel():
    hits = r.get('hits') or 0
    info = r.info('memory')
    used_mem = info.get('used_memory_human', 'N/A')
    return f"""
    <html><head><meta charset="UTF-8"><title>Admin Zone | Maks DevOps</title></head>
    <body style="background:#120d1d;color:#ffcc00;font-family:monospace;text-align:center;padding-top:8%;">
      <h1>🔐 ADMIN CONTROL PANEL (AUTHORIZED)</h1>
      <p>Контейнер API: <b>{socket.gethostname()}</b></p>
      <p>Текущий счётчик Redis: <b style="color:#00ffcc;">{hits}</b> | Память Redis: <b>{used_mem}</b></p>
      <form action="/admin/reset" method="post" style="margin-top:25px;">
        <button type="submit" style="background:#ff3366;color:white;border:none;padding:12px 24px;font-family:monospace;font-size:15px;cursor:pointer;border-radius:6px;">
          ♻️ Сбросить счётчик Redis (RESET)
        </button>
      </form>
      <p style="margin-top:30px;"><a href="/" style="color:#00ffcc;">← Вернуться на публичную витрину</a></p>
    </body></html>
    """

@app.route('/admin/reset', methods=['POST'])
def admin_reset():
    r.set('hits', 0)
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
