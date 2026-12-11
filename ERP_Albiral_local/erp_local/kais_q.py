# -*- coding: utf-8 -*-
# Consulta puntual a Kais (SOLO LECTURA): OF de un año con cierta descripción y sus nº de serie.
# Uso: python kais_q.py [AÑO] [TERMINO]   (por defecto 2018 AH17BTX)
import configparser, os, re, sys
BASE=os.path.dirname(os.path.abspath(__file__))
cfg=configparser.ConfigParser(); cfg.read(os.path.join(BASE,"config.ini"), encoding="utf-8")
def g(s,k,d=""):
    try: return cfg.get(s,k).strip()
    except: return d
EJE = sys.argv[1] if len(sys.argv)>1 else "2018"
TERM= sys.argv[2] if len(sys.argv)>2 else "AH17BTX"
out=[]
def w(s): out.append(str(s)); print(s)
try:
    import pyodbc
    serv=g("conexion","servidor"); base=g("conexion","base_datos")
    auth=g("conexion","autenticacion","sql").lower()
    drv=g("conexion","driver") or next((d for d in ["ODBC Driver 18 for SQL Server","ODBC Driver 17 for SQL Server","SQL Server Native Client 11.0","SQL Server"] if d in pyodbc.drivers()), None)
    if not drv: raise RuntimeError("No hay driver ODBC de SQL Server instalado.")
    p=["DRIVER={%s}"%drv,"SERVER=%s"%serv,"DATABASE=%s"%base]
    if auth=="sql": p+=["UID="+g("conexion","usuario"),"PWD="+g("conexion","contrasena")]
    else: p+=["Trusted_Connection=yes"]
    if drv.lower().startswith("odbc driver"): p+=["Encrypt=no","TrustServerCertificate=yes"]
    cn=pyodbc.connect(";".join(p)+";", timeout=25, readonly=True); cur=cn.cursor()

    w("Buscando OF de %s con descripcion que contiene '%s'..."%(EJE,TERM))
    cur.execute("""SELECT eje_ejercicio, Ofs_Codigo, Ofa_Codigo, art_codi, Ofa_DescrArtic, Ofa_CantPrevista, Ofa_DescrEstado
                   FROM PrOrdFab WHERE eje_ejercicio = ? AND Ofa_DescrArtic LIKE ?""", (EJE, "%"+TERM+"%"))
    ofs=cur.fetchall()
    w("OF encontradas: %d"%len(ofs))
    cur.execute("SELECT mtc_matricula, mtc_documentoentrada, mtc_serieentrada FROM Matric WHERE mtc_origen='PR' AND eje_ejercicioentrada=?", (EJE,))
    allmat=cur.fetchall()
    def serials_for(serie_i, cod_i):
        res=[]
        for mat,doc,ser in allmat:
            try: si=str(int(ser))
            except: si=str(ser).strip()
            m=re.search(r"(\d+)", str(doc) or "")
            if not m: continue
            if si==serie_i and str(int(m.group(1)))==cod_i and mat is not None:
                res.append(str(mat).strip())
        return res
    for eje,serie,cod,art,desc,cant,estado in ofs:
        eje=str(eje).strip()
        try: serie_i=str(int(serie))
        except: serie_i=str(serie).strip()
        try: cod_i=str(int(cod))
        except: cod_i=str(cod).strip()
        codigo="%s/%s/%s"%(eje,serie_i,cod_i)
        sns=serials_for(serie_i,cod_i)
        w(""); w("OF %s | articulo %s | %s | estado %s | cant %s"%(codigo,str(art).strip(),str(desc).strip(),str(estado).strip(),cant))
        w("  n de serie (%d): %s"%(len(sns), ", ".join(sns) if sns else "(ninguno)"))
    cn.close(); w(""); w("== FIN OK ==")
except Exception as e:
    w("ERROR: %r"%(e,))
safe=re.sub(r"[^A-Za-z0-9_-]","_",TERM)
open(os.path.join(BASE,"kais_resultado_%s.txt"%safe),"w",encoding="utf-8").write("\n".join(out)+"\n")
