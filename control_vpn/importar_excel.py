from pathlib import Path
from typing import Dict

import pandas as pd

from .config import RUTA_EXCEL_CONFIGURACION
from .utils import normalizar_frases


def cargar_hojas_excel(ruta_excel: str = RUTA_EXCEL_CONFIGURACION) -> Dict[str, pd.DataFrame]:
    """
    Abre el archivo Excel de configuración y carga cada hoja como un DataFrame.

    Cada hoja se almacena en un diccionario con el siguiente formato:
        nombre_dataframe -> DataFrame

    Ejemplo:
        Hoja 'Cat Proyectos' -> 'df_cat_proyectos'
        Hoja 'Rutas' -> 'df_rutas'
        Hoja "RFI's" -> 'df_rfi_s'
    """

    ruta = Path(ruta_excel)

    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo Excel: {ruta_excel}")

    hojas_excel = pd.read_excel(
        ruta_excel,
        sheet_name=None,
        dtype=object
    )

    dataframes = {}

    for nombre_hoja, df in hojas_excel.items():
        nombre_hoja_normalizado = normalizar_frases(nombre_hoja)
        nombre_dataframe = f"df_{nombre_hoja_normalizado}"

        dataframes[nombre_dataframe] = df

    return dataframes