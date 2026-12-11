# -*- coding: utf-8 -*-
"""
kais_extraer_of.py
------------------
FASE 2 - Extractor de las Órdenes de Fabricación (OF) de Kais.

Vuelca el resultado de una consulta SELECT a tres formatos a la vez:
    of_kais.xlsx, of_kais.csv y of_kais.json

IMPORTANTE:
  Este archivo trae una consulta de EJEMPLO. Una vez tengamos el informe
  del explorador (kais_explorar.py) y sepamos las tablas/columnas reales
  de Kais, ajustaremos la variable CONSULTA_SQL de más abajo para que
  saque exactamente las OF "en marcha" con los campos que necesitamos.

  Es SOLO LECTURA: solo ejecuta SELECT. Nunca modifica datos de Kais.

Uso:
    python kais_extraer_of.py
"""

import sys

try:
    import pandas as pd
except ImportError:
    print("ERROR: falta la librería 'pandas'. Instálala con:  pip install pandas openpyxl")
    sys.exit(1)

from kais_conexion import conectar


# ============================================================
#  >>> AJUSTA AQUÍ LA CONSULTA CUANDO SEPAMOS LAS TABLAS <<<
# ============================================================
#
# Por defecto trae las primeras 1000 filas de una tabla de ejemplo.
# Cambia el nombre de la tabla (esquema.tabla) por la real de Kais, o
# sustituye toda la consulta por una a medida (con JOINs, filtro de
# "en marcha", fechas, etc.).
#
# Ejemplo real que montaremos más adelante, algo del estilo:
#   SELECT o.numero_of, o.articulo, o.descripcion, o.cliente,
#          o.cantidad, o.cantidad_fabricada, o.estado,
#          o.fecha_inicio, o.fecha_entrega
#   FROM dbo.ordenes_fabricacion o
#   WHERE o.estado IN ('EN CURSO', 'ABIERTA')
#   ORDER BY o.fecha_entrega

TABLA_EJEMPLO = "dbo.CAMBIA_ESTE_NOMBRE"

CONSULTA_SQL = f"""
    SELECT TOP 1000 *
    FROM {TABLA_EJEMPLO}
"""
# ============================================================


NOMBRE_BASE_SALIDA = "of_kais"


def main():
    if "CAMBIA_ESTE_NOMBRE" in CONSULTA_SQL:
        print("=" * 62)
        print(" AVISO: todavía no has ajustado la consulta.")
        print("=" * 62)
        print(" Primero ejecuta  python kais_explorar.py  para descubrir las")
        print(" tablas de OF, y luego edita la variable CONSULTA_SQL de este")
        print(" archivo (o mándame el informe y te la preparo yo).")
        print()
        respuesta = input(" ¿Quieres continuar de todos modos con la consulta de ejemplo? (s/N): ")
        if respuesta.strip().lower() not in ("s", "si", "sí"):
            print(" Cancelado.")
            return

    cnx, _conf = conectar(incluir_base=True)

    print("Ejecutando la consulta...")
    try:
        df = pd.read_sql(CONSULTA_SQL, cnx)
    except Exception as e:
        cnx.close()
        print("\nERROR al ejecutar la consulta:")
        print(f"  {e}")
        print("\nComprueba el nombre de la tabla/columnas en el informe del explorador.")
        sys.exit(1)
    cnx.close()

    print(f"  -> {len(df)} filas y {len(df.columns)} columnas obtenidas.\n")

    # Exportar a los tres formatos.
    df.to_excel(f"{NOMBRE_BASE_SALIDA}.xlsx", index=False)
    df.to_csv(f"{NOMBRE_BASE_SALIDA}.csv", index=False, sep=";", encoding="utf-8-sig")
    df.to_json(f"{NOMBRE_BASE_SALIDA}.json", orient="records", force_ascii=False, indent=2)

    print("Archivos generados:")
    print(f"   - {NOMBRE_BASE_SALIDA}.xlsx")
    print(f"   - {NOMBRE_BASE_SALIDA}.csv")
    print(f"   - {NOMBRE_BASE_SALIDA}.json")
    print("\nEstos son los datos de las OF listos para el ERP nuevo.")


if __name__ == "__main__":
    main()
