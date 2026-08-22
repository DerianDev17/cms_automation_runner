# Preparación para producción del CMS Runner

Fecha de revisión: 2026-08-22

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
- Archivos de carga limitados y validados; Excel sensible eliminado al terminar.
- Rutas absolutas independientes del directorio desde el que inicia el servicio.
- Retención configurable de evidencias completadas.
- Endpoints `/health` y `/health/ready` para vida y disponibilidad.
- CI para pruebas unitarias, descubrimiento de casos, auditoría, lint y build.
- Smoke CM35 manual protegido por entorno, secretos y publicación de evidencia.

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

## Deuda pendiente

| ID | Prioridad | Riesgo | Recomendación |
|---|---|---|---|
| PROD-005 | P1 | `requirements.txt` usa rangos `>=`; una instalación futura puede cambiar sin revisión. | Generar y aprobar un lock reproducible con hashes. |
| PROD-007 | P1 | El registro de trabajos activos vive en memoria y se pierde al reiniciar el servicio. | Persistir jobs en SQLite/PostgreSQL o marcar ejecuciones interrumpidas durante el arranque. |
| PROD-008 | P1 | HTTPS, certificados, límites de body y acceso de red dependen de infraestructura externa. | Publicar detrás de un proxy TLS con límite de 10 MB, allowlist/red privada y logs centralizados. |
| PROD-009 | P2 | No hay política externa de respaldo de evidencias ni métricas/alertas. | Definir backup, cuota de disco, alertas por readiness/errores y tiempo de retención empresarial. |

## Evidencia de verificación local

- `pytest tests/unit`: **133 aprobadas**.
- Descubrimiento seguro: **181 casos encontrados** sin ejecutar el CMS.
- `npm run lint`: aprobado.
- `npm run build`: aprobado.
- `npm audit`: **0 vulnerabilidades**.
- `python -m pip check`: sin dependencias Python rotas.
- Smoke aislado de Chromium: aprobado.
- Readiness local: `frontend`, `evidence_storage` y `playwright_browser` en `true`.
- Prueba UI aislada: 2 trabajos creados, 2 cancelados y 0 llamadas a la ruta
  bloqueante retirada.
- No se lanzó ninguna automatización contra el CMS real durante esta revisión.

## Criterio de GO

1. Resolver PROD-003 y PROD-004.
2. Confirmar `/health` con HTTP 200 y `/health/ready` con HTTP 200.
3. Confirmar `npm audit` sin vulnerabilidades altas o documentar una excepción aprobada.
4. Ejecutar el smoke CM35 y conservar su evidencia.
5. Validar despliegue HTTPS, restauración/rollback y monitoreo antes de habilitar usuarios.
