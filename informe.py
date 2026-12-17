import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

ARCHIVO_HISTORIAL = "noticias_vistas.json"
ARCHIVO_VERIFICACION = "verificacion_enlaces.txt"

# Ajustado para que quepa cómodo y limpio en 1 página
MAX_POR_BUSQUEDA = 1
VENTANA_DIAS = "when:90d"  # Cambia a "when:30d" o "" si necesitas más o menos antigüedad

MESES_ES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
    5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
    9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre",
}

BUSQUEDAS_POR_SECCION = {
    "competidores": [
        ("EGGER Group", "Egger Group"),
        ("KRONOSPAN", "Kronospan"),
        ("FINSA", "Finsa madera"),
    ],
    "regulacion": [
        ("Normativa de Trazabilidad", "reglamento deforestación madera UE"),
    ],
    "mercado": [
        ("Costes Operativos", "industria madera energía tabler
