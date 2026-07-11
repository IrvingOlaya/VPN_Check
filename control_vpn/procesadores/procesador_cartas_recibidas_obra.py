from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ..utils import normalizar_frases
from .motor_cartas import procesar_carpeta_cartas


# ============================================================
# BÚSQUEDA DE CARPETA ESPECÍFICA
# ============================================================

def buscar_carpetas_recibidas_obra(
    ruta_base: Path,
    anio_revision: int
) -> List[Path]:
    """
    Busca directamente dentro de ruta_base carpetas cuyo nombre
    contenga:

        Recibidas en Obra AAAA

    La búsqueda no es recursiva.
    """

    texto_objetivo = normalizar_frases(
        f"Recibidas en Obra {anio_revision}"
    )

    carpetas_encontradas = []

    for elemento in ruta_base.iterdir():

        if not elemento.is_dir():
            continue

        nombre_normalizado = normalizar_frases(
            elemento.name
        )

        if texto_objetivo in nombre_normalizado:
            carpetas_encontradas.append(elemento)

    return carpetas_encontradas


# ============================================================
# RESULTADO BASE
# ============================================================

def generar_resultado_base(
    fila_ruta: pd.Series
) -> Dict[str, Any]:
    """
    Genera la estructura de salida del procesador específico.
    """

    return {
        "id_proyecto": fila_ruta.get("id_proyecto"),
        "id_doc": fila_ruta.get("id_doc"),
        "id_ruta": fila_ruta.get("id_ruta"),
        "identificador_carta": None,
        "nombre_carta_mas_reciente": None,
        "estado_c_r_obra": "No actualizado",
        "fecha_carta_mas_reciente": None,
        "observaciones_c_r_obra": "",
        "ruta_carta_mas_reciente": None,
        "ultima_ruta_proceso": "",
    }


# ============================================================
# FUNCIÓN PRINCIPAL
# ============================================================

def procesar_ruta_cartas_recibidas_obra(
    fila_ruta: pd.Series,
    fecha_revision: Optional[date] = None
) -> Dict[str, Any]:
    """
    Procesa una ruta correspondiente a cartas enviadas en obra.

    El procesador:
    1. Valida la ruta principal.
    2. Busca la carpeta "Recibidas en Obra AAAA".
    3. Entrega esa carpeta a motor_cartas.
    4. Adapta el resultado genérico del motor al resultado
       específico de cartas enviadas en obra.
    """

    if fecha_revision is None:
        fecha_revision = date.today()

    resultado = generar_resultado_base(
        fila_ruta
    )

    ruta_original = fila_ruta.get("ruta")

    # --------------------------------------------------------
    # 1. Validar ruta registrada
    # --------------------------------------------------------

    if (
        pd.isna(ruta_original)
        or str(ruta_original).strip() == ""
    ):
        resultado["observaciones_c_r_obra"] = (
            "La fila no contiene una ruta válida."
        )
        return resultado

    ruta_base = Path(
        str(ruta_original).strip()
    )

    resultado["ultima_ruta_proceso"] = str(
        ruta_base
    )

    try:
        if not ruta_base.exists():
            resultado["observaciones_c_r_obra"] = (
                f"La ruta principal no existe: {ruta_base}"
            )
            return resultado

        if not ruta_base.is_dir():
            resultado["observaciones_c_r_obra"] = (
                "La ruta principal existe, pero no corresponde "
                f"a una carpeta: {ruta_base}"
            )
            return resultado

    except PermissionError:
        resultado["observaciones_c_r_obra"] = (
            f"No se tiene permiso para acceder a: {ruta_base}"
        )
        return resultado

    except OSError as error:
        resultado["observaciones_c_r_obra"] = (
            "No se pudo comprobar la ruta principal. "
            f"Detalle: {error}"
        )
        return resultado

    # --------------------------------------------------------
    # 2. Buscar carpeta Recibidas en Obra AAAA
    # --------------------------------------------------------

    try:
        carpetas_encontradas = buscar_carpetas_recibidas_obra(
            ruta_base=ruta_base,
            anio_revision=fecha_revision.year
        )

    except PermissionError:
        resultado["observaciones_c_r_obra"] = (
            "No se tiene permiso para revisar el contenido "
            f"de la ruta: {ruta_base}"
        )
        return resultado

    except OSError as error:
        resultado["observaciones_c_r_obra"] = (
            "No se pudo revisar el contenido de la ruta. "
            f"Detalle: {error}"
        )
        return resultado

    if not carpetas_encontradas:
        resultado["observaciones_c_r_obra"] = (
            "No se encontró una carpeta cuyo nombre contenga "
            f"'Recibidas en Obra {fecha_revision.year}'."
        )
        return resultado

    if len(carpetas_encontradas) > 1:
        carpetas_texto = " | ".join(
            str(carpeta)
            for carpeta in carpetas_encontradas
        )

        resultado["estado_c_r_obra"] = "No evaluado"
        resultado["observaciones_c_r_obra"] = (
            "Se encontró más de una carpeta que coincide con "
            f"'Recibidas en Obra {fecha_revision.year}'. "
            f"Carpetas detectadas: {carpetas_texto}"
        )
        return resultado

    carpeta_cartas = carpetas_encontradas[0]

    resultado["ultima_ruta_proceso"] = str(
        carpeta_cartas
    )

    # --------------------------------------------------------
    # 3. Ejecutar motor común de cartas
    # --------------------------------------------------------

    try:
        resultado_motor = procesar_carpeta_cartas(
            ruta_carpeta_cartas=carpeta_cartas,
            fecha_revision=fecha_revision
        )

    except Exception as error:
        resultado["estado_c_r_obra"] = (
            "Error de procesamiento"
        )
        resultado["observaciones_c_r_obra"] = (
            "Se encontró la carpeta de cartas, pero ocurrió "
            f"un error al ejecutar motor_cartas. Detalle: {error}"
        )
        return resultado

    # --------------------------------------------------------
# 4. Adaptar salida del motor
# --------------------------------------------------------

    resultado["identificador_carta"] = (
        resultado_motor.get(
            "identificador_carta"
        )
    )

    resultado["nombre_carta_mas_reciente"] = (
        resultado_motor.get(
            "nombre_carta_mas_reciente"
        )
    )

    resultado["estado_c_r_obra"] = (
        resultado_motor.get(
            "estado_carta",
            "No actualizado"
        )
    )

    resultado["fecha_carta_mas_reciente"] = (
        resultado_motor.get(
            "fecha_carta_mas_reciente"
        )
    )

    resultado["observaciones_c_r_obra"] = (
        resultado_motor.get(
            "observaciones_carta",
            ""
        )
    )

    resultado["ruta_carta_mas_reciente"] = (
        resultado_motor.get(
            "ruta_carta_mas_reciente"
        )
    )

    resultado["ultima_ruta_proceso"] = (
        resultado_motor.get(
            "ultima_ruta_proceso",
            str(carpeta_cartas)
        )
    )

    return resultado


__all__ = [
    "procesar_ruta_cartas_enviadas_obra",
]