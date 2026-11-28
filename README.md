# 🚀 3-Tier Microservices Production Lab (`devops-3tier-lab`)

![OS](https://shields.io)
![Compose](https://shields.io)
![Nginx](https://shields.io)
![Python](https://shields.io)
![Redis](https://shields.io)

Эталонный учебно-боевой стенд трёхзвенной микросервисной архитектуры (**Infrastructure as Code**), развёрнутый на **РЕД ОС 7.3 (RHEL-based)** с использованием **Podman / Docker Compose** и **Git**.

## 🏗 Архитектура кластера

```text
[ Client / Browser ] ──▶ [ Nginx Reverse Proxy (:80) ] ──▶ [ Python Flask API (:5000) ] ──▶ [ Redis DB (:6379) ]
```

* **Web / Reverse Proxy (`nginx`):** Единая точка входа на порту `80`, проксирование HTTP-запросов во внутреннюю изолированную сеть контейнеров.
* **Backend API (`api`):** Микросервис на Python (Flask), собранный поверх минималистичного образа **Alpine Linux**.
* **In-Memory Storage (`redis`):** Изолированное хранилище состояния (счётчик запросов в реальном времени) без публикации портов наружу.

## ⚡ Быстрый запуск (Deploy за 10 секунд)

```bash
git clone https://github.com
cd devops-3tier-lab
docker-compose up -d --build
```
