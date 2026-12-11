# -*- coding: utf-8 -*-
"""
kais_series.py  (v2)
--------------------
Los números de serie de Kais son las MATRÍCULAS (tabla Matric, col mtc_matricula).
Este script (SOLO LECTURA):
  1. Muestra la fila de la matrícula 132072 para ver cómo enlaza con la OF.
  2. Deduce el enlace (ejercicio + serie + documento de entrada = OF) y lista
     las matrículas de la OF 935 para confirmar.
  3. Exporta las matrículas de las OF 900-1000 de 2026 a  series_kais.json

Uso (en la carpeta del extractor, junto a kais_conexion.py):
    python kais_series.py
"""
import json, re, sys
from kais_conexion import conectar

cnx, _ = conectar(incluir_base=True)
cur = cnx.cursor()

def q(sql, params=()):
    try: return cur.execute(sql, params).fetchall(), None
    except Exception as e: return None, str(e)

def parse_of(*vals):
    """Extrae el número de OF (entero) de los campos de documento."""
    for v in vals:
        if v is None: continue
        m = re.search(r"(\d+)", str(v))
        if m: return int(m.group(1))
    return None

CAMPOS = ["mtc_matricula","art_codi","eje_ejercicioentrada","mtc_origen",
          "mtc_serieentrada","mtc_documentoentrada","mtc_docinternentrada",
          "mtc_fechaentrada"]

print("="*60); print("1) Fila de la matrícula 132072 en Matric"); print("="*60)
rows, err = q(f"SELECT {','.join(CAMPOS)} FROM Matric WHERE mtc_matricula = ?", ("132072",))
if err or not rows:
    print("  No encontrada / error:", err); cnx.close(); sys.exit(1)
r0 = rows[0]
for c, v in zip(CAMPOS, r0):
    print(f"   {c:<22} = {v}")

eje    = str(r0[2]).strip()          # eje_ejercicioentrada
origen = str(r0[3]).strip()          # mtc_origen
serie  = str(r0[4]).strip()          # mtc_serieentrada
of_935_doc = str(r0[5]).strip()      # mtc_documentoentrada
print(f"\n  -> Usaré: ejercicio={eje}, origen={origen}, serie={serie}")

print("\n"+"="*60); print("2) Matrículas de la OF 935 (mismo enlace)"); print("="*60)
rows, err = q("SELECT mtc_matricula, mtc_documentoentrada, mtc_docinternentrada "
              "FROM Matric WHERE eje_ejercicioentrada=? AND mtc_origen=? AND mtc_serieentrada=?",
              (eje, origen, serie))
if err: print("  Error:", err); cnx.close(); sys.exit(1)

# Agrupar por número de OF deducido del documento de entrada
por_of = {}
for mat, docent, docint in rows:
    n = parse_of(docent, docint)
    if n is None: continue
    por_of.setdefault(n, set()).add(str(mat).strip())

de935 = sorted(por_of.get(935, []))
print(f"  OF 935 -> {len(de935)} matrículas. Primeras: {de935[:10]}")

print("\n"+"="*60); print("3) Exportando matrículas de las OF 900-1000 (2026)"); print("="*60)
out = [{"ofa_codigo": str(n), "series": sorted(por_of[n])}
       for n in sorted(por_of) if 900 <= n <= 1000]
json.dump(out, open("series_kais.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
tot = sum(len(o["series"]) for o in out)
print(f"  OF con matrículas: {len(out)}  ·  nº de serie totales: {tot}")
print("  Guardado: series_kais.json  (envíamelo y los cargo en la app)")
cnx.close()
