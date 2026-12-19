# 🚀 Maks 3-Tier DevOps Cluster (`v3.4`)

Отказоустойчивый трёхзвенный веб-кластер на базе **РЕД ОС** и **Rootless Podman / Docker** с многопоточным WSGI-бэкендом (**Gunicorn**), разделением ролей доступа (Public Guest / Admin), защитой от флуда (Rate Limiting), автоматическим восстановлением после перезагрузки и проактивным мониторингом через **Zabbix 7.0 + Telegram Webhook**.

## 🏗 Архитектура стека

    Client (HTTPS) ──▶ Reverse Tunnel ──▶ Nginx Reverse Proxy (:80)
                                              ├── GET /        ──▶ Rate Limit (5r/s) ──▶ Gunicorn WSGI (2w×2t, :5000) ──▶ Redis DB (:6379)
                                              ├── GET /health  ──▶ Healthcheck Endpoint ◀── Zabbix 7.0 HTTP Agent ──▶ Telegram Alerts
                                              └── /admin       ──▶ HTTP Basic Auth ──▶ Admin Control Panel

## 🛡️ Безопасность и DevOps-практики
* **Production WSGI Backend:** `maks-api` переведён с однопоточного dev-сервера Flask на многопоточный **Gunicorn** (`2 workers × 2 gthread`, `--access-logfile -` в `stdout`).
* **Rootless / Daemonless Containers:** запуск под непривилегированным пользователем `admin` (без прав `sudo`) с SELinux-изоляцией томов (`:ro,Z`).
* **Auto-Recovery:** политика `restart: unless-stopped` + пользовательский `systemd` сервис (`podman-restart.service` + `enable-linger`) для автоматического старта кластера после перезагрузки ОС без входа пользователя.
* **Nginx Hardening & RBAC:**
  * Ограничение HTTP-методов (`limit_except GET HEAD`) для публичной витрины.
  * Защита от L7-флуда и накрутки (`limit_req_zone` — `5r/s`, статус `429`).
  * Скрытие версии веб-сервера (`server_tokens off`) и заголовки безопасности (`X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`).
  * Закрытая паролем админ-зона `/admin` (`HTTP Basic Auth`, `.htpasswd` исключён из Git).
* **Observability & Alerting:** эндпоинт `/health` под постоянным контролем **Zabbix 7.0** (`HTTP agent` + триггер `nodata`), мгновенные уведомления об инцидентах через нативный **Telegram Webhook** (принцип KISS без лишних промежуточных ботов), резервное копирование и CI/CD пайплайн.

- **Container & Redis Hardening (v3.4):** корневые ФС сервисов в `read_only`, временные каталоги в `tmpfs`, сброс привилегий ядра (`cap_drop: ALL`, `no-new-privileges`), лимиты памяти и обязательная парольная авторизация Redis (`--requirepass` + AOF).
- **App Security & Speed (v3.4):** кастомная сессионная авторизация `/admin/login` с защитой от Timing Attack (`compare_digest`), CSRF-токены на POST-действия, фильтрация доверенных подсетей через `ProxyFix` и предкомпиляция шаблонов в ОЗУ.

## ⚡ Быстрый запуск

    # Создание файла паролей для админ-панели /admin
    python3 -c 'import crypt; print("admin:" + crypt.crypt("YourStrongPassword", crypt.mksalt(crypt.METHOD_SHA512)))' > nginx/.htpasswd

    # Сборка и запуск кластера
    docker compose up -d --build
