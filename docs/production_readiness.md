# Preparación para producción del CMS Runner

Fecha de revisión: 2026-08-24

## Decisión actual

**NO-GO** hasta rotar la credencial local expuesta. La prueba controlada de
CM35 contra el ambiente CMS autorizado ya fue aprobada con un perfil de solo
lectura; el backend, la interfaz, las pruebas unitarias y Chromium quedaron
estables en local y esta estación informa `ready`.

## Controles implementados

- Autenticación obligatoria y documentación desactivada en producción.
- Sesión firmada en cookie `HttpOnly`, `Secure` y `SameSite=Strict`.
- CSP, HSTS, CORS cerrado por defecto y respuestas API sin caché.
- Reportes HTML de evidencia entregados como descarga.
- Ejecuciones con cola acotada, cancelación del árbol pytest/Chromium y timeout.
- Estados fallidos diferenciados de los completados.
- Planes Excel con progreso, dos trabajadores y cancelación real.
- Trabajos persistidos; un reinicio conserva los terminados y marca los activos como interrumpidos.
- Archivos de carga limitados y validados; Excel sensible eliminado al terminar.
- Cuerpos HTTP limitados a 12 MB, incluso cuando llegan fragmentados.
- Rutas absolutas independientes del directorio desde el que inicia el servicio.
- Retención configurable de evidencias completadas.
- Endpoints `/health` y `/health/ready` para vida y disponibilidad.
- CI para pruebas unitarias, descubrimiento de casos, auditoría, lint y build.
- Smoke CM35 manual protegido por entorno, secretos y publicación de evidencia.
- Asistente supervisado: genera planes, bloquea ambigüedades, rechaza pasos
  incompletos antes de abrir Chromium y retira datos numéricos sensibles de su
  memoria aprobada.
- Resolución adaptable para los módulos implementados: prioriza selectores
  aprobados y usa roles, etiquetas, placeholders o texto visible solo cuando el
  control es único; no fuerza clics ni depende de pausas predeterminadas.
- Aprendizaje equivalente dentro de un módulo y reutilización entre módulos
  únicamente después del consenso de al menos dos aprobaciones QA sin conflicto.
- Pasos de evidencia, manuales, condicionales y externos clasificados de forma
  explícita; un paso manual nunca puede cerrar una ejecución como aprobada.
- Evidencia del asistente aislada por ejecución, visible en el historial y
  sometida a la retención configurada.
- Evidencia E2E, capturas finales y vídeos aislados por ejecución y módulo,
  incluso cuando no se selecciona un caso individual.
- Reportes emergentes y postbacks WebForms sincronizados con estados visibles;
  el helper compartido ya no usa pausas fijas ni oculta timeouts de carga.
- La espera compartida de módulos filtra controles visibles antes de elegir el
  primero, por lo que tolera formularios WebForms con controles ocultos.
- El smoke CM35 valida presencia de valores y registra sus permisos sin exigir
  edición; funciona con perfiles editables y de solo lectura sin cambiar costos.
- Aprendizaje transaccional: una regla solo cambia en memoria después de
  confirmarse su persistencia; los fallos de almacenamiento se reportan.
- Los casos E2E que cambian estado en el CMS se omiten por defecto y requieren
  `CMS_ALLOW_MUTATIONS=1` más datos QA explícitos para ejecutarse.
- Los reportes con resultados vacíos válidos conservan evidencia y no se
  clasifican como fallos de automatización.

## Bloqueos de salida

| ID | Prioridad | Evidencia comprobada | Acción de cierre |
|---|---|---|---|
| PROD-003 | P0 | El archivo local ignorado `config/qa.yaml` contiene una contraseña real en texto plano. | Rotar esa contraseña y mover el secreto al mecanismo aprobado por operaciones. No versionarlo. |

## Bloqueos cerrados en esta revisión

| ID | Resultado |
|---|---|
| PROD-001 | Chromium instalado; smoke aislado correcto y readiness en estado `ready`. |
| PROD-002 | Dependencias actualizadas; `npm audit` informa cero vulnerabilidades. |
| PROD-004 | Smoke real CM35 aprobado en QA con un perfil de solo lectura; reporte, captura y vídeo conservados en `evidencias/20260824_100626/CM35`. |
| PROD-006 | CI versionado y smoke CM35 manual protegido disponibles en GitHub Actions. |
| PROD-007 | Estado de trabajos persistido; las ejecuciones interrumpidas se recuperan como fallidas al reiniciar. |
| PROD-010 | Las capturas del asistente usan una carpeta única por ejecución, se registran y respetan `CMS_RUNNER_MAX_EVIDENCE_RUNS`. |
| PROD-011 | La memoria aprendida conserva el último estado confirmado si falla el disco y la API responde 503. |

## Deuda técnica cerrada en esta revisión

| ID | Resultado |
|---|---|
| TECH-001 | Capturas, vídeos y adjuntos de pytest comparten la ruta configurada `<raíz>/<run_id>/<módulo>` sin depender de `CASE_ID`. |
| TECH-002 | Los reportes emergentes esperan carga y contenido visible; los timeouts ya no producen capturas vacías silenciosas. |
| TECH-003 | Se retiró la pausa fija de 3 segundos del postback compartido por CM17, CM88, CM89, CMA4, CM97 y MD16. |
| TECH-004 | El asistente navega los 37 módulos implementados y resuelve 103 acciones del catálogo por selector u objetivo visible; 27 acciones ambiguas permanecen bloqueadas. |
| TECH-005 | El aprendizaje reconoce frases equivalentes y solo cruza módulos cuando dos módulos aprobados coinciden en el selector. |
| TECH-006 | Once instrucciones condicionales o externas y una captura se clasifican explícitamente; ya no caen en un clic genérico. |
| TECH-007 | La espera de carga selecciona el primer control visible y evita timeouts cuando el DOM conserva controles ocultos. |
| TECH-008 | CM35 distingue valores editables y de solo lectura; el smoke ya no confunde permisos limitados con una pantalla incompleta. |
| TECH-009 | Los filtros WebForms dependientes usan `select_option` y respetan controles deshabilitados o de solo lectura; CM17, CM88, CM89, CM97, CMA4 y MD16 quedaron validados. |
| TECH-010 | CM22 y CM46 aceptan estados vacíos comprobados; CM19, CM83, WS01 y CM06 distinguen falta de datos de una falla del bot. |
| TECH-011 | Los módulos transaccionales están bloqueados por defecto y solo se habilitan mediante una autorización explícita por entorno. |

## Deuda pendiente

| ID | Prioridad | Riesgo | Recomendación |
|---|---|---|---|
| PROD-005 | P1 | `requirements.txt` usa rangos `>=`; una instalación futura puede cambiar sin revisión. | Generar y aprobar un lock reproducible con hashes. |
| PROD-008 | P1 | HTTPS, certificados, acceso de red y logs centralizados todavía dependen de infraestructura externa. El runner ya rechaza cuerpos mayores a 12 MB. | Publicar detrás de un proxy TLS, aplicar allowlist/red privada y centralizar logs. Mantener un límite externo igual o menor al interno. |
| TECH-012 | P1 | Persisten importaciones mixtas (`utils`/`pages` y `cms_automation.utils`/`cms_automation.pages`) en 54 archivos. Esto puede duplicar tipos de excepción, como se comprobó en CM06. | Migrar por módulo a importaciones canónicas, con una prueba que confirme identidad de excepciones y la suite unitaria completa por cada lote. |
| QA-001 | P1 | No hay tarjetas ni cuentas QA en los archivos runtime y WS01 no ofrece una red de origen. Seis consultas y los flujos transaccionales no pueden validarse de extremo a extremo. | Proporcionar entidades QA descartables y su procedimiento de limpieza antes de habilitar mutaciones. |
| QA-002 | P1 | El CMS rechazó intermitentemente la misma cuenta durante dos lotes largos, aunque los casos aislados posteriores iniciaron sesión correctamente. | Correlacionar los intentos con logs del CMS y definir una política de reintento que considere el bloqueo de cuenta antes de automatizarla. |
| PROD-009 | P2 | No hay política externa de respaldo de evidencias ni métricas/alertas. | Definir backup, cuota de disco, alertas por readiness/errores y tiempo de retención empresarial. |

## Evidencia de verificación local

- `pytest tests/unit`: **207 aprobadas**.
- Descubrimiento seguro: **239 casos encontrados** sin ejecutar el CMS.
- `npm run lint`: aprobado.
- `npm run build`: aprobado.
- `npm audit`: **0 vulnerabilidades**.
- `python -m pip check`: sin dependencias Python rotas.
- Smoke aislado de Chromium: aprobado.
- Readiness local: `frontend`, `evidence_storage` y `playwright_browser` en `true`.
- Prueba UI aislada: 2 trabajos creados, 2 cancelados y 0 llamadas a la ruta
  bloqueante retirada.
- Asistente UI aislado: plan CM35 generado, paso ambiguo bloqueado después de editar
  su selector y 0 errores de consola.
- Smoke real CM35: **1 aprobado en 7.85 s**, sin guardar ni modificar valores;
  evidencia en `evidencias/20260824_100626/CM35`.
- Lote de solo lectura: **15 casos aprobados y 6 omitidos por falta de datos QA**.
  El lote consolidado está en `evidencias/20260824_152515/READ_ONLY_FINAL` y
  la confirmación aislada de CM85 en `evidencias/20260824_153408/CM85`.
- Protección transaccional: **15 casos bloqueados antes de autenticarse**;
  evidencia en `evidencias/20260824_154000/TRANSACTION_GUARD`.
- CM06 aislado: autenticación y navegación correctas; caso omitido de forma
  controlada por ausencia de `TEST_CARDS`, con evidencia en
  `evidencias/20260824_154500/CM06`.

## Criterio de GO

1. Resolver PROD-003.
2. Confirmar `/health` con HTTP 200 y `/health/ready` con HTTP 200.
3. Confirmar `npm audit` sin vulnerabilidades altas o documentar una excepción aprobada.
4. Conservar la evidencia aprobada de CM35 y repetir el smoke antes de la salida.
5. Validar despliegue HTTPS, restauración/rollback y monitoreo antes de habilitar usuarios.
