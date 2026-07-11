from typing import Any, Callable, Dict, Optional

import pandas as pd

from .utils import normalizar_entero
from .procesadores.procesador_sctr import procesar_ruta_sctr
from .procesadores.procesador_cartas_enviadas_obra import procesar_ruta_cartas_enviadas_obra
from .procesadores.procesador_cartas_enviadas_lima import procesar_ruta_cartas_enviadas_lima
from .procesadores.procesador_cartas_recibidas_obra import procesar_ruta_cartas_recibidas_obra
from .procesadores.procesador_cartas_recibidas_lima import procesar_ruta_cartas_recibidas_lima



# ============================================================
# REGISTRO DE PROCESADORES
# ============================================================

PROCESADORES_POR_ID_DOC: Dict[int, Callable] = {
    1: procesar_ruta_sctr,
    2: procesar_ruta_cartas_enviadas_obra,
    3: procesar_ruta_cartas_enviadas_lima,
    4: procesar_ruta_cartas_recibidas_obra, 
    5: procesar_ruta_cartas_recibidas_lima,
}


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def obtener_funcion_procesadora_por_id_doc(id_doc: Any) -> Optional[Callable]:
    """
    Obtiene la función procesadora correspondiente a un id_doc.

    Si el id_doc no es válido o no tiene procesador registrado,
    devuelve None.
    """

    id_doc_normalizado = normalizar_entero(id_doc)

    if id_doc_normalizado is None:
        return None

    return PROCESADORES_POR_ID_DOC.get(id_doc_normalizado)


def validar_columnas_requeridas(
    df: pd.DataFrame,
    columnas_requeridas: set,
    nombre_dataframe: str
) -> None:
    """
    Valida que un DataFrame contenga las columnas requeridas.
    """

    columnas_actuales = set(df.columns)
    columnas_faltantes = columnas_requeridas - columnas_actuales

    if columnas_faltantes:
        raise ValueError(
            f"{nombre_dataframe} no contiene las columnas requeridas: "
            f"{columnas_faltantes}"
        )


# ============================================================
# FUNCIÓN PRINCIPAL
# ============================================================

def generar_df_rutas_coordinadas(
    df_cat_rutas: pd.DataFrame,
    df_cat_documentos: pd.DataFrame
) -> pd.DataFrame:
    """
    Genera df_rutas_coordinadas.

    El DataFrame resultante indica qué función procesadora debe usarse
    para cada ruta, según su id_doc.

    Columnas de salida:
    - id_proyecto
    - id_doc
    - id_ruta
    - ruta
    - tipo_doc
    - función_procesadora
    - nombre_función_procesadora
    - estado_coordinación
    - observación_coordinación
    """

    validar_columnas_requeridas(
        df=df_cat_rutas,
        columnas_requeridas={"id_proyecto", "id_doc", "id_ruta", "ruta"},
        nombre_dataframe="df_cat_rutas"
    )

    validar_columnas_requeridas(
        df=df_cat_documentos,
        columnas_requeridas={"id_doc", "tipo_doc"},
        nombre_dataframe="df_cat_documentos"
    )

    df_rutas = df_cat_rutas.copy()
    df_documentos = df_cat_documentos.copy()

    # Normalizar identificadores provenientes del Excel
    df_rutas["id_proyecto"] = df_rutas["id_proyecto"].apply(normalizar_entero)
    df_rutas["id_doc"] = df_rutas["id_doc"].apply(normalizar_entero)
    df_rutas["id_ruta"] = df_rutas["id_ruta"].apply(normalizar_entero)

    df_documentos["id_doc"] = df_documentos["id_doc"].apply(normalizar_entero)

    # Mantener solo la información documental necesaria
    df_documentos_base = (
        df_documentos[["id_doc", "tipo_doc"]]
        .dropna(subset=["id_doc"])
        .drop_duplicates(subset=["id_doc"])
    )

    # Relacionar rutas con su tipo documental
    df_rutas_coordinadas = df_rutas.merge(
        df_documentos_base,
        on="id_doc",
        how="left"
    )

    # Asignar función procesadora real
    df_rutas_coordinadas["función_procesadora"] = df_rutas_coordinadas["id_doc"].apply(
        obtener_funcion_procesadora_por_id_doc
    )

    # Crear una versión legible del nombre de la función procesadora
    df_rutas_coordinadas["nombre_función_procesadora"] = df_rutas_coordinadas[
    "función_procesadora"
    ].apply(
        lambda funcion: funcion.__name__ if funcion is not None else ""
    )
    
    def determinar_estado_coordinacion(row: pd.Series) -> str:
        if row["id_doc"] is None:
            return "ID_DOC_NO_VALIDO"

        if pd.isna(row["tipo_doc"]):
            return "TIPO_DOC_NO_ENCONTRADO"

        if row["función_procesadora"] is None:
            return "PROCESADOR_NO_IMPLEMENTADO"

        return "PROCESADOR_ASIGNADO"

    def generar_observacion_coordinacion(row: pd.Series) -> str:
        if row["id_doc"] is None:
            return "El valor de id_doc está vacío o no se puede interpretar como número."

        if pd.isna(row["tipo_doc"]):
            return f"No se encontró el id_doc={row['id_doc']} en df_cat_documentos."

        if row["función_procesadora"] is None:
            return f"No existe función procesadora registrada para id_doc={row['id_doc']}."

        nombre_funcion = row["función_procesadora"].__name__

        return (
            f"Se asignó la función '{nombre_funcion}' "
            f"para procesar rutas del tipo_doc='{row['tipo_doc']}'."
        )

    df_rutas_coordinadas["estado_coordinación"] = df_rutas_coordinadas.apply(
        determinar_estado_coordinacion,
        axis=1
    )

    df_rutas_coordinadas["observación_coordinación"] = df_rutas_coordinadas.apply(
        generar_observacion_coordinacion,
        axis=1
    )

    columnas_salida = [
        "id_proyecto",
        "id_doc",
        "id_ruta",
        "ruta",
        "tipo_doc",
        "nombre_función_procesadora",
        "función_procesadora",
        "estado_coordinación",
        "observación_coordinación",
    ]

    return df_rutas_coordinadas[columnas_salida]