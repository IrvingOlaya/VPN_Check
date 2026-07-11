from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import re


from ..config import TOLERANCIA_DIAS_CARTAS


# ============================================================
# PATRONES DE BÚSQUEDA
# ============================================================

PATRON_IDENTIFICADOR_CARTA = re.compile(
    r"^\s*(\d+)(?:\.\d+)?"
)

PATRON_FECHA_CARTA = re.compile(
    r"(?<!\d)"
    r"(\d{1,2})[./](\d{1,2})"
    r"(?:[./](\d{2}|\d{4}))?"
    r"(?!\d)"
)


# ============================================================
# RESULTADO BASE
# ============================================================

def generar_resultado_motor_cartas(
    ruta_carpeta_cartas: Path
) -> Dict[str, Any]:
    """
    Genera la estructura de salida estándar del motor de cartas.
    """

    return {
        "identificador_carta": None,
        "nombre_carta_mas_reciente": None,
        "estado_carta": "No actualizado",
        "fecha_carta_mas_reciente": None,
        "observaciones_carta": "",
        "ruta_carta_mas_reciente": None,
        "ultima_ruta_proceso": str(ruta_carpeta_cartas),
    }


# ============================================================
# LISTADO DE PDF
# ============================================================

def listar_pdfs_no_recursivo(
    ruta_carpeta_cartas: Path
) -> List[Path]:
    """
    Lista únicamente los archivos PDF ubicados directamente
    dentro de la carpeta proporcionada.

    No ingresa a subcarpetas.
    """

    archivos_pdf = []

    for elemento in ruta_carpeta_cartas.iterdir():
        if (
            elemento.is_file()
            and elemento.suffix.lower() == ".pdf"
        ):
            archivos_pdf.append(elemento)

    return archivos_pdf


# ============================================================
# IDENTIFICADOR DE CARTA
# ============================================================

def extraer_identificador_carta(
    nombre_archivo: str
) -> Optional[int]:
    """
    Extrae el identificador numérico ubicado al inicio del nombre.

    Ejemplos:
    - 0425. Carta... -> 425
    - 437. Co...     -> 437
    - 428.1 Co...    -> 428

    Si no se detecta un identificador inicial, devuelve None.
    """

    nombre_sin_extension = Path(nombre_archivo).stem

    coincidencia = PATRON_IDENTIFICADOR_CARTA.match(
        nombre_sin_extension
    )

    if not coincidencia:
        return None

    try:
        return int(coincidencia.group(1))
    except ValueError:
        return None


def seleccionar_carta_mayor_identificador(
    archivos_pdf: List[Path]
) -> Tuple[Optional[Path], Optional[int]]:
    """
    Selecciona el PDF que tenga el identificador inicial más alto.

    En caso de empate, conserva el primer archivo encontrado durante
    el recorrido de la carpeta.
    """

    ruta_candidata: Optional[Path] = None
    identificador_mayor: Optional[int] = None

    for ruta_pdf in archivos_pdf:

        identificador = extraer_identificador_carta(
            ruta_pdf.name
        )

        if identificador is None:
            continue

        if (
            identificador_mayor is None
            or identificador > identificador_mayor
        ):
            identificador_mayor = identificador
            ruta_candidata = ruta_pdf

    return ruta_candidata, identificador_mayor


# ============================================================
# FECHA DE LA CARTA
# ============================================================

def extraer_fecha_mas_derecha(
    nombre_archivo: str,
    anio_revision: int
) -> Dict[str, Any]:
    """
    Extrae la fecha situada más a la derecha del nombre del archivo.

    Formatos admitidos:
    - DD.MM.AAAA
    - DD.MM.AA
    - DD.MM
    - DD/MM/AAAA
    - DD/MM/AA
    - DD/MM

    Si la fecha no contiene año, se utiliza anio_revision.
    """

    nombre_sin_extension = Path(nombre_archivo).stem

    coincidencias = list(
        PATRON_FECHA_CARTA.finditer(
            nombre_sin_extension
        )
    )

    if not coincidencias:
        return {
            "ok": False,
            "fecha_carta": None,
            "fecha_texto": None,
            "observacion": (
                "No se encontró una fecha válida en el nombre "
                "de la carta."
            ),
        }

    # Tomar la fecha ubicada más a la derecha.
    coincidencia = coincidencias[-1]

    dia = int(coincidencia.group(1))
    mes = int(coincidencia.group(2))
    anio_texto = coincidencia.group(3)

    if anio_texto is None:
        anio = anio_revision
        origen_anio = "AÑO_ASUMIDO_DESDE_REVISION"

    elif len(anio_texto) == 2:
        anio = 2000 + int(anio_texto)
        origen_anio = "AÑO_DOS_DIGITOS"

    else:
        anio = int(anio_texto)
        origen_anio = "AÑO_CUATRO_DIGITOS"

    try:
        fecha_carta = date(
            year=anio,
            month=mes,
            day=dia
        )

    except ValueError:
        return {
            "ok": False,
            "fecha_carta": None,
            "fecha_texto": coincidencia.group(0),
            "observacion": (
                "La fecha detectada en el nombre de la carta "
                f"no es válida: {coincidencia.group(0)}."
            ),
        }

    return {
        "ok": True,
        "fecha_carta": fecha_carta,
        "fecha_texto": coincidencia.group(0),
        "origen_anio": origen_anio,
        "observacion": "",
    }


# ============================================================
# EVALUACIÓN DE ACTUALIZACIÓN
# ============================================================

def evaluar_actualizacion_carta(
    fecha_carta: date,
    fecha_revision: date,
    tolerancia_dias: int
) -> Dict[str, Any]:
    """
    Evalúa si la carta se encuentra dentro de la tolerancia.

    Regla:
        fecha_revision <= fecha_carta + tolerancia_dias
    """

    dias_diferencia = (
        fecha_revision - fecha_carta
    ).days

    fecha_limite = fecha_carta + timedelta(
        days=tolerancia_dias
    )

    if fecha_carta > fecha_revision:
        return {
            "estado_carta": "No actualizado",
            "dias_diferencia": dias_diferencia,
            "fecha_limite": fecha_limite,
            "observacion": (
                f"La fecha de la carta ({fecha_carta:%d/%m/%Y}) "
                f"es posterior a la fecha de revisión "
                f"({fecha_revision:%d/%m/%Y})."
            ),
        }

    if fecha_revision <= fecha_limite:
        return {
            "estado_carta": "Actualizado",
            "dias_diferencia": dias_diferencia,
            "fecha_limite": fecha_limite,
            "observacion": (
                f"La carta tiene {dias_diferencia} día(s) de antigüedad "
                f"y cumple con la tolerancia de "
                f"{tolerancia_dias} día(s)."
            ),
        }

    return {
        "estado_carta": "No actualizado",
        "dias_diferencia": dias_diferencia,
        "fecha_limite": fecha_limite,
        "observacion": (
            f"La carta tiene {dias_diferencia} día(s) de antigüedad "
            f"y supera la tolerancia de "
            f"{tolerancia_dias} día(s)."
        ),
    }


# ============================================================
# FUNCIÓN PRINCIPAL DEL MOTOR
# ============================================================

def procesar_carpeta_cartas(
    ruta_carpeta_cartas: Path,
    fecha_revision: Optional[date] = None,
    tolerancia_dias: int = TOLERANCIA_DIAS_CARTAS
) -> Dict[str, Any]:
    """
    Analiza una carpeta de cartas.

    Proceso:
    1. Valida la carpeta.
    2. Lista los PDF directamente contenidos.
    3. Extrae el identificador inicial de cada carta.
    4. Selecciona la carta con identificador más alto.
    5. Extrae la fecha más a la derecha de su nombre.
    6. Aplica la tolerancia de días.
    7. Devuelve el resultado del análisis.
    """

    if fecha_revision is None:
        fecha_revision = date.today()

    ruta_carpeta_cartas = Path(
        ruta_carpeta_cartas
    )

    resultado = generar_resultado_motor_cartas(
        ruta_carpeta_cartas
    )

    # --------------------------------------------------------
    # 1. Validar la carpeta
    # --------------------------------------------------------

    try:
        if not ruta_carpeta_cartas.exists():
            resultado["observaciones_carta"] = (
                "La carpeta entregada al motor de cartas "
                f"no existe: {ruta_carpeta_cartas}"
            )
            return resultado

        if not ruta_carpeta_cartas.is_dir():
            resultado["observaciones_carta"] = (
                "La ruta entregada al motor existe, pero no "
                f"corresponde a una carpeta: {ruta_carpeta_cartas}"
            )
            return resultado

    except PermissionError:
        resultado["observaciones_carta"] = (
            "No se tiene permiso para acceder a la carpeta "
            f"de cartas: {ruta_carpeta_cartas}"
        )
        return resultado

    except OSError as error:
        resultado["observaciones_carta"] = (
            "No se pudo comprobar la carpeta de cartas. "
            f"Detalle: {error}"
        )
        return resultado

    # --------------------------------------------------------
    # 2. Listar PDF
    # --------------------------------------------------------

    try:
        archivos_pdf = listar_pdfs_no_recursivo(
            ruta_carpeta_cartas
        )

    except PermissionError:
        resultado["observaciones_carta"] = (
            "La carpeta de cartas existe, pero no se tiene "
            "permiso para revisar su contenido."
        )
        return resultado

    except OSError as error:
        resultado["observaciones_carta"] = (
            "No se pudo listar el contenido de la carpeta "
            f"de cartas. Detalle: {error}"
        )
        return resultado

    if not archivos_pdf:
        resultado["observaciones_carta"] = (
            "La carpeta de cartas existe, pero no contiene "
            "archivos PDF."
        )
        return resultado

    # --------------------------------------------------------
    # 3. Seleccionar carta con identificador más alto
    # --------------------------------------------------------

    (
        ruta_carta_candidata,
        identificador_carta
    ) = seleccionar_carta_mayor_identificador(
        archivos_pdf
    )

    if ruta_carta_candidata is None:
        resultado["observaciones_carta"] = (
            "Se encontraron archivos PDF, pero ninguno tenía "
            "un identificador numérico válido al inicio del nombre."
        )
        return resultado

    resultado["identificador_carta"] = identificador_carta

    resultado["nombre_carta_mas_reciente"] = (
        ruta_carta_candidata.name
    )

    resultado["ruta_carta_mas_reciente"] = str(
        ruta_carta_candidata
    )

    resultado["ultima_ruta_proceso"] = str(
        ruta_carta_candidata
)

    # --------------------------------------------------------
    # 4. Extraer fecha del nombre de la carta
    # --------------------------------------------------------

    resultado_fecha = extraer_fecha_mas_derecha(
        nombre_archivo=ruta_carta_candidata.name,
        anio_revision=fecha_revision.year
    )

    if not resultado_fecha["ok"]:
        resultado["observaciones_carta"] = (
            f"Se seleccionó la carta con identificador "
            f"{identificador_carta}, pero "
            f"{resultado_fecha['observacion']}"
        )
        return resultado

    fecha_carta = resultado_fecha["fecha_carta"]

    resultado["fecha_carta_mas_reciente"] = (
        fecha_carta
    )

    # --------------------------------------------------------
    # 5. Evaluar tolerancia
    # --------------------------------------------------------

    evaluacion = evaluar_actualizacion_carta(
        fecha_carta=fecha_carta,
        fecha_revision=fecha_revision,
        tolerancia_dias=tolerancia_dias
    )

    resultado["estado_carta"] = evaluacion[
        "estado_carta"
    ]

    observaciones = [
        (
            f"Se seleccionó la carta con identificador "
            f"{identificador_carta}: "
            f"'{ruta_carta_candidata.name}'."
        ),
        (
            f"Fecha detectada: "
            f"{fecha_carta:%d/%m/%Y}."
        ),
        evaluacion["observacion"],
    ]

    if (
        resultado_fecha.get("origen_anio")
        == "AÑO_ASUMIDO_DESDE_REVISION"
    ):
        observaciones.append(
            "El año no estaba presente en el nombre y fue "
            f"asumido como {fecha_revision.year}."
        )

    resultado["observaciones_carta"] = " ".join(
        observaciones
    )

    return resultado


__all__ = [
    "procesar_carpeta_cartas",
]