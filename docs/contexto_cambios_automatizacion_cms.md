# Contexto de cambios - Automatizacion CMS

Fecha: 2026-05-26  
Objetivo: dejar una base mas estable para las pruebas E2E del CMS, reduciendo fallas por datos hardcodeados, selectores fragiles y esperas incompletas.

## Resumen ejecutivo

Se implemento una primera base tecnica para que los tests distingan entre:

- problema real del CMS;
- dato de prueba inexistente, vencido o no usable;
- error de automatizacion;
- ejecucion exitosa.

La mejora principal es que los datos ya no deben vivir quemados dentro de los tests. Los casos reales deben cargarse desde fixtures locales en `tests/data/`. Si el archivo real no existe o el dato no cumple lo minimo, el test puede quedar como `skipped` con una razon clara en vez de fallar como si fuera bug funcional.

Tambien se agrego una base comun para pantallas WebForms dentro de iframes, porque el CMS usa controles ASP.NET con IDs reales como `ctl00_maincontent_BtnConsultar` e inputs tipo submit. Esto evita depender tanto de selectores fragiles tipo `button:has-text(...)`.

## Archivos nuevos agregados

### `utils/test_data.py`

Helper central para datos de prueba.

Incluye:

- `CaseStatus`: estados esperados `success`, `data_invalid`, `app_error`, `automation_error`.
- `DataUnavailable`: excepcion para indicar que no hay datos validos.
- `load_cases(module_name)`: carga casos desde `tests/data/<modulo>.csv`.
- `validate_case(module_name, case)`: valida columnas obligatorias y estado esperado.
- `mark_data_unavailable(reason)`: marca el caso como `pytest.skip` con mensaje explicito.

Uso esperado:

```python
from cms_automation.utils.test_data import DataUnavailable, load_cases, mark_data_unavailable

try:
    case = load_cases("cm85", required_columns={"bin", "modelo", "fecha_emision"})[0]
except DataUnavailable as exc:
    mark_data_unavailable(str(exc))
```

### `pages/base_webforms_page.py`

Base comun para modulos WebForms dentro de iframes.

Incluye:

- `get_module_frame(module_code, ready_selector)`: espera `iframe_CMXX` y luego un control interno real.
- `click_submit(frame, value=None, selector=None)`: soporta `input[type=submit]`.
- `wait_for_error_or_ready(...)`: espera un selector de exito o detecta banner de error.
- `capture_evidence(module_code, label)`: captura evidencia con nombre consistente.
- `AppErrorDetected`: excepcion para errores visibles del CMS.

### `tests/unit/test_test_data.py`

Pruebas unitarias para el loader de datos:

- CSV valido carga correctamente.
- Archivo faltante produce `DataUnavailable`.
- Columnas faltantes producen error claro.
- Estados esperados validan contra el enum definido.

### `tests/unit/test_login_config.py`

Pruebas unitarias para login y configuracion:

- Login llena usuario, clave y oficina.
- Login puede llenar modulo opcional.
- Oficina vacia produce error claro.
- `conftest.creds` carga `office` y `module` desde config o variables de entorno.

### `tests/unit/test_webforms_helpers.py`

Pruebas unitarias para helpers WebForms:

- Espera iframe del modulo.
- Espera control interno real antes de continuar.
- Click en `input[type=submit]`.
- Constantes de selectores WebForms disponibles.

### `tests/data/cm85.csv example`

Fixture de ejemplo para CM85.

Importante: los archivos reales `.csv` estan ignorados por `.gitignore`, por lo que se debe crear un archivo local real llamado:

```text
tests/data/cm85.csv
```

con la misma estructura del ejemplo.

### `tests/e2e/ciclos/test_cm01_nominada.py`

Test E2E para ciclo CM01 nominada ajustado para usar el fixture `login` comun, evitando credenciales hardcodeadas dentro del test.

## Archivos modificados principales

### `pages/login_page.py`

Cambios:

- `login()` ahora recibe `username`, `password`, `office` y `module` opcional.
- Llena el campo `Oficina`.
- Valida que `office` no venga vacio.
- Usa selectores centralizados desde `utils/selectors.py`.
- Espera entrada al home con `#Sbar` o input de opcion.

Motivo:

El login del CMS requiere oficina. Si no se llena, los tests pueden fallar de forma inconsistente o entrar en estados incompletos.

### `conftest.py`

Cambios:

- La fixture de credenciales ahora contempla:
  - `username`;
  - `password`;
  - `office`;
  - `module` opcional.
- `login()` llama a `LoginPage.login(...)` pasando la oficina.

Recomendacion:

No guardar contrasenas reales en archivos versionados. Usar `config/qa.yaml` local o variables de entorno.

### `config/qa.yaml example`

Cambios:

- Se agregaron campos de ejemplo:
  - `office: "0001"`;
  - `module: ""`.

Uso recomendado:

Crear o actualizar `config/qa.yaml` local con valores reales. Evitar subir credenciales reales al repositorio.

### `utils/selectors.py`

Cambios:

- Se agregaron selectores para login:
  - `LOGIN_USER_INPUT`;
  - `LOGIN_PASS_INPUT`;
  - `LOGIN_OFFICE_INPUT`;
  - `LOGIN_MODULE_INPUT`;
  - `LOGIN_BUTTON`;
  - `HOME_OPTION_INPUT`.
- Se normalizaron selectores WebForms:
  - `INPUT_SUBMIT_CONSULTAR`;
  - `INPUT_SUBMIT_ACEPTAR`;
  - `INPUT_SUBMIT_IMPRIMIR`;
  - `INPUT_EXPORTAR_EXCEL`;
  - `ERROR_BANNER`.
- `BTN_CONSULTAR` prioriza IDs reales WebForms antes de textos genericos.

### `pages/ws02_transacciones_page.py`

Cambios:

- Hereda de `BaseWebFormsPage`.
- `_get_frame()` espera `iframe_WS02` y el boton real `#ctl00_maincontent_BtnConsultar`.
- La consulta usa `#ctl00_maincontent_BtnConsultar`.

Motivo:

WS02 debe usar el ID real del boton. Esto reduce fallas cuando la UI no renderiza un `<button>` sino un `input[type=submit]`.

### `pages/cm60_canceladas_page.py`

Cambios:

- Hereda de `BaseWebFormsPage`.
- `_get_frame()` espera controles reales dentro de `iframe_CM60`.
- La seleccion de tipo/oficina prioriza `#ctl00_maincontent_CboTipoOficina`.
- Se corrigio el uso de `select_option` sobre el locator.

Motivo:

CM60 no debe depender de `CboPor` cuando el selector real esperado es `CboTipoOficina`.

### `pages/cm85_emitidas_page.py`

Cambios:

- `set_modelo()` valida que el modelo exista dentro del combo antes de seleccionarlo.
- Si el modelo del fixture no existe, lanza `DataUnavailable`.

Motivo:

Si el dato ya no existe en el CMS, el test debe quedar como dato no disponible, no como fallo funcional.

### `tests/e2e/test_cm85_reporte_tarjetas_emitidas.py`

Cambios:

- Usa fixture `cm85_case`.
- Carga datos desde `tests/data/cm85.csv`.
- Si no hay archivo real o el dato no existe, marca `skipped`.

### `tests/e2e/test_cm14_trazabilidad_tarjetas.py`

Cambios:

- Cuando no hay datos exitosos en el flujo, usa skip controlado con razon clara.

Motivo:

Evita marcar como bug funcional un caso donde el dato de tarjeta ya no existe o cambio de estado.

### `tests/e2e/test_cm16_tarjetas_por_cuentas.py`

Archivo aparece modificado en el working tree y forma parte del contexto de estabilizacion de pruebas por datos/cuentas.

### `pages/cm01_page.py`, `pages/cm14_trazabilidad_page.py`, `pages/cm16_cuenta_page.py`, `pages/ciclos/ciclo_tarjeta.py`

Estos archivos aparecen modificados en el working tree y forman parte del contexto actual de refactorizacion de Page Objects y ciclos. No se revirtieron cambios existentes; la implementacion se hizo respetando el estado actual del repositorio.

### `pages/base_account_page.py`, `pages/base_report_page.py`, `utils/exceptions.py`, `REFACTORING_REPORT.md`

Estos archivos estan sin trackear en el working tree y ya forman parte del contexto actual del proyecto. No se eliminaron ni revirtieron.

## Como preparar datos reales sin romper la automatizacion

Los datos reales deben estar en archivos locales dentro de `tests/data/`.

Ejemplo para CM85:

```text
tests/data/cm85.csv
```

Estructura:

```csv
description,bin,modelo,fecha_emision,expected_status
tarjetas emitidas visa clasica,423216,VISA CLASICA,2025/09/17,success
```

Reglas:

- El archivo real debe llamarse sin `example`.
- Los `.csv` estan ignorados por `.gitignore`, por lo que no se versionan datos reales.
- Si no existe `tests/data/cm85.csv`, el test CM85 queda `skipped`.
- Si el modelo no existe en el combo del CMS, queda `skipped` por dato no disponible.
- Si el CMS muestra un error visible, debe tratarse como `app_error` y capturar evidencia.
- Si falla el selector, timeout o estructura esperada, debe tratarse como `automation_error`.

## Como configurar credenciales y oficina

Usar `config/qa.yaml` local o variables de entorno.

Ejemplo conceptual de `config/qa.yaml`:

```yaml
base_url: "https://atmfrontqa2.coonecta.com.ec/ExtremeWebTs/#/Login"
username: "usuario"
password: "clave"
office: "0001"
module: ""
```

Tambien se pueden usar variables de entorno:

```powershell
$env:ADMIN_USERNAME="usuario"
$env:ADMIN_PASSWORD="clave"
$env:ADMIN_OFFICE="0001"
$env:ADMIN_MODULE=""
```

No guardar claves reales en archivos que se vayan a compartir.

## Comandos de prueba recomendados

### 1. Validar imports y coleccion

```powershell
python -m pytest --collect-only -q
```

Resultado esperado actual:

```text
41 tests collected
```

Si esto falla, normalmente hay un problema de import, nombre de archivo, dependencia o sintaxis.

### 2. Ejecutar unit tests de la nueva base

```powershell
python -m pytest tests/unit -q
```

Resultado esperado actual:

```text
10 passed
```

Si esto falla, el problema esta en la capa comun: login, data loader o WebForms helpers.

### 3. Ejecutar smoke de un modulo con fixture

Ejemplo CM85:

```powershell
python -m pytest tests/e2e/test_cm85_reporte_tarjetas_emitidas.py -q
```

Resultados aceptables:

- `passed`: el dato real existe y el flujo funciono.
- `skipped`: falta fixture real o el dato no esta disponible.
- `failed`: revisar si es error de app o automatizacion.

El estado `skipped` por datos no debe tratarse como bug del CMS.

### 4. Ejecutar por marcador

```powershell
python -m pytest -m cm85 -q
python -m pytest -m ws02 -q
python -m pytest -m cm60 -q
```

### 5. Revisar reporte HTML

Pytest genera:

```text
reports/report.html
```

Este archivo es artefacto local y no debe versionarse.

## Checklist para evitar errores comunes

Antes de ejecutar E2E:

- Confirmar que la maquina tiene acceso al CMS.
- Confirmar que el certificado fue aceptado en el navegador si aplica.
- Confirmar que `config/qa.yaml` o variables de entorno tienen `office`.
- Confirmar que existe el fixture real en `tests/data/<modulo>.csv`.
- Confirmar que los datos del fixture existen en el CMS y estan en estado usable.
- Ejecutar primero `pytest --collect-only`.
- Ejecutar luego `tests/unit`.
- Ejecutar despues un solo modulo, no toda la suite de golpe.

Durante un fallo:

- Si falta CSV o dato: debe ser `skipped`.
- Si aparece banner del CMS como "Ha ocurrido un error": clasificar como problema de app/dato y guardar evidencia.
- Si hay timeout esperando iframe/control: revisar selector o carga del modulo.
- Si el login no entra al home: revisar `office`, usuario, clave, certificado o disponibilidad del CMS.

## Estado de verificacion realizado

Comandos ejecutados despues de los cambios:

```powershell
python -m pytest tests/unit -q
```

Resultado:

```text
10 passed
```

```powershell
python -m pytest --collect-only -q
```

Resultado:

```text
41 tests collected
```

```powershell
python -m pytest tests/e2e/test_cm85_reporte_tarjetas_emitidas.py -q
```

Resultado:

```text
1 skipped
```

Razon: no existe aun el fixture real `tests/data/cm85.csv`; solo existe el ejemplo `tests/data/cm85.csv example`.

## Estado actual del working tree

Archivos modificados detectados:

```text
config/qa.yaml
config/qa.yaml example
conftest.py
pages/ciclos/ciclo_tarjeta.py
pages/cm01_page.py
pages/cm14_trazabilidad_page.py
pages/cm16_cuenta_page.py
pages/cm60_canceladas_page.py
pages/cm85_emitidas_page.py
pages/login_page.py
pages/ws02_transacciones_page.py
tests/e2e/test_cm14_trazabilidad_tarjetas.py
tests/e2e/test_cm16_tarjetas_por_cuentas.py
tests/e2e/test_cm85_reporte_tarjetas_emitidas.py
utils/selectors.py
```

Archivos nuevos o sin trackear detectados:

```text
REFACTORING_REPORT.md
pages/base_account_page.py
pages/base_report_page.py
pages/base_webforms_page.py
tests/data/cm85.csv example
tests/e2e/ciclos/test_cm01_nominada.py
tests/unit/
utils/exceptions.py
utils/test_data.py
```

Nota: habia cambios previos en el working tree. No se revirtieron ni se eliminaron; se trabajo sobre el estado actual.

## Proxima fase recomendada

1. Crear fixtures reales para los modulos prioritarios:
   - `tests/data/cm85.csv`;
   - `tests/data/cm60.csv`;
   - `tests/data/ws02.csv`;
   - `tests/data/cm14.csv`;
   - `tests/data/cm16.csv`.
2. Migrar cada test E2E para cargar desde `utils/test_data.py`.
3. Agregar descubrimiento progresivo solo en modulos donde el dato cambia mucho.
4. Clasificar resultados de cada flujo como `success`, `data_invalid`, `app_error` o `automation_error`.
5. Adjuntar siempre screenshot, modulo, caso usado y razon de skip/fallo.
