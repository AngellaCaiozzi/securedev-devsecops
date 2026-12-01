"""
Simula tráfico normal + un ataque de XSS contra la app desplegada,
para generar un incidente visible en Grafana y en las alertas de Prometheus.

Uso (con la app corriendo en el puerto 5000):
    python scripts/simular_ataque.py
"""
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://localhost:5000/"

NORMAL = ["Hola", "Bienvenida", "SecureDev", "Angy", "Duoc"]
PAYLOADS_XSS = [
    "<script>alert('XSS')</script>",
    "<img src=x onerror=alert(1)>",
    "<svg onload=alert(document.cookie)>",
    "<iframe src=javascript:alert(1)>",
    "<body onload=alert('hack')>",
    "javascript:alert(1)",
]


def pedir(valor):
    url = BASE + "?" + urllib.parse.urlencode({"input": valor})
    try:
        with urllib.request.urlopen(url, timeout=3) as r:  # nosec B310 - URL fija local
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def fase(nombre, valores, repeticiones, pausa):
    print(f"\n--- {nombre} ---")
    for i in range(repeticiones):
        valor = valores[i % len(valores)]
        estado = pedir(valor)
        print(f"{estado}  {valor[:50]}")
        time.sleep(pausa)


try:
    fase("Tráfico normal", NORMAL, 20, 0.3)
    fase("ATAQUE: intentos de XSS", PAYLOADS_XSS, 40, 0.1)
    fase("ATAQUE: entradas demasiado largas", ["A" * 500], 10, 0.1)
    fase("Tráfico normal", NORMAL, 10, 0.3)
except urllib.error.URLError as exc:
    print(f"No se pudo conectar a la app ({exc}). ¿Está desplegada en el puerto 5000?")
else:
    print("\nListo. Revisa Grafana (http://localhost:3000) y las alertas de Prometheus (http://localhost:9090/alerts)")
