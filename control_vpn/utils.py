import re
import unicodedata
from typing import Any, Optional
import pandas as pd

def normalizar_frases(nombre: Any) -> str:
    """
    Normaliza nombres de hojas o columnas para usarlos de forma segura en Python.

    Ejemplos:
    - 'Cat Proyectos' -> 'cat_proyectos'
    - 'RFI's' -> 'rfi_s'
    - 'Año' -> 'ano'
    """

    texto = str(nombre).strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^A-Za-z0-9]+", "_", texto)
    texto = texto.strip("_").lower()

    return texto

def normalizar_entero(valor: Any) -> Optional[int]:
    """
    Convierte un valor a entero de forma segura.

    Permite manejar valores provenientes de Excel como:
    - 2
    - 2.0
    - "2"
    - "2.0"

    Si el valor está vacío o no se puede convertir, devuelve None.
    """

    if pd.isna(valor):
        return None

    texto = str(valor).strip()

    if texto == "":
        return None

    try:
        return int(float(texto))
    except (ValueError, TypeError):
        return None