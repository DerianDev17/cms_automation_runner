"""Pasos de validacion extraidos del manual CMS GUIA.pdf.
Formato amigable para testers: cada modulo tiene descripcion, pasos y resultado esperado.
"""

VALIDATIONS: dict[str, dict] = {
    "CM01": {
        "name": "Solicitud de Tarjetas",
        "description": "Verifica el proceso de solicitud inicial de una tarjeta de debito para un cliente.",
        "steps": [
            "Seleccionar el criterio de busqueda (por numero de cuenta o identificacion del cliente)",
            "Hacer clic en 'Buscar por' y elegir la opcion deseada",
            "Hacer clic en 'Consultar' para desplegar la lista de resultados",
            "Seleccionar el cliente deseado haciendo doble clic en el registro",
            "Seleccionar la cuenta del cliente, hacer clic en 'Edit', marcar redes y 'Update'",
            "Hacer clic en 'Continuar'",
            "Completar pestana Generales: BIN, Producto, Grupo, Tipo Solicitud, Nombre en Tarjeta, Oficina Entrega, Limites",
            "Completar pestana Autorizaciones: seleccionar canales de operacion",
            "Hacer clic en boton para generar numero de tarjeta",
            "Validar que se genere ventana de impresion de solicitud si la configuracion lo permite",
        ],
        "expected_result": "La solicitud de tarjeta se completa exitosamente y se genera el numero de tarjeta.",
    },
    "CM02": {
        "name": "Solicitud de Tarjetas Adicionales",
        "description": "Verifica el proceso de solicitud de una tarjeta adicional asociada a una tarjeta principal existente.",
        "steps": [
            "Ingresar el numero completo de la tarjeta principal o usar el icono de busqueda",
            "Seleccionar la tarjeta principal y hacer clic en 'Continuar'",
            "Seleccionar los canales en los cuales la tarjeta adicional podra operar",
            "Editar cada registro de cuenta definiendo permisos (Consulta, Retiro, Transferencias, Compras)",
            "Validar que al menos una cuenta sea especificada para usarse",
            "Ingresar datos del tarjetahabiente adicional: Identificacion, Tipo ID, Fecha Nacimiento, Nombre",
            "Completar limites: Nro.Max.Mov.Dia, Monto Max.Ret.Dia, Monto Max.Ret.Mes",
            "Hacer clic en 'Solicitar'",
        ],
        "expected_result": "La tarjeta adicional se solicita correctamente y se genera ventana de impresion si aplica.",
    },
    "CM10": {
        "name": "Emision de Tarjetas",
        "description": "Verifica el proceso de emision de tarjetas realizado por el departamento encargado.",
        "steps": [
            "Seleccionar Entidad, BIN a emitir, Modelo a emitir, Region a emitir",
            "Ingresar fecha de emision",
            "Opcional: Generar listado oficinas (1x1), Genera archivo tarjetas, Genera sobres",
            "Marcar 'Emite Nuevas Tarjetas' o 'Re-Emision' segun corresponda",
            "Definir rango Tarjeta Desde - Tarjeta Hasta si es necesario",
            "Hacer clic en opcion para generar archivos bajo estructura Logikard",
            "Validar que los archivos se ingresen automaticamente en el buzon SFTP",
            "Validar que se presente ventana con el reporte de tarjetas emitidas",
        ],
        "expected_result": "Las tarjetas se emiten correctamente y se genera el reporte de emision.",
    },
    "CM07": {
        "name": "Recepcion de Tarjetas",
        "description": "Verifica el proceso de recepcion de tarjetas por parte de la entidad.",
        "steps": [
            "Ingresar numero de lote (obtenido de reportes diarios de emision)",
            "O seleccionar 'No. Lote a recibir' para ver lotes pendientes automaticos",
            "Seleccionar la oficina que realizara la recepcion y el departamento encargado",
            "Validar que la oficina tenga lotes pendientes",
            "Hacer clic en 'Continuar'",
            "Gestionar tarjetas en mal estado o no entregadas cambiando su estatus",
            "Hacer clic en 'Procesar'",
            "Validar que el sistema genere el reporte correspondiente",
        ],
        "expected_result": "Las tarjetas se reciben correctamente y se genera el reporte de recepcion.",
    },
    "CM03": {
        "name": "Entrega de Tarjetas",
        "description": "Verifica el proceso de entrega de tarjetas a los clientes una vez emitidas y recibidas.",
        "steps": [
            "Digitar el numero de tarjeta o usar el icono de busqueda",
            "En la pantalla de ayuda, seleccionar el tipo de dato o busqueda requerido",
            "Hacer clic en 'Consultar'",
            "Seleccionar la tarjeta encontrada haciendo doble clic",
            "Hacer clic en 'Continuar'",
            "Hacer clic en 'Entregar' para otorgar la tarjeta al cliente",
        ],
        "expected_result": "La tarjeta se entrega exitosamente al cliente.",
    },
    "CM06": {
        "name": "Mantenimiento de Tarjetas",
        "description": "Permite realizar diversas operaciones de mantenimiento sobre una tarjeta existente.",
        "steps": [
            "Ingresar el numero de tarjeta o usar el icono de busqueda para localizarla",
            "Seleccionar la tarjeta deseada de los resultados de busqueda",
            "Realizar las modificaciones o acciones de mantenimiento segun el caso",
            "Guardar los cambios",
            "Validar que los cambios se apliquen correctamente",
        ],
        "expected_result": "Las operaciones de mantenimiento se ejecutan correctamente.",
    },
    "CM04": {
        "name": "Suspension / Reposicion de Tarjetas",
        "description": "Cubre la suspension temporal o permanente de una tarjeta y su posterior reposicion.",
        "steps": [
            "Buscar la tarjeta a suspender",
            "Seleccionar la opcion de suspension (temporal o permanente)",
            "Confirmar la accion",
            "Validar que el estado de la tarjeta cambie a suspendido segun lo seleccionado",
            "Para reposicion: buscar la tarjeta suspendida",
            "Seleccionar la opcion de reposicion",
            "Validar que se genere una nueva tarjeta y la anterior quede inactiva",
            "Verificar que la nueva tarjeta este activa y funcional",
        ],
        "expected_result": "La suspension se aplica correctamente. La reposicion genera nueva tarjeta activa.",
    },
    "CM13": {
        "name": "Activacion de Tarjetas",
        "description": "Verifica la activacion de una tarjeta inactiva o suspendida temporalmente.",
        "steps": [
            "Buscar la tarjeta a activar",
            "Seleccionar la opcion de activacion",
            "Confirmar la accion",
            "Validar que el estado de la tarjeta cambie a activo",
        ],
        "expected_result": "La tarjeta se activa correctamente.",
    },
    "CM63": {
        "name": "Desbloqueo de Tarjetas",
        "description": "Verifica el desbloqueo de una tarjeta bloqueada (ej. por intentos fallidos de PIN).",
        "steps": [
            "Buscar la tarjeta bloqueada",
            "Seleccionar la opcion de desbloqueo",
            "Confirmar la accion",
            "Validar que la tarjeta se encuentre desbloqueada y funcional",
        ],
        "expected_result": "La tarjeta se desbloquea correctamente.",
    },
    "CM14": {
        "name": "Trazabilidad de Tarjetas",
        "description": "Rastrea el historial de una tarjeta desde su ingreso al sistema hasta su entrega al cliente.",
        "steps": [
            "Ingresar el numero de tarjeta directamente o usar el icono de busqueda",
            "Seleccionar la tarjeta deseada de los resultados de busqueda",
            "Hacer clic en 'Aceptar'",
            "Validar que se genere el reporte de trazabilidad de la tarjeta",
            "Verificar que muestre todos los movimientos y estados por los que ha pasado",
        ],
        "expected_result": "Se genera el reporte de trazabilidad mostrando el historial completo de la tarjeta.",
    },
    "CM35": {
        "name": "Parametros de Costos",
        "description": "Verifica que la configuracion de tarifas de emision este disponible por tipo de tarjeta y cliente.",
        "steps": [
            "Ingresar al CMS y abrir el modulo CM35",
            "Verificar que se muestre la pantalla Parametros de Costos",
            "Validar que existan parametros seleccionables de configuracion",
            "Validar que se muestren los campos editables de tarifas",
            "Capturar la vista final como evidencia sin alterar las tarifas globales",
        ],
        "expected_result": "La configuracion de costos de emision se muestra con sus parametros y tarifas editables.",
    },
    "CM44": {
        "name": "Reimpresion de Solicitudes",
        "description": "Permite reimprimir la solicitud de tarjeta de debito o el documento de entrega.",
        "steps": [
            "Seleccionar la tarjeta o ingresar su numero",
            "Hacer clic en 'Continuar'",
            "En el campo 'Tipo Documento', escoger la opcion a reimprimir (solicitud o documento de entrega)",
            "Hacer clic en 'Imprimir'",
            "Validar que el reporte definido por la entidad se genere correctamente",
        ],
        "expected_result": "El documento se reimprime correctamente con el formato definido por la entidad.",
    },
    "CM45": {
        "name": "Consulta de Tarjetas",
        "description": "Realiza consultas detalladas sobre las tarjetas mostrando informacion en diferentes pestanas.",
        "steps": [
            "Ingresar el numero de tarjeta o usar el icono de busqueda",
            "Seleccionar el tipo de dato o busqueda y hacer clic en 'Consultar'",
            "Seleccionar la tarjeta deseada y hacer doble clic, luego clic en 'Continuar'",
            "Pestana Personal: verificar identificacion, nombre, direccion, correo, fechas, ubicacion/estado",
            "Pestana Cuentas: verificar permisos de consulta, retiro, transferencia, compras, numero de cuenta",
            "Pestana General: verificar datos adicionales, categoria, limites de movimientos y retiros",
            "Pestana Autorizaciones: verificar los canales autorizados para la tarjeta",
            "Pestana Adicionales: verificar tarjetas adicionales relacionadas a la principal",
            "Pestana Cupos Usados: verificar cupos usados en diferentes canales",
            "Al finalizar, hacer clic en 'Salir' para volver a la pantalla original",
        ],
        "expected_result": "Todas las pestanas muestran la informacion correcta de la tarjeta consultada.",
    },
    "CM18": {
        "name": "Tarjetas Por Opcion",
        "description": "Visualiza la informacion de las tarjetas segun sus diferentes procesos y estados.",
        "steps": [
            "Elegir los criterios de filtrado: Entidad, BIN, Producto, Grupo, rangos de fecha",
            "Seleccionar todas las tarjetas, todos los estados, o combinaciones especificas",
            "Nota: rango de fechas de vencimiento tiene prioridad sobre otros rangos de fechas",
            "Hacer clic en 'Aceptar'",
            "Validar que el reporte se genere correctamente mostrando la informacion segun los filtros",
        ],
        "expected_result": "El reporte se genera correctamente con las tarjetas filtradas por los criterios seleccionados.",
    },
    "CM19": {
        "name": "Historial de Tarjetas",
        "description": "Lista todos los movimientos administrativos de una tarjeta en un rango de fechas.",
        "steps": [
            "Si se ingresa numero de tarjeta: lista todas las transacciones de esa tarjeta",
            "Si no se ingresa tarjeta: ingresar rango de fechas para historial de todas las tarjetas",
            "Usar el icono de busqueda para seleccionar la tarjeta si es necesario",
            "Hacer clic en 'Aceptar'",
            "Validar que el reporte de historial de tarjetas se genere correctamente",
        ],
        "expected_result": "El reporte de historial se genera correctamente con todos los movimientos administrativos.",
    },
    "CM21": {
        "name": "Consulta de Clave",
        "description": "Genera un historial de los usuarios que han accedido al chequeo de claves.",
        "steps": [
            "Seleccionar la Oficina, el Usuario, el rango de fechas y el numero de tarjeta",
            "Usar el icono de ayuda para seleccionar la tarjeta si es necesario",
            "Hacer clic en 'Aceptar'",
            "Validar que el reporte se refleje correctamente y se pueda imprimir",
            "Verificar que si la tarjeta tuvo movimientos de consulta de claves, aparezcan en el reporte",
        ],
        "expected_result": "El reporte de consulta de clave se genera correctamente con los movimientos registrados.",
    },
    "CM22": {
        "name": "Reporte de Tarjetas por Procesos",
        "description": "Muestra las tarjetas segun los procesos por los que han pasado.",
        "steps": [
            "Seleccionar los filtros necesarios: tipo de proceso, estado, rango de fechas",
            "Generar el reporte",
            "Validar que el reporte muestre las tarjetas agrupadas por proceso",
        ],
        "expected_result": "El reporte muestra las tarjetas correctamente agrupadas por proceso.",
    },
    "CM16": {
        "name": "Tarjeta Por Cuenta",
        "description": "Muestra todas las tarjetas asociadas a la cuenta de un cliente (principales, adicionales, activas, canceladas).",
        "steps": [
            "Ingresar la Entidad, el tipo de Cuenta (Corriente o de Ahorros) y el numero de Cuenta",
            "Usar el icono de ayuda para buscar la cuenta si es necesario",
            "Hacer clic en 'Aceptar'",
            "Validar que el reporte se genere y se pueda imprimir",
            "Verificar que muestre el historial de tarjetas por cuenta",
        ],
        "expected_result": "El reporte historico de tarjetas por cuenta se genera correctamente.",
    },
    "CM85": {
        "name": "Reporte de Tarjetas Emitidas",
        "description": "Visualiza el listado de las tarjetas que seran emitidas.",
        "steps": [
            "Ingresar: Entidad, Bin, Region",
            "Seleccionar un modelo especifico o 'Procesar Todos los Modelos'",
            "Definir una oficina o 'Procesar Todas las Oficinas'",
            "Indicar la fecha de emision",
            "Escoger 'Tarjetas Emitidas' o 'Emitidas - Impresion'",
            "Generar el reporte",
            "Validar que muestre el listado de tarjetas a emitir",
        ],
        "expected_result": "El reporte de tarjetas emitidas se genera correctamente con el listado esperado.",
    },
    "CM60": {
        "name": "Tarjetas Canceladas",
        "description": "Lista las tarjetas que han sido canceladas.",
        "steps": [
            "Seleccionar los filtros necesarios (rango de fechas de cancelacion)",
            "Generar el reporte",
            "Validar que el reporte muestre correctamente las tarjetas canceladas",
        ],
        "expected_result": "El reporte muestra las tarjetas canceladas en el periodo especificado.",
    },
    "CM46": {
        "name": "Reporte de Lotes Pendientes",
        "description": "Lista los lotes de tarjetas que estan pendientes de procesamiento.",
        "steps": [
            "Generar el reporte",
            "Validar que el reporte muestre los lotes pendientes y su estado",
        ],
        "expected_result": "El reporte muestra correctamente los lotes pendientes de procesamiento.",
    },
    "CM83": {
        "name": "Cupos por Oficina",
        "description": "Verifica la asignacion y gestion de cupos de tarjetas innominadas por oficina.",
        "steps": [
            "Navegar a la opcion de gestion de cupos por oficina",
            "Seleccionar una oficina especifica",
            "Verificar los cupos asignados para tarjetas innominadas",
            "Si es necesario, modificar los cupos y guardar los cambios",
            "Validar que los cambios se reflejen correctamente",
        ],
        "expected_result": "Los cupos por oficina se visualizan y modifican correctamente.",
    },
    "CM70": {
        "name": "Solicitud de Tarjetas Innominadas",
        "description": "Verifica el proceso de solicitud de tarjetas innominadas.",
        "steps": [
            "Navegar a la opcion de solicitud de tarjetas innominadas",
            "Ingresar la cantidad de tarjetas innominadas a solicitar",
            "Especificar el tipo de producto o BIN si es requerido",
            "Confirmar la solicitud",
            "Validar que la solicitud se registre correctamente en el sistema",
        ],
        "expected_result": "La solicitud de tarjetas innominadas se registra correctamente.",
    },
    "CM86": {
        "name": "Impresion de Tarjetas Innominadas",
        "description": "Verifica el proceso de impresion de tarjetas innominadas.",
        "steps": [
            "Seleccionar las tarjetas innominadas que se desean imprimir",
            "Iniciar el proceso de impresion",
            "Validar que las tarjetas se impriman correctamente con los datos esperados",
        ],
        "expected_result": "Las tarjetas innominadas se imprimen correctamente.",
    },
    "WS01": {
        "name": "Movimientos del Switch",
        "description": "Genera reportes de movimientos del switch con opcion de ver detalle completo.",
        "steps": [
            "Configurar el rango de fechas para el reporte",
            "Seleccionar la opcion 'Detalles' para vista completa",
            "Generar el reporte",
            "Validar que el reporte muestre los movimientos del switch correctamente",
            "Verificar que los datos de cada transaccion sean correctos",
        ],
        "expected_result": "El reporte de movimientos del switch se genera correctamente con los detalles.",
    },
    "WS02": {
        "name": "Consulta de Transacciones Switch",
        "description": "Consulta transacciones del switch con rango de fechas y captura resultados.",
        "steps": [
            "Configurar el rango de fechas para la consulta",
            "Ejecutar la consulta",
            "Validar que se muestren los resultados o el mensaje 'sin registros'",
            "Verificar el detalle de las transacciones si existen",
        ],
        "expected_result": "La consulta retorna las transacciones del switch en el rango de fechas especificado.",
    },
}


def get_validation(module_code: str) -> dict | None:
    """Retorna los pasos de validacion para un modulo, o None si no existe."""
    return VALIDATIONS.get(module_code.upper())


def list_validations() -> list[dict]:
    """Retorna todos los modulos con sus pasos de validacion."""
    return [{"code": k, **v} for k, v in VALIDATIONS.items()]
