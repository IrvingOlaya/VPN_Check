"""Configuración general del sistema de control documental."""
from typing import Dict, Set

RUTA_EXCEL_CONFIGURACION=r"C:\Users\IDC\Desktop\Control_VPN_v2\BD_proyectos.xlsx"
TOLERANCIA_DIAS_CARTAS = 3

MESES_ES: Dict[int, Set[str]] = {
    1: {"enero"},
    2: {"febrero"},
    3: {"marzo"},
    4: {"abril"},
    5: {"mayo"},
    6: {"junio"},
    7: {"julio"},
    8: {"agosto"},
    9: {"septiembre", "setiembre"},
    10: {"octubre"},
    11: {"noviembre"},
    12: {"diciembre"},
}