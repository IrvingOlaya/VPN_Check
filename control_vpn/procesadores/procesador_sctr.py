from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import re

import pandas as pd
from pypdf import PdfReader

from ..config import MESES_ES
from ..utils import normalizar_frases, obtener_tokens_nombre

# ============================================================
# CONFIGURACIÓN DEL PROCESADOR SCTR
# ============================================================

FRASE_CONSTANCIA = normalizar_frases(
    "Constancia de Aseguramiento"
)

FRASE_CONSORCIO = normalizar_frases(
    "CONSORCIO SUPERVISOR SUREÑO"
)


PATRON_VIGENCIA = re.compile(
    r"con\s+vigencia\s+del\s+"
    r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})"
    r"\s+hasta\s+el\s+"
    r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})",
    re.IGNORECASE,
)


# ============================================================
# FUNCIONES AUXILIARES DE CARPETAS
# ============================================================

def buscar_carpetas_del_anio(
    ruta_base: Path,
    anio_actual: int
) -> List[Path]:
    """
    Busca carpetas directamente dentro de ruta_base cuyo nombre
    contenga el año actual como un elemento independiente.

    Ejemplos válidos:
    - SCTR 2026
    - 03. SCTR 2026
    - 2026 SCTR
    """

    carpetas_encontradas = []

    for elemento in ruta_base.iterdir():
        if not elemento.is_dir():
            continue

        tokens = obtener_tokens_nombre(elemento.name)

        if str(anio_actual) in tokens:
            carpetas_encontradas.append(elemento)

    return sorted(
        carpetas_encontradas,
        key=lambda carpeta: normalizar_frases(carpeta.name)
    )


def buscar_carpetas_del_mes(
    ruta_anio: Path,
    mes_actual: int
) -> List[Path]:
    """
    Busca carpetas directamente dentro de la carpeta del año
    cuyo nombre contenga el mes actual.

    Se reconocen:
    - El nombre del mes: julio
    - El número del mes: 7
    - El número con cero inicial: 07

    Ejemplos válidos:
    - Julio SCTR
    - 7. SCTR Julio
    - 07 SCTR
    """

    nombres_mes = MESES_ES[mes_actual]

    numeros_mes = {
        str(mes_actual),
        f"{mes_actual:02d}",
    }

    carpetas_encontradas = []

    for elemento in ruta_anio.iterdir():
        if not elemento.is_dir():
            continue

        tokens = obtener_tokens_nombre(elemento.name)

        contiene_nombre_mes = bool(tokens.intersection(nombres_mes))
        contiene_numero_mes = bool(tokens.intersection(numeros_mes))

        if contiene_nombre_mes or contiene_numero_mes:
            carpetas_encontradas.append(elemento)

    return sorted(
        carpetas_encontradas,
        key=lambda carpeta: normalizar_frases(carpeta.name)
    )


def listar_pdfs_no_recursivo(ruta_mes: Path) -> List[Path]:
    """
    Lista solamente los PDF ubicados directamente dentro
    de la carpeta mensual.

    No ingresa a subcarpetas.
    """

    archivos_pdf = [
        elemento
        for elemento in ruta_mes.iterdir()
        if elemento.is_file()
        and elemento.suffix.lower() == ".pdf"
    ]

    return sorted(
        archivos_pdf,
        key=lambda archivo: normalizar_frases(archivo.name)
    )


# ============================================================
# LECTURA Y VALIDACIÓN DEL PDF
# ============================================================

def leer_texto_pdf(ruta_pdf: Path) -> str:
    """
    Extrae el texto de todas las páginas de un PDF digital.

    Si el archivo no contiene texto extraíble, genera ValueError.
    """

    lector = PdfReader(str(ruta_pdf))

    textos_paginas = []

    for pagina in lector.pages:
        texto_pagina = pagina.extract_text() or ""

        if texto_pagina.strip():
            textos_paginas.append(texto_pagina)

    texto_completo = "\n".join(textos_paginas).strip()

    if not texto_completo:
        raise ValueError(
            "El PDF no contiene texto extraíble."
        )

    return texto_completo


def extraer_periodos_vigencia(
    texto_pdf: str
) -> List[Tuple[date, date]]:
    """
    Busca periodos con la estructura:

        con vigencia del DD/MM/AAAA hasta el DD/MM/AAAA

    Devuelve una lista de pares:
        (fecha_inicio, fecha_fin)
    """

    texto_compacto = re.sub(
        r"\s+",
        " ",
        texto_pdf
    ).strip()

    periodos = []

    for coincidencia in PATRON_VIGENCIA.finditer(texto_compacto):
        dia_inicio = int(coincidencia.group(1))
        mes_inicio = int(coincidencia.group(2))
        anio_inicio = int(coincidencia.group(3))

        dia_fin = int(coincidencia.group(4))
        mes_fin = int(coincidencia.group(5))
        anio_fin = int(coincidencia.group(6))

        try:
            fecha_inicio = date(
                anio_inicio,
                mes_inicio,
                dia_inicio
            )

            fecha_fin = date(
                anio_fin,
                mes_fin,
                dia_fin
            )

        except ValueError:
            # Ignora coincidencias con fechas imposibles.
            continue

        periodos.append(
            (fecha_inicio, fecha_fin)
        )

    return periodos


def periodo_corresponde_al_mes_actual(
    fecha_inicio: date,
    fecha_fin: date,
    fecha_revision: date
) -> bool:
    """
    Comprueba que ambas fechas de vigencia correspondan
    al mes y año de revisión.
    """

    inicio_correcto = (
        fecha_inicio.year == fecha_revision.year
        and fecha_inicio.month == fecha_revision.month
    )

    fin_correcto = (
        fecha_fin.year == fecha_revision.year
        and fecha_fin.month == fecha_revision.month
    )

    return inicio_correcto and fin_correcto


def evaluar_pdf_sctr(
    ruta_pdf: Path,
    fecha_revision: date
) -> Tuple[bool, List[str]]:
    """
    Comprueba los requisitos del PDF SCTR.

    Requisitos:
    1. Contener "Constancia de Aseguramiento".
    2. Contener "CONSORCIO SUPERVISOR SUREÑO".
    3. Contener una vigencia correspondiente al mes y año actuales.

    Devuelve:
        cumple_requisitos, observaciones
    """

    observaciones = []

    try:
        texto_pdf = leer_texto_pdf(ruta_pdf)

    except Exception as error:
        return False, [
            f"No se pudo leer el PDF '{ruta_pdf.name}': {error}"
        ]

    texto_normalizado = normalizar_frases(texto_pdf)

    if FRASE_CONSTANCIA not in texto_normalizado:
        observaciones.append(
            "No se encontró la frase "
            "'Constancia de Aseguramiento'."
        )

    if FRASE_CONSORCIO not in texto_normalizado:
        observaciones.append(
            "No se encontró la frase "
            "'CONSORCIO SUPERVISOR SUREÑO'."
        )

    periodos_vigencia = extraer_periodos_vigencia(
        texto_pdf
    )

    if not periodos_vigencia:
        observaciones.append(
            "No se encontró un periodo con el formato "
            "'con vigencia del DD/MM/AAAA hasta el DD/MM/AAAA'."
        )

    else:
        periodo_valido = any(
            periodo_corresponde_al_mes_actual(
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                fecha_revision=fecha_revision
            )
            for fecha_inicio, fecha_fin in periodos_vigencia
        )

        if not periodo_valido:
            periodos_detectados = ", ".join(
                (
                    f"{fecha_inicio:%d/%m/%Y}"
                    f" - "
                    f"{fecha_fin:%d/%m/%Y}"
                )
                for fecha_inicio, fecha_fin
                in periodos_vigencia
            )

            observaciones.append(
                "Se encontró información de vigencia, pero no "
                f"corresponde a {fecha_revision:%m/%Y}. "
                f"Periodos detectados: {periodos_detectados}."
            )

    cumple_requisitos = not observaciones

    if cumple_requisitos:
        observaciones.append(
            "El PDF contiene la constancia, el nombre del consorcio "
            "y una vigencia correspondiente al mes y año actuales."
        )

    return cumple_requisitos, observaciones


# ============================================================
# FUNCIÓN PRINCIPAL DEL PROCESADOR
# ============================================================

def procesar_ruta_sctr(
    fila_ruta: pd.Series,
    fecha_revision: Optional[date] = None
) -> Dict[str, Any]:
    """
    Procesa una fila de df_rutas_coordinadas correspondiente a SCTR.

    El proceso:
    1. Valida la ruta principal.
    2. Busca una carpeta del año actual.
    3. Busca una carpeta del mes actual.
    4. Busca archivos PDF.
    5. Comprueba el contenido de cada PDF.
    6. Clasifica la ruta como Actualizado o No actualizado.

    Retorna un diccionario con:
    - id_proyecto
    - id_doc
    - id_ruta
    - estado_sctr
    - observacion_sctr
    - ultima_ruta_proceso
    """

    if fecha_revision is None:
        fecha_revision = date.today()

    resultado = {
        "id_proyecto": fila_ruta.get("id_proyecto"),
        "id_doc": fila_ruta.get("id_doc"),
        "id_ruta": fila_ruta.get("id_ruta"),
        "estado_sctr": "No actualizado",
        "observacion_sctr": "",
        "ultima_ruta_proceso": "",
    }

    ruta_original = fila_ruta.get("ruta")

    if pd.isna(ruta_original) or str(ruta_original).strip() == "":
        resultado["observacion_sctr"] = (
            "La fila no contiene una ruta válida."
        )
        return resultado

    ruta_base = Path(str(ruta_original).strip())

    resultado["ultima_ruta_proceso"] = str(ruta_base)

    # --------------------------------------------------------
    # 1. Comprobar ruta principal
    # --------------------------------------------------------

    try:
        if not ruta_base.exists():
            resultado["observacion_sctr"] = (
                f"La ruta principal no existe: {ruta_base}"
            )
            return resultado

        if not ruta_base.is_dir():
            resultado["observacion_sctr"] = (
                f"La ruta principal existe, pero no es una carpeta: "
                f"{ruta_base}"
            )
            return resultado

    except PermissionError:
        resultado["observacion_sctr"] = (
            f"No se tiene permiso para acceder a la ruta: {ruta_base}"
        )
        return resultado

    except OSError as error:
        resultado["observacion_sctr"] = (
            f"No se pudo acceder a la ruta principal: {error}"
        )
        return resultado

    # --------------------------------------------------------
    # 2. Buscar carpetas del año actual
    # --------------------------------------------------------

    try:
        carpetas_anio = buscar_carpetas_del_anio(
            ruta_base=ruta_base,
            anio_actual=fecha_revision.year
        )

    except PermissionError:
        resultado["observacion_sctr"] = (
            f"No se tiene permiso para revisar la ruta: {ruta_base}"
        )
        return resultado

    except OSError as error:
        resultado["observacion_sctr"] = (
            f"No se pudo listar el contenido de la ruta principal: "
            f"{error}"
        )
        return resultado

    if not carpetas_anio:
        resultado["observacion_sctr"] = (
            "La ruta principal existe, pero no se encontró una "
            f"carpeta cuyo nombre contenga el año "
            f"{fecha_revision.year}."
        )
        return resultado

    # --------------------------------------------------------
    # 3. Buscar carpetas del mes actual
    # --------------------------------------------------------

    carpetas_mes = []
    errores_carpetas_anio = []

    for carpeta_anio in carpetas_anio:
        resultado["ultima_ruta_proceso"] = str(carpeta_anio)

        try:
            carpetas_encontradas = buscar_carpetas_del_mes(
                ruta_anio=carpeta_anio,
                mes_actual=fecha_revision.month
            )

            carpetas_mes.extend(
                carpetas_encontradas
            )

        except PermissionError:
            errores_carpetas_anio.append(
                f"Sin permiso para acceder a '{carpeta_anio}'."
            )

        except OSError as error:
            errores_carpetas_anio.append(
                f"Error al revisar '{carpeta_anio}': {error}"
            )

    if not carpetas_mes:
        observaciones = [
            "Se encontró la carpeta del año actual, pero no una "
            f"carpeta correspondiente al mes "
            f"{MESES_ES[fecha_revision.month]}."
        ]

        observaciones.extend(
            errores_carpetas_anio
        )

        resultado["observacion_sctr"] = " ".join(
            observaciones
        )

        return resultado

    # Eliminar posibles rutas duplicadas
    carpetas_mes = list(
        dict.fromkeys(carpetas_mes)
    )

    # --------------------------------------------------------
    # 4. Buscar documentos PDF
    # --------------------------------------------------------

    archivos_pdf = []
    errores_carpetas_mes = []

    for carpeta_mes in carpetas_mes:
        resultado["ultima_ruta_proceso"] = str(carpeta_mes)

        try:
            pdfs_encontrados = listar_pdfs_no_recursivo(
                carpeta_mes
            )

            archivos_pdf.extend(
                pdfs_encontrados
            )

        except PermissionError:
            errores_carpetas_mes.append(
                f"Sin permiso para acceder a '{carpeta_mes}'."
            )

        except OSError as error:
            errores_carpetas_mes.append(
                f"Error al revisar '{carpeta_mes}': {error}"
            )

    if not archivos_pdf:
        observaciones = [
            "Se encontró la carpeta del mes actual, pero no "
            "contiene archivos PDF."
        ]

        observaciones.extend(
            errores_carpetas_mes
        )

        resultado["observacion_sctr"] = " ".join(
            observaciones
        )

        return resultado

    archivos_pdf = list(
        dict.fromkeys(archivos_pdf)
    )

    # --------------------------------------------------------
    # 5. Revisar el contenido de los PDF
    # --------------------------------------------------------

    observaciones_pdfs = []

    for ruta_pdf in archivos_pdf:
        resultado["ultima_ruta_proceso"] = str(ruta_pdf)

        cumple_requisitos, observaciones = evaluar_pdf_sctr(
            ruta_pdf=ruta_pdf,
            fecha_revision=fecha_revision
        )

        if cumple_requisitos:
            resultado["estado_sctr"] = "Actualizado"

            resultado["observacion_sctr"] = (
                f"Se encontró un documento SCTR válido para "
                f"{fecha_revision:%m/%Y}: {ruta_pdf.name}. "
                + " ".join(observaciones)
            )

            resultado["ultima_ruta_proceso"] = str(ruta_pdf)

            return resultado

        detalle_pdf = (
            f"{ruta_pdf.name}: "
            + " ".join(observaciones)
        )

        observaciones_pdfs.append(
            detalle_pdf
        )

    # --------------------------------------------------------
    # 6. Ningún PDF cumplió todos los requisitos
    # --------------------------------------------------------

    resultado["estado_sctr"] = "No actualizado"

    resultado["observacion_sctr"] = (
        "Se encontraron archivos PDF, pero ninguno cumplió "
        "todos los requisitos del SCTR del mes actual. "
        + " | ".join(observaciones_pdfs)
    )

    return resultado


__all__ = [
    "procesar_ruta_sctr",
]