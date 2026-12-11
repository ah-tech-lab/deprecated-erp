# -*- coding: utf-8 -*-
"""
kais_explorar.py
----------------
FASE 1 - Explorador de la base de datos de Kais.

Qué hace (todo en SOLO LECTURA):
  1. Se conecta al SQL Server de Kais según config.ini.
  2. Si no has indicado la base de datos, te lista todas las disponibles
     y termina para que elijas una y la pongas en config.ini.
  3. Con la base de datos elegida:
       - lista todas las tablas y vistas con su nº de columnas y de filas,
       - lista todas las columnas,
       - detecta de forma heurística las tablas/columnas que parecen
         relacionadas con las ÓRDENES DE FABRICACIÓN (OF).
  4. Guarda todo en un Excel:  informe_esquema_kais.xlsx

Con ese informe identificamos las tablas correctas y luego ajustamos
el extractor (kais_extraer_of.py) para sacar exactamente las OF.

Uso:
    python kais_explorar.py
"""

import sys

try:
    import pandas as pd
except ImportError:
    print("ERROR: falta la librería 'pandas'. Instálala con:  pip install pandas openpyxl")
    sys.exit(1)

from kais_conexion import conectar


# Palabras clave para detectar tablas/columnas de órdenes de fabricación.
# (Kais suele usar nombres en castellano/catalán; añadimos varias variantes.)
PALABRAS_OF = [
    "of", "orden", "ordre", "fabric", "fabrica", "produc", "producc",
    "prod", "workorder", "work_order", "wo", "lot", "lote", "partida",
    "ot", "orden_trabajo", "ordentrabajo", "manufact", "montaje", "muntatge",
]

ARCHIVO_SALIDA = "informe_esquema_kais.xlsx"


def listar_bases(cnx):
    q = """
        SELECT name
        FROM sys.databases
        WHERE database_id > 4          -- excluye master, tempdb, model, msdb
        ORDER BY name
    """
    return [row[0] for row in cnx.cursor().execute(q).fetchall()]


def obtener_tablas(cnx):
    q = """
        SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
        FROM INFORMATION_SCHEMA.TABLES
        ORDER BY TABLE_TYPE, TABLE_SCHEMA, TABLE_NAME
    """
    filas = cnx.cursor().execute(q).fetchall()
    return [(f[0], f[1], f[2]) for f in filas]


def obtener_columnas(cnx):
    q = """
        SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, DATA_TYPE,
               CHARACTER_MAXIMUM_LENGTH, IS_NULLABLE, ORDINAL_POSITION
        FROM INFORMATION_SCHEMA.COLUMNS
        ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION
    """
    filas = cnx.cursor().execute(q).fetchall()
    return filas


def contar_filas(cnx, schema, tabla):
    """Cuenta filas de forma barata usando las estadísticas del sistema."""
    q = """
        SELECT SUM(p.rows)
        FROM sys.tables t
        JOIN sys.schemas s ON s.schema_id = t.schema_id
        JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0,1)
        WHERE s.name = ? AND t.name = ?
    """
    try:
        r = cnx.cursor().execute(q, schema, tabla).fetchone()
        return int(r[0]) if r and r[0] is not None else None
    except Exception:
        return None


def parece_of(nombre):
    n = nombre.lower()
    return any(clave in n for clave in PALABRAS_OF)


def main():
    cnx, conf = conectar(incluir_base=bool(_base_en_config()))

    # Si no hay base de datos indicada, listamos y salimos.
    if not conf["base_datos"]:
        print("No has indicado ninguna base de datos en config.ini.")
        print("Estas son las bases de datos disponibles en el servidor:\n")
        for b in listar_bases(cnx):
            print(f"   - {b}")
        print("\nElige la de Kais, ponla en config.ini (base_datos = ...) y")
        print("vuelve a ejecutar:  python kais_explorar.py")
        cnx.close()
        return

    print("Leyendo el catálogo de tablas y columnas...\n")

    tablas = obtener_tablas(cnx)
    columnas = obtener_columnas(cnx)

    # --- Hoja 1: tablas ---
    filas_tablas = []
    n_cols_por_tabla = {}
    for (s, t, _tt) in tablas:
        n_cols_por_tabla[(s, t)] = 0
    for c in columnas:
        clave = (c[0], c[1])
        if clave in n_cols_por_tabla:
            n_cols_por_tabla[clave] += 1

    for (s, t, tt) in tablas:
        n_filas = contar_filas(cnx, s, t) if tt == "BASE TABLE" else None
        filas_tablas.append({
            "esquema": s,
            "tabla": t,
            "tipo": "Tabla" if tt == "BASE TABLE" else "Vista",
            "columnas": n_cols_por_tabla.get((s, t), 0),
            "filas_aprox": n_filas,
            "candidata_OF": "SÍ" if parece_of(t) else "",
        })
    df_tablas = pd.DataFrame(filas_tablas)

    # --- Hoja 2: columnas ---
    filas_cols = []
    for c in columnas:
        filas_cols.append({
            "esquema": c[0],
            "tabla": c[1],
            "columna": c[2],
            "tipo_dato": c[3],
            "longitud": c[4],
            "acepta_nulos": c[5],
            "posicion": c[6],
            "candidata_OF": "SÍ" if (parece_of(c[1]) or parece_of(c[2])) else "",
        })
    df_cols = pd.DataFrame(filas_cols)

    # --- Hoja 3: candidatas OF (tablas) ---
    df_cand = df_tablas[df_tablas["candidata_OF"] == "SÍ"].copy()
    df_cand = df_cand.sort_values(by=["filas_aprox"], ascending=False, na_position="last")

    # --- Guardar Excel ---
    with pd.ExcelWriter(ARCHIVO_SALIDA, engine="openpyxl") as xls:
        df_cand.to_excel(xls, sheet_name="Candidatas_OF", index=False)
        df_tablas.to_excel(xls, sheet_name="Todas_las_tablas", index=False)
        df_cols.to_excel(xls, sheet_name="Todas_las_columnas", index=False)

    cnx.close()

    print("=" * 60)
    print(f"Informe generado: {ARCHIVO_SALIDA}")
    print("=" * 60)
    print(f"  Tablas y vistas totales : {len(df_tablas)}")
    print(f"  Columnas totales        : {len(df_cols)}")
    print(f"  Tablas candidatas a OF  : {len(df_cand)}")
    if len(df_cand):
        print("\n  Principales candidatas (por nº de filas):")
        for _, r in df_cand.head(15).iterrows():
            print(f"     {r['esquema']}.{r['tabla']}  "
                  f"({r['columnas']} col., {r['filas_aprox']} filas aprox.)")
    print("\nEnvíame ese archivo Excel y con él te preparo la consulta exacta de las OF.")


def _base_en_config():
    from kais_conexion import leer_config
    return leer_config()["base_datos"]


if __name__ == "__main__":
    main()
