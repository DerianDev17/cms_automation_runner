"""Catalogo de modulos CMS disponibles para automatizacion."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ..execution_catalog import test_cases_for_module

router = APIRouter()


class ModuleCaseInfo(BaseModel):
    case_id: str
    name: str
    line_number: int


class ModuleCasesResponse(BaseModel):
    module_code: str
    total: int
    cases: list[ModuleCaseInfo]


MODULES_DATA = [
    {"code": "CM01", "name": "Solicitud de Tarjetas", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "clients"},
    {"code": "CM02", "name": "Solicitud Tarjeta Adicional", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "cards"},
    {"code": "CM10", "name": "Emision de Tarjetas", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "none"},
    {"code": "CM07", "name": "Recepcion de Tarjetas", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "none"},
    {"code": "CM03", "name": "Entrega de Tarjetas", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "cards"},
    {"code": "CM11", "name": "Cambio de Clave", "type": "ciclo_nominada", "implemented": True, "category": "Ciclo Nominada", "required_data": "cards"},
    {"code": "CM83", "name": "Cupos por Oficina", "type": "ciclo_innominada", "implemented": True, "category": "Ciclo Innominada", "required_data": "none"},
    {"code": "CM70", "name": "Solicitud Tarjetas Innominadas", "type": "ciclo_innominada", "implemented": True, "category": "Ciclo Innominada", "required_data": "none"},
    {"code": "CMB7", "name": "Tarjeta Adicional Innominada", "type": "ciclo_innominada", "implemented": True, "category": "Ciclo Innominada", "required_data": "cards"},
    {"code": "CM86", "name": "Impresion Innominadas", "type": "ciclo_innominada", "implemented": True, "category": "Ciclo Innominada", "required_data": "none"},
    {"code": "CM06", "name": "Mantenimiento de Tarjetas", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "cards"},
    {"code": "CM08", "name": "Renovacion por Vigencia", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "none"},
    {"code": "CM04", "name": "Suspension / Reposicion", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "cards"},
    {"code": "CM13", "name": "Activacion de Tarjetas", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "cards"},
    {"code": "CM63", "name": "Desbloqueo de Tarjetas", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "cards"},
    {"code": "CMC2", "name": "Reposicion Tarjetas Anuladas", "type": "mantenimiento", "implemented": True, "category": "Mantenimiento", "required_data": "cards"},
    {"code": "CM14", "name": "Trazabilidad de Tarjetas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "cards"},
    {"code": "CM44", "name": "Reimpresion de Solicitudes", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "cards"},
    {"code": "CM45", "name": "Consulta de Tarjetas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "cards"},
    {"code": "CM18", "name": "Tarjetas por Opcion", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM87", "name": "Historia Tarjetas por Oficina", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM19", "name": "Historial de Tarjetas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "cards"},
    {"code": "CMA4", "name": "Emitidas por Producto", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM85", "name": "Reporte de Tarjetas Emitidas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "params"},
    {"code": "CM16", "name": "Tarjeta por Cuenta", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "accounts"},
    {"code": "CM21", "name": "Consulta de Clave", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "cards"},
    {"code": "CM88", "name": "Tarjetas Anuladas/Suspendidas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM60", "name": "Tarjetas Canceladas", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM17", "name": "Reporte de Costos", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM22", "name": "Tarjetas por Procesos", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM89", "name": "Tarjetas por Vencer", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM97", "name": "Tarjetas por BIN", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "CM46", "name": "Lotes Pendientes", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "MD16", "name": "Autorizacion de Transacciones", "type": "consulta", "implemented": True, "category": "Consultas y Reportes", "required_data": "none"},
    {"code": "WS01", "name": "Movimientos del Switch", "type": "switch", "implemented": True, "category": "Switch", "required_data": "none"},
    {"code": "WS02", "name": "Consulta Transacciones Switch", "type": "switch", "implemented": True, "category": "Switch", "required_data": "none"},
]


@router.get("/modules")
def list_modules(category: str | None = None):
    if category:
        return [m for m in MODULES_DATA if m["category"] == category]
    return MODULES_DATA


@router.get("/modules/{code}")
def get_module(code: str):
    code_upper = code.upper()
    for m in MODULES_DATA:
        if m["code"] == code_upper:
            return m
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail=f"Modulo {code_upper} no encontrado")


@router.get("/modules/{code}/cases")
def get_module_cases(code: str) -> ModuleCasesResponse:
    code_upper = code.upper()
    get_module(code_upper)
    cases = [ModuleCaseInfo(**vars(case)) for case in test_cases_for_module(code_upper)]
    return ModuleCasesResponse(
        module_code=code_upper,
        total=len(cases),
        cases=cases,
    )
