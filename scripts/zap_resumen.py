"""
Resume el reporte JSON de OWASP ZAP y marca el build como inestable
si hay alertas de riesgo ALTO.

Uso: python3 scripts/zap_resumen.py reports/zap-report.json
"""
import json
import sys

RIESGOS = {"3": "ALTO", "2": "MEDIO", "1": "BAJO", "0": "INFORMATIVO"}

ruta = sys.argv[1] if len(sys.argv) > 1 else "reports/zap-report.json"

try:
    with open(ruta, encoding="utf-8") as f:
        reporte = json.load(f)
except (OSError, json.JSONDecodeError) as exc:
    print(f"No se pudo leer el reporte de ZAP: {exc}")
    sys.exit(1)

conteo = {"3": 0, "2": 0, "1": 0, "0": 0}
lineas = []
for sitio in reporte.get("site", []):
    for alerta in sitio.get("alerts", []):
        riesgo = str(alerta.get("riskcode", "0"))
        conteo[riesgo] = conteo.get(riesgo, 0) + 1
        lineas.append(
            f"[{RIESGOS.get(riesgo, riesgo):11}] {alerta.get('name')} "
            f"(CWE-{alerta.get('cweid')}, instancias: {alerta.get('count')})"
        )

print("=" * 70)
print("RESUMEN OWASP ZAP")
print("=" * 70)
for codigo in ("3", "2", "1", "0"):
    print(f"  {RIESGOS[codigo]:11}: {conteo[codigo]}")
print("-" * 70)
for linea in sorted(lineas):
    print(linea)
print("=" * 70)

if conteo["3"] > 0:
    print(f"Se encontraron {conteo['3']} alertas de riesgo ALTO -> build UNSTABLE")
    sys.exit(1)
print("Sin alertas de riesgo ALTO")
