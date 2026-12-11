# -*- coding: utf-8 -*-
"""
etiquetas_ns.py — Impresión de etiquetas de número de serie (Albiral / AH)
==========================================================================
1. El usuario escribe el nº de OF (p. ej. 2026/1/359 o solo 359).
2. El programa busca la OF en Kais (PrOrdFab) y sus números de serie
   (matrículas, tabla Matric). SOLO LECTURA: nunca escribe en Kais.
3. El usuario elige logo (AH / Albiral), descripción, tensión, potencia y
   nº de copias, y se imprimen en una Zebra (ZPL), etiqueta 60 x 40 mm.
   Las copias de cada nº de serie salen seguidas: SN1, SN1, SN2, SN2…
4. QR de cada etiqueta:  (93)<referencia>(92)<nº serie>(91)<descripción>

Uso:  python etiquetas_ns.py
"""
import configparser
import json
import math
import os
import re
import socket
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

if getattr(sys, "frozen", False):          # ejecutable .exe (PyInstaller)
    CARPETA = os.path.dirname(os.path.abspath(sys.executable))
else:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_CONFIG = os.path.join(CARPETA, "config.ini")
RUTA_PREFS = os.path.join(CARPETA, "preferencias.json")

try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
except ImportError:
    Image = None

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    import win32print  # pywin32 (solo Windows)
except ImportError:
    win32print = None


# ----------------------------------------------------------------------------
# Configuración
# ----------------------------------------------------------------------------
def leer_config():
    cfg = configparser.ConfigParser()
    if os.path.exists(RUTA_CONFIG):
        cfg.read(RUTA_CONFIG, encoding="utf-8")
    for s in ("conexion", "etiqueta", "kais", "impresora"):
        if s not in cfg:
            cfg[s] = {}
    return cfg


def leer_prefs():
    try:
        with open(RUTA_PREFS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def guardar_prefs(p):
    try:
        with open(RUTA_PREFS, "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# Kais (SQL Server) — solo lectura
# ----------------------------------------------------------------------------
def conectar_kais(cfg):
    try:
        import pyodbc
    except ImportError:
        raise RuntimeError("Falta la librería 'pyodbc'. Ejecuta Instalar_dependencias.bat")
    c = cfg["conexion"]
    servidor = c.get("servidor", "").strip()
    if not servidor:
        raise RuntimeError("Falta 'servidor' en config.ini [conexion].")
    driver = c.get("driver", "").strip()
    if not driver:
        disp = [d for d in pyodbc.drivers() if "SQL Server" in d]
        for p in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server",
                  "SQL Server Native Client 11.0", "SQL Server"):
            if p in disp:
                driver = p
                break
        else:
            driver = disp[0] if disp else ""
    if not driver:
        raise RuntimeError("No hay ningún driver ODBC de SQL Server instalado.")
    partes = [f"DRIVER={{{driver}}}", f"SERVER={servidor}"]
    if c.get("base_datos", "").strip():
        partes.append(f"DATABASE={c.get('base_datos').strip()}")
    if c.get("autenticacion", "windows").strip().lower() == "sql":
        partes += [f"UID={c.get('usuario', '').strip()}", f"PWD={c.get('contrasena', '').strip()}"]
    else:
        partes.append("Trusted_Connection=yes")
    if driver.lower().startswith("odbc driver"):
        partes += ["Encrypt=no", "TrustServerCertificate=yes"]
    try:
        return pyodbc.connect(";".join(partes) + ";", timeout=10, readonly=True)
    except Exception as e:
        raise RuntimeError(f"No se puede conectar a Kais ({servidor}):\n{e}")


def _s(v):
    return "" if v is None else str(v).strip()


def _num(v):
    m = re.search(r"(\d+)", _s(v))
    return int(m.group(1)) if m else None


def parse_entrada_of(texto):
    """'2026/1/359' -> (2026,'1',359) · '1/359' -> (None,'1',359) · '359' -> (None,None,359)"""
    partes = [p for p in re.split(r"[\/\-\s.]+", texto.strip()) if p]
    if not partes or not partes[-1].isdigit():
        return None
    num = int(partes[-1])
    eje = serie = None
    if len(partes) == 3:
        eje, serie = partes[0], partes[1]
    elif len(partes) == 2:
        if len(partes[0]) == 4:
            eje = partes[0]
        else:
            serie = partes[0]
    return eje, serie, num


def buscar_ofs(cnx, texto):
    """Devuelve la lista de OF de PrOrdFab que encajan con lo escrito."""
    p = parse_entrada_of(texto)
    if not p:
        raise RuntimeError("Formato de OF no válido. Ejemplos: 2026/1/359  ·  359")
    eje, serie, num = p
    sql = ("SELECT eje_ejercicio, Ofs_Codigo, Ofa_Codigo, art_codi, Ofa_DescrArtic, "
           "Ofa_DescrEstado, Ofa_CantPrevista FROM PrOrdFab "
           "WHERE LTRIM(RTRIM(Ofa_Codigo)) LIKE ?")
    params = ["%" + str(num)]
    if eje:
        sql += " AND LTRIM(RTRIM(eje_ejercicio)) = ?"
        params.append(str(eje))
    if serie:
        sql += " AND LTRIM(RTRIM(Ofs_Codigo)) = ?"
        params.append(str(serie))
    sql += " ORDER BY eje_ejercicio DESC, Ofs_Codigo"
    rows = cnx.cursor().execute(sql, params).fetchall()
    res = []
    for r in rows:
        if _num(r[2]) != num:
            continue
        res.append({
            "eje": _s(r[0]), "serie": _s(r[1]), "num": _s(r[2]),
            "codigo": f"{_s(r[0])}/{_s(r[1])}/{_num(r[2])}",
            "referencia": _s(r[3]), "descripcion": _s(r[4]),
            "estado": _s(r[5]), "cantidad": r[6],
        })
    return res


def buscar_series(cnx, of, origen_cfg=""):
    """Matrículas (nº de serie) de una OF.  Enlace: Matric.eje_ejercicioentrada +
    mtc_serieentrada + nº de OF dentro de mtc_documentoentrada / mtc_docinternentrada.
    Devuelve (lista_series, aviso)."""
    num = _num(of["num"])
    patron = f"%{num}%"
    base = ("SELECT mtc_matricula, mtc_documentoentrada, mtc_docinternentrada, mtc_origen, art_codi "
            "FROM Matric WHERE LTRIM(RTRIM(eje_ejercicioentrada)) = ? "
            "AND (mtc_documentoentrada LIKE ? OR mtc_docinternentrada LIKE ?)")
    cur = cnx.cursor()
    aviso = ""

    def consulta(con_serie):
        sql, prm = base, [of["eje"], patron, patron]
        if con_serie:
            sql += " AND LTRIM(RTRIM(mtc_serieentrada)) = ?"
            prm.append(of["serie"])
        if origen_cfg:
            sql += " AND LTRIM(RTRIM(mtc_origen)) = ?"
            prm.append(origen_cfg)
        out = []
        for mat, docent, docint, origen, art in cur.execute(sql, prm).fetchall():
            n = _num(docent)
            if n is None:
                n = _num(docint)
            if n == num:
                out.append({"sn": _s(mat), "art": _s(art), "origen": _s(origen)})
        return out

    filas = consulta(True)
    if not filas:
        filas = consulta(False)
        if filas:
            aviso = "Encontrados sin coincidir la serie de la OF; revisa que sean correctos."
    # Si hay matrículas del mismo artículo de la OF, nos quedamos con esas
    # (descarta coincidencias de otros documentos con el mismo número).
    del_art = [f for f in filas if f["art"] == of["referencia"]]
    if del_art:
        filas = del_art
    elif filas:
        aviso = ("Ojo: las matrículas encontradas no son del artículo de la OF "
                 f"({of['referencia']}). Revísalas antes de imprimir.")
    vistos, series = set(), []
    for f in filas:
        if f["sn"] not in vistos:
            vistos.add(f["sn"])
            series.append(f["sn"])
    series.sort(key=lambda s: (0, int(s)) if s.isdigit() else (1, s))
    return series, aviso


# ----------------------------------------------------------------------------
# Diseño de la etiqueta (copia del formato actual de AH, 60 x 40 mm)
# La etiqueta se dibuja entera como imagen (Pillow) y se envía a la Zebra como
# un gráfico ZPL: así la vista previa y lo impreso son idénticos.
# Todas las medidas en mm, origen arriba a la izquierda de la etiqueta.
# ----------------------------------------------------------------------------
DIRECCION_DEFECTO = ["ALBIRAL DISPLAY SOLUTIONS", "FATIMA 25, ST. HIPOLIT DE VOLTREGA",
                     "08512 BARCELONA", "WWW.ARTHURHOLM.COM", "MADE IN SPAIN"]

LAYOUT = {
    "logo":   (14.5, 0.3, 31.0, 10.7),      # x, y, ancho, alto (centrado en la caja)
    "lbl_x": 2.1, "val_x": 14.0,            # columna de etiquetas y de valores
    "lin_y": [13.0, 16.6, 20.2],            # MODEL / S/N / POWER (parte alta de las mayúsculas)
    "cap_h": 2.2,                           # altura de mayúscula de esas líneas
    "ce":    (34.2, 16.1, 4.8),             # x, y, alto del marcado CE
    "raee":  (48.2, 9.2, 9.1, 8.4),         # contenedor tachado: x, y, ancho, alto
    "barra": (48.9, 20.6, 8.1, 1.9),        # barra negra bajo el contenedor
    "qr":    (2.4, 24.2, 15.3),             # x, y, lado máximo
    "dir_x": 20.1, "dir_y": 24.5, "dir_paso": 3.13, "dir_cap": 1.45, "dir_ancho": 37.6,
}


def texto_qr(ref, sn, desc):
    return f"(93){ref}(92){sn}(91){desc}"


_cache_fuentes = {}


def buscar_fuente(nombres):
    """Busca un fichero de fuente en la carpeta del programa y en las de Windows."""
    dirs = [CARPETA, os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")]
    for n in nombres:
        if not n:
            continue
        if os.path.isabs(n) and os.path.exists(n):
            return n
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
        try:                                   # nombres que Pillow encuentra solo (Linux)
            ImageFont.truetype(n, 10)
            return n
        except Exception:
            pass
    return None


def fuente(px, negrita=False, cfg=None):
    e = cfg["etiqueta"] if cfg is not None else {}
    if negrita:
        nombres = [e.get("fuente_negrita", "") if e else "", "GOTHICB.TTF", "URWGothic-Demi.otf",
                   "arialbd.ttf", "DejaVuSans-Bold.ttf"]
    else:
        nombres = [e.get("fuente", "") if e else "", "GOTHIC.TTF", "URWGothic-Book.otf",
                   "arial.ttf", "DejaVuSans.ttf"]
    clave = (tuple(nombres), px)
    if clave not in _cache_fuentes:
        ruta = buscar_fuente(nombres)
        _cache_fuentes[clave] = ImageFont.truetype(ruta, px) if ruta else ImageFont.load_default()
    return _cache_fuentes[clave]


def fuente_por_mayuscula(cap_px, negrita=False, cfg=None):
    """Fuente cuya altura de mayúscula ('H') mide cap_px píxeles."""
    px = max(6, int(cap_px / 0.72))
    for _ in range(6):
        f = fuente(px, negrita, cfg)
        try:
            b = f.getbbox("H")
            alto = b[3] - b[1]
        except Exception:
            return f
        if alto <= 0 or abs(alto - cap_px) < 1:
            break
        px = max(6, int(round(px * cap_px / alto)))
    return fuente(px, negrita, cfg)


def texto(dr, x, y_cap, s, f):
    """Escribe s con la parte alta de las mayúsculas en y_cap."""
    top = f.getbbox("H")[1]
    dr.text((x, y_cap - top), s, fill=0, font=f)
    return x + dr.textlength(s, font=f)


UMBRAL_LOGO = 200      # gris por debajo del cual un punto de un logo se imprime negro


def cargar_logo(path, w, h):
    if not path or not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
    img = Image.alpha_composite(fondo, img).convert("L")
    bbox = img.point(lambda p: 255 if p < UMBRAL_LOGO else 0).getbbox()   # recorta el blanco
    if bbox:
        img = img.crop(bbox)
    esc = min(w / img.width, h / img.height)
    img = img.resize((max(1, int(img.width * esc)), max(1, int(img.height * esc))), Image.LANCZOS)
    return img.point(lambda p: 0 if p < UMBRAL_LOGO else 255)


def dibujar_ce(img, dr, x, y, alto, k):
    """Marcado CE (dos semicírculos con la proporción del modelo oficial)."""
    H = alto * k
    R = H / 2
    t = max(2, H * 0.125)                         # grosor del trazo
    def letra(cx, corte, barra):
        cy = y * k + R
        caja = [cx - R, cy - R, cx + R, cy + R]
        capa = Image.new("L", img.size, 0)
        dc = ImageDraw.Draw(capa)
        dc.ellipse(caja, fill=255)
        dc.ellipse([cx - R + t, cy - R + t, cx + R - t, cy + R - t], fill=0)
        dc.rectangle([cx + corte * R, cy - R - 2, cx + R + 2, cy + R + 2], fill=0)
        if barra:
            dc.rectangle([cx - R + t, cy - t / 2, cx + corte * R - t * 0.6, cy + t / 2], fill=255)
        dr.bitmap((0, 0), capa.point(lambda p: 255 if p > 127 else 0).convert("1"), fill=0)
    cx_c = x * k + R
    letra(cx_c, 0.5, False)
    cx_e = cx_c + 0.5 * R + 0.1 * H + R           # hueco de 0,1·H entre letras
    letra(cx_e, 0.2, True)


def dibujar_raee(dr, x, y, w, h, k):
    """Contenedor con ruedas tachado (RAEE / WEEE)."""
    X = lambda f: (x + f * w) * k
    Y = lambda f: (y + f * h) * k
    lw = max(2, int(round(0.25 * k)))
    dr.line([X(0), Y(0), X(1), Y(1)], fill=0, width=lw)        # aspa
    dr.line([X(1), Y(0), X(0), Y(1)], fill=0, width=lw)
    dr.rectangle([X(0.43), Y(0.10), X(0.60), Y(0.18)], outline=0, width=lw)   # asa tapa
    dr.rectangle([X(0.27), Y(0.18), X(0.76), Y(0.27)], outline=0, width=lw)   # tapa
    dr.polygon([X(0.30), Y(0.27), X(0.73), Y(0.27), X(0.68), Y(0.86), X(0.35), Y(0.86)],
               outline=0, width=lw)                                           # cuerpo
    dr.line([X(0.76), Y(0.22), X(0.84), Y(0.22), X(0.80), Y(0.86)], fill=0, width=lw)  # tirador
    r = 0.065 * w * k
    cx, cy = X(0.76), Y(0.88)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=0, width=lw)         # rueda


def dibujar_simbolo(img, path, x, y, w, h, k):
    """Si existe un PNG del símbolo en la carpeta, se usa en lugar del dibujado."""
    if not path or not os.path.exists(path):
        return False
    s = cargar_logo(path, w * k, h * k)
    img.paste(s, (int(x * k + (w * k - s.width) / 2), int(y * k + (h * k - s.height) / 2)))
    return True


def dibujar_qr(img, data, x, y, lado, k):
    if qrcode is None:
        raise RuntimeError("Falta la librería 'qrcode'. Ejecuta Instalar_dependencias.bat")
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=0, box_size=1)
    q.add_data(data.encode("utf-8"))
    q.make(fit=True)
    n = q.modules_count
    mod = max(1, int(lado * k // n))                         # módulo entero de puntos
    qi = q.make_image(fill_color="black", back_color="white").convert("L")
    qi = qi.resize((n * mod, n * mod), Image.NEAREST)
    img.paste(qi, (int(round(x * k)), int(round(y * k))))


def dibujar_etiqueta(d, dpi=203, ancho_mm=60.0, alto_mm=40.0, cfg=None):
    """Devuelve la etiqueta como imagen 'L' (0 = negro) a la resolución de la impresora."""
    if Image is None:
        raise RuntimeError("Falta 'Pillow'. Ejecuta Instalar_dependencias.bat")
    L = LAYOUT
    k = dpi / 25.4
    img = Image.new("L", (int(round(ancho_mm * k)), int(round(alto_mm * k))), 255)
    dr = ImageDraw.Draw(img)
    dr.fontmode = "1"                                         # texto sin antialias (térmica)

    # Logo
    lx, ly, lw, lh = L["logo"]
    logo = cargar_logo(d.get("logo_path"), lw * k, lh * k)
    if logo:
        img.paste(logo, (int(lx * k + (lw * k - logo.width) / 2), int(ly * k + (lh * k - logo.height) / 2)))

    # MODEL / S/N / POWER
    f = fuente_por_mayuscula(L["cap_h"] * k, False, cfg)
    vx = L["val_x"] * k
    filas = [("MODEL:", d.get("descripcion", "")), ("S/N:", d.get("sn", "")), ("POWER:", None)]
    for (lbl, val), yy in zip(filas, L["lin_y"]):
        texto(dr, L["lbl_x"] * k, yy * k, lbl, f)
        if val is not None:
            texto(dr, vx, yy * k, val, f)
    # POWER: <tensión> <símbolo DC/AC> <potencia>
    yy = L["lin_y"][2] * k
    cap = L["cap_h"] * k
    x = vx
    if d.get("tension"):
        x = texto(dr, x, yy, d["tension"], f) + 0.8 * k
        w = 3.4                                               # símbolo DC (⎓)
        if not dibujar_simbolo(img, os.path.join(CARPETA, "Logo DC.png"), x / k, yy / k + 0.35, w, 1.5, k):
            lw_ = max(2, int(round(0.22 * k)))
            dr.line([x, yy + cap * 0.35, x + w * k, yy + cap * 0.35], fill=0, width=lw_)
            seg = w * k / 5
            for i in (0, 2, 4):
                dr.line([x + i * seg, yy + cap * 0.75, x + (i + 1) * seg - 1, yy + cap * 0.75], fill=0, width=lw_)
        x += (w + 0.8) * k
    if d.get("potencia"):
        texto(dr, x, yy, d["potencia"], f)

    # CE y contenedor tachado: imágenes de la carpeta (si faltan, se dibujan)
    cx, cy, ch = L["ce"]
    if not dibujar_simbolo(img, os.path.join(CARPETA, "logo_comunitat_europea.png"), cx, cy, ch * 1.5, ch, k):
        dibujar_ce(img, dr, cx, cy, ch, k)
    rx, ry, rw, rh = L["raee"]
    if not dibujar_simbolo(img, os.path.join(CARPETA, "logo_paperera.png"), rx, ry, rw, rh, k):
        dibujar_raee(dr, rx, ry, rw, rh, k)
    bx, by, bw, bh = L["barra"]
    dr.rectangle([bx * k, by * k, (bx + bw) * k, (by + bh) * k], fill=0)

    # QR
    qx, qy, ql = L["qr"]
    dibujar_qr(img, texto_qr(d.get("referencia", ""), d.get("sn", ""), d.get("descripcion", "")),
               qx, qy, ql, k)

    # Dirección (se ajusta el tamaño para que la línea más larga quepa)
    lineas = d.get("direccion") or DIRECCION_DEFECTO
    fd = fuente_por_mayuscula(L["dir_cap"] * k, True, cfg)
    larga = max(lineas, key=lambda s: dr.textlength(s, font=fd))
    if dr.textlength(larga, font=fd) > L["dir_ancho"] * k:
        fd = fuente_por_mayuscula(L["dir_cap"] * k * L["dir_ancho"] * k / dr.textlength(larga, font=fd), True, cfg)
    for i, s in enumerate(lineas):
        texto(dr, L["dir_x"] * k, (L["dir_y"] + i * L["dir_paso"]) * k, s, fd)

    return img.point(lambda p: 0 if p < 128 else 255)


def render_preview(d, dpi=203, ancho_mm=60.0, alto_mm=40.0, escala=1, cfg=None):
    img = dibujar_etiqueta(d, dpi, ancho_mm, alto_mm, cfg)
    if escala != 1:
        img = img.resize((img.width * escala, img.height * escala), Image.NEAREST)
    return img


# ----------------------------------------------------------------------------
# ZPL
# ----------------------------------------------------------------------------
def imagen_a_gfa(img):
    """Imagen 'L' -> comando ^GFA (1 = punto negro)."""
    bw = img.point(lambda p: 255 if p < 128 else 0).convert("1")
    bpr = math.ceil(bw.width / 8)
    datos = bw.tobytes()
    total = bpr * bw.height
    return f"^GFA,{total},{total},{bpr},{datos.hex().upper()}"


def zpl_etiqueta(d, copias=1, dpi=203, ancho_mm=60.0, alto_mm=40.0, cfg=None):
    img = dibujar_etiqueta(d, dpi, ancho_mm, alto_mm, cfg)
    # Ajuste fino de posición al imprimir (config.ini [etiqueta]):
    # desplazamiento_vertical_mm > 0 baja el contenido; desplazamiento_horizontal_mm > 0 lo mueve a la derecha
    dx = dy = 0.0
    if cfg is not None:
        try:
            dy = float(cfg["etiqueta"].get("desplazamiento_vertical_mm", "0").replace(",", "."))
            dx = float(cfg["etiqueta"].get("desplazamiento_horizontal_mm", "0").replace(",", "."))
        except ValueError:
            pass
    if dx or dy:
        k = dpi / 25.4
        movida = Image.new("L", img.size, 255)
        movida.paste(img, (int(round(dx * k)), int(round(dy * k))))
        img = movida
    return "\n".join(["^XA", f"^PW{img.width}", f"^LL{img.height}", "^LH0,0",
                      f"^FO0,0{imagen_a_gfa(img)}^FS", f"^PQ{max(1, int(copias))},0,1,N", "^XZ"])


def zpl_trabajo(series, comun, copias, dpi, ancho_mm, alto_mm, cfg=None):
    """Un formato por nº de serie, cada uno con ^PQ copias -> copias consecutivas."""
    return "\n".join(zpl_etiqueta(dict(comun, sn=sn), copias, dpi, ancho_mm, alto_mm, cfg)
                     for sn in series) + "\n"

# ----------------------------------------------------------------------------
# Envío a impresora
# ----------------------------------------------------------------------------
def impresoras_windows():
    if win32print is None:
        return []
    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    return [p[2] for p in win32print.EnumPrinters(flags)]


def dpi_impresora(nombre):
    """Lee la resolución del nombre del driver, p. ej. 'Zebra ZD230 (203 dpi) - ZPL' -> 203."""
    if win32print is None or not nombre or nombre.startswith("IP "):
        return None
    try:
        h = win32print.OpenPrinter(nombre)
        try:
            drv = win32print.GetPrinter(h, 2).get("pDriverName", "")
        finally:
            win32print.ClosePrinter(h)
        m = re.search(r"(\d{3})\s*dpi", drv, re.I)
        return int(m.group(1)) if m else None
    except Exception:
        return None


ZPL_PRUEBA = ("^XA^CI28^LH0,0^FO20,20^A0N,40,40^FDPRUEBA ZPL^FS"
              "^FO20,80^A0N,25,25^FDEtiquetas NS - OK^FS^FO20,120^BQN,2,4^FDMA,PRUEBA^FS^XZ\n")


def enviar_raw(nombre, datos):
    if win32print is None:
        raise RuntimeError("Falta 'pywin32'. Ejecuta Instalar_dependencias.bat")
    h = win32print.OpenPrinter(nombre)
    try:
        # Los drivers de tipo v4 ignoran los trabajos "RAW": hay que usar "XPS_PASS".
        tipo = "RAW"
        try:
            if win32print.GetPrinterDriver(h, None, 2).get("Version") == 4:
                tipo = "XPS_PASS"
        except Exception:
            pass
        win32print.StartDocPrinter(h, 1, ("Etiquetas NS", None, tipo))
        try:
            win32print.StartPagePrinter(h)
            win32print.WritePrinter(h, datos)
            win32print.EndPagePrinter(h)
        finally:
            win32print.EndDocPrinter(h)
    finally:
        win32print.ClosePrinter(h)


def enviar_ip(ip, puerto, datos):
    with socket.create_connection((ip, int(puerto or 9100)), timeout=10) as s:
        s.sendall(datos)


# ----------------------------------------------------------------------------
# Interfaz
# ----------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Etiquetas de nº de serie")
        self.resizable(False, False)
        self.cfg = leer_config()
        self.prefs = leer_prefs()
        self.of = None
        self.cnx = None
        e = self.cfg["etiqueta"]
        self.ancho = e.getfloat("ancho_mm", 60.0)
        self.alto = e.getfloat("alto_mm", 40.0)

        pad = {"padx": 6, "pady": 3}
        frm = ttk.Frame(self, padding=10)
        frm.grid(sticky="nsew")

        # --- OF
        ttk.Label(frm, text="Nº de OF:").grid(row=0, column=0, sticky="w", **pad)
        self.v_of = tk.StringVar()
        ent = ttk.Entry(frm, textvariable=self.v_of, width=18, font=("Segoe UI", 11))
        ent.grid(row=0, column=1, sticky="w", **pad)
        ent.bind("<Return>", lambda _e: self.buscar())
        ent.focus_set()
        ttk.Button(frm, text="Buscar", command=self.buscar).grid(row=0, column=2, sticky="w", **pad)
        self.v_info = tk.StringVar(value="Escribe la OF (2026/1/359 o 359) y pulsa Buscar.")
        ttk.Label(frm, textvariable=self.v_info, foreground="#555").grid(
            row=1, column=0, columnspan=4, sticky="w", **pad)

        # --- Logo
        ttk.Label(frm, text="Logo:").grid(row=2, column=0, sticky="w", **pad)
        self.v_logo = tk.StringVar(value=self.prefs.get("logo", "AH"))
        fl = ttk.Frame(frm)
        fl.grid(row=2, column=1, columnspan=3, sticky="w")
        ttk.Radiobutton(fl, text="AH", value="AH", variable=self.v_logo).pack(side="left", padx=6)
        ttk.Radiobutton(fl, text="Albiral", value="Albiral", variable=self.v_logo).pack(side="left", padx=6)

        # --- Campos
        self.v_ref = tk.StringVar()
        self.v_desc = tk.StringVar()
        self.v_ten = tk.StringVar()
        self.v_pot = tk.StringVar()
        self.v_cop = tk.StringVar(value="1")
        filas = [("Referencia:", self.v_ref, 22), ("Descripción:", self.v_desc, 44),
                 ("Tensión:", self.v_ten, 22), ("Potencia:", self.v_pot, 22)]
        for i, (lbl, var, w) in enumerate(filas, start=3):
            ttk.Label(frm, text=lbl).grid(row=i, column=0, sticky="w", **pad)
            ttk.Entry(frm, textvariable=var, width=w).grid(row=i, column=1, columnspan=3, sticky="w", **pad)
        ttk.Label(frm, text="Copias por etiqueta:").grid(row=7, column=0, sticky="w", **pad)
        ttk.Spinbox(frm, from_=1, to=50, textvariable=self.v_cop, width=5).grid(
            row=7, column=1, sticky="w", **pad)

        # --- Series
        ttk.Label(frm, text="Nº de serie:").grid(row=8, column=0, sticky="nw", **pad)
        fs = ttk.Frame(frm)
        fs.grid(row=8, column=1, columnspan=3, sticky="w", **pad)
        self.lb = tk.Listbox(fs, selectmode="extended", height=10, width=24, exportselection=False)
        sb = ttk.Scrollbar(fs, orient="vertical", command=self.lb.yview)
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.grid(row=0, column=0, rowspan=4)
        sb.grid(row=0, column=1, rowspan=4, sticky="ns")
        ttk.Button(fs, text="Todos", command=lambda: self.lb.select_set(0, "end")).grid(row=0, column=2, padx=6, sticky="w")
        ttk.Button(fs, text="Ninguno", command=lambda: self.lb.select_clear(0, "end")).grid(row=1, column=2, padx=6, sticky="w")
        self.v_cnt = tk.StringVar()
        ttk.Label(fs, textvariable=self.v_cnt, foreground="#555").grid(row=2, column=2, padx=6, sticky="w")
        self.lb.bind("<<ListboxSelect>>", lambda _e: self.contar())

        # --- Impresora
        ttk.Label(frm, text="Impresora:").grid(row=9, column=0, sticky="w", **pad)
        imp = self.cfg["impresora"]
        self.ip = imp.get("ip", "").strip()
        if self.ip:
            lista = [f"IP {self.ip}"]
        else:
            lista = impresoras_windows()
        self.v_imp = tk.StringVar()
        cb = ttk.Combobox(frm, textvariable=self.v_imp, values=lista, width=40, state="readonly")
        cb.grid(row=9, column=1, columnspan=3, sticky="w", **pad)
        pref = self.prefs.get("impresora") or imp.get("nombre", "").strip()
        if pref in lista:
            self.v_imp.set(pref)
        else:
            zebras = [p for p in lista if "zebra" in p.lower() or "zdesigner" in p.lower()]
            self.v_imp.set(zebras[0] if zebras else (lista[0] if lista else ""))
        ttk.Label(frm, text="Resolución:").grid(row=10, column=0, sticky="w", **pad)
        self.v_dpi = tk.StringVar(value=str(self.prefs.get("dpi") or e.get("dpi", "203")))
        ttk.Combobox(frm, textvariable=self.v_dpi, values=["203", "300", "600"], width=6,
                     state="readonly").grid(row=10, column=1, sticky="w", **pad)
        ttk.Button(frm, text="Prueba de impresora", command=self.prueba).grid(
            row=10, column=2, columnspan=2, sticky="w", **pad)
        # La resolución se toma del driver de la impresora (evita elegirla mal)
        cb.bind("<<ComboboxSelected>>", lambda _e: self.ajustar_dpi())
        self.ajustar_dpi()

        # --- Botones
        fb = ttk.Frame(frm)
        fb.grid(row=11, column=0, columnspan=4, sticky="e", pady=(10, 0))
        ttk.Button(fb, text="Vista previa", command=self.preview).pack(side="left", padx=4)
        ttk.Button(fb, text="Guardar ZPL…", command=self.guardar_zpl).pack(side="left", padx=4)
        ttk.Button(fb, text="Imprimir", command=self.imprimir).pack(side="left", padx=4)

    # ---------------------------------------------------------------- datos
    def conexion(self):
        if self.cnx is None:
            self.cnx = conectar_kais(self.cfg)
        return self.cnx

    def buscar(self):
        txt = self.v_of.get().strip()
        if not txt:
            return
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            try:
                ofs = buscar_ofs(self.conexion(), txt)
            except RuntimeError:
                raise
            except Exception:
                self.cnx = None            # reconectar una vez si la conexión cayó
                ofs = buscar_ofs(self.conexion(), txt)
            if not ofs:
                raise RuntimeError(f"No existe ninguna OF «{txt}» en Kais.")
            of = ofs[0] if len(ofs) == 1 else self.elegir_of(ofs)
            if not of:
                return
            series, aviso = buscar_series(self.conexion(), of,
                                          self.cfg["kais"].get("origen_of", "").strip())
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
            return
        finally:
            self.config(cursor="")
        self.of = of
        self.v_ref.set(of["referencia"])
        self.v_desc.set(of["descripcion"])
        self.lb.delete(0, "end")
        for s in series:
            self.lb.insert("end", s)
        self.lb.select_set(0, "end")
        self.contar()
        cant = of["cantidad"]
        try:
            cant = f"{float(cant):g}"
        except Exception:
            pass
        self.v_info.set(f"OF {of['codigo']} · {of['estado']} · {cant} uds previstas · "
                        f"{len(series)} nº de serie encontrados")
        if aviso:
            messagebox.showwarning("Atención", aviso)
        if not series:
            messagebox.showwarning("Sin nº de serie",
                                   "Esta OF no tiene números de serie (matrículas) en Kais.")

    def elegir_of(self, ofs):
        top = tk.Toplevel(self)
        top.title("Varias OF con ese número")
        top.transient(self)
        top.grab_set()
        ttk.Label(top, text="Elige la OF:", padding=8).pack(anchor="w")
        lb = tk.Listbox(top, width=70, height=min(10, len(ofs)))
        for o in ofs:
            lb.insert("end", f"{o['codigo']}  ·  {o['referencia']}  ·  {o['descripcion']}  ·  {o['estado']}")
        lb.pack(padx=8)
        lb.select_set(0)
        res = {}

        def ok(_e=None):
            sel = lb.curselection()
            if sel:
                res["of"] = ofs[sel[0]]
            top.destroy()
        lb.bind("<Double-1>", ok)
        ttk.Button(top, text="Aceptar", command=ok).pack(pady=8)
        self.wait_window(top)
        return res.get("of")

    def contar(self):
        n = len(self.lb.curselection())
        self.v_cnt.set(f"{n} seleccionados")

    def comun(self):
        e = self.cfg["etiqueta"]
        nombre = e.get("logo_ah", "Logo AH.png") if self.v_logo.get() == "AH" \
            else e.get("logo_albiral", "logoalbiral.jpg")
        ruta = nombre if os.path.isabs(nombre) else os.path.join(CARPETA, nombre)
        sec = "direccion_ah" if self.v_logo.get() == "AH" else "direccion_albiral"
        direccion = None
        if sec in self.cfg:
            direccion = [self.cfg[sec][k] for k in sorted(self.cfg[sec]) if self.cfg[sec][k].strip()]
        return {"logo_path": ruta, "referencia": self.v_ref.get().strip(),
                "descripcion": self.v_desc.get().strip(), "tension": self.v_ten.get().strip(),
                "potencia": self.v_pot.get().strip(),
                "direccion": direccion or None}

    def seleccion(self):
        return [self.lb.get(i) for i in self.lb.curselection()]

    def validar(self, para_imprimir=True):
        c = self.comun()
        if not c["referencia"]:
            messagebox.showwarning("Falta dato", "Busca primero una OF (falta la referencia).")
            return None
        if not c["descripcion"]:
            messagebox.showwarning("Falta dato", "Escribe la descripción.")
            return None
        if not os.path.exists(c["logo_path"]):
            if not messagebox.askyesno("Logo no encontrado",
                                       f"No encuentro el logo:\n{c['logo_path']}\n\n¿Seguir sin logo?"):
                return None
        try:
            copias = int(self.v_cop.get())
            assert 1 <= copias <= 500
        except Exception:
            messagebox.showwarning("Copias", "El nº de copias debe ser un número entre 1 y 500.")
            return None
        series = self.seleccion()
        if para_imprimir and not series:
            messagebox.showwarning("Nº de serie", "No hay ningún nº de serie seleccionado.")
            return None
        return c, copias, series

    def dpi(self):
        try:
            return int(self.v_dpi.get())
        except Exception:
            return 203

    def ajustar_dpi(self):
        d = dpi_impresora(self.v_imp.get())
        if d:
            self.v_dpi.set(str(d))

    def enviar(self, datos):
        imp = self.v_imp.get()
        if imp.startswith("IP "):
            enviar_ip(self.ip, self.cfg["impresora"].get("puerto", "9100"), datos)
        else:
            enviar_raw(imp, datos)

    def prueba(self):
        if not self.v_imp.get():
            messagebox.showwarning("Impresora", "Elige una impresora.")
            return
        try:
            self.enviar(ZPL_PRUEBA.encode("utf-8"))
        except Exception as ex:
            messagebox.showerror("Error al imprimir", str(ex))
            return
        messagebox.showinfo("Prueba", f"Enviada una etiqueta de prueba a {self.v_imp.get()}.")

    def guardar_preferencias(self):
        self.prefs.update({"logo": self.v_logo.get(), "impresora": self.v_imp.get(), "dpi": self.dpi()})
        guardar_prefs(self.prefs)

    # ---------------------------------------------------------------- acciones
    def preview(self):
        v = self.validar(para_imprimir=False)
        if not v:
            return
        c, copias, series = v
        sn = series[0] if series else "000000"
        try:
            img = render_preview(dict(c, sn=sn), self.dpi(), self.ancho, self.alto, escala=1, cfg=self.cfg)
        except Exception as ex:
            messagebox.showerror("Vista previa", str(ex))
            return
        # Siempre al mismo tamaño en pantalla (~12 px/mm), sea cual sea la resolución
        ancho_px = int(self.ancho * 12)
        img = img.resize((ancho_px, int(img.height * ancho_px / img.width)),
                         Image.NEAREST if ancho_px >= img.width else Image.LANCZOS)
        top = tk.Toplevel(self)
        top.title(f"Vista previa · S/N {sn}")
        borde = Image.new("L", (img.width + 2, img.height + 2), 0)
        borde.paste(img, (1, 1))
        foto = ImageTk.PhotoImage(borde)
        lbl = ttk.Label(top, image=foto, padding=12)
        lbl.image = foto
        lbl.pack()
        ttk.Label(top, text="QR: " + texto_qr(c["referencia"], sn, c["descripcion"]),
                  padding=(12, 0, 12, 12), wraplength=img.width).pack(anchor="w")

    def generar(self):
        v = self.validar()
        if not v:
            return None
        c, copias, series = v
        try:
            zpl = zpl_trabajo(series, c, copias, self.dpi(), self.ancho, self.alto, self.cfg)
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
            return None
        return zpl, len(series), copias

    def guardar_zpl(self):
        g = self.generar()
        if not g:
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".zpl", filetypes=[("ZPL", "*.zpl")],
                                            initialfile=f"etiquetas_OF_{self.of['codigo'].replace('/', '-') if self.of else 'x'}.zpl")
        if ruta:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(g[0])

    def imprimir(self):
        g = self.generar()
        if not g:
            return
        zpl, n, copias = g
        imp = self.v_imp.get()
        if not imp:
            messagebox.showwarning("Impresora", "Elige una impresora.")
            return
        if not messagebox.askyesno(
                "Imprimir", f"{n} nº de serie × {copias} copia(s) = {n * copias} etiquetas\n"
                            f"Impresora: {imp}\n\n¿Imprimir?"):
            return
        try:
            self.enviar(zpl.encode("utf-8"))
        except Exception as ex:
            messagebox.showerror("Error al imprimir", str(ex))
            return
        self.guardar_preferencias()
        self.v_info.set(self.v_info.get().split("  ✔")[0] + f"  ✔ Enviadas {n * copias} etiquetas")


if __name__ == "__main__":
    App().mainloop()
