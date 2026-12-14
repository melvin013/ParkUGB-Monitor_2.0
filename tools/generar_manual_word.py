"""Genera el manual de usuario en Word (.docx) con el mismo contenido que el PDF.
Coloque las capturas en capturas/manual_01.png ... manual_14.png (o péguelas directamente en Word sobre cada recuadro) y ejecute
desde la raíz del proyecto:
    python3 tools/generar_manual_word.py
El archivo se crea en docs/Manual_Usuario_ParkUGB_Monitor_2.0.docx."""
import html
import os
import re
import subprocess
import sys
import tempfile

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.platypus import Image as RLImage, KeepTogether, PageBreak, Paragraph, Spacer, Table

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_manual_pdf as pdf  # noqa: E402

SALIDA = "docs/Manual_Usuario_ParkUGB_Monitor_2.0.docx"
AZUL, NAVY, GRIS, CLARO, LINEA = "1C21D1", "0F1240", "6B7280", "EEF0FB", "D5D9E8"
FUENTE = "Arial"
ANCHO = 16.9  # cm útiles para tablas
SANGRIA = Cm(2.35)  # margen izquierdo de la portada


# ---------- utilidades de formato ----------
def rgb(h):
    return RGBColor.from_string(h)


def sombrear(celda, color):
    pr = celda._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color)
    pr.append(sh)


def sangria_tabla(tabla, cm=2.35):
    ind = OxmlElement("w:tblInd")
    ind.set(qn("w:w"), str(int(cm * 567))); ind.set(qn("w:type"), "dxa")
    tabla._tbl.tblPr.append(ind)


def bordes_tabla(tabla, color=LINEA, tam=4, estilo="single"):
    pr = tabla._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), estilo); e.set(qn("w:sz"), str(tam)); e.set(qn("w:space"), "0"); e.set(qn("w:color"), color)
        b.append(e)
    pr.append(b)


def margenes_celdas(tabla, arriba=60, abajo=60, lados=110):
    pr = tabla._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for lado, v in (("top", arriba), ("left", lados), ("bottom", abajo), ("right", lados)):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa")
        m.append(e)
    pr.append(m)


def tabla_fija(tabla):
    pr = tabla._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    pr.append(lay)


def fuente(run, tam=None, negrita=None, cursiva=None, color=None, nombre=FUENTE):
    run.font.name = nombre
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), nombre)
    if tam:
        run.font.size = Pt(tam)
    if negrita is not None:
        run.bold = negrita
    if cursiva is not None:
        run.italic = cursiva
    if color:
        run.font.color.rgb = rgb(color)


def escribir(par, marcado, tam=10, color="1F2937", negrita_base=False):
    """Escribe en el párrafo un texto con las marcas <b>, <i>, <font face='Courier'> y <br/> de reportlab."""
    negrita, cursiva, mono = negrita_base, False, False
    for trozo in re.split(r"(<[^>]+>)", marcado):
        if not trozo:
            continue
        if trozo.startswith("<"):
            t = trozo.lower()
            if t == "<b>": negrita = True
            elif t == "</b>": negrita = negrita_base
            elif t == "<i>": cursiva = True
            elif t == "</i>": cursiva = False
            elif t.startswith("<font"): mono = "courier" in t
            elif t == "</font>": mono = False
            elif t.startswith("<br"): par.add_run().add_break()
            continue
        r = par.add_run(html.unescape(trozo))
        fuente(r, tam=tam - 0.5 if mono else tam, negrita=negrita, cursiva=cursiva, color=color, nombre="Courier New" if mono else FUENTE)


def espaciado(par, antes=0, despues=5, interlineado=1.25):
    pf = par.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(antes), Pt(despues), interlineado


def campo(par, instruccion, tam=8, color=GRIS):
    """Inserta un campo de Word (por ejemplo PAGE)."""
    for tipo, texto in (("begin", None), (None, instruccion), ("separate", None), ("txt", "1"), ("end", None)):
        r = par.add_run()
        fuente(r, tam=tam, color=color)
        if tipo in ("begin", "separate", "end"):
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), tipo); r._element.append(f)
        elif tipo is None:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {texto} "; r._element.append(it)
        else:
            r.text = texto


# ---------- portada ----------
def banda_portada(ruta):
    """Franja azul de la portada (logo de la UGB y tarjeta con el logo del sistema), igual que en el PDF."""
    esc, W, Hb = 4, 612, 234
    img = PILImage.new("RGB", (W * esc, Hb * esc), "#" + AZUL)
    d = ImageDraw.Draw(img)
    ugb = PILImage.open("assets/logo_ugb.png").convert("RGBA")
    ancho = 292 * esc
    ugb = ugb.resize((ancho, int(ancho * ugb.height / ugb.width)))
    img.paste(ugb, (58 * esc, 48 * esc), ugb)
    d.rounded_rectangle((372 * esc, 50 * esc, 560 * esc, 150 * esc), radius=10 * esc, fill="white")
    logo = PILImage.open("assets/logo.png").convert("RGBA")
    lw = 172 * esc
    logo = logo.resize((lw, int(lw * logo.height / logo.width)))
    img.paste(logo, (380 * esc, 70 * esc), logo)
    fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 8 * esc)
    x = 58 * esc
    for ch in "FACULTAD DE CIENCIA Y TECNOLOGÍA":
        d.text((x, 180 * esc), ch, font=fnt, fill="white")
        x += d.textlength(ch, font=fnt) + 3.2 * esc
    img.save(ruta)


def portada(doc):
    tmp = os.path.join(tempfile.gettempdir(), "banda_portada.png")
    banda_portada(tmp)
    p = doc.add_paragraph()
    espaciado(p, 0, 0, 1.0)
    p.add_run().add_picture(tmp, width=Cm(21.59))
    p = doc.add_paragraph(); espaciado(p, 30, 0); p.paragraph_format.left_indent = SANGRIA
    r = p.add_run("MANUAL DE USUARIO"); fuente(r, 28, True, color=NAVY)
    p = doc.add_paragraph(); espaciado(p, 0, 14); p.paragraph_format.left_indent = SANGRIA
    r = p.add_run(f"ParkUGB Monitor 2.0  ·  Versión {pdf.VERSION}"); fuente(r, 12, True, color=AZUL)

    filas = [("INTEGRANTES", [f"{n}   {c}" for n, c in pdf.INTEGRANTES]), ("DOCENTE", [pdf.DOCENTE]),
             ("ASIGNATURA", ["Programación Computacional III"]),
             ("TRABAJO", ["Parcial del tercer cómputo: manual de usuario, políticas y privacidad"])]
    t = doc.add_table(rows=len(filas), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    tabla_fija(t); margenes_celdas(t, 90, 90, 60); sangria_tabla(t)
    pr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    e = OxmlElement("w:insideH"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), LINEA); b.append(e)
    e = OxmlElement("w:bottom"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), LINEA); b.append(e)
    pr.append(b)
    for i, (et, vals) in enumerate(filas):
        a, c = t.rows[i].cells
        a.width, c.width = Cm(4.2), Cm(12.7)
        pa = a.paragraphs[0]; r = pa.add_run(et); fuente(r, 7.5, True, color=AZUL)
        for j, v in enumerate(vals):
            pc = c.paragraphs[0] if j == 0 else c.add_paragraph()
            espaciado(pc, 0, 2, 1.1)
            r = pc.add_run(v); fuente(r, 10, color="1F2937")
    p = doc.add_paragraph(); espaciado(p, 40, 0)
    t = doc.add_table(rows=1, cols=3)
    tabla_fija(t); margenes_celdas(t, 120, 120, 150); sangria_tabla(t)
    for c, (et, val) in zip(t.rows[0].cells, (("FECHA", pdf.FECHA), ("GRUPO", "A2SSPO1"), ("CICLO", "2 - 2026"))):
        c.width = Cm(5.6); sombrear(c, CLARO)
        p1 = c.paragraphs[0]; r = p1.add_run(et); fuente(r, 7, True, color=AZUL)
        p2 = c.add_paragraph(); r = p2.add_run(val); fuente(r, 11, True, color=NAVY)


# ---------- estilos, encabezado y pie ----------
def pagina(sec, portada=False):
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    if portada:
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(0)
        sec.header_distance = sec.footer_distance = Cm(0)
    else:
        sec.left_margin = sec.right_margin = Cm(2.35)
        sec.top_margin, sec.bottom_margin = Cm(2.6), Cm(2.2)
        sec.header_distance = sec.footer_distance = Cm(1.1)


def configurar(doc):
    pagina(doc.sections[0], portada=True)
    st = doc.styles["Normal"]
    st.font.name = FUENTE; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    for nombre, tam, color, antes, despues in (("Heading 1", 16, AZUL, 14, 6), ("Heading 2", 11.5, NAVY, 10, 3)):
        h = doc.styles[nombre]
        h.font.name = FUENTE; h.font.size = Pt(tam); h.font.bold = True; h.font.italic = False; h.font.color.rgb = rgb(color)
        rf = h.element.rPr.rFonts
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), FUENTE)
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(antes), Pt(despues)
        h.paragraph_format.keep_with_next = True


def cuerpo(doc):
    """Segunda sección: márgenes normales y encabezado con el logo y el pie con el número de página."""
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    pagina(sec)
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    enc = sec.header.paragraphs[0]
    enc.paragraph_format.tab_stops.add_tab_stop(Cm(16.9), WD_TAB_ALIGNMENT.RIGHT)
    enc.add_run().add_picture("assets/logo.png", width=Cm(2.5))
    r = enc.add_run(f"\tManual de usuario  ·  Versión {pdf.VERSION}"); fuente(r, 8, color=GRIS)
    pie = sec.footer.paragraphs[0]
    pie.paragraph_format.tab_stops.add_tab_stop(Cm(16.9), WD_TAB_ALIGNMENT.RIGHT)
    r = pie.add_run("ParkUGB Monitor 2.0 · Universidad Gerardo Barrios · Uso académico\tPágina "); fuente(r, 8, color=GRIS)
    campo(pie, "PAGE")


# ---------- conversión de los elementos del manual ----------
def parrafo(doc, fl, agrupar=False):
    nombre, marcado = fl.style.name, fl.text
    if nombre in ("H1", "H2"):                       # títulos fuera del índice (ficha del documento, aviso...)
        p = doc.add_paragraph()
        espaciado(p, 6 if nombre == "H2" else 0, 4, 1.1)
        p.paragraph_format.keep_with_next = True
        escribir(p, marcado, 16 if nombre == "H1" else 11.5, AZUL if nombre == "H1" else NAVY, True)
        return p
    p = doc.add_paragraph()
    if nombre == "BUL":
        pf = p.paragraph_format
        pf.left_indent, pf.first_line_indent = Cm(0.75), Cm(-0.5)
        pf.tab_stops.add_tab_stop(Cm(0.75))
        espaciado(p, 0, 2.5)
        escribir(p, f"{fl.bulletText}\t{marcado}")
    elif nombre == "PIE":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        espaciado(p, 2, 8, 1.1)
        escribir(p, marcado, 8.5, GRIS)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if nombre == "P" else WD_ALIGN_PARAGRAPH.LEFT
        espaciado(p, 0, 5)
        if marcado.startswith("<b>Quién"):            # la línea «Quién» queda pegada a los pasos que siguen
            p.paragraph_format.keep_with_next = True
        escribir(p, marcado)
    return p


def texto_celda(c):
    return c.text if isinstance(c, Paragraph) else str(c)


def tabla(doc, t):
    datos = t._cellvalues
    if len(datos) == 1 and len(datos[0]) == 1 and "Insertar" in texto_celda(datos[0][0]):   # recuadro de captura
        tb = doc.add_table(rows=1, cols=1)
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        tabla_fija(tb); bordes_tabla(tb, GRIS, 6, "dashed")
        tb.rows[0].height = Cm(3.8)
        c = tb.rows[0].cells[0]; c.width = Cm(15.5); sombrear(c, "F6F7FB")
        tcpr = c._tc.get_or_add_tcPr(); va = OxmlElement("w:vAlign"); va.set(qn("w:val"), "center"); tcpr.append(va)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True       # el recuadro no se separa de su pie de figura
        escribir(p, texto_celda(datos[0][0]), 8.5, GRIS)
        return
    anchos = [w / 28.3465 for w in t._colWidths]
    tb = doc.add_table(rows=len(datos), cols=len(anchos))
    tb.alignment = WD_TABLE_ALIGNMENT.LEFT
    tabla_fija(tb); bordes_tabla(tb); margenes_celdas(tb)
    for i, fila in enumerate(datos):
        tr = tb.rows[i]
        trpr = tr._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trpr.append(cs)
        if i == 0:
            th = OxmlElement("w:tblHeader"); trpr.append(th)
        for j, cel in enumerate(fila):
            c = tr.cells[j]; c.width = Cm(anchos[j])
            p = c.paragraphs[0]; espaciado(p, 0, 0, 1.1)
            if i == 0:
                sombrear(c, AZUL); escribir(p, texto_celda(cel), 8.5, "FFFFFF", True)
            else:
                if i % 2 == 0:
                    sombrear(c, CLARO)
                escribir(p, texto_celda(cel), 8.5)
    sp = doc.add_paragraph(); espaciado(sp, 0, 4, 1.0)


def recorrer(doc, fls, indice_pos, entradas_toc, estado):
    for i, fl in enumerate(fls):
        if estado["pos"] == indice_pos and not estado["toc"]:
            toc(doc, entradas_toc, estado["paginas"]); estado["toc"] = True
        estado["pos"] += 1
        procesar(doc, fl)


def procesar(doc, fl, grupo=False):
    if isinstance(fl, pdf.Titulo):
        nivel = 1 if fl.style.name == "H1" else 2
        doc.add_heading(html.unescape(fl.text), level=nivel)
    elif isinstance(fl, Paragraph):
        parrafo(doc, fl)
    elif isinstance(fl, Table):
        tabla(doc, fl)
    elif isinstance(fl, KeepTogether):
        contenido = list(fl._content)
        for k, sub in enumerate(contenido):
            procesar(doc, sub, True)
            if isinstance(sub, Paragraph) and k < len(contenido) - 1:
                doc.paragraphs[-1].paragraph_format.keep_with_next = True
    elif isinstance(fl, RLImage):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        espaciado(p, 4, 2, 1.0); p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(fl.filename, width=Cm(fl.drawWidth / 28.3465))
    elif isinstance(fl, PageBreak):
        doc.add_page_break()
    elif isinstance(fl, Spacer):
        pass


def toc(doc, entradas, paginas):
    """Índice como campo TOC de Word, con el resultado ya calculado (se actualiza con clic derecho, Actualizar campo)."""
    p = doc.add_paragraph()
    r = p.add_run(); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), "begin"); r._element.append(f)
    r = p.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = ' TOC \\o "1-2" \\h \\z \\u '; r._element.append(it)
    r = p.add_run(); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), "separate"); r._element.append(f)
    for k, (clave, texto, nivel) in enumerate(entradas):
        if k:
            p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0 if nivel == 1 else 0.8)
        pf.tab_stops.add_tab_stop(Cm(16.9), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        espaciado(p, 3 if nivel == 1 else 0, 1, 1.1)
        etiqueta = f"{clave}. {texto}" if nivel == 1 else f"{clave} {texto}"
        r = p.add_run(f"{etiqueta}\t{paginas.get(clave, '')}")
        fuente(r, 10 if nivel == 1 else 9, nivel == 1, color=NAVY)
    r = p.add_run(); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), "end"); r._element.append(f)


def construir_docx(ruta, paginas):
    doc = Document()
    configurar(doc)
    portada(doc)
    cuerpo(doc)
    fls, entradas, pos = pdf.contenido()
    estado = {"pos": 0, "toc": False, "paginas": paginas}
    # el primer elemento del flujo del PDF es la portada vacía (Spacer + PageBreak): ya la dibujamos arriba
    recorrer(doc, fls[2:], max(pos - 2, 0), entradas, estado)
    doc.core_properties.title = "ParkUGB Monitor 2.0 - Manual de usuario"
    doc.core_properties.author = "Equipo ParkUGB Monitor"
    doc.save(ruta)
    return entradas


def paginas_reales(ruta_docx, entradas):
    """Convierte a PDF con LibreOffice para saber en qué página cae cada título."""
    sal = tempfile.mkdtemp()
    ok = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", sal, ruta_docx], capture_output=True).returncode == 0
    pdf_ruta = os.path.join(sal, os.path.basename(ruta_docx).replace(".docx", ".pdf"))
    if not ok or not os.path.exists(pdf_ruta):
        return {}
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf_ruta], capture_output=True, text=True).stdout).group(1))
    textos = [subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", pdf_ruta, "-"], capture_output=True, text=True).stdout for p in range(1, n + 1)]
    res = {}
    for clave, texto, nivel in entradas:
        patron = f"{clave}. {texto}" if nivel == 1 else f"{clave} {texto}"
        corto = re.sub(r"\s+", " ", patron)[:34]
        for pag in range(n, 0, -1):         # la última aparición es la del cuerpo; las anteriores son del índice
            if any(re.sub(r"\s+", " ", ln.strip()).startswith(corto) for ln in textos[pag - 1].splitlines()):
                res[clave] = pag
                break
    return res


def construir():
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    entradas = construir_docx(SALIDA, {})
    paginas = paginas_reales(SALIDA, entradas)
    if paginas:
        construir_docx(SALIDA, paginas)
    print("Manual en Word generado:", SALIDA)
    faltan = [n for n in pdf.FIGURAS if not pdf.ruta_captura(n)]
    if faltan:
        print("Capturas que faltan (capturas/manual_NN.png):", ", ".join(f"{n:02d}" for n in faltan))


if __name__ == "__main__":
    construir()
