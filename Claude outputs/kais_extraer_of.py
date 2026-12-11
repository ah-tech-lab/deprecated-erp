# -*- coding: utf-8 -*-
"""
kais_extraer_of.py
------------------
FASE 2 - Extractor de las Órdenes de Fabricación (OF) de Kais.

Tabla maestra de OF:  dbo.PrOrdFab  (84 columnas, ~30.000 registros)

Qué hace (SOLO LECTURA, solo SELECT):
  1. Muestra un DIAGNÓSTICO: los estados de OF existentes (con su nº de
     registros) y el nº de OF por ejercicio. Sirve para saber qué estados
     significan "en marcha".
  2. Exporta las OF a  of_kais.xlsx / of_kais.csv / of_kais.json
     según el filtro configurado abajo.

Por defecto exporta las OF "en marcha" (lanzadas y sin fecha de fin).
Si quieres TODAS, pon FILTRO = "" (cadena vacía).

Uso:
    python kais_extraer_of.py
"""

import sys

try:
    import pandas as pd
except ImportError:
    print("ERROR: falta 'pandas'. Instálala con:  pip install pandas openpyxl")
    sys.exit(1)

from kais_conexion import conectar

TABLA = "dbo.PrOrdFab"

# ------------------------------------------------------------------
#  FILTRO de las OF a exportar (cláusula WHERE de SQL Server).
#  - "En marcha" (por defecto): lanzadas y aún sin fecha de finalización.
#  - Para TODAS las OF: deja  FILTRO = ""
#  Cuando veamos el diagnóstico de estados, podremos afinarlo, p. ej.:
#     FILTRO = "WHERE Ofa_DescrEstado IN ('EN CURSO','INICIADA','LANZADA')"
# ------------------------------------------------------------------
FILTRO = "WHERE Ofa_FHFinal IS NULL AND Ofa_FHLanzado IS NOT NULL"

CONSULTA = f"SELECT * FROM {TABLA} {FILTRO} ORDER BY eje_ejercicio DESC, Ofa_Codigo"

NOMBRE_BASE_SALIDA = "of_kais"


def diagnostico(cnx):
    cur = cnx.cursor()
    print("=" * 62)
    print("DIAGNÓSTICO DE ESTADOS (Est_Codigo / Ofa_DescrEstado):")
    print("=" * 62)
    q1 = ("SELECT Est_Codigo, Ofa_DescrEstado, COUNT(*) AS n "
          f"FROM {TABLA} GROUP BY Est_Codigo, Ofa_DescrEstado ORDER BY n DESC")
    for r in cur.execute(q1).fetchall():
        est = (r[0] or "").strip()
        desc = (r[1] or "").strip()
        print(f"   [{est:<2}] {desc:<35} -> {r[2]:>7} OF")

    print("\n" + "=" * 62)
    print("OF POR EJERCICIO:")
    print("=" * 62)
    q2 = (f"SELECT eje_ejercicio, COUNT(*) AS n FROM {TABLA} "
          "GROUP BY eje_ejercicio ORDER BY eje_ejercicio DESC")
    for r in cur.execute(q2).fetchall():
        print(f"   {(r[0] or '').strip():<6} -> {r[1]:>7} OF")
    print()


def main():
    cnx, _conf = conectar(incluir_base=True)

    # 1) Diagnóstico
    try:
        diagnostico(cnx)
    except Exception as e:
        print(f"(No se pudo mostrar el diagnóstico: {e})")

    # 2) Exportación
    print("=" * 62)
    print(f"Exportando OF con el filtro: {FILTRO or '(TODAS)'}")
    print("=" * 62)
    try:
        cur = cnx.cursor().execute(CONSULTA)
        columnas = [c[0] for c in cur.description]
        filas = [list(f) for f in cur.fetchall()]
        df = pd.DataFrame(filas, columns=columnas)
    except Exception as e:
        cnx.close()
        print("\nERROR al ejecutar la consulta:")
        print(f"  {e}")
        sys.exit(1)
    cnx.close()

    print(f"  -> {len(df)} OF y {len(df.columns)} columnas.\n")

    df.to_excel(f"{NOMBRE_BASE_SALIDA}.xlsx", index=False)
    df.to_csv(f"{NOMBRE_BASE_SALIDA}.csv", index=False, sep=";", encoding="utf-8-sig")
    df.to_json(f"{NOMBRE_BASE_SALIDA}.json", orient="records", force_ascii=False,
               indent=2, date_format="iso")

    print("Archivos generados:")
    print(f"   - {NOMBRE_BASE_SALIDA}.xlsx")
    print(f"   - {NOMBRE_BASE_SALIDA}.csv")
    print(f"   - {NOMBRE_BASE_SALIDA}.json")


if __name__ == "__main__":
    main()
