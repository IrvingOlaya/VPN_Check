from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
import re

import pandas as pd


def generar_nombre_hoja(nombre_dataframe: str) -> str:
    """
    Convierte el nombre interno de un DataFrame en un nombre válido
    para una hoja de Excel.

    Ejemplos:
    - df_SCTR -> SCTR
    - df_CARTAS -> CARTAS

    Excel permite un máximo de 31 caracteres por nombre de hoja.
    """

    nombre_hoja = str(nombre_dataframe).strip()

    if nombre_hoja.lower().startswith("df_"):
        nombre_hoja = nombre_hoja[3:]

    # Reemplazar caracteres no permitidos en nombres de hojas Excel
    nombre_hoja = re.sub(r"[:\\/?*\[\]]", "_", nombre_hoja)

    nombre_hoja = nombre_hoja.strip()

    if nombre_hoja == "":
        nombre_hoja = "Resultado"

    return nombre_hoja[:31]


def guardar_resultados_excel(
    dataframes_resultantes: Dict[str, pd.DataFrame],
    nombre_archivo: Optional[str] = None
) -> Path:
    """
    Exporta los DataFrames resultantes a un archivo Excel.

    El archivo se guarda dentro de la carpeta control_vpn,
    es decir, en la misma carpeta donde se encuentra este módulo.

    Cada elemento del diccionario se exporta como una hoja independiente.

    Ejemplo de entrada:

        {
            "df_SCTR": df_sctr
        }

    Resultado en Excel:

        Hoja "SCTR"
    """

    if not isinstance(dataframes_resultantes, dict):
        raise TypeError(
            "dataframes_resultantes debe ser un diccionario."
        )

    if not dataframes_resultantes:
        raise ValueError(
            "No existen DataFrames para exportar."
        )

    # Carpeta raíz del proyecto: Control_VPN_v2
    carpeta_proyecto = Path(__file__).resolve().parent.parent

    if nombre_archivo is None:
        fecha_hora = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    nombre_archivo = (
        f"reporte_revision_vpn_{fecha_hora}.xlsx"
    )

    if not nombre_archivo.lower().endswith(".xlsx"):
        nombre_archivo = f"{nombre_archivo}.xlsx"

    ruta_salida = carpeta_proyecto / nombre_archivo

    nombres_hojas_usados = set()

    with pd.ExcelWriter(
        ruta_salida,
        engine="openpyxl"
    ) as writer:

        for nombre_dataframe, df in dataframes_resultantes.items():

            if not isinstance(df, pd.DataFrame):
                raise TypeError(
                    f"El elemento '{nombre_dataframe}' "
                    "no es un DataFrame de pandas."
                )

            nombre_hoja_base = generar_nombre_hoja(
                nombre_dataframe
            )

            nombre_hoja = nombre_hoja_base
            contador = 2

            # Evitar nombres de hojas repetidos
            while nombre_hoja.lower() in nombres_hojas_usados:
                sufijo = f"_{contador}"

                nombre_hoja = (
                    nombre_hoja_base[:31 - len(sufijo)]
                    + sufijo
                )

                contador += 1

            nombres_hojas_usados.add(
                nombre_hoja.lower()
            )

            df.to_excel(
                writer,
                sheet_name=nombre_hoja,
                index=False
            )

    return ruta_salida


__all__ = [
    "guardar_resultados_excel",
]