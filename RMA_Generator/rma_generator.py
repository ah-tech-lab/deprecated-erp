# -*- coding: utf-8 -*-
"""
Generador de informes RMA - Arthur Holm / Albiral
--------------------------------------------------
Abre un formulario con el mismo formato que la plantilla "RMA Template.pdf".
Al pulsar "Generar PDF" escribe los datos sobre la plantilla original y guarda
el resultado en la subcarpeta RAPORTS (junto a este programa).

Requisitos:  pip install reportlab pypdf pillow
"""

import os
import re
import sys
import subprocess
from datetime import datetime
from io import BytesIO

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font as tkfont

try:
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.utils import simpleSplit
    from PIL import Image, ImageTk
except ImportError as exc:  # pragma: no cover
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Faltan librerías",
        "No se encuentran las librerías necesarias.\n\n"
        "Ejecuta en una consola:\n\n    pip install reportlab pypdf pillow\n\n"
        f"Detalle: {exc}",
    )
    sys.exit(1)


# --------------------------------------------------------------------------
# Rutas
# --------------------------------------------------------------------------
if getattr(sys, "frozen", False):
    # Ejecutable (.exe): RAPORTS se crea junto al .exe; plantilla y logos van dentro.
    BASE_DIR = os.path.dirname(sys.executable)
    BUNDLE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = BASE_DIR

# Si hay una "RMA Template.pdf" junto al programa se usa esa (permite actualizarla);
# si no, la que va incluida dentro del ejecutable.
_local_template = os.path.join(BASE_DIR, "RMA Template.pdf")
TEMPLATE_PATH = _local_template if os.path.isfile(_local_template) else os.path.join(BUNDLE_DIR, "RMA Template.pdf")
ASSETS_DIR = os.path.join(BUNDLE_DIR, "assets")
OUTPUT_DIR = os.path.join(BASE_DIR, "RAPORTS")

PAGE_W, PAGE_H = 612.0, 792.0  # tamaño de la plantilla en puntos (Letter)

# --------------------------------------------------------------------------
# Geometría de la plantilla (en puntos, origen arriba-izquierda, como el PDF)
# Cada campo: clave -> (x0, top, x1, bottom, tipo, max_líneas)
# --------------------------------------------------------------------------
VAL_X0, VAL_X1 = 113.4, 298.1

FIELDS = {
    # Cabecera
    "rma_number":   (VAL_X0, 115.9, VAL_X1, 131.4, "line", 1),
    "date":         (VAL_X0, 131.4, VAL_X1, 146.9, "line", 1),
    "contact":      (VAL_X0, 146.9, VAL_X1, 174.4, "text", 2),
    # Company details
    "company_name": (VAL_X0, 220.8, VAL_X1, 236.3, "line", 1),
    "address":      (VAL_X0, 236.3, VAL_X1, 251.8, "line", 1),
    "city":         (VAL_X0, 251.8, VAL_X1, 267.3, "line", 1),
    "country":      (VAL_X0, 267.3, VAL_X1, 282.8, "line", 1),
    "postcode":     (VAL_X0, 282.8, VAL_X1, 298.3, "line", 1),
    "telephone":    (VAL_X0, 298.3, VAL_X1, 313.8, "line", 1),
    "email":        (VAL_X0, 313.8, VAL_X1, 329.3, "line", 1),
    # Product details
    "model":        (VAL_X0, 378.2, VAL_X1, 393.7, "line", 1),
    "serial":       (VAL_X0, 393.7, VAL_X1, 409.2, "line", 1),
    "purchase":     (VAL_X0, 409.2, VAL_X1, 424.7, "line", 1),
    "symptoms":     (388.4, 378.2, 573.1, 424.7, "text", 4),
    # Incidence report
    "incidence":    (36.1, 458.6, 575.9, 559.2, "text", 9),
    # Estimated delivery date
    "delivery":     (144.6, 569.9, 298.1, 585.4, "line", 1),
}

# Filas etiqueta / valor de las tablas pequeñas: (etiqueta, campo, x_label0, top, bottom)
TABLE_ROWS = [
    ("RMA Number", "rma_number", 36.1, 115.9, 131.4),
    ("Date", "date", 36.1, 131.4, 146.9),
    ("Arthur Holm /\nAlbiral contact", "contact", 36.1, 146.9, 174.4),
    ("Name", "company_name", 36.1, 220.8, 236.3),
    ("Addresss", "address", 36.1, 236.3, 251.8),
    ("Town/City", "city", 36.1, 251.8, 267.3),
    ("Country", "country", 36.1, 267.3, 282.8),
    ("Postcode", "postcode", 36.1, 282.8, 298.3),
    ("Telephone", "telephone", 36.1, 298.3, 313.8),
    ("Email", "email", 36.1, 313.8, 329.3),
    ("Model", "model", 36.1, 378.2, 393.7),
    ("Serial number", "serial", 36.1, 393.7, 409.2),
    ("Purchase date", "purchase", 36.1, 409.2, 424.7),
]

SECTION_TITLES = [
    ("Company details", 193.9),
    ("Product details", 351.3),
    ("Incidence report", 447.2),
]
SEPARATORS = [99.2, 182.6, 338.5, 433.8]

PROCEDURE = [
    ("1.", "Send this document to customersupport@arthurholm.com. Only one article must be specified on each page. "
           "The after sales deparment will return this RMA document with a RMA number assigned."),
    ("2.", "The product must be sent with the RMA number located in a visible part."),
    ("3.", "The material must be sent with the original packaging. Albiral will not be responsible for the damages "
           "caused during the transport arranged by the distributor."),
    ("4.", "Transport costs:"),
    ("›", "In the case that a manufacturing defect occurs within 30 days after the purchase date, both freight and "
          "insurance will be paid by Albiral Display Solutions, S.L. Although Albiral Display Solutions, S.L. pays for "
          "transport and insurance costs, Albiral Display Solutions, S.L. will not be responsible for the damages caused "
          "by transport if the customer does not inform in writing when receiving the goods."),
    ("›", "After 30 days of purchase date both freight and insurance costs will be paid by the customer."),
    ("5.", "If after 15 days of the RMA number assignment Albiral Display Solutions, S.L. does not receive the product, "
           "the RMA request will be cancelled."),
]

FOOTER = [
    "Albiral Display Solutions, S.L. · Fàtima, 25 Sant Hipòlit de Voltregà 08512 Barcelona, Spain · "
    "Tel. +34 938 502 376 · customersupport@arthurholm.com",
    "Arthur Holm and Albiral are registered brands of Albiral Display Solutions, S.L.",
    "www.arthurholm.com  |  www.albiral.com",
]

# --------------------------------------------------------------------------
# Generación del PDF
# --------------------------------------------------------------------------
PDF_FONT = "Helvetica"
TEXT_COLOR = (0.10, 0.10, 0.10)
PAD = 4.0  # margen interior de las celdas (pt)


def _register_font():
    """Usa Arial de Windows (soporta todos los acentos) si existe; si no, Helvetica."""
    global PDF_FONT
    candidates = [
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                pdfmetrics.registerFont(TTFont("RMAFont", path))
                PDF_FONT = "RMAFont"
                return
            except Exception:
                pass


def _draw_single_line(c, text, x0, top, x1, bottom):
    width = x1 - x0 - 2 * PAD
    size = 9.0
    while size > 5.5 and pdfmetrics.stringWidth(text, PDF_FONT, size) > width:
        size -= 0.25
    # si aún no cabe, recorta con "…"
    if pdfmetrics.stringWidth(text, PDF_FONT, size) > width:
        while text and pdfmetrics.stringWidth(text + "…", PDF_FONT, size) > width:
            text = text[:-1]
        text += "…"
    h = bottom - top
    y = PAGE_H - bottom + (h - size * 0.72) / 2 - 0.4  # centrado vertical
    c.setFont(PDF_FONT, size)
    c.drawString(x0 + PAD, y, text)


def _split_long_word(word, size, width):
    """Parte una palabra que no cabe en una línea en trozos que sí caben."""
    parts, cur = [], ""
    for ch in word:
        if cur and pdfmetrics.stringWidth(cur + ch, PDF_FONT, size) > width:
            parts.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        parts.append(cur)
    return parts


def _wrap(text, size, width):
    """Divide el texto en líneas que caben en 'width'. Nunca devuelve una línea más ancha."""
    lines = []
    for para in text.replace("\t", "    ").split("\n"):
        if not para.strip():
            lines.append("")
            continue
        cur = ""
        for word in para.split():
            cand = f"{cur} {word}" if cur else word
            if pdfmetrics.stringWidth(cand, PDF_FONT, size) <= width:
                cur = cand
                continue
            if cur:
                lines.append(cur)
            if pdfmetrics.stringWidth(word, PDF_FONT, size) <= width:
                cur = word
            else:  # palabra más larga que la casilla: se corta
                pieces = _split_long_word(word, size, width)
                lines.extend(pieces[:-1])
                cur = pieces[-1]
        if cur:
            lines.append(cur)
    return lines


def _draw_multi_line(c, text, x0, top, x1, bottom):
    width = x1 - x0 - 2 * PAD
    height = bottom - top - 2 * PAD + 2
    size = 9.0
    while True:
        leading = size * 1.2
        lines = _wrap(text, size, width)
        if len(lines) * leading <= height or size <= 5.0:
            break
        size -= 0.25
    max_lines = max(1, int(height // leading))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and pdfmetrics.stringWidth(last + "…", PDF_FONT, size) > width:
            last = last[:-1]
        lines[-1] = last + "…"
    c.setFont(PDF_FONT, size)
    y = PAGE_H - top - PAD - size * 0.85
    for line in lines:
        c.drawString(x0 + PAD, y, line)
        y -= leading


# --------------------------------------------------------------------------
# ¿Cabe el texto en el formato original?
# --------------------------------------------------------------------------
FIT_MIN_SIZE = 8.0          # por debajo de este tamaño de letra se considera que "no cabe"
BODY_SIZE = 9.0             # tamaño de letra de los datos en el formato ampliado
LEADING = BODY_SIZE * 1.2
CONTENT_LIMIT = 704.0       # límite inferior de las casillas (la línea del pie está en 717.1)
TABLE_K = 0.25              # gris de las líneas de las tablas (CMYK, K=25 %)
LINE_W = 0.25


def _fits_single(text, x0, x1, min_size=FIT_MIN_SIZE):
    return pdfmetrics.stringWidth(text, PDF_FONT, min_size) <= x1 - x0 - 2 * PAD


def _fits_multi(text, x0, top, x1, bottom, min_size=FIT_MIN_SIZE):
    width = x1 - x0 - 2 * PAD
    height = bottom - top - 2 * PAD + 2
    return len(_wrap(text, min_size, width)) * min_size * 1.2 <= height


def _box_height(n_lines):
    return n_lines * LEADING + 2 * PAD + 1.5


def _clean(data, key):
    text = (data.get(key) or "").strip()
    if FIELDS[key][4] == "line":
        text = " ".join(text.split())
    return text


def _field_fits(key, text, x0=None, x1=None, top=None, bottom=None):
    fx0, ftop, fx1, fbottom, kind, _ = FIELDS[key]
    x0 = fx0 if x0 is None else x0
    x1 = fx1 if x1 is None else x1
    top = ftop if top is None else top
    bottom = fbottom if bottom is None else bottom
    if kind == "line":
        return _fits_single(text, x0, x1)
    return _fits_multi(text, x0, top, x1, bottom)


def needs_expanded_layout(data):
    """True si algún campo no cabe en su casilla original (con letra de 8 pt o más)."""
    for key in FIELDS:
        text = _clean(data, key)
        if text and not _field_fits(key, text):
            return True
    return False


def build_pdf(data, template_path, out_path):
    """Genera el PDF: formato original si todo cabe; formato ampliado si no."""
    if needs_expanded_layout(data):
        _build_expanded(data, template_path, out_path)
    else:
        _build_original(data, template_path, out_path)


def _metadata(data):
    return {
        "/Title": f"RMA {data.get('rma_number', '')}".strip(),
        "/Author": "Albiral Display Solutions, S.L.",
        "/Subject": "Return Material Authorisation (RMA)",
    }


# --------------------------------------------------------------------------
# Formato ampliado
# --------------------------------------------------------------------------
# Se reutiliza el texto de la plantilla original (logos, títulos, etiquetas,
# procedimiento y pie, con su tipografía corporativa) cortado en franjas
# horizontales; las líneas y casillas se dibujan de nuevo con la altura que
# necesite cada dato. Si el contenido no cabe en una página, continúa en otra.

class _TemplateText:
    """Texto e imágenes de la plantilla, filtrables por franja vertical."""

    def __init__(self, template_path):
        from pypdf.generic import ContentStream

        self.reader = PdfReader(template_path)
        page = self.reader.pages[0]
        form = page["/Resources"]["/XObject"]["/Fm0"].get_object()
        self.resources = form.raw_get("/Resources")
        self.ops = list(ContentStream(form, self.reader).operations)
        self._ContentStream = ContentStream
        self._form = form
        self._analyse()

    @staticmethod
    def _mul(m, n):
        a, b, c, d, e, f = m
        a2, b2, c2, d2, e2, f2 = n
        return (a * a2 + b * c2, a * b2 + b * d2, c * a2 + d * c2, c * b2 + d * d2,
                e * a2 + f * c2 + e2, e * b2 + f * d2 + f2)

    def _analyse(self):
        """Marca bloques gráficos (líneas, rellenos, imágenes) y la posición de cada texto."""
        ops = self.ops
        self.drop_paths = set()   # índices de bloques q..Q con trazados (se redibujan aparte)
        self.image_ops = set()    # índices de bloques q..Q con imágenes (logos)
        self.text_top = {}        # índice de TJ/Tj -> coordenada 'top' de su línea base
        stack = []
        ctm_stack = []
        ctm = (1, 0, 0, 1, 0, 0)
        tlm = (1, 0, 0, 1, 0, 0)
        tl = 0.0
        for i, (args, op) in enumerate(ops):
            if op == b"q":
                stack.append(i)
                ctm_stack.append(ctm)
            elif op == b"Q":
                start = stack.pop() if stack else 0
                ctm = ctm_stack.pop() if ctm_stack else (1, 0, 0, 1, 0, 0)
                block = [o for _, o in ops[start:i + 1]]
                has_text = b"BT" in block
                if b"Do" in block and not has_text:
                    self.image_ops.update(range(start, i + 1))
                elif not has_text and any(o in block for o in (b"S", b"s", b"f", b"F", b"f*", b"B", b"b")):
                    self.drop_paths.update(range(start, i + 1))
            elif op == b"cm":
                ctm = self._mul(tuple(float(x) for x in args), ctm)
            elif op == b"BT":
                tlm = (1, 0, 0, 1, 0, 0)
            elif op == b"Tm":
                tlm = tuple(float(x) for x in args)
            elif op in (b"Td", b"TD"):
                tx, ty = float(args[0]), float(args[1])
                if op == b"TD":
                    tl = -ty
                tlm = self._mul((1, 0, 0, 1, tx, ty), tlm)
            elif op == b"TL":
                tl = float(args[0])
            elif op == b"T*":
                tlm = self._mul((1, 0, 0, 1, 0, -tl), tlm)
            elif op in (b"Tj", b"TJ", b"'", b'"'):
                if op in (b"'", b'"'):
                    tlm = self._mul((1, 0, 0, 1, 0, -tl), tlm)
                y = self._mul(tlm, ctm)[5]
                self.text_top[i] = PAGE_H - y

    def band(self, top, bottom, images=False):
        """Página con solo el texto cuya línea base cae entre top y bottom."""
        from pypdf import PageObject
        from pypdf.generic import NameObject, DecodedStreamObject

        keep = []
        for i, item in enumerate(self.ops):
            if i in self.drop_paths:
                continue
            if i in self.image_ops and not images:
                continue
            if i in self.text_top and not (top <= self.text_top[i] < bottom):
                continue
            keep.append(item)
        cs = self._ContentStream(None, self.reader)
        cs.operations = keep
        clip = f"q 0 0 {PAGE_W:.2f} {PAGE_H:.2f} re W n\n".encode()
        page = PageObject.create_blank_page(width=PAGE_W, height=PAGE_H)
        page[NameObject("/Resources")] = self.resources
        stream = DecodedStreamObject()
        stream.set_data(clip + cs.get_data() + b"\nQ\n")
        page[NameObject("/Contents")] = stream
        return page


# Franjas de la plantilla (coordenadas 'top' en puntos). Cada etiqueta de fila
# pertenece a la franja de su fila; los títulos de sección, a la franja entre tablas.
BAND_HEADER = (0.0, 112.0)
BAND_PROCEDURE = (590.0, 714.0)
BAND_FOOTER = (714.0, PAGE_H)

TABLE_A = [("rma_number", 115.9, 131.4, True), ("date", 131.4, 146.9, False),
           ("contact", 146.9, 174.4, False)]
TABLE_B = [("company_name", 220.8, 236.3, False), ("address", 236.3, 251.8, False),
           ("city", 251.8, 267.3, False), ("country", 267.3, 282.8, False),
           ("postcode", 282.8, 298.3, False), ("telephone", 298.3, 313.8, False),
           ("email", 313.8, 329.3, False)]
PRODUCT_LEFT = [("model", 378.2, 393.7), ("serial", 393.7, 409.2), ("purchase", 409.2, 424.7)]
GAP_COMPANY = (174.4, 220.8, 182.6)   # (desde, hasta, línea separadora)
GAP_PRODUCT = (329.3, 378.2, 338.5)
GAP_INCIDENCE = (424.7, 458.6, 433.8)
DELIVERY = (569.9, 585.4)
INCIDENCE_ORIG_H = 559.2 - 458.6
GREY_K = 0.05


def _rect(c, x0, top, x1, bottom, fill=False):
    c.setStrokeColorCMYK(0, 0, 0, TABLE_K)
    c.setLineWidth(LINE_W)
    if fill:
        c.setFillColorCMYK(0, 0, 0, GREY_K)
    c.rect(x0, PAGE_H - bottom, x1 - x0, bottom - top, stroke=0 if fill else 1, fill=1 if fill else 0)


def _separator(c, y):
    c.setStrokeColorCMYK(0, 0, 0, 0.75)
    c.setLineWidth(LINE_W)
    c.line(36.0, PAGE_H - y, 576.0, PAGE_H - y)


def _draw_lines(c, lines, x0, top, size=BODY_SIZE):
    c.setFont(PDF_FONT, size)
    y = PAGE_H - top - PAD - size * 0.85
    for line in lines:
        c.drawString(x0 + PAD, y, line)
        y -= size * 1.2


class _Page:
    def __init__(self):
        self.bands = []      # (top, bottom, dy, images)
        self.under = []      # rellenos grises (debajo del texto de la plantilla)
        self.over = []       # líneas y datos (encima)


def _build_expanded(data, template_path, out_path):
    from pypdf import Transformation

    tpl = _TemplateText(template_path)
    pages = []

    def value(key):
        return _clean(data, key)

    # --- altura necesaria de una fila (crece si el dato no cabe) -----------------
    def row_height(key, x0, x1, orig_h, cap=260.0):
        text = value(key)
        if not text or _field_fits(key, text, x0=x0, x1=x1, top=0, bottom=orig_h):
            return orig_h
        n = len(_wrap(text, BODY_SIZE, x1 - x0 - 2 * PAD))
        return min(max(orig_h, _box_height(n)), cap)

    def draw_value(c, key, x0, top, x1, bottom):
        text = value(key)
        if not text:
            return
        c.setFillColorRGB(*TEXT_COLOR)
        if FIELDS[key][4] == "line" and _fits_single(text, x0, x1):
            _draw_single_line(c, text, x0, top, x1, bottom)
        else:
            _draw_multi_line(c, text, x0, top, x1, bottom)

    # --- fila etiqueta / valor de las tablas de la izquierda ------------------------
    def place_row(pg, key, otop, obottom, grey, top, h, label_x1=VAL_X0, val_x0=VAL_X0, val_x1=VAL_X1):
        bottom = top + h
        pg.bands.append((otop, obottom, top - otop, False))
        if grey:
            pg.under.append(lambda c, t=top, b=bottom: _rect(c, 36.1, t, val_x1, b, fill=True))
        pg.over.append(lambda c, t=top, b=bottom: (_rect(c, 36.1, t, label_x1, b), _rect(c, val_x0, t, val_x1, b)))
        pg.over.append(lambda c, t=top, b=bottom: draw_value(c, key, val_x0, t, val_x1, b))
        return bottom

    def place_gap(pg, gap, top):
        g0, g1, sep = gap
        dy = top - g0
        pg.bands.append((g0, g1, dy, False))
        pg.over.append(lambda c, y=sep + dy: _separator(c, y))
        return g1 + dy

    def new_page(first=False):
        pg = _Page()
        pages.append(pg)
        pg.bands.append((*BAND_FOOTER, 0.0, False))
        pg.over.append(lambda c: _separator(c, 717.1))
        pg.bands.append((*BAND_HEADER, 0.0, True))
        pg.over.append(lambda c: _separator(c, 99.2))
        if first:
            return pg, 115.9
        # páginas de continuación: cabecera + fila RMA Number
        key, otop, obottom, grey = TABLE_A[0]
        h = row_height(key, VAL_X0, VAL_X1, obottom - otop, cap=60)
        return pg, place_row(pg, key, otop, obottom, grey, 115.9, h)

    pg, cursor = new_page(first=True)
    growth = 0.0  # cuánto ha crecido la página 1 respecto a la plantilla

    def ensure_space(height):
        nonlocal pg, cursor
        if cursor + height > CONTENT_LIMIT:
            pg, cursor = new_page()
            return True
        return False

    # --- Tabla 1: RMA Number / Date / Contact ---------------------------------------
    heights_a = [row_height(k, VAL_X0, VAL_X1, b - t) for k, t, b, _ in TABLE_A]
    for (key, otop, obottom, grey), h in zip(TABLE_A, heights_a):
        cursor = place_row(pg, key, otop, obottom, grey, cursor, h)
        growth += h - (obottom - otop)

    # --- Company details --------------------------------------------------------------
    heights_b = [row_height(k, VAL_X0, VAL_X1, b - t) for k, t, b, _ in TABLE_B]
    block_h = (GAP_COMPANY[1] - GAP_COMPANY[0]) + sum(heights_b)
    if ensure_space(block_h):
        growth = 1e9
    cursor = place_gap(pg, GAP_COMPANY, cursor)
    for (key, otop, obottom, grey), h in zip(TABLE_B, heights_b):
        cursor = place_row(pg, key, otop, obottom, grey, cursor, h)
        growth += h - (obottom - otop)

    # --- Product details --------------------------------------------------------------
    sx0, _, sx1, _, _, _ = FIELDS["symptoms"]
    heights_p = [row_height(k, VAL_X0, VAL_X1, b - t) for k, t, b in PRODUCT_LEFT]
    left_h = sum(heights_p)
    sym_h = left_h
    sym = value("symptoms")
    if sym and not _fits_multi(sym, sx0, 0, sx1, left_h):
        sym_h = max(left_h, _box_height(len(_wrap(sym, BODY_SIZE, sx1 - sx0 - 2 * PAD))))
    gap_h = GAP_PRODUCT[1] - GAP_PRODUCT[0]
    max_sym = CONTENT_LIMIT - 115.9 - 30 - gap_h  # nunca más alto que una página
    sym_h = min(sym_h, max(left_h, max_sym))
    prod_h = max(left_h, sym_h)
    if ensure_space(gap_h + prod_h):
        growth = 1e9
    cursor = place_gap(pg, GAP_PRODUCT, cursor)
    ptop = cursor
    # Model + Symptoms comparten franja de etiquetas (misma línea base)
    t = ptop
    for (key, otop, obottom), h in zip(PRODUCT_LEFT, heights_p):
        place_row(pg, key, otop, obottom, False, t, h)
        t += h
    pg.over.append(lambda c, t=ptop, h=sym_h: (_rect(c, 311.2, t, 388.4, t + h), _rect(c, 388.4, t, 573.1, t + h)))
    pg.over.append(lambda c, t=ptop, h=sym_h: draw_value(c, "symptoms", sx0, t, sx1, t + h))
    cursor = ptop + prod_h
    growth += prod_h - (424.7 - 378.2)

    # --- Incidence report (puede repartirse entre páginas) -----------------------------
    ix0, _, ix1, _, _, _ = FIELDS["incidence"]
    inc = value("incidence")
    inc_lines = _wrap(inc, BODY_SIZE, ix1 - ix0 - 2 * PAD) if inc else []
    gap_i = GAP_INCIDENCE[1] - GAP_INCIDENCE[0]
    # si lo de arriba ha crecido un poco y el informe es corto, su casilla cede espacio
    min_inc_h = max(45.0, INCIDENCE_ORIG_H - max(0.0, growth))
    ensure_space(gap_i + _box_height(3))
    box_top = place_gap(pg, GAP_INCIDENCE, cursor)
    remaining = inc_lines
    first = True
    while True:
        avail = CONTENT_LIMIT - box_top
        if first and _fits_multi(inc, ix0, 0, ix1, min(min_inc_h, avail)):
            # cabe en la casilla (tamaño original o algo menor): se dibuja tal cual
            box_h = min(min_inc_h, avail)
            pg.over.append(lambda c, t=box_top, h=box_h: (
                _rect(c, 36.1, t, 575.9, t + h), draw_value(c, "incidence", ix0, t, ix1, t + h)))
            cursor = box_top + box_h
            break
        need = _box_height(len(remaining))
        full_h = max(min_inc_h, need) if first else need
        if full_h <= avail:
            box_h, chunk, remaining = full_h, remaining, []
        else:
            n_fit = max(1, int((avail - 2 * PAD - 1.5) // LEADING))
            chunk, remaining = remaining[:n_fit], remaining[n_fit:]
            box_h = avail
        pg.over.append(lambda c, t=box_top, h=box_h, ls=chunk: (
            _rect(c, 36.1, t, 575.9, t + h), c.setFillColorRGB(*TEXT_COLOR), _draw_lines(c, ls, ix0, t)))
        cursor = box_top + box_h
        if not remaining:
            break
        first = False
        pg, cursor = new_page()
        box_top = place_gap(pg, GAP_INCIDENCE, cursor)

    # --- Estimated delivery date ---------------------------------------------------------
    dx0, _, dx1, _, _, _ = FIELDS["delivery"]
    d_orig_h = DELIVERY[1] - DELIVERY[0]
    d_h = row_height("delivery", dx0, dx1, d_orig_h, cap=120)
    gap_d = DELIVERY[0] - 559.2
    ensure_space(gap_d + d_h)
    dtop = cursor + gap_d
    place_row(pg, "delivery", DELIVERY[0], DELIVERY[1], True, dtop, d_h, label_x1=dx0, val_x0=dx0, val_x1=dx1)
    cursor = dtop + d_h

    # --- RMA Procedure ---------------------------------------------------------------------
    proc_gap = BAND_PROCEDURE[0] - DELIVERY[1]   # distancia original casilla -> título
    proc_h = BAND_PROCEDURE[1] - BAND_PROCEDURE[0]
    if cursor + proc_gap + proc_h <= 716.0:
        pg.bands.append((*BAND_PROCEDURE, cursor + proc_gap - BAND_PROCEDURE[0], False))
    else:
        pg, cursor = new_page()
        sep = cursor + 9.1
        pg.over.append(lambda c, y=sep: _separator(c, y))
        pg.bands.append((*BAND_PROCEDURE, sep + 6.0 - BAND_PROCEDURE[0], False))

    # --- Montaje ---------------------------------------------------------------------------
    total = len(pages)

    def render(layer):
        buf = BytesIO()
        c = rl_canvas.Canvas(buf, pagesize=(PAGE_W, PAGE_H))
        for i, page in enumerate(pages, 1):
            for op in getattr(page, layer):
                c.setFillColorRGB(*TEXT_COLOR)
                op(c)
            if layer == "over" and total > 1:
                c.setFillColorRGB(0.35, 0.35, 0.35)
                c.setFont(PDF_FONT, 7.5)
                c.drawRightString(576.0, PAGE_H - 756.6, f"Page {i} of {total}")
            c.showPage()
        c.save()
        buf.seek(0)
        return PdfReader(buf)

    under, over = render("under"), render("over")
    writer = PdfWriter()
    cache = {}
    for i, page in enumerate(pages):
        out = writer.add_blank_page(PAGE_W, PAGE_H)
        out.merge_page(under.pages[i])
        for top, bottom, dy, images in page.bands:
            k = (top, bottom, images)
            if k not in cache:
                cache[k] = tpl.band(top, bottom, images)
            out.merge_transformed_page(cache[k], Transformation().translate(0, -dy))
        out.merge_page(over.pages[i])
    for out in writer.pages:
        try:
            out.compress_content_streams()
        except Exception:
            pass
    try:
        writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    except Exception:
        pass
    writer.add_metadata(_metadata(data))
    with open(out_path, "wb") as fh:
        writer.write(fh)


def _build_original(data, template_path, out_path):
    """Escribe los datos sobre la plantilla y guarda el PDF resultante."""
    buf = BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(PAGE_W, PAGE_H))
    c.setFillColorRGB(*TEXT_COLOR)
    for key, (x0, top, x1, bottom, kind, _) in FIELDS.items():
        text = (data.get(key) or "").strip()
        if not text:
            continue
        if kind == "line":
            _draw_single_line(c, " ".join(text.split()), x0, top, x1, bottom)
        else:
            _draw_multi_line(c, text, x0, top, x1, bottom)
    c.save()
    buf.seek(0)

    template = PdfReader(template_path)
    overlay = PdfReader(buf)
    writer = PdfWriter()
    page = template.pages[0]
    page.merge_page(overlay.pages[0])
    writer.add_page(page)
    writer.add_metadata(_metadata(data))
    with open(out_path, "wb") as fh:
        writer.write(fh)


def safe_name(text):
    text = re.sub(r'[\\/:*?"<>|\s]+', "_", text.strip())
    return text.strip("._")[:40]


# --------------------------------------------------------------------------
# Interfaz
# --------------------------------------------------------------------------
INK = "#3c3c3c"
LINE = "#a8a8a8"
GREY_FILL = "#f2f2f2"
PAGE_BG = "#ffffff"
DESK_BG = "#d9d9d9"
ACCENT = "#a6192e"


class RMAApp:
    def __init__(self, root):
        self.root = root
        root.title("Generador RMA · Arthur Holm / Albiral")
        try:
            root.iconbitmap(os.path.join(ASSETS_DIR, "rma.ico"))
        except Exception:
            pass
        root.configure(bg=DESK_BG)

        # Escala: puntos PDF -> píxeles de pantalla
        dpi = root.winfo_fpixels("1i")
        self.S = max(1.25, dpi / 72.0 * 1.05)
        S = self.S

        self.template_path = TEMPLATE_PATH
        self.widgets = {}
        self._images = []

        family = self._pick_family()
        self.f_label = tkfont.Font(family=family, size=-int(round(9.6 * S)))
        self.f_bold = tkfont.Font(family=family, size=-int(round(10 * S)), weight="bold")
        self.f_title = tkfont.Font(family=family, size=-int(round(15.5 * S)))
        self.f_sub = tkfont.Font(family=family, size=-int(round(13 * S)))
        self.f_small = tkfont.Font(family=family, size=-int(round(6.6 * S)))
        self.f_small_b = tkfont.Font(family=family, size=-int(round(6.6 * S)), weight="bold")
        self.f_foot = tkfont.Font(family=family, size=-int(round(8.2 * S)))
        self.f_input = tkfont.Font(family=family, size=-int(round(9.6 * S)))

        self._build_toolbar()
        self._build_page()
        self._fill_defaults()

        w = int(PAGE_W * S) + 60
        h = min(int(PAGE_H * S) + 110, root.winfo_screenheight() - 80)
        root.geometry(f"{w}x{h}")
        root.minsize(500, 400)

    # ---------- utilidades ----------
    def _pick_family(self):
        available = set(tkfont.families())
        for fam in ("Segoe UI", "Helvetica Neue", "Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"):
            if fam in available:
                return fam
        return "TkDefaultFont"

    def p(self, v):
        return v * self.S

    # ---------- barra superior ----------
    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg="#ffffff", highlightthickness=0)
        bar.pack(side="top", fill="x")
        tk.Frame(self.root, bg="#c8c8c8", height=1).pack(side="top", fill="x")

        tk.Label(bar, text="Formulario RMA", bg="#ffffff", fg=INK,
                 font=(self.f_bold.actual("family"), 12, "bold")).pack(side="left", padx=14, pady=10)

        btn_cfg = dict(relief="flat", bd=0, padx=16, pady=7, cursor="hand2",
                       font=(self.f_bold.actual("family"), 10, "bold"))
        tk.Button(bar, text="Generar PDF", bg=ACCENT, fg="white", activebackground="#871424",
                  activeforeground="white", command=self.generate, **btn_cfg).pack(side="right", padx=(6, 14), pady=8)
        tk.Button(bar, text="Abrir RAPORTS", bg="#eeeeee", fg=INK, activebackground="#e0e0e0",
                  command=self.open_output, **btn_cfg).pack(side="right", padx=6, pady=8)
        tk.Button(bar, text="Nuevo / Limpiar", bg="#eeeeee", fg=INK, activebackground="#e0e0e0",
                  command=self.clear, **btn_cfg).pack(side="right", padx=6, pady=8)

        self.status = tk.Label(self.root, text="", anchor="w", bg=DESK_BG, fg="#555555",
                               font=(self.f_bold.actual("family"), 9))
        self.status.pack(side="bottom", fill="x", padx=12, pady=(0, 4))

    # ---------- página ----------
    def _build_page(self):
        S = self.S
        outer = tk.Frame(self.root, bg=DESK_BG)
        outer.pack(side="top", fill="both", expand=True)

        self.view = tk.Canvas(outer, bg=DESK_BG, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.view.yview)
        hsb = ttk.Scrollbar(outer, orient="horizontal", command=self.view.xview)
        self.view.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.view.pack(side="left", fill="both", expand=True)

        pw, ph = int(PAGE_W * S), int(PAGE_H * S)
        self.page = tk.Canvas(self.view, width=pw, height=ph, bg=PAGE_BG, highlightthickness=1,
                              highlightbackground="#bdbdbd")
        self.page_win = self.view.create_window(20, 16, window=self.page, anchor="nw")
        self.page_h = PAGE_H
        self.view.bind("<Configure>", self._center_page)

        # rueda del ratón (Windows / macOS / Linux)
        self.root.bind_all("<MouseWheel>", self._on_wheel)
        self.root.bind_all("<Button-4>", lambda e: self.view.yview_scroll(-3, "units"))
        self.root.bind_all("<Button-5>", lambda e: self.view.yview_scroll(3, "units"))

        self._draw_static()
        self._create_inputs()
        self.view.configure(scrollregion=(0, 0, pw + 40, int(self.page_h * S) + 32))

    def _center_page(self, event):
        pw = int(PAGE_W * self.S)
        x = max(20, (event.width - pw) // 2)
        self.view.coords(self.page_win, x, 16)
        self.view.configure(scrollregion=(0, 0, max(event.width, pw + 40), int(self.page_h * self.S) + 32))

    def _on_wheel(self, event):
        # no desplazar la página si el cursor está dentro de un cuadro de texto con scroll propio
        if isinstance(event.widget, tk.Text):
            return
        self.view.yview_scroll(int(-event.delta / 40) if abs(event.delta) >= 40 else -int(event.delta), "units")

    def _rect(self, x0, top, x1, bottom, fill=""):
        p = self.p
        self.page.create_rectangle(p(x0), p(top), p(x1), p(bottom), outline=LINE, width=1, fill=fill)

    def _text(self, x, y, txt, font, fill=INK, anchor="nw", width=None):
        kw = {}
        if width:
            kw["width"] = width
        self.page.create_text(self.p(x), self.p(y), text=txt, font=font, fill=fill, anchor=anchor, **kw)

    def _draw_static(self):
        p, c = self.p, self.page

        # Logos
        for fname, (x0, top, x1, bottom) in (("logo0.png", (36, 52, 135, 88)),
                                             ("logo1.png", (147, 57, 232, 88))):
            path = os.path.join(ASSETS_DIR, fname)
            if os.path.isfile(path):
                img = Image.open(path)
                img = img.resize((int(p(x1 - x0)), int(p(bottom - top))), Image.LANCZOS)
                tkimg = ImageTk.PhotoImage(img)
                self._images.append(tkimg)
                c.create_image(p(x0), p(top), image=tkimg, anchor="nw")

        # Títulos cabecera
        self._text(576, 36.0, "CS-004", self.f_label, anchor="ne")
        self._text(576, 55.5, "Return Material Authorisation (RMA)", self.f_title, fill="#2b2b2b", anchor="ne")
        self._text(576, 76.5, "Customer Support Department", self.f_sub, fill="#2b2b2b", anchor="ne")

        # Separadores horizontales
        for y in SEPARATORS:
            c.create_line(p(36), p(y), p(576), p(y), fill="#8c8c8c", width=1)

        # Títulos de sección
        for title, y in SECTION_TITLES:
            self._text(40.1, y - 0.5, title, self.f_bold)

        # Tablas etiqueta / valor
        for label, key, xl, top, bottom in TABLE_ROWS:
            header = key == "rma_number"
            fill = GREY_FILL if header else ""
            self._rect(xl, top, VAL_X0, bottom, fill=fill)
            self._rect(VAL_X0, top, VAL_X1, bottom, fill=fill)
            font = self.f_bold if header else self.f_label
            if "\n" in label:
                self._text(40.1, top + 3.0, label, font)
            else:
                self._text(40.1, (top + bottom) / 2, label, font, anchor="w")

        # Symptoms
        self._rect(311.2, 378.2, 388.4, 424.7)
        self._rect(388.4, 378.2, 573.1, 424.7)
        self._text(315.2, 381.5, "Symptoms", self.f_label)

        # Incidence report
        self._rect(36.1, 458.6, 575.9, 559.2)

        # Estimated delivery date
        self._rect(36.1, 569.9, 144.6, 585.4, fill=GREY_FILL)
        self._rect(144.6, 569.9, 298.1, 585.4, fill=GREY_FILL)
        self._text(40.1, 577.6, "Estimated delivery date", self.f_label, anchor="w")

        # RMA Procedure
        self._text(36.0, 598.5, "RMA Procedure", self.f_bold)
        y = 615.5
        for num, txt in PROCEDURE:
            indent = 72.8 if num == "›" else 54.0
            numx = 54.8 if num == "›" else 36.0
            self._text(numx, y, num, self.f_small)
            item = c.create_text(p(indent), p(y), text=txt, font=self.f_small, fill=INK, anchor="nw",
                                 width=p(576 - indent))
            bbox = c.bbox(item)
            y += (bbox[3] - bbox[1]) / self.S + 1.2

        # Separador y pie (se desplazan si el texto anterior ocupa más de lo previsto)
        sep_y = max(717.1, y + 4.0)
        c.create_line(p(36), p(sep_y), p(576), p(sep_y), fill="#8c8c8c", width=1)
        fy = sep_y + 8.0
        for line in FOOTER:
            item = c.create_text(p(36.0), p(fy), text=line, font=self.f_foot, fill="#555555",
                                 anchor="nw", width=p(540))
            bbox = c.bbox(item)
            fy += (bbox[3] - bbox[1]) / self.S + 1.5
        self.page_h = max(PAGE_H, fy + 20)
        c.configure(height=int(p(self.page_h)))

    def _create_inputs(self):
        p = self.p
        common = dict(font=self.f_input, relief="flat", bd=0, highlightthickness=1,
                      highlightbackground=PAGE_BG, highlightcolor=ACCENT, fg="#111111",
                      insertbackground="#111111")
        order = ["rma_number", "date", "contact", "company_name", "address", "city", "country",
                 "postcode", "telephone", "email", "model", "serial", "purchase", "symptoms",
                 "incidence", "delivery"]
        for key in order:
            x0, top, x1, bottom, kind, _ = FIELDS[key]
            bg = GREY_FILL if key in ("rma_number", "delivery") else PAGE_BG
            inset = 1.5
            X, Y = p(x0) + inset + 1, p(top) + inset + 1
            W, H = p(x1 - x0) - 2 * inset - 1, p(bottom - top) - 2 * inset - 1
            if kind == "line":
                w = tk.Entry(self.page, bg=bg, **{**common, "highlightbackground": bg})
            else:
                w = tk.Text(self.page, bg=bg, wrap="word", padx=int(p(2)), pady=int(p(1.5)),
                            undo=True, **{**common, "highlightbackground": bg})
                # Tab salta al siguiente campo en lugar de insertar tabulador
                w.bind("<Tab>", lambda e: (e.widget.tk_focusNext().focus_set(), "break")[1])
                w.bind("<Shift-Tab>", lambda e: (e.widget.tk_focusPrev().focus_set(), "break")[1])
            self.page.create_window(X, Y, window=w, anchor="nw", width=W, height=H)
            self.widgets[key] = w
        self.widgets["rma_number"].focus_set()

        # placeholders de ayuda para fechas
        for key in ("date", "purchase", "delivery"):
            self._attach_hint(self.widgets[key], "dd/mm/aaaa")

    def _attach_hint(self, entry, hint):
        def show(_=None):
            if not entry.get():
                entry.insert(0, hint)
                entry.config(fg="#9a9a9a")
                entry._hint = True

        def hide(_=None):
            if getattr(entry, "_hint", False):
                entry.delete(0, "end")
                entry.config(fg="#111111")
                entry._hint = False

        entry._hint = False
        entry._show_hint = show
        entry.bind("<FocusIn>", hide)
        entry.bind("<FocusOut>", show)
        show()

    # ---------- datos ----------
    def _get(self, key):
        w = self.widgets[key]
        if isinstance(w, tk.Text):
            return w.get("1.0", "end-1c").strip()
        if getattr(w, "_hint", False):
            return ""
        return w.get().strip()

    def collect(self):
        return {k: self._get(k) for k in FIELDS}

    def _fill_defaults(self):
        e = self.widgets["date"]
        if getattr(e, "_hint", False):
            e.delete(0, "end")
            e.config(fg="#111111")
            e._hint = False
        e.insert(0, datetime.now().strftime("%d/%m/%Y"))

    def clear(self):
        if not messagebox.askyesno("Nuevo formulario", "¿Borrar todos los campos para empezar un RMA nuevo?"):
            return
        for key, w in self.widgets.items():
            if isinstance(w, tk.Text):
                w.delete("1.0", "end")
            else:
                w.delete(0, "end")
                w.config(fg="#111111")
                w._hint = False
                if hasattr(w, "_show_hint"):
                    w._show_hint()
        self._fill_defaults()
        self.widgets["rma_number"].focus_set()
        self.status.config(text="Formulario vacío.")

    # ---------- acciones ----------
    def _ensure_template(self):
        if os.path.isfile(self.template_path):
            return True
        messagebox.showwarning("Plantilla no encontrada",
                               f"No se encuentra la plantilla:\n{self.template_path}\n\nSelecciónala a continuación.")
        path = filedialog.askopenfilename(title="Selecciona la plantilla RMA",
                                          filetypes=[("PDF", "*.pdf")], initialdir=BASE_DIR)
        if path:
            self.template_path = path
            return True
        return False

    def generate(self):
        data = self.collect()
        if not any(data.values()):
            messagebox.showinfo("Formulario vacío", "Rellena al menos un campo antes de generar el PDF.")
            return

        empty = [lbl.replace("\n", " ") for lbl, key, *_ in TABLE_ROWS if not data[key]]
        if not data["symptoms"]:
            empty.append("Symptoms")
        if not data["incidence"]:
            empty.append("Incidence report")
        if not data["delivery"]:
            empty.append("Estimated delivery date")
        if empty:
            msg = "Estos campos están vacíos:\n\n• " + "\n• ".join(empty) + "\n\n¿Generar el PDF igualmente?"
            if not messagebox.askyesno("Campos vacíos", msg):
                return

        if not self._ensure_template():
            return

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        parts = ["RMA"]
        if data["rma_number"]:
            parts.append(safe_name(data["rma_number"]))
        if data["company_name"]:
            parts.append(safe_name(data["company_name"]))
        if data["serial"]:
            parts.append("SN-" + safe_name(data["serial"]))
        parts.append(datetime.now().strftime("%Y%m%d_%H%M%S"))
        out_path = os.path.join(OUTPUT_DIR, "_".join(p for p in parts if p) + ".pdf")

        try:
            build_pdf(data, self.template_path, out_path)
        except PermissionError:
            messagebox.showerror("Error", f"No se puede escribir en:\n{out_path}\n\n¿Está abierto en otro programa?")
            return
        except Exception as exc:
            messagebox.showerror("Error al generar el PDF", str(exc))
            return

        self.status.config(text=f"PDF guardado: {out_path}")
        if messagebox.askyesno("PDF generado", f"PDF guardado en:\n\n{out_path}\n\n¿Quieres abrirlo ahora?"):
            self._open(out_path)

    def open_output(self):
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        self._open(OUTPUT_DIR)

    @staticmethod
    def _open(path):
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showerror("No se pudo abrir", str(exc))


def main():
    if sys.platform.startswith("win"):
        try:  # texto nítido en pantallas con escalado
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    _register_font()
    root = tk.Tk()
    RMAApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
