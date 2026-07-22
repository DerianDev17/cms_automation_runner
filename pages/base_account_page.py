"""
Clase base para páginas que trabajan con cuentas de ahorro.
Proporciona funcionalidad común como cargar cuentas desde CSV.
"""

import csv
from pathlib import Path
from typing import List, Optional
from cms_automation.utils.exceptions import DataLoadingError, InvalidDataError


class BaseAccountPage:
    """Clase base para páginas que trabajan con cuentas de ahorro."""

    def load_accounts_from_csv(self, csv_path: Optional[str] = None) -> list:
        """
        Carga números de cuenta y tipos desde un archivo CSV.
        
        Args:
            csv_path: Ruta al archivo CSV. Si es None, usa la ruta por defecto.
            
        Returns:
            list: Lista de diccionarios con 'cuenta' y 'tipo'.
            
        Raises:
            DataLoadingError: Si hay un error al cargar los datos del CSV.
            InvalidDataError: Si los datos del CSV no son válidos.
        """
        if csv_path is None:
            from cms_automation.utils.test_data import get_runtime_accounts_csv
            runtime = get_runtime_accounts_csv()
            if runtime:
                csv_path = runtime
            else:
                csv_path = self.default_accounts_csv
            
        accounts = []
        
        try:
            # Validar que el archivo existe
            csv_file = Path(csv_path)
            if not csv_file.exists():
                raise DataLoadingError(f"No se encontró el archivo CSV: {csv_path}")
                
            if not csv_file.is_file():
                raise DataLoadingError(f"La ruta especificada no es un archivo: {csv_path}")
            
            with open(csv_path, mode='r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                # Validar que el CSV tenga las columnas necesarias
                if reader.fieldnames is None:
                    raise InvalidDataError("El archivo CSV está vacío o no tiene encabezados")
                    
                required_columns = {'cuenta', 'tipo'}
                missing_columns = required_columns - set(reader.fieldnames)
                if missing_columns:
                    raise InvalidDataError(
                        f"El CSV debe contener las columnas: {required_columns}. "
                        f"Columnas faltantes: {missing_columns}"
                    )
                
                row_count = 0
                for row_num, row in enumerate(reader, start=2):  # Comenzar en 2 (fila 1 es header)
                    row_count += 1
                    cuenta = row.get('cuenta', '').strip()
                    tipo = row.get('tipo', 'AH').strip()
                    
                    # Validar datos de la fila
                    if not cuenta:
                        continue  # Saltar filas sin cuenta
                        
                    if not tipo:
                        tipo = 'AH'  # Valor por defecto
                        
                    accounts.append({
                        'cuenta': cuenta,
                        'tipo': tipo
                    })
                
                if row_count == 0:
                    raise InvalidDataError("El archivo CSV no contiene datos")
                        
        except DataLoadingError:
            raise  # Re-lanzar excepciones personalizadas
        except csv.Error as e:
            raise DataLoadingError(f"Error al leer el archivo CSV: {e}")
        except Exception as e:
            raise DataLoadingError(f"Error inesperado al cargar el CSV: {e}")
        
        return accounts
