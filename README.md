# Automatización del Card Management System (CMS)

Este repositorio contiene la automatización end-to-end de los módulos de **Consultas y Reportes** del *Card Management System* (CMS) de la Red Transaccional Cooperativa. Las pruebas están implementadas con **Python**, **pytest** y **Playwright** utilizando el patrón **Page Object Model (POM)** para facilitar el mantenimiento y la reutilización.

El objetivo es ofrecer una base probada, bien documentada y lista para extender la cobertura funcional del CMS sin fricción para nuevos integrantes del equipo.

## Características principales

- Page Objects especializados para cada módulo automatizado (CM14, CM16, CM18, CM19, CM21, CM22, CM44, CM45, CM46, CM60, CM85), además de la autenticación y navegación principal.
- Fixtures centralizadas en `conftest.py` para cargar configuración YAML, preparar credenciales, lanzar Playwright con manejo de vídeo y mover evidencias a una ubicación controlada.
- Configuración por entorno en `config/` con soporte para variables de entorno y archivos `.env`.
- Integración nativa con `pytest-html`, posibilidad de ejecutar en paralelo (`pytest-xdist`) y hooks que generan artefactos listos para auditoría.
- Documentación ampliada en `docs/` para profundizar en la arquitectura y el flujo operativo.

## Requisitos previos

- Python 3.11 o superior.
- `pip` actualizado a la última versión disponible.
- Navegador Chromium de Playwright instalado (se descarga con `playwright install chromium`).
- Acceso a la URL del CMS del entorno que se desea automatizar y credenciales válidas.

> ℹ️ El paquete se importa como `cms_automation`. Se recomienda clonar el repositorio usando ese nombre para evitar configurar rutas adicionales.

## Instalación rápida (paso a paso por terminal)

Selecciona la terminal que uses habitualmente y sigue los comandos indicados. En todos los casos se asume que cuentas con Python 3.11+ en el `PATH`.

### PowerShell (Windows)

```powershell
# 1. Clonar el repositorio
git clone <url-del-repositorio> cms_automation
Set-Location cms_automation

# 2. Crear el entorno virtual
python -m venv .venv

# 3. Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# 4. Actualizar pip e instalar dependencias
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 5. Descargar navegadores de Playwright
playwright install chromium
```

> Si PowerShell bloquea la ejecución del script de activación, ejecuta una sola vez `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

### Símbolo del sistema o Git Bash en Windows

```bash
# 1. Clonar el repositorio
git clone <url-del-repositorio> cms_automation
cd cms_automation

# 2. Crear el entorno virtual
python -m venv .venv

# 3. Activar el entorno virtual
source .venv/Scripts/activate

# 4. Actualizar pip e instalar dependencias
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Credenciales y variables de entorno

- Las credenciales del YAML pueden sobrescribirse mediante variables de entorno (`ADMIN_USER`, `ADMIN_PASS`, etc.) o un archivo `.env` en la raíz.
- Ejemplo de `.env` (no debe versionarse):

  ```env
  ADMIN_USER=usuario_admin
  ADMIN_PASS=clave-super-segura
  CMS_ENV=qa
  ```

- El proyecto utiliza `python-dotenv`, por lo que las variables definidas se cargan automáticamente al ejecutar `pytest`.

### Datos de prueba

- Algunos flujos consumen archivos CSV ubicados en `tests/data/`. Crea la carpeta y el archivo `cards.csv` con una columna `card_number` si vas a ejecutar los escenarios de trazabilidad.
- Ajusta los valores a tarjetas válidas en tu entorno para evitar falsos negativos.

## Uso habitual

Antes de desplegar, revisa el [estado y checklist de producción](docs/production_readiness.md).

Con el entorno virtual activo, estos son los comandos principales:

### Iniciar la aplicacion web

Ejecuta el runner desde la raiz del repositorio, no desde `runner_app/`:

```powershell
Set-Location C:\ruta\al\repositorio\cms_automation
python -m runner_app --reload
```

La API queda disponible en `http://127.0.0.1:8010`, que coincide con el proxy
de desarrollo del frontend. Para usar la interfaz en modo desarrollo, abre otra
terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

El punto de entrada de Uvicorn equivalente es
`python -m uvicorn runner_app.app:app --host 127.0.0.1 --port 8010 --reload`.
No existe un modulo `app.main`; por eso `app.main:app` no es un comando valido
para esta estructura.

> Evita `--host 0.0.0.0` salvo que realmente necesites acceso desde otros
> equipos y la red sea confiable: el runner puede iniciar automatizaciones y
> recibe credenciales del CMS.

### Ejecución segura en producción

El modo de producción exige autenticación y desactiva la documentación pública
de la API. Define un token aleatorio de al menos 16 caracteres antes de publicar
el servicio:

```powershell
$env:CMS_RUNNER_ENV = "production"
$env:CMS_RUNNER_API_TOKEN = "reemplace-por-un-token-largo-y-aleatorio"
$env:CMS_RUNNER_CORS_ORIGINS = "https://runner.ejemplo.local"
$env:CMS_RUNNER_MAX_CONCURRENT_JOBS = "2"
$env:CMS_RUNNER_MAX_PENDING_JOBS = "10"
$env:CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS = "1800"
$env:CMS_RUNNER_MAX_EVIDENCE_RUNS = "100"
python -m runner_app --host 0.0.0.0 --port 8010
```

La interfaz solicita este token y crea una sesión en una cookie `HttpOnly`. En
producción la cookie es `Secure`, por lo que el servicio debe publicarse detrás
de un proxy HTTPS. El endpoint `/health` permanece público para monitoreo, pero
solo informa estado, versión y si la autenticación está activa.
Los límites del ejemplo permiten dos automatizaciones simultáneas, hasta diez
trabajos pendientes, un máximo de treinta minutos por ejecución y conservan
las cien ejecuciones completadas más recientes.
El estado de la cola se persiste en `runtime/execution_jobs.json`; puede cambiarse
con `CMS_RUNNER_JOB_STATE_FILE`. Ejecuta una sola instancia/worker del runner:
la cancelación de Chromium necesita el manejador de proceso del worker que lo creó.
Usa `/health/ready` como comprobación de disponibilidad: valida el frontend,
el almacenamiento de evidencias y el navegador requerido por Playwright.

### Validación automática y smoke CM35

El flujo `CI` valida pruebas unitarias, descubrimiento de casos, dependencias y
compilación en cada cambio a `main`; no se conecta al CMS. La ejecución real de
CM35 está separada en el flujo manual `CM35 smoke (QA)` para evitar cambios
accidentales en el ambiente.

Antes de usar el smoke, crea en GitHub el entorno protegido `cms-qa`, habilita
la aprobación requerida por el equipo y configura estos secretos:
`CMS_BASE_URL`, `ADMIN_USER`, `ADMIN_PASS` y `ADMIN_OFFICE`. El resultado, las
capturas y los vídeos se conservan como un artefacto durante 14 días.

### Asistente de automatización

El asistente convierte instrucciones manuales en un plan estructurado con nivel
de confianza para cualquiera de los módulos implementados. Primero usa los
selectores conocidos; cuando no existen, resuelve controles por su nombre
visible y exige que el resultado sea único. Los pasos condicionales, externos o
ambiguos quedan identificados como manuales en lugar de convertirse en clics.

Una corrección solo se reutiliza después de aprobarla y puede rechazarse para
desactivarla. Las frases equivalentes reutilizan el aprendizaje dentro del
mismo módulo; entre módulos se requiere que al menos dos aprobaciones de QA
coincidan en el mismo selector. La memoria se guarda en
`runtime/automation_memory.json` y puede cambiarse con
`CMS_RUNNER_LEARNING_FILE`; no contiene credenciales ni datos de prueba.

- **Ejecutar toda la suite end-to-end**:

  ```bash
  pytest tests/e2e
  ```

- **Filtrar por marcador** (marcadores declarados en `pytest.ini`):

  ```bash
  pytest -m cm14
  pytest -m "cm14 or cm45"
  pytest -m "not ws"
  ```

- **Ejecutar un archivo o una prueba específica**:

  ```bash
  pytest tests/e2e/test_cm14_trazabilidad_tarjetas.py
  pytest tests/e2e/test_cm14_trazabilidad_tarjetas.py::test_cm14_trazabilidad_tarjetas
  ```

- **Depurar con interfaz visible y cámara lenta**:

  ```bash
  pytest --headed --slowmo 300 -m cm45
  ```

- **Ejecución en paralelo** (requiere instalar `pytest-xdist`):

  ```bash
  pytest -n auto -m "cm14 or cm60"
  ```



## Reportes y evidencias

- `pytest.ini` añade por defecto `--html=reports/report.html --self-contained-html`, generando un reporte HTML independiente por ejecución.
- En ejecuciones locales, el hook centraliza capturas en `evidencias/imagenes/`; los Page Objects usan `evidencias/<modulo>/` y Playwright guarda vídeos en `videos/`.
- El runner aísla el reporte, las capturas y los vídeos en `CMS_RUNNER_EVIDENCE_DIR/<run_id>/<modulo>/` y adjunta los archivos relevantes al reporte.
- Las capturas de los módulos siguen la convención `<modulo>_<etiqueta>_<timestamp>.png`.
- Para generar reportes **Allure** (opcional):

  ```bash
  pytest --alluredir=reports/allure
  allure serve reports/allure
  ```

  Asegúrate de tener Allure instalado localmente (`npm install -g allure-commandline` o instaladores oficiales).

## Estructura del repositorio

```
cms_automation/
├── config/                  # Configuración por entorno (YAML, seleccionados con CMS_ENV)
├── docs/                    # Guías detalladas y documentación de arquitectura
├── pages/                   # Page Objects y helpers de navegación

├── fixtures/                # Datos compartidos para pruebas específicas
├── conftest.py              # Fixtures globales y hooks de pytest
├── pytest.ini               # Marcadores y configuración general de pytest
├── requirements.txt         # Dependencias Python del proyecto
└── README.md                # Este documento
```

## Extender la automatización

1. **Crear/actualizar el Page Object** del módulo en `pages/`, encapsulando acciones de negocio y selectores.
2. **Agregar la prueba** correspondiente en `tests/e2e/`, reutilizando la fixture `login` para autenticarse y `MenuPage` para navegar.
3. **Definir o reutilizar un marcador `cmXX`** en `pytest.ini` para facilitar ejecuciones filtradas.
4. **Centralizar selectores** en `utils/selectors.py` cuando se reutilicen en varias pantallas.
5. **Actualizar la documentación** (`README.md`, `docs/`) cada vez que se incorpore un nuevo flujo.

## Documentación adicional

- [`docs/usage.md`](docs/usage.md): guía operativa paso a paso para configurar el entorno, ejecutar pruebas y revisar reportes.
- [`docs/project_doc.md`](docs/project_doc.md): descripción arquitectónica, estado de los módulos y convenciones de desarrollo.
- [`docs/improvement_checklist.md`](docs/improvement_checklist.md): lista de verificación con oportunidades de mejora priorizadas.
- [`docs/collaboration_workflow.md`](docs/collaboration_workflow.md): flujo de colaboración, versionado y rollback para el equipo.

## Buenas prácticas

- Prioriza selectores estables (`data-testid`, atributos semánticos) para reducir roturas por cambios de UI.
- Mantén los Page Objects con responsabilidades acotadas; las aserciones complejas deben vivir en los tests o helpers.
- Versiona únicamente datos ficticios. Las credenciales reales deben cargarse vía `.env` o variables de entorno.
- Limpia periódicamente las ejecuciones locales de `evidencias/`, `videos/`, `reports/` y `downloads/`; el runner aplica retención automática a sus ejecuciones completadas.
- Ejecuta `pytest` localmente antes de subir cambios o abrir un Pull Request.

Con esta guía tendrás una referencia completa para preparar el entorno, ejecutar las pruebas y extender la automatización del CMS con confianza.
