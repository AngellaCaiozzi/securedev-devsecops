# Registro de seguridad y trazabilidad: SecureDev

Este archivo conecta cada vulnerabilidad con su corrección, el commit que la corrige y el build de Jenkins que lo verifica.

## 1. Vulnerabilidades del código

| ID | Vulnerabilidad | Archivo | CWE | OWASP 2021 | Severidad | Detectada por | Corrección | Commit | Build |
|---|---|---|---|---|---|---|---|---|---|
| V-01 | XSS reflejado: el parámetro `input` se inserta sin escapar en el HTML | app.py | CWE-79 | A03 Injection | Alta | OWASP ZAP (DAST) + revisión manual | `markupsafe.escape()` sobre la entrada | 2b8f00d | #3 |
| V-02 | Sin validación de largo de la entrada | app.py | CWE-20 | A03 Injection | Baja | Revisión manual | Máximo de 200 caracteres, responde 400 si se supera | 2b8f00d | #3 |
| V-03 | Sin cabeceras de seguridad (CSP, X-Frame-Options, nosniff, etc.) | app.py | CWE-693 | A05 Security Misconfiguration | Media | OWASP ZAP | Cabeceras agregadas en `after_request` | 2b8f00d | #3 |
| V-04 | Sin registro ni monitoreo de ataques | app.py | CWE-778 | A09 Logging and Monitoring Failures | Media | Revisión manual | Log de intentos con IP + métrica `xss_attempts_total` + alertas de Prometheus | 2b8f00d | #3 |
| V-05 | Servidor de desarrollo de Flask (`app.run()`) | app.py / Dockerfile | CWE-489 | A05 Security Misconfiguration | Media | Revisión manual | Gunicorn como servidor de producción, contenedor sin root | 2b8f00d | #3 |

## 2. Vulnerabilidades en dependencias (pip-audit)

| Paquete | Versión vulnerable | Vulnerabilidades (CVE) | Versión corregida | Commit | Build |
|---|---|---|---|---|---|
| flask | 2.2.2 | CVE-2023-30861, CVE-2026-27205 | 3.1.3 | 1e3c983 | #2 |
| werkzeug | 2.2.2 | CVE-2023-23934, CVE-2023-25577, CVE-2023-46136, CVE-2024-34069, CVE-2024-49766, CVE-2024-49767, CVE-2025-66221, CVE-2026-21860, CVE-2026-27199, CVE-2026-102598 | 3.1.9 | 1e3c983 | #2 |
| gunicorn | 21.2.0 | CVE-2024-1135, CVE-2024-6827 (HTTP Request Smuggling) | 27.0.1 | 1e3c983 | #2 |

## 3. Historial de builds

| Build | Commit | Qué se probó | Resultado |
|---|---|---|---|
| #1 | 8567ee9 | Código original vulnerable + dependencias antiguas | UNSTABLE: pip-audit con vulnerabilidades, ZAP con XSS de riesgo alto |
| #2 | 1e3c983 | Dependencias actualizadas | UNSTABLE: pip-audit OK, ZAP sigue detectando XSS |
| #3 | 2b8f00d | Código corregido | SUCCESS: sin vulnerabilidades conocidas ni alertas altas |

## 4. Incidentes detectados en producción

| Fecha / hora | Incidente | Detectado por | Acción tomada | Estado |
|---|---|---|---|---|
| 2026-12-01 17:40 | Ráfaga de intentos de XSS (`IntentosXSSDetectados` / `AtaqueXSSMasivo`) | Prometheus + dashboard Grafana | Se revisaron los logs (`docker logs securedev-app`), se identificó la IP de origen (172.18.0.1) y se verificó que los payloads quedaron escapados. En producción se bloquearía la IP en el firewall o WAF | Resuelto |
| 2026-12-01 17:50 | App caída (`AppCaida`) | Prometheus + panel "Estado de la app" | Se reinició el contenedor (`docker start securedev-app`) y se confirmó que volvió a responder | Resuelto |