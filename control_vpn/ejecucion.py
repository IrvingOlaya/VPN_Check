from typing import Any, Dict, List

import pandas as pd

from .utils import normalizar_frases


# ============================================================
# VALIDACIONES
# ============================================================

def validar_df_rutas_coordinadas(
    df_rutas_coordinadas: pd.DataFrame
) -> None:
    """
    Valida que df_rutas_coordinadas contenga las columnas mínimas
    necesarias para ejecutar los procesadores.
    """

    columnas_requeridas = {
        "id_proyecto",
        "id_doc",
        "id_ruta",
        "ruta",
        "tipo_doc",
        "función_procesadora",
    }

    columnas_actuales = set(df_rutas_coordinadas.columns)
    columnas_faltantes = columnas_requeridas - columnas_actuales

    if columnas_faltantes:
        raise ValueError(
            "df_rutas_coordinadas no contiene las columnas requeridas: "
            f"{columnas_faltantes}"
        )


# ============================================================
# NOMBRE DEL DATAFRAME RESULTANTE
# ============================================================

def generar_nombre_dataframe(tipo_doc: Any) -> str:
    """
    Genera el nombre del DataFrame correspondiente a un tipo documental.

    Ejemplos:
    - SCTR -> df_SCTR
    - Cartas -> df_CARTAS
    - Informe Jefe -> df_INFORME_JEFE

    Si tipo_doc está vacío, devuelve:
    - df_SIN_TIPO_DOC
    """

    if pd.isna(tipo_doc):
        return "df_SIN_TIPO_DOC"

    tipo_doc_normalizado = normalizar_frases(tipo_doc)

    if tipo_doc_normalizado == "":
        return "df_SIN_TIPO_DOC"

    return f"df_{tipo_doc_normalizado.upper()}"


# ============================================================
# RESULTADOS DE ERROR
# ============================================================

def generar_resultado_error(
    fila_ruta: pd.Series,
    observacion: str
) -> Dict[str, Any]:
    """
    Genera un resultado genérico cuando una ruta no puede procesarse.

    Se usa si:
    - No existe una función procesadora válida.
    - La función genera una excepción.
    - El procesador no devuelve un diccionario.
    """

    return {
        "id_proyecto": fila_ruta.get("id_proyecto"),
        "id_doc": fila_ruta.get("id_doc"),
        "id_ruta": fila_ruta.get("id_ruta"),
        "ruta": fila_ruta.get("ruta"),
        "estado_ejecucion": "ERROR_EJECUCION",
        "observacion_ejecucion": observacion,
    }


# ============================================================
# EJECUCIÓN DE UNA FILA
# ============================================================

def ejecutar_procesador_fila(
    fila_ruta: pd.Series
) -> Dict[str, Any]:
    """
    Ejecuta la función procesadora asignada a una fila de
    df_rutas_coordinadas.

    La función procesadora debe:
    - Recibir la fila como pd.Series.
    - Devolver un diccionario con el resultado del análisis.
    """

    funcion_procesadora = fila_ruta.get("función_procesadora")

    if not callable(funcion_procesadora):
        return generar_resultado_error(
            fila_ruta=fila_ruta,
            observacion=(
                "La ruta no tiene una función procesadora válida asignada."
            )
        )

    try:
        resultado = funcion_procesadora(fila_ruta)

    except Exception as error:
        return generar_resultado_error(
            fila_ruta=fila_ruta,
            observacion=(
                f"Se produjo un error al ejecutar "
                f"'{funcion_procesadora.__name__}': {error}"
            )
        )

    if not isinstance(resultado, dict):
        return generar_resultado_error(
            fila_ruta=fila_ruta,
            observacion=(
                f"El procesador '{funcion_procesadora.__name__}' "
                "no devolvió un diccionario."
            )
        )

    # Completar identificadores en caso el procesador no los incluya.
    resultado.setdefault(
        "id_proyecto",
        fila_ruta.get("id_proyecto")
    )

    resultado.setdefault(
        "id_doc",
        fila_ruta.get("id_doc")
    )

    resultado.setdefault(
        "id_ruta",
        fila_ruta.get("id_ruta")
    )

    return resultado


# ============================================================
# FUNCIÓN PRINCIPAL
# ============================================================

def ejecutar_procesadores(
    df_rutas_coordinadas: pd.DataFrame
) -> Dict[str, pd.DataFrame]:
    """
    Ejecuta el procesador correspondiente para cada fila de
    df_rutas_coordinadas.

    Los resultados se agrupan por tipo_doc y se convierten
    en DataFrames independientes.

    Ejemplo de retorno:

        {
            "df_SCTR": df_sctr,
            "df_CARTAS": df_cartas,
        }

    Cada procesador puede devolver columnas diferentes,
    porque cada tipo documental tiene una lógica propia.
    """

    validar_df_rutas_coordinadas(
        df_rutas_coordinadas
    )

    resultados_por_dataframe: Dict[
        str,
        List[Dict[str, Any]]
    ] = {}

    for _, fila_ruta in df_rutas_coordinadas.iterrows():

        tipo_doc = fila_ruta.get("tipo_doc")

        nombre_dataframe = generar_nombre_dataframe(
            tipo_doc
        )

        resultado = ejecutar_procesador_fila(
            fila_ruta
        )

        if nombre_dataframe not in resultados_por_dataframe:
            resultados_por_dataframe[nombre_dataframe] = []

        resultados_por_dataframe[nombre_dataframe].append(
            resultado
        )

    dataframes_resultantes = {
        nombre_dataframe: pd.DataFrame(registros)
        for nombre_dataframe, registros
        in resultados_por_dataframe.items()
    }

    return dataframes_resultantes


__all__ = [
    "generar_nombre_dataframe",
    "ejecutar_procesador_fila",
    "ejecutar_procesadores",
]