"""Fuente canonica de metadatos y tests ejecutables por modulo CMS."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ModuleDefinition:
    code: str
    name: str
    type: str
    category: str
    required_data: str
    test_path: str | None = None
    marker: str | None = None

    @property
    def implemented(self) -> bool:
        return bool(self.test_path and self.marker)

    def to_api_dict(self) -> dict[str, str | bool]:
        data = asdict(self)
        data.pop("test_path")
        data.pop("marker")
        data["implemented"] = self.implemented
        return data


MODULE_CATALOG: tuple[ModuleDefinition, ...] = (
    ModuleDefinition("CM01", "Solicitud de Tarjetas", "ciclo_nominada", "Ciclo Nominada", "clients", "tests/e2e/test_cm01_solicitud.py", "cm01"),
    ModuleDefinition("CM02", "Solicitud Tarjeta Adicional", "ciclo_nominada", "Ciclo Nominada", "cards", "tests/e2e/test_cm02_adicional.py", "cm02"),
    ModuleDefinition("CM10", "Emision de Tarjetas", "ciclo_nominada", "Ciclo Nominada", "none", "tests/e2e/test_cm10_emision.py", "cm10"),
    ModuleDefinition("CM07", "Recepcion de Tarjetas", "ciclo_nominada", "Ciclo Nominada", "none", "tests/e2e/test_cm07_recepcion.py", "cm07"),
    ModuleDefinition("CM03", "Entrega de Tarjetas", "ciclo_nominada", "Ciclo Nominada", "cards", "tests/e2e/test_cm03_entrega.py", "cm03"),
    ModuleDefinition("CM11", "Cambio de Clave", "ciclo_nominada", "Ciclo Nominada", "cards", "tests/e2e/test_cm11_cambio_clave.py", "cm11"),
    ModuleDefinition("CM83", "Cupos por Oficina", "ciclo_innominada", "Ciclo Innominada", "none", "tests/e2e/test_cm83_cupos_oficina.py", "cm83"),
    ModuleDefinition("CM70", "Solicitud Tarjetas Innominadas", "ciclo_innominada", "Ciclo Innominada", "none", "tests/e2e/test_cm70_innominada.py", "cm70"),
    ModuleDefinition("CMB7", "Tarjeta Adicional Innominada", "ciclo_innominada", "Ciclo Innominada", "cards", "tests/e2e/test_cmb7_adicional_innominada.py", "cmb7"),
    ModuleDefinition("CM86", "Impresion Innominadas", "ciclo_innominada", "Ciclo Innominada", "none", "tests/e2e/test_cm86_impresion_innominada.py", "cm86"),
    ModuleDefinition("CM06", "Mantenimiento de Tarjetas", "mantenimiento", "Mantenimiento", "cards", "tests/e2e/test_cm06_mantenimiento.py", "cm06"),
    ModuleDefinition("CM08", "Renovacion por Vigencia", "mantenimiento", "Mantenimiento", "none", "tests/e2e/test_cm08_renovacion.py", "cm08"),
    ModuleDefinition("CM04", "Suspension / Reposicion", "mantenimiento", "Mantenimiento", "cards", "tests/e2e/test_cm04_suspension.py", "cm04"),
    ModuleDefinition("CM13", "Activacion de Tarjetas", "mantenimiento", "Mantenimiento", "cards", "tests/e2e/test_cm13_activacion.py", "cm13"),
    ModuleDefinition("CM63", "Desbloqueo de Tarjetas", "mantenimiento", "Mantenimiento", "cards", "tests/e2e/test_cm63_desbloqueo.py", "cm63"),
    ModuleDefinition("CMC2", "Reposicion Tarjetas Anuladas", "mantenimiento", "Mantenimiento", "cards", "tests/e2e/test_cmc2_reposicion.py", "cmc2"),
    ModuleDefinition("CM35", "Parametros de Costos", "configuracion", "Mantenimiento", "none", "tests/e2e/test_cm35_parametros_costos.py", "cm35"),
    ModuleDefinition("CM14", "Trazabilidad de Tarjetas", "consulta", "Consultas y Reportes", "cards", "tests/e2e/test_cm14_trazabilidad_tarjetas.py", "cm14"),
    ModuleDefinition("CM44", "Reimpresion de Solicitudes", "consulta", "Consultas y Reportes", "cards", "tests/e2e/test_cm44_reimpresion_documentos.py", "cm44"),
    ModuleDefinition("CM45", "Consulta de Tarjetas", "consulta", "Consultas y Reportes", "cards", "tests/e2e/test_cm45_personal.py", "cm45"),
    ModuleDefinition("CM18", "Tarjetas por Opcion", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm18_reporte_tarjetas_por_opcion.py", "cm18"),
    ModuleDefinition("CM87", "Historia Tarjetas por Oficina", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm87_historia_oficina.py", "cm87"),
    ModuleDefinition("CM19", "Historial de Tarjetas", "consulta", "Consultas y Reportes", "cards", "tests/e2e/test_cm19_historial_tarjetas_debito.py", "cm19"),
    ModuleDefinition("CMA4", "Emitidas por Producto", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cma4_emitidas_producto.py", "cma4"),
    ModuleDefinition("CM85", "Reporte de Tarjetas Emitidas", "consulta", "Consultas y Reportes", "params", "tests/e2e/test_cm85_reporte_tarjetas_emitidas.py", "cm85"),
    ModuleDefinition("CM16", "Tarjeta por Cuenta", "consulta", "Consultas y Reportes", "accounts", "tests/e2e/test_cm16_tarjetas_por_cuentas.py", "cm16"),
    ModuleDefinition("CM21", "Consulta de Clave", "consulta", "Consultas y Reportes", "cards", "tests/e2e/test_cm21_reporte_consultas_clave.py", "cm21"),
    ModuleDefinition("CM88", "Tarjetas Anuladas/Suspendidas", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm88_anuladas_suspendidas.py", "cm88"),
    ModuleDefinition("CM60", "Tarjetas Canceladas", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm60_reporte_tarjetas_canceladas.py", "cm60"),
    ModuleDefinition("CM17", "Reporte de Costos", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm17_costos.py", "cm17"),
    ModuleDefinition("CM22", "Tarjetas por Procesos", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm22_reporte_tarjetas_por_procesos.py", "cm22"),
    ModuleDefinition("CM89", "Tarjetas por Vencer", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm89_vencer.py", "cm89"),
    ModuleDefinition("CM97", "Tarjetas por BIN", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm97_bin.py", "cm97"),
    ModuleDefinition("CM46", "Lotes Pendientes", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_cm46_reporte_lotes_pendientes.py", "cm46"),
    ModuleDefinition("MD16", "Autorizacion de Transacciones", "consulta", "Consultas y Reportes", "none", "tests/e2e/test_md16_autorizaciones.py", "md16"),
    ModuleDefinition("WS01", "Movimientos del Switch", "switch", "Switch", "none", "tests/e2e/test_ws01_movimientos_switch.py", "ws01"),
    ModuleDefinition("WS02", "Consulta Transacciones Switch", "switch", "Switch", "none", "tests/e2e/test_ws02_consulta_transacciones_switch.py", "ws02"),
)

MODULES_BY_CODE = {module.code: module for module in MODULE_CATALOG}


def module_api_data() -> list[dict[str, str | bool]]:
    """Devuelve copias serializables para que la API no exponga estado mutable."""
    return [module.to_api_dict() for module in MODULE_CATALOG]


def implemented_module_tests() -> dict[str, tuple[str, str]]:
    """Construye el indice de ejecucion a partir del catalogo canonico."""
    return {
        module.code: (module.test_path, module.marker)
        for module in MODULE_CATALOG
        if module.test_path and module.marker
    }
