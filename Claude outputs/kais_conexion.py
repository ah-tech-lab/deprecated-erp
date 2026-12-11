# -*- coding: utf-8 -*-
"""
kais_conexion.py
----------------
Utilidades compartidas para conectarse a la base de datos SQL Server de Kais.

SOLO LECTURA: este módulo abre conexiones que únicamente se usan para
consultas SELECT. No contiene ninguna instrucción de escritura.
"""

import configparser
import os
import sys

try:
    import pyodbc
except ImportError:
    print("ERROR: falta la librería 'pyodbc'.")
    print("Instálala con:  pip install pyodbc")
    sys.exit(1)


RUTA_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.ini")


def leer_config():
    """Lee config.ini y devuelve un diccionario con los parámetros de conexión."""
    if not os.path.exists(RUTA_CONFIG):
        print(f"ERROR: no se encuentra el archivo de configuración:\n  {RUTA_CONFIG}")
        sys.exit(1)

    cfg = configparser.ConfigParser()
    cfg.read(RUTA_CONFIG, encoding="utf-8")

    if "conexion" not in cfg:
        print("ERROR: config.ini no tiene la sección [conexion].")
        sys.exit(1)

    c = cfg["conexion"]
    return {
        "servidor": c.get("servidor", "").strip(),
        "base_datos": c.get("base_datos", "").strip(),
        "autenticacion": c.get("autenticacion", "windows").strip().lower(),
        "usuario": c.get("usuario", "").strip(),
        "contrasena": c.get("contrasena", "").strip(),
        "driver": c.get("driver", "").strip(),
    }


def detectar_driver():
    """Devuelve el mejor driver ODBC de SQL Server instalado, o None."""
    candidatos = [d for d in pyodbc.drivers() if "SQL Server" in d]
    # Preferimos los más modernos primero.
    preferencia = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "ODBC Driver 13 for SQL Server",
        "SQL Server Native Client 11.0",
        "SQL Server",
    ]
    for p in preferencia:
        if p in candidatos:
            return p
    return candidatos[0] if candidatos else None


def construir_cadena(conf, incluir_base=True):
    """Construye la cadena de conexión ODBC a partir de la configuración."""
    driver = conf["driver"] or detectar_driver()
    if not driver:
        print("ERROR: no hay ningún driver ODBC de SQL Server instalado en este equipo.")
        print("Descarga e instala 'ODBC Driver 17 for SQL Server' de Microsoft.")
        sys.exit(1)

    partes = [f"DRIVER={{{driver}}}", f"SERVER={conf['servidor']}"]

    if incluir_base and conf["base_datos"]:
        partes.append(f"DATABASE={conf['base_datos']}")

    if conf["autenticacion"] == "sql":
        partes.append(f"UID={conf['usuario']}")
        partes.append(f"PWD={conf['contrasena']}")
    else:
        partes.append("Trusted_Connection=yes")

    # Los parámetros de cifrado SOLO los entienden los drivers modernos
    # ("ODBC Driver 17/18 for SQL Server"). El driver antiguo llamado
    # simplemente "SQL Server" los rechaza, así que no se los añadimos.
    if driver.lower().startswith("odbc driver"):
        partes.append("Encrypt=no")
        partes.append("TrustServerCertificate=yes")

    return ";".join(partes) + ";", driver


def conectar(incluir_base=True):
    """Abre y devuelve una conexión pyodbc en modo solo lectura."""
    conf = leer_config()
    if not conf["servidor"]:
        print("ERROR: falta el 'servidor' en config.ini.")
        sys.exit(1)

    cadena, driver = construir_cadena(conf, incluir_base=incluir_base)
    print(f"Conectando a SQL Server...")
    print(f"  Servidor : {conf['servidor']}")
    print(f"  Base     : {conf['base_datos'] or '(sin especificar)'}")
    print(f"  Auth     : {conf['autenticacion']}")
    print(f"  Driver   : {driver}")
    try:
        cnx = pyodbc.connect(cadena, timeout=10, readonly=True)
        print("  -> Conexión establecida correctamente.\n")
        return cnx, conf
    except pyodbc.Error as e:
        print("\nERROR al conectar:")
        print(f"  {e}")
        print("\nRevisa:")
        print("  - Que el nombre del servidor/instancia sea correcto.")
        print("  - Que este equipo tenga acceso de red a SERWIN1.")
        print("  - Que el usuario tenga permiso de lectura sobre la base de datos.")
        sys.exit(1)
