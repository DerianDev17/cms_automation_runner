"""Flujos / procesos de negocio del CMS."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()

FLOWS_DATA = [
    {
        "id": "ciclo_nominada",
        "name": "Ciclo de Vida - Tarjeta Nominada",
        "description": "Solicitud, emision, recepcion y entrega de tarjetas nominadas con datos del cliente.",
        "icon": "id-card",
        "steps": [
            {"code": "CM01", "name": "Solicitud de Tarjeta", "order": 1},
            {"code": "CM02", "name": "Tarjeta Adicional", "order": 2},
            {"code": "CM10", "name": "Emision de Tarjetas", "order": 3},
            {"code": "CM07", "name": "Recepcion de Tarjetas", "order": 4},
            {"code": "CM03", "name": "Entrega de Tarjetas", "order": 5},
        ],
    },
    {
        "id": "ciclo_innominada",
        "name": "Ciclo de Vida - Tarjeta Innominada",
        "description": "Gestion de cupos, solicitud, emision, recepcion y mantenimiento de tarjetas innominadas.",
        "icon": "layers",
        "steps": [
            {"code": "CM83", "name": "Cupos por Oficina", "order": 1},
            {"code": "CM70", "name": "Solicitud Innominadas", "order": 2},
            {"code": "CMB7", "name": "Adicional Innominada", "order": 3},
            {"code": "CM10", "name": "Emision", "order": 4},
            {"code": "CM07", "name": "Recepcion", "order": 5},
            {"code": "CM06", "name": "Mantenimiento", "order": 6},
            {"code": "CM86", "name": "Impresion", "order": 7},
            {"code": "CM03", "name": "Entrega", "order": 8},
        ],
    },
    {
        "id": "mantenimiento",
        "name": "Mantenimiento de Tarjetas",
        "description": "Suspension, activacion, desbloqueo, renovacion y reposicion de tarjetas.",
        "icon": "settings",
        "steps": [
            {"code": "CM06", "name": "Mantenimiento General", "order": 1},
            {"code": "CM08", "name": "Renovacion por Vigencia", "order": 2},
            {"code": "CM04", "name": "Suspension / Reposicion", "order": 3},
            {"code": "CM13", "name": "Activacion", "order": 4},
            {"code": "CM63", "name": "Desbloqueo", "order": 5},
            {"code": "CMC2", "name": "Reposicion Anuladas", "order": 6},
            {"code": "CM35", "name": "Parametros de Costos", "order": 7},
        ],
    },
    {
        "id": "consultas",
        "name": "Consultas y Reportes",
        "description": "Generacion de reportes, consultas y trazabilidad de tarjetas.",
        "icon": "file-text",
        "steps": [
            {"code": "CM14", "name": "Trazabilidad", "order": 1},
            {"code": "CM45", "name": "Consulta de Tarjetas", "order": 2},
            {"code": "CM16", "name": "Tarjeta por Cuenta", "order": 3},
            {"code": "CM18", "name": "Tarjetas por Opcion", "order": 4},
            {"code": "CM19", "name": "Historial de Tarjetas", "order": 5},
            {"code": "CM21", "name": "Consulta de Clave", "order": 6},
            {"code": "CM22", "name": "Tarjetas por Procesos", "order": 7},
            {"code": "CM44", "name": "Reimpresion", "order": 8},
            {"code": "CM46", "name": "Lotes Pendientes", "order": 9},
            {"code": "CM60", "name": "Tarjetas Canceladas", "order": 10},
            {"code": "CM85", "name": "Tarjetas Emitidas", "order": 11},
        ],
    },
    {
        "id": "switch",
        "name": "Servicios Switch",
        "description": "Movimientos y consultas de transacciones del switch.",
        "icon": "activity",
        "steps": [
            {"code": "WS01", "name": "Movimientos Switch", "order": 1},
            {"code": "WS02", "name": "Consulta Transacciones", "order": 2},
        ],
    },
]


@router.get("/flows")
def list_flows():
    return FLOWS_DATA


@router.get("/flows/{flow_id}")
def get_flow(flow_id: str):
    for f in FLOWS_DATA:
        if f["id"] == flow_id:
            return f
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail=f"Flujo {flow_id} no encontrado")
