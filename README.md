# 🚀 Maks 3-Tier DevOps Cluster (`v3.1`)

Отказоустойчивый трёхзвенный веб-кластер на базе **РЕД ОС** и **Rootless Podman** с разделением ролей доступа (Public Guest / Admin), защитой от флуда (Rate Limiting), автоматическим восстановлением после перезагрузки и безопасным HTTPS-туннелем.

## 🏗 Архитектура стека
```text
Client (HTTPS) ──▶ Reverse Tunnel ──▶ Nginx Reverse Proxy (:80)
                                          ├── GET /        ──▶ Rate Limit (5r/s) ──▶ Flask API (:5000) ──▶ Redis DB (:6379)
                                          ├── GET /health  ──▶ Healthcheck JSON
                                          └── /admin       ──▶ HTTP Basic Auth ──▶ Admin Control Panel
```

## 🛡️ Безопасность и DevOps-практики
* **Rootless / Daemonless Containers:** запуск под непривилегированным пользователем `admin` (без прав `sudo`) с SELinux-изоляцией томов (`:ro,Z`).
* **Auto-Recovery:** политика `restart: unless-stopped` + пользовательский `systemd` сервис (`podman-restart.service` + `enable-linger`) для автоматического старта кластера после перезагрузки ОС без входа пользователя.
* **Nginx Hardening & RBAC:**
  * Ограничение HTTP-методов (`limit_except GET HEAD`) для публичной витрины.
  * Защита от L7-флуда и накрутки (`limit_req_zone` — `5r/s`, статус `429`).
  * Скрытие версии веб-сервера (`server_tokens off`) и заголовки безопасности (`X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`).
  * Закрытая паролем админ-зона `/admin` (`HTTP Basic Auth`, `.htpasswd` исключён из Git).
* **Observability & Backups:** эндпоинт `/health` для мониторинга связности API ↔ Redis, резервное копирование данных и CI/CD пайплайн.

## ⚡ Быстрый запуск
```bash
# Создание файла паролей для админ-панели /admin
python3 -c 'import crypt; print("admin:" + crypt.crypt("YourStrongPassword", crypt.mksalt(crypt.METHOD_SHA512)))' > nginx/.htpasswd

# Сборка и запуск кластера
docker compose up -d --build
```
