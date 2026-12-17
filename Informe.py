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
VENTANA_DIAS = "when:30d"  # Cambia a "when:90d" o "" si necesitas más antigüedad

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
        ("Normativa de Trazabilidad", "trazabilidad madera UE deforestación"),
    ],
    "mercado": [
        ("Costes Operativos", "precio energía industrial madera tableros"),
    ],
}


def cargar_historial():
    """Carga los enlaces ya vistos desde un archivo JSON local."""
    if not os.path.exists(ARCHIVO_HISTORIAL):
        return set()
    try:
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as f:
            datos = json.load(f)
            return set(datos)
    except Exception:
        return set()


def guardar_historial(enlaces_vistos):
    """Guarda el conjunto actualizado de enlaces vistos en disco."""
    with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as f:
        json.dump(sorted(list(enlaces_vistos)), f, ensure_ascii=False, indent=2)


def formatear_fecha(pub_date_texto):
    """Convierte la fecha del RSS a formato corto (dd/mm/yyyy)."""
    if not pub_date_texto:
        return "s/f"
    try:
        dt = parsedate_to_datetime(pub_date_texto)
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return pub_date_texto.strip()


def extraer_noticias(etiqueta_item, termino_busqueda, enlaces_vistos):
    """Busca noticias nuevas y devuelve una lista de tuplas (etiqueta, titulo, link, fecha)."""
    noticias_nuevas = []
    consulta = f"{termino_busqueda} {VENTANA_DIAS}".strip()
    termino_encoded = urllib.parse.quote(consulta)
    url = f"https://news.google.com/rss/search?q={termino_encoded}&hl=es&gl=ES&ceid=ES:es"

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=8) as cliente:
            xml_datos = cliente.read()

        sopa = BeautifulSoup(xml_datos, "xml")
        items = sopa.find_all("item")

        palabras_filtro = [
            "recruitment", "job", "career", "football", "sponsor",
            "empleo", "trabajo", "etapa", "clasificación", "clasificacion",
            "carrera", "ciclismo", "epic", "torneo", "deporte", "maratón", "maraton"
        ]

        for item in items:
            titulo = item.title.text.strip() if item.title else ""
            link = item.link.text.strip() if item.link else ""
            pub_date = item.pubDate.text.strip() if item.pubDate else ""

            if not titulo or not link:
                continue

            if link in enlaces_vistos:
                continue

            if any(p in titulo.lower() for p in palabras_filtro):
                continue

            titulo_limpio = titulo.split(" - ")[0].strip() if " - " in titulo else titulo
            fecha_corta = formatear_fecha(pub_date)
            noticias_nuevas.append((etiqueta_item, titulo_limpio, link, fecha_corta))

            enlaces_vistos.add(link)
            if len(noticias_nuevas) >= MAX_POR_BUSQUEDA:
                break

    except Exception as e:
        print(f"   [Aviso] Error consultando '{termino_busqueda}': {e}")

    return noticias_nuevas


def guardar_enlaces_verificacion(secciones_datos, fecha_hoy):
    """Guarda un archivo solo para ti con los enlaces para comprobar las noticias."""
    with open(ARCHIVO_VERIFICACION, "w", encoding="utf-8") as f:
        f.write(f"ENLACES DE VERIFICACIÓN - {fecha_hoy} (USO INTERNO / TU REVISIÓN)\n")
        f.write("=" * 65 + "\n\n")

        total = sum(len(lista) for lista in secciones_datos.values())
        if total == 0:
            f.write("No hubo noticias nuevas para verificar en esta ejecución.\n")
            return

        contador = 1
        for nombre_sec, lista_items in secciones_datos.items():
            if not lista_items:
                continue
            f.write(f"--- {nombre_sec.upper()} ---\n")
            for etiqueta, titulo, link, fecha_noticia in lista_items:
                f.write(f"{contador}. [{etiqueta}] {titulo} ({fecha_noticia})\n")
                f.write(f"   Enlace: {link}\n\n")
                contador += 1


def generar_pdf(secciones_datos, fecha_legible_es):
    """Genera un PDF compacto tipo one-pager sin enlaces para Dirección."""
    fecha_archivo = datetime.now().strftime("%Y-%m-%d")
    nombre_pdf = f"Informe_Competencia_{fecha_archivo}.pdf"

    doc = SimpleDocTemplate(
        nombre_pdf,
        pagesize=A4,
        rightMargin=2.2 * cm,
        leftMargin=2.2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    estilos = getSampleStyleSheet()
    azul_oscuro = colors.HexColor("#1B365D")
    gris_texto = colors.HexColor("#222222")
    gris_sub = colors.HexColor("#555555")
    gris_pie = colors.HexColor("#777777")
    linea_suave = colors.HexColor("#D8DEE4")

    estilo_marca = ParagraphStyle(
        "MarcaStyle",
        parent=estilos["Normal"],
        fontSize=8,
        leading=10,
        textColor=gris_sub,
        fontName="Helvetica-Bold",
        spaceAfter=5,
    )
    estilo_titulo = ParagraphStyle(
        "TituloStyle",
        parent=estilos["Heading1"],
        fontSize=14.5,
        leading=18,
        textColor=colors.HexColor("#111111"),
        fontName="Helvetica-Bold",
        spaceAfter=3,
    )
    estilo_subtitulo = ParagraphStyle(
        "SubtituloStyle",
        parent=estilos["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=gris_sub,
        spaceAfter=8,
    )
    estilo_seccion = ParagraphStyle(
        "SeccionStyle",
        parent=estilos["Heading2"],
        fontSize=10,
        leading=13,
        textColor=azul_oscuro,
        fontName="Helvetica-Bold",
        spaceBefore=9,
        spaceAfter=4,
    )
    estilo_item = ParagraphStyle(
        "ItemStyle",
        parent=estilos["Normal"],
        fontSize=9.2,
        leading=12.8,
        textColor=gris_texto,
        leftIndent=6,
        spaceAfter=5.5,
    )
    estilo_vacio = ParagraphStyle(
        "VacioStyle",
        parent=estilos["Normal"],
        fontSize=8.8,
        leading=12,
        textColor=gris_sub,
        leftIndent=6,
        spaceAfter=5,
    )
    estilo_pie = ParagraphStyle(
        "PieStyle",
        parent=estilos["Normal"],
        fontSize=7.5,
        leading=10.2,
        textColor=gris_pie,
        spaceBefore=8,
    )

    contenido = []

    contenido.append(Paragraph("WOODDATA ANALYTICS", estilo_marca))
    contenido.append(Paragraph("INFORME SEMANAL DE INTELIGENCIA COMPETITIVA", estilo_titulo))
    contenido.append(Paragraph(
        f"Reporte Ejecutivo Exclusivo para la Dirección de Sonae Arauco &nbsp;|&nbsp; {fecha_legible_es}",
        estilo_subtitulo
    ))
    contenido.append(HRFlowable(width="100%", thickness=1.4, color=azul_oscuro, spaceAfter=6))

    bloques = [
        ("1. ALERTA DE COMPETIDORES CLAVE (MONITOREO SECTORIAL)", "competidores"),
        ("2. MONITORIZACION REGULATORIA Y SOSTENIBILIDAD (UE 2026)", "regulacion"),
        ("3. ESTADO GENERAL DEL MERCADO", "mercado"),
    ]

    for titulo_sec, clave_sec in bloques:
        contenido.append(Paragraph(titulo_sec, estilo_seccion))
        contenido.append(HRFlowable(width="100%", thickness=0.5, color=linea_suave, spaceAfter=6))

        items = secciones_datos.get(clave_sec, [])
        if items:
            for etiqueta, titulo_limpio, _, fecha_noticia in items:
                texto_item = (
                    f'<font color="#2C6E9E"><b>•</b></font> '
                    f'<b>{etiqueta}:</b> {titulo_limpio} '
                    f'<font color="#666666">({fecha_noticia})</font>'
                )
                contenido.append(Paragraph(texto_item, estilo_item))
        else:
            contenido.append(Paragraph(
                '<font color="#2C6E9E">•</font> Sin novedades nuevas en este bloque respecto a revisiones anteriores.',
                estilo_vacio
            ))

    contenido.append(Spacer(1, 0.25 * cm))
    contenido.append(HRFlowable(width="100%", thickness=0.5, color=linea_suave, spaceAfter=5))
    contenido.append(Paragraph(
        "Aviso técnico: Este informe ejecutivo ha sido compilado mediante herramientas automatizadas de recopilación de datos públicos "
        "(WoodData Engine). La información se proporciona con fines informativos para la monitorización estratégica de la competencia. "
        "Verificación y control de calidad activos.",
        estilo_pie
    ))

    doc.build(contenido)
    return nombre_pdf


def generar_informe_ejecutivo():
    print("1. Rastreando últimas noticias del sector de la madera...")

    enlaces_vistos = cargar_historial()
    secciones_datos = {"competidores": [], "regulacion": [], "mercado": []}

    for clave_sec, lista_consultas in BUSQUEDAS_POR_SECCION.items():
        for etiqueta, termino in lista_consultas:
            print(f"   -> Escaneando [{clave_sec}] {etiqueta} ({termino})...")
            nuevas = extraer_noticias(etiqueta, termino, enlaces_vistos)
            secciones_datos[clave_sec].extend(nuevas)

    guardar_historial(enlaces_vistos)

    print("2. Generando PDF y archivo de verificación...")

    ahora = datetime.now()
    fecha_hoy_es = ahora.strftime("%d/%m/%Y")
    fecha_legible_es = f"{ahora.day} de {MESES_ES[ahora.month]} de {ahora.year}"

    guardar_enlaces_verificacion(secciones_datos, fecha_hoy_es)
    archivo_pdf = generar_pdf(secciones_datos, fecha_legible_es)

    total_noticias = sum(len(v) for v in secciones_datos.values())
    print("\n" + "=" * 65)
    print(f"Listo. PDF generado ({total_noticias} novedades): {archivo_pdf}")
    print(f"Tus enlaces para comprobar están en: {ARCHIVO_VERIFICACION}")
    print("=" * 65)


if __name__ == "__main__":
    generar_informe_ejecutivo()
