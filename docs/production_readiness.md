# Preparación para producción del CMS Runner

Fecha de revisión: 2026-08-24

## Decisión actual

**NO-GO** hasta rotar la credencial local expuesta y completar una prueba
controlada contra el ambiente CMS autorizado. El backend, la interfaz, las
pruebas unitarias y Chromium quedaron estables en local; esta estación ya
informa `ready`.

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
- Aprendizaje transaccional: una regla solo cambia en memoria después de
  confirmarse su persistencia; los fallos de almacenamiento se reportan.

## Bloqueos de salida

| ID | Prioridad | Evidencia comprobada | Acción de cierre |
|---|---|---|---|
| PROD-003 | P0 | El archivo local ignorado `config/qa.yaml` contiene una contraseña real en texto plano. | Rotar esa contraseña y mover el secreto al mecanismo aprobado por operaciones. No versionarlo. |
| PROD-004 | P0 | No se ejecutó un smoke real de CM35 durante esta revisión. | Con navegador instalado y acceso autorizado, ejecutar CM35 y revisar evidencia, resultado e historial. |

## Bloqueos cerrados en esta revisión

| ID | Resultado |
|---|---|
| PROD-001 | Chromium instalado; smoke aislado correcto y readiness en estado `ready`. |
| PROD-002 | Dependencias actualizadas; `npm audit` informa cero vulnerabilidades. |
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

## Deuda pendiente

| ID | Prioridad | Riesgo | Recomendación |
|---|---|---|---|
| PROD-005 | P1 | `requirements.txt` usa rangos `>=`; una instalación futura puede cambiar sin revisión. | Generar y aprobar un lock reproducible con hashes. |
| PROD-008 | P1 | HTTPS, certificados, acceso de red y logs centralizados todavía dependen de infraestructura externa. El runner ya rechaza cuerpos mayores a 12 MB. | Publicar detrás de un proxy TLS, aplicar allowlist/red privada y centralizar logs. Mantener un límite externo igual o menor al interno. |
| PROD-009 | P2 | No hay política externa de respaldo de evidencias ni métricas/alertas. | Definir backup, cuota de disco, alertas por readiness/errores y tiempo de retención empresarial. |

## Evidencia de verificación local

- `pytest tests/unit`: **191 aprobadas**.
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
- No se lanzó ninguna automatización contra el CMS real durante esta revisión.

## Criterio de GO

1. Resolver PROD-003 y PROD-004.
2. Confirmar `/health` con HTTP 200 y `/health/ready` con HTTP 200.
3. Confirmar `npm audit` sin vulnerabilidades altas o documentar una excepción aprobada.
4. Ejecutar el smoke CM35 y conservar su evidencia.
5. Validar despliegue HTTPS, restauración/rollback y monitoreo antes de habilitar usuarios.
