# 🚀 3-Tier Microservices Production Lab (`devops-3tier-lab`)

Эталонный учебно-боевой стенд трёхзвенной микросервисной архитектуры (Infrastructure as Code), развёрнутый на **РЕД ОС 7.3 (RHEL-based)** с использованием **Podman / Docker Compose** и **Git**.

## 🏗 Архитектура кластера

```text
[ Client / Browser ] ──▶ [ Nginx Reverse Proxy (:80) ] ──▶ [ Python Flask API (:5000) ] ──▶ [ Redis DB (:6379) ]
```

* **Web / Reverse Proxy (`nginx`):** Единая точка входа на порту `80`, проксирование HTTP-запросов во внутреннюю изолированную сеть контейнеров.
* **Backend API (`api`):** Микросервис на Python (Flask), собранный поверх минималистичного образа **Alpine Linux**.
* **In-Memory Storage (`redis`):** Изолированное хранилище состояния (счётчик запросов в реальном времени) без публикации портов наружу.

## 🛠 Стек технологий
* **ОС:** РЕД ОС 7.3 («Муром»), SELinux (`Enforcing`)
* **Контейнеризация и оркестрация:** Podman / Docker CLI, Docker Compose
* **Веб-сервер и бэкенд:** Nginx, Python 3, Flask, Redis
* **Контроль версий:** Git (Conventional Commits)

## ⚡ Быстрый запуск (Deploy за 10 секунд)

```bash
git clone https://github.com
cd devops-3tier-lab
docker-compose up -d --build
```
