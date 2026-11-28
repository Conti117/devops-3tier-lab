from flask import Flask
import redis, socket

app = Flask(__name__)
r = redis.Redis(host='redis', port=6379, decode_responses=True)

@app.route('/')
def index():
    hits = r.incr('hits')
    return f"""
    <html><head><meta charset="UTF-8"><title>Maks 3-Tier DevOps</title></head>
    <body style="background:#0b0f19;color:#00ffcc;font-family:monospace;text-align:center;padding-top:10%;">
      <h1>🚀 MAKS 3-TIER CLUSTER: v3.0 ONLINE</h1>
      <h2>Счётчик запросов из Redis: <span style="color:#ff66cc;">{hits}</span></h2>
      <p>Обработано контейнером: <b>{socket.gethostname()}</b></p>
      <p style="color:#8899aa;">Стек: Chrome -> Nginx Reverse Proxy -> Python Flask -> Redis DB</p>
    </body></html>
    """

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
