"""
Excepciones personalizadas para el proyecto CMS Automation.
Proporciona excepciones específicas para diferentes tipos de errores.
"""


class CMSAutomationError(Exception):
    """Excepción base para todos los errores del proyecto."""
    pass


class ConfigurationError(CMSAutomationError):
    """Error relacionado con la configuración del proyecto."""
    pass


class AuthenticationError(CMSAutomationError):
    """Error durante el proceso de autenticación."""
    pass


class DataLoadingError(CMSAutomationError):
    """Error al cargar datos desde archivos CSV u otras fuentes."""
    pass


class ElementNotFoundError(CMSAutomationError):
    """Error cuando no se encuentra un elemento en la página."""
    pass


class ReportGenerationError(CMSAutomationError):
    """Error durante la generación o captura de reportes."""
    pass


class TimeoutError(CMSAutomationError):
    """Error cuando una operación excede el tiempo límite."""
    pass


class InvalidDataError(CMSAutomationError):
    """Error cuando los datos proporcionados no son válidos."""
    pass