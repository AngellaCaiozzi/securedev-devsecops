# Guía paso a paso: Parcial 3 OCY1102

**Código elegido:** `vulnerable_xss_flask.py`, la única de las 4 opciones que es una aplicación web (ZAP y Grafana necesitan una app corriendo).

📸 = pantallazo para el informe. Todo se ejecuta en **PowerShell**.

**Plan:** subes el código **vulnerable** y el pipeline lo detecta (build #1). Actualizas las dependencias (build #2). Corriges el código (build #3). Luego monitoreas con Grafana y simulas ataques.

---

## 0. Preparación (5 min)

**a) Descarga las imágenes por adelantado.** La de ZAP pesa más de 1 GB y conviene bajarla mientras haces lo demás:
```powershell
docker pull ghcr.io/zaproxy/zaproxy:stable
docker pull python:3.12-slim
docker pull prom/prometheus:latest
docker pull grafana/grafana:latest
```

**b) Plugins de Jenkins:** en *Manage Jenkins → Plugins → Available plugins* instala **HTML Publisher** y **Pipeline: Stage View**, y reinicia Jenkins.
> ⚠️ Sin **HTML Publisher**, el pipeline termina en error al final.

**c)** Si sigue corriendo la app de la Formativa en el puerto 5000, detenla: `docker rm -f appsegura`

**d)** Descomprime el zip en `C:\EV3\securedev`.

---

## 1. Repositorio en GitHub

1. En GitHub crea un repo **público** llamado `securedev-devsecops`, **sin** README.
2. **Antes de subir nada**, en el repo entra a **Settings → Advanced Security** (en algunas cuentas se llama *Code security*) y activa:
   - **Dependency graph**
   - **Dependabot alerts**
   - **Dependabot security updates**

📸 Configuración de Dependabot activada

---

## 2. FASE 1: código vulnerable

```powershell
cd C:\EV3\securedev
Copy-Item fase1_vulnerable\* . -Force

git init
git add .
git commit -m "Fase 1: codigo original vulnerable (vulnerable_xss_flask.py) y dependencias sin actualizar"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/securedev-devsecops.git
git push -u origin main
```

**Demuestra la vulnerabilidad a mano.** Levanta la app vulnerable en un contenedor de prueba:
```powershell
docker build -t securedev-vulnerable .
docker run -d --name prueba-xss -p 5000:5000 securedev-vulnerable
```
En el navegador abre:
```
http://localhost:5000/?input=<script>alert('XSS')</script>
```
Aparece una ventana emergente: **el XSS funciona**.
📸 Ventana del `alert` (evidencia de explotación)

Después borra ese contenedor (el pipeline usa el puerto 5000):
```powershell
docker rm -f prueba-xss
```

---

## 3. Pipeline en Jenkins

1. **New Item** → nombre `securedev-pipeline` → **Pipeline** → OK.
2. En la sección **Pipeline** configura:
   - **Definition:** Pipeline script from SCM
   - **SCM:** Git
   - **Repository URL:** `https://github.com/TU_USUARIO/securedev-devsecops.git`
   - **Branch Specifier:** `*/main` ⚠️
   - **Script Path:** `Jenkinsfile`
3. **Save** → **Build Now**.

📸 Configuración del pipeline

El build #1 demora unos minutos, porque ZAP hace un escaneo activo. Debería terminar **UNSTABLE (amarillo)**:

| Etapa | Resultado esperado | 📸 |
|---|---|---|
| Gestión de dependencias (pip-audit) | 🟡 15 vulnerabilidades en flask, werkzeug y gunicorn | Console Output de esa etapa |
| SAST (Bandit) | 🟢 sin hallazgos (Bandit no detecta XSS en f-strings, por eso hace falta DAST) | Console Output |
| Pruebas | 🟢 | |
| Despliegue | 🟢 | |
| DAST (OWASP ZAP) | 🟡 **Cross Site Scripting (Reflected): riesgo ALTO** + alertas medias y bajas | Resumen en Console Output + reporte |

📸 Stage View del build #1 (las etapas en colores)
📸 Reporte de ZAP: en el menú izquierdo del build, **OWASP ZAP** (o en *Build Artifacts → reports/zap-report.html*, para abrirlo con todos los estilos)

> Para ver la salida de una etapa: entra al build → **Console Output** y busca el nombre de la etapa.

---

## 4. FASE 2a: actualizar las dependencias (build #2)

```powershell
Copy-Item fase2_corregida\requirements.txt . -Force
git add requirements.txt
git commit -m "Actualiza dependencias vulnerables: flask 3.1.3, werkzeug 3.1.9, gunicorn 27.0.1"
git push
```
En Jenkins, **Build Now**. Resultado esperado: **pip-audit en verde** y **ZAP todavía en amarillo**, porque el XSS sigue en el código.
📸 Stage View del build #2 + "No known vulnerabilities found" de pip-audit

> ⏱️ Si estás corta de tiempo, puedes saltarte este build y hacer los pasos 4 y 5 en un solo commit.

---

## 5. FASE 2b: corregir el código (build #3)

```powershell
Copy-Item fase2_corregida\* . -Force
git add .
git commit -m "Corrige XSS reflejado (CWE-79): escape de entrada, validacion, cabeceras de seguridad, logging y metricas"
git push
```
📸 Código corregido (`app.py` en tu editor, sobre todo la línea del `escape()` y las cabeceras)

En Jenkins, **Build Now**. Resultado esperado: **todo verde** y **sin alertas de riesgo ALTO** en ZAP. Pueden quedar alertas bajas o informativas, que se documentan igual.
📸 Stage View del build #3
📸 Pruebas: los 9 tests pasan, incluidas las pruebas de seguridad
📸 Resumen de ZAP sin riesgo ALTO

**Verifica a mano** con el mismo link de antes:
```
http://localhost:5000/?input=<script>alert('XSS')</script>
```
Ahora se ve el texto `<script>alert('XSS')</script>` y **no aparece ninguna ventana**.
📸 Navegador mostrando el texto escapado
📸 F12 → pestaña Network → clic en la petición → **Response Headers** (se ven `Content-Security-Policy`, `X-Frame-Options`, etc.)

---

## 6. Monitorización con Grafana

```powershell
cd C:\EV3\securedev\monitoring
docker compose up -d
```

1. Entra a **http://localhost:9090/targets**: `securedev-app` debe aparecer **UP** 🟢.
   📸 Targets de Prometheus
2. Entra a **http://localhost:3000** con usuario `admin` y contraseña `admin` (en la pantalla para cambiar la contraseña puedes hacer *Skip*).
3. Ve a **Connections → Data sources → Prometheus** → baja al final → **Save & test** → debe aparecer *"Successfully queried the Prometheus API"*.
   📸 Data source configurado
4. Ve a **Dashboards → SecureDev → "SecureDev - Monitorización de seguridad"**. Se actualiza solo cada 5 segundos (tiempo real).
   📸 Dashboard funcionando, con la app **ARRIBA**

---

## 7. Incidente 1: ataque XSS

Abre otra terminal y ejecuta:
```powershell
cd C:\EV3\securedev
python scripts\simular_ataque.py
```
<details><summary>Si no tienes Python instalado en Windows, usa esto en vez del script</summary>

```powershell
$payloads = "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "<svg onload=alert(1)>"
1..40 | ForEach-Object {
  $p = [uri]::EscapeDataString($payloads[$_ % 3])
  try { Invoke-WebRequest -UseBasicParsing "http://localhost:5000/?input=$p" | Out-Null } catch {}
}
1..10 | ForEach-Object { try { Invoke-WebRequest -UseBasicParsing ("http://localhost:5000/?input=" + ("A" * 500)) | Out-Null } catch {} }
```
</details>

Luego revisa:
- **Grafana:** sube el panel "Intentos de XSS" y aparecen entradas rechazadas.
  📸 Dashboard durante el ataque
- **http://localhost:9090/alerts:** las alertas `IntentosXSSDetectados` y `AtaqueXSSMasivo` aparecen en **FIRING** 🔴.
  📸 Alertas activas
- **Logs** (aquí se ve la IP del atacante):
  ```powershell
  docker logs --tail 20 securedev-app
  ```
  📸 Líneas `WARNING Posible intento de XSS desde 172.x.x.x: '<script>...'`

**Respuesta al incidente (para el informe):**
1. **Detección:** la alerta de Prometheus y el pico en Grafana.
2. **Análisis:** en los logs se identifica la IP de origen y los payloads.
3. **Contención:** se verifica que los payloads llegaron **escapados**, es decir, sin impacto. En producción se bloquearía la IP en el firewall o el WAF.
4. **Cierre:** la alerta vuelve a *inactive* cuando termina el ataque.

## 8. Incidente 2: caída de la app

```powershell
docker stop securedev-app
```
Espera unos 20 segundos. En Grafana el estado pasa a **CAÍDA** 🔴 y en Prometheus la alerta `AppCaida` queda en FIRING.
📸 Dashboard con la app caída + alerta

**Respuesta:**
```powershell
docker start securedev-app
```
📸 La app vuelve a estar **ARRIBA**

---

## 9. Gestión de dependencias: evidencias

- 📸 `requirements.txt` antes (fase 1) y después (fase 2). Puedes mostrarlo con `git show HEAD~1:requirements.txt`, o con el diff del commit en GitHub.
- 📸 Salida de pip-audit del build #1 (vulnerabilidades) vs. build #2/#3 (*No known vulnerabilities found*).
- 📸 GitHub → pestaña **Security → Dependabot alerts**: aparecen las alertas de la fase 1, que se cierran solas después de la fase 2.
- 📸 Archivo `.github/dependabot.yml` (actualizaciones automáticas semanales).

## 10. Documentación y trazabilidad: evidencias

```powershell
git log --oneline
```
📸 Historial de commits (cada corrección con su propio commit)

- 📸 Jenkins → `securedev-pipeline` → **Build History** (#1 amarillo, #2 amarillo, #3 azul o verde).
- 📸 Un build → **Build Artifacts** (reports: `trazabilidad.txt`, `pip-audit.txt`, `bandit.html`, `pruebas.txt`, `zap-report.html`).
- Completa en `REGISTRO_SEGURIDAD.md` las columnas *Commit* y *Build*, y súbelo:
  ```powershell
  git add REGISTRO_SEGURIDAD.md
  git commit -m "Actualiza registro de seguridad con commits y builds"
  git push
  ```
  📸 `REGISTRO_SEGURIDAD.md` en GitHub

---

## 🆘 Si algo falla

| Problema | Solución |
|---|---|
| Error `No such DSL method 'publishHTML'` | Falta el plugin **HTML Publisher** (paso 0b) |
| `docker: not found` en Jenkins | El Jenkins no es la imagen `jenkins-devsecops`, o falta el `-v /var/run/docker.sock...` |
| `port is already allocated` (5000) | `docker ps`, y luego `docker rm -f <contenedor que use el 5000>` |
| La etapa Despliegue no responde | Revisa `docker logs securedev-app` |
| ZAP demora mucho | Es normal la primera vez (descarga más de 1 GB). Haz el `docker pull` del paso 0 |
| Prometheus muestra `securedev-app` DOWN | La app tiene que estar desplegada por el pipeline (fase 2), en la red `devsecops` |
| `network devsecops not found` al levantar el monitoreo | `docker network create devsecops` y repite `docker compose up -d` |
| Grafana no muestra el dashboard | `docker compose restart grafana`, y busca en *Dashboards* la carpeta **SecureDev** |
