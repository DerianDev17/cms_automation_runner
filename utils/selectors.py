# cms_automation/selectors.py
"""
Centralización de selectores comunes para evitar duplicación
y mejorar la mantenibilidad del código.
"""

from typing import List

# --- Login ---
LOGIN_USER_INPUT = "input[placeholder='Usuario']"
LOGIN_PASS_INPUT = "input[placeholder='Clave']"
LOGIN_PASS_FALLBACK_INPUT = "input[placeholder='Contraseña']"
LOGIN_OFFICE_INPUT = "input[placeholder='Oficina']"
LOGIN_MODULE_INPUT = "input[placeholder='Modulo']"
LOGIN_BUTTON     = "button[type='submit'], button:has-text('Iniciar sesión'), button:has-text('Ingresar')"
HOME_OPTION_INPUT = "input[placeholder='Opción']"

# --- Selectores genéricos comunes ---
class CommonSelectors:
    """Selectores reutilizables comunes a todos los módulos."""

    # Controles ASP.NET WebForms
    INPUT_SUBMIT_CONSULTAR = "input[type='submit'][value='Consultar']"
    INPUT_SUBMIT_ACEPTAR = "input[type='submit'][value='Aceptar']"
    INPUT_SUBMIT_IMPRIMIR = "input[type='submit'][value='Imprimir']"
    INPUT_EXPORTAR_EXCEL = "input[type='submit'][value='Exportar Excel']"
    ERROR_BANNER = "text=Ha ocurrido un error"
    
    # Botones genéricos
    BTN_BUSCAR = "button:has-text('Buscar'), input[type='submit'][value='Buscar']"
    BTN_IMPRIMIR = "button:has-text('Imprimir'), input[type='submit'][value='Imprimir'], #ctl00_maincontent_BtnImprimir"
    BTN_EXPORTAR = "button:has-text('Exportar'), input[type='submit'][value='Exportar'], input[type='submit'][value='Exportar Excel']"
    BTN_CONTINUAR = "button:has-text('Continuar'), input[type='submit'][value='Continuar'], #ctl00_maincontent_BtnContinuar"
    BTN_CONSULTAR = "#ctl00_maincontent_BtnConsultar, button:has-text('Consultar'), input[type='submit'][value='Consultar'], input[type='button'][value='Consultar']"
    
    # Tablas y resultados
    TABLA_RESULTADOS = "table tr"
    GRID_ROWS = "//tr[td]"  # xpath: filas con <td> (evita headers)
    
    # Formularios
    INPUT_FECHA_INICIO = "input[name='fechaInicio']"
    INPUT_FECHA_FIN = "input[name='fechaFin']"
    
    # Mensajes y validaciones
    MSJ_ERROR = ".error, .alert-danger, [class*='error']"
    MSJ_EXITO = ".success, .alert-success, [class*='success']"
    MSJ_TIENE_TARJETA = "text=Ya tiene una Tarjeta Principal, text=EL CLIENTE YA TIENE UNA TARJETA"
    MSG_NO_REGISTROS = "text=No existen registros, text=No se encontraron registros, text=Sin resultados"
    
    # Indicadores de carga
    LOADER = ".loading, .k-loading-mask, .spinner, .fa-spinner, .glyphicon-refresh-animate"

# --- CM01: iframe y controles ---
CM01_IFRAME = "iframe[name^='iframe_CM01']"

# Si tienes un buscador de opción en el Home, úsalo; si no, omite:
HOME_BUSCADOR_OPCION = "input[placeholder='Opción']"

# Controles de búsqueda (Consulta por nombre)
CM01_CBO_BUSCAR_POR = "#ctl00_maincontent_CboBuscar"
CM01_TXT_APELLIDOS  = "#ctl00_maincontent_TxtApellidos"
CM01_TXT_NOMBRES    = "#ctl00_maincontent_TxtNombres"
CM01_BTN_CONSULTAR  = "button:has-text('Consultar'), #ctl00_maincontent_BtnConsultar"

# Grilla
CM01_GRID      = "#ctl00_maincontent_XGrid1"
CM01_GRID_ROWS = f"{CM01_GRID} //tr[td]"   # xpath: filas con <td> (evita headers)

# Botón continuar
CM01_BTN_CONTINUAR = "button:has-text('Continuar'), #ctl00_maincontent_BtnContinuar"

# Loaders / mensajes (ajusta si tu DOM cambia)
ANY_SPINNER = ".loading, .k-loading-mask, .spinner, .fa-spinner, .glyphicon-refresh-animate"
ERR_TOAST   = "text=Debe Elegir una cuenta, text=EL TIPO DE IDENTIFICACION INGRESADA NO CORRESPONDE A LA PERSONA"
MSJ_TIENE_TARJETA = "text=Ya tiene una Tarjeta Principal, text=EL CLIENTE YA TIENE UNA TARJETA"

# --- Funciones utilitarias para selectores ---
def get_iframe_selector(modulo: str) -> str:
    """Obtiene el selector para un iframe específico."""
    return f"iframe[name='iframe_{modulo.upper()}']"

def get_error_selectors() -> List[str]:
    """Obtiene selectores comunes para mensajes de error."""
    return [
        ".error",
        ".alert-danger",
        "[class*='error']",
        "text='Error'",
        "text='Error:'"
    ]

def get_loading_selectors() -> List[str]:
    """Obtiene selectores para indicadores de carga."""
    return [
        ".loading",
        "[class*='loading']",
        "text='Procesando...'",
        "text='Cargando...'"
    ]
