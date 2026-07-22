"""
Clase base para páginas que generan y capturan reportes.
Centraliza la funcionalidad común de captura de evidencias y manejo de errores.
"""

from pathlib import Path
from playwright.sync_api import Page
import time
from datetime import datetime
from cms_automation.utils.exceptions import ReportGenerationError, TimeoutError


class BaseReportPage:
    """Clase base para paginas que generan reportes y capturan evidencias."""

    def __init__(self, page: Page):
        self.page = page
        self.evidence_dir = Path("evidencias")
        
    def _ensure_evidence_directory(self) -> Path:
        """Asegura que el directorio de evidencias exista y devuelve la ruta."""
        evidence_path = self.evidence_dir / datetime.now().strftime("%Y%m%d")
        evidence_path.mkdir(parents=True, exist_ok=True)
        return evidence_path
        
    def capture_screenshot(self, filename_prefix: str) -> str:
        """
        Captura una captura de pantalla con nombre basado en timestamp.
        
        Args:
            filename_prefix: Prefijo para el nombre del archivo
            
        Returns:
            str: Ruta del archivo capturado
            
        Raises:
            ReportGenerationError: Si hay un error al capturar la screenshot
        """
        try:
            evidence_path = self._ensure_evidence_directory()
            timestamp = datetime.now().strftime("%H%M%S")
            screenshot_path = evidence_path / f"{filename_prefix}_{timestamp}.png"
            
            self.page.screenshot(path=str(screenshot_path), full_page=True)
            return str(screenshot_path)
            
        except Exception as e:
            raise ReportGenerationError(f"Error al capturar screenshot: {str(e)}")
        
    def capture_pdf_report(self, filename_prefix: str, wait_time: float = 2.0) -> str:
        """
        Captura un reporte PDF con espera configurable.
        
        Args:
            filename_prefix: Prefijo para el nombre del archivo
            wait_time: Tiempo de espera antes de la captura (segundos)
            
        Returns:
            str: Ruta del archivo PDF capturado
            
        Raises:
            ReportGenerationError: Si hay un error al capturar el PDF
            TimeoutError: Si el tiempo de espera es negativo o excesivo
        """
        try:
            # Validar tiempo de espera
            if wait_time < 0:
                raise TimeoutError("El tiempo de espera no puede ser negativo")
            if wait_time > 30:  # 30 segundos máximo
                raise TimeoutError(f"El tiempo de espera ({wait_time}s) excede el máximo permitido (30s)")
            
            evidence_path = self._ensure_evidence_directory()
            timestamp = datetime.now().strftime("%H%M%S")
            pdf_path = evidence_path / f"{filename_prefix}_{timestamp}.pdf"
            
            # Esperar a que se cargue el reporte
            time.sleep(wait_time)
            
            # Capturar como PDF
            self.page.pdf(path=str(pdf_path))
            return str(pdf_path)
            
        except (ReportGenerationError, TimeoutError):
            raise  # Re-lanzar excepciones personalizadas
        except Exception as e:
            raise ReportGenerationError(f"Error al capturar PDF: {str(e)}")
        
    def wait_for_load_and_capture(self, filename_prefix: str, 
                                 screenshot_before: bool = False,
                                 pdf_after: bool = True,
                                 wait_time: float = 2.0) -> dict:
        """
        Método completo para esperar carga y capturar evidencias.
        
        Args:
            filename_prefix: Prefijo para los nombres de archivo
            screenshot_before: Si se debe capturar screenshot antes de esperar
            pdf_after: Si se debe capturar PDF después de esperar
            wait_time: Tiempo de espera (segundos)
            
        Returns:
            dict: Diccionario con las rutas de los archivos capturados
        """
        captured_files = {}
        
        # Capturar screenshot inicial si se solicita
        if screenshot_before:
            captured_files['screenshot_before'] = self.capture_screenshot(f"{filename_prefix}_before")
            
        # Esperar carga
        time.sleep(wait_time)
        
        # Capturar PDF final si se solicita
        if pdf_after:
            captured_files['pdf_report'] = self.capture_pdf_report(filename_prefix, wait_time=0)
            
        return captured_files
