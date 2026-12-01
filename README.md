# SecureDev: pipeline DevSecOps

Aplicación Flask (basada en `vulnerable_xss_flask.py`) con un pipeline CI/CD en Jenkins que integra seguridad en todas las etapas.

## Pipeline

| Etapa | Herramienta | Qué revisa |
|---|---|---|
| Trazabilidad | Git | Build, commit, autor y mensaje |
| Build | pip / venv | Instala las dependencias |
| Gestión de dependencias | pip-audit | CVE conocidos en las dependencias |
| SAST | Bandit | Análisis estático del código |
| Pruebas | unittest | Pruebas funcionales y de seguridad |
| Docker Build | Docker | Imagen de la app |
| Despliegue | Docker | Contenedor `securedev-app` (puerto 5000) |
| DAST | OWASP ZAP | Escaneo activo de la app desplegada |

Los reportes quedan como artefactos de cada build, en `reports/`.

## Monitoreo

- **Prometheus** (http://localhost:9090): métricas y alertas (`monitoring/alertas.yml`).
- **Grafana** (http://localhost:3000): dashboard "SecureDev - Monitorización de seguridad".

## Gestión de dependencias

- Versiones fijadas en `requirements.txt`.
- **pip-audit** en cada build.
- **Dependabot** (`.github/dependabot.yml`): pull requests automáticos de actualización.

Ver `REGISTRO_SEGURIDAD.md` para la trazabilidad de vulnerabilidades, correcciones e incidentes.
