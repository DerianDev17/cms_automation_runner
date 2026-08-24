# Lista de verificación de mejoras sugeridas

Esta lista agrupa iniciativas que pueden planificarse para aumentar la robustez y el alcance de la automatización. Marca cada elemento al completarlo y añade comentarios cuando sea necesario.

## Infraestructura y mantenimiento

- [x] Configurar un pipeline de integración continua que ejecute pruebas unitarias, descubrimiento de casos, auditoría, lint y build en cada cambio a `main`.
- [x] Publicar el reporte unitario HTML y el panel compilado como artefactos del pipeline.
- [ ] Completar la limpieza periódica de `artefacts/`, `videos/` y `reports/`.
  Las evidencias del runner y del asistente ya tienen retención automática;
  aún falta cubrir las carpetas heredadas externas a `evidencias/`.
- [ ] Documentar un procedimiento de restauración de dependencias cuando se actualicen versiones de Playwright o Python.

## Cobertura funcional

- [ ] Priorizar con el equipo funcional los módulos de Consultas y Reportes que aún no tienen automatización.
- [ ] Elaborar casos de prueba para WS01 y WS02 una vez que los endpoints estén disponibles.

- [ ] Incorporar pruebas negativas (errores esperados, validaciones de permisos) en los módulos existentes.
- [ ] Añadir validaciones de contenido descargado (por ejemplo, comparar CSVs o PDFs generados).

## Calidad de código y reutilización

- [ ] Unificar los selectores en `utils/selectors.py` y reemplazar localizaciones frágiles por atributos `data-testid` cuando estén disponibles.
- [ ] Implementar validaciones de esquema de datos (con `pydantic` o `jsonschema`) para los servicios web.
- [ ] Crear utilidades para manejar datos de prueba parametrizados en `fixtures/`.
- [x] Definir convenciones de nombrado y aislamiento para evidencias (capturas y vídeos); documentadas en `docs/usage.md`.

## Observabilidad y reporte

- [ ] Habilitar Allure en el pipeline y publicar el reporte en cada ejecución nocturna.
- [ ] Registrar métricas de duración de pruebas y fallas repetidas para priorizar refactorizaciones.
- [ ] Evaluar la integración con herramientas de gestión de pruebas (TestRail, Zephyr) para vincular casos automáticos con casos manuales.

## Onboarding y documentación

- [ ] Revisar la documentación cada sprint y actualizarla cuando cambien los flujos del CMS.
- [ ] Añadir capturas de pantalla de los módulos clave para facilitar el entendimiento de nuevos integrantes.
- [ ] Documentar requisitos de red o VPN necesarios para acceder al CMS desde fuera de la intranet.
- [ ] Crear un glosario de términos y siglas utilizados en el proyecto dentro de `docs/`.

Personaliza esta lista según las prioridades del equipo e incorpora nuevas tareas conforme se identifiquen oportunidades adicionales.
