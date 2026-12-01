"""
SecureDev - Aplicación Flask corregida (fase 2).

Correcciones respecto del código original (vulnerable_xss_flask.py):
  1. XSS reflejado (CWE-79 / OWASP A03:2021 Injection):
     la entrada del usuario se escapa con markupsafe.escape() antes de insertarla en el HTML.
  2. Validación de entrada: largo máximo para el parámetro "input".
  3. Cabeceras de seguridad (OWASP A05:2021 Security Misconfiguration):
     Content-Security-Policy, X-Content-Type-Options, X-Frame-Options, etc.
  4. Detección y registro de intentos de XSS (OWASP A09:2021 Logging and Monitoring Failures):
     cada entrada con patrones de ataque se cuenta en la métrica xss_attempts_total
     y se registra en el log con la IP de origen.
  5. Métricas para Prometheus/Grafana en /metrics y endpoint /health para el despliegue.
"""

import logging
import re
import sys
import time

from flask import Flask, Response, g, request
from markupsafe import escape
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
MAX_INPUT_LENGTH = 200

# Patrones típicos de XSS. NO se usan para "filtrar" (la defensa real es el escapado),
# sino para DETECTAR y registrar intentos de ataque y poder monitorearlos.
PATRON_XSS = re.compile(
    r"<\s*script|javascript\s*:|on\w+\s*=|<\s*iframe|<\s*img|<\s*svg|<\s*body|alert\s*\(",
    re.IGNORECASE,
)

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("securedev")

# ---------------------------------------------------------------------------
# Métricas Prometheus
# ---------------------------------------------------------------------------
REQUESTS = Counter(
    "http_requests_total",
    "Total de peticiones HTTP",
    ["method", "endpoint", "status"],
)
XSS_ATTEMPTS = Counter(
    "xss_attempts_total",
    "Entradas con patrones de XSS detectadas y neutralizadas",
)
INPUT_REJECTED = Counter(
    "input_rejected_total",
    "Entradas rechazadas por superar el largo máximo",
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Tiempo de respuesta de las peticiones",
    ["endpoint"],
)


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------
@app.before_request
def iniciar_cronometro():
    g.inicio = time.time()


@app.after_request
def cabeceras_y_metricas(response):
    # Cabeceras de seguridad
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    response.headers["Cache-Control"] = "no-store"

    # Métricas (no se cuenta el propio /metrics)
    if request.path != "/metrics":
        endpoint = request.url_rule.rule if request.url_rule else "404"
        REQUESTS.labels(request.method, endpoint, response.status_code).inc()
        LATENCY.labels(endpoint).observe(time.time() - getattr(g, "inicio", time.time()))
    return response


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    user_input = request.args.get("input", "")

    # Validación: largo máximo
    if len(user_input) > MAX_INPUT_LENGTH:
        INPUT_REJECTED.inc()
        logger.warning("Entrada rechazada por largo (%d caracteres) desde %s",
                       len(user_input), request.remote_addr)
        return "<h1>Entrada demasiado larga</h1>", 400

    # Detección de intento de XSS (para monitoreo)
    if PATRON_XSS.search(user_input):
        XSS_ATTEMPTS.inc()
        # %r evita que el atacante inyecte saltos de línea falsos en el log
        logger.warning("Posible intento de XSS desde %s: %r",
                       request.remote_addr, user_input[:100])

    # CORRECCIÓN: se escapa la entrada (< > " ' & pasan a entidades HTML)
    return f"<h1>{escape(user_input)}</h1>"


@app.route("/health")
def health():
    return {"status": "ok"}


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    # Solo para pruebas locales. En el contenedor la app corre con gunicorn.
    app.run(host="127.0.0.1", port=5000, debug=False)
