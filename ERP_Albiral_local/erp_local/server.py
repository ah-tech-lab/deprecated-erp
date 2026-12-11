# -*- coding: utf-8 -*-
"""
ERP Albiral — Servidor local (prototipo real, sin Claude)
=========================================================
Corre en el ordenador de Jordi. Sirve la aplicación web y guarda TODO en una
base de datos local (SQLite, archivo erp.db). Las tabletas y el PC entran por
el navegador a  http://<IP-del-PC>:8000

- Base de datos:   erp.db  (en esta misma carpeta)
- Sincroniza OF + números de serie desde Kais (SQL Server) a las horas
  configuradas (por defecto 06:00 y 10:00) y con el botón "Sincronizar ahora".
- SOLO LEE de Kais (SELECT). Nunca escribe en Kais.

Arranque:   python server.py
"""

import os, sys, json, sqlite3, threading, time, hashlib, secrets, configparser, base64, uuid, re as _re
from datetime import datetime, date
from wsgiref.simple_server import make_server

try:
    from flask import Flask, request, jsonify, send_from_directory
except ImportError:
    print("Falta Flask. Instala las dependencias:  pip install -r requirements.txt")
    sys.exit(1)
try:
    from waitress import serve as waitress_serve
except ImportError:
    waitress_serve = None

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "erp.db")
CFG_PATH = os.path.join(BASE, "config.ini")
UPLOAD_DIR = os.path.join(BASE, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ----------------------------------------------------------------------------
# Configuración
# ----------------------------------------------------------------------------
cfg = configparser.ConfigParser()
cfg.read(CFG_PATH, encoding="utf-8")

def cfg_get(section, key, default=""):
    try: return cfg.get(section, key).strip()
    except Exception: return default

PUERTO     = int(cfg_get("servidor_local", "puerto", "8000") or "8000")
HORAS_SYNC = [h.strip() for h in cfg_get("servidor_local", "horas_sync", "06:00,10:00").split(",") if h.strip()]
EJERCICIOS = [e.strip() for e in cfg_get("servidor_local", "ejercicios", "2026").split(",") if e.strip()]

# ----------------------------------------------------------------------------
# Base de datos
# ----------------------------------------------------------------------------
db_lock = threading.Lock()
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA journal_mode=WAL")

REVSEED = json.loads(r'''{"rc-dx2":{"id":"rc-dx2","niveles":["DX2"],"preguntas":[{"id":"dx2-s1","tipo":"seccion","texto":"PRIMERA REVISIÓN · MECÁNICA"},{"id":"dx2-q1","texto":"Ha superado el Test de fatiga?"},{"id":"dx2-q2","texto":"Están apretadas todas las tuercas de la carátula?"},{"id":"dx2-q3","texto":"El resto de tornillos están apretados?"},{"id":"dx2-q4","texto":"La presilla del motor está puesta?"},{"id":"dx2-q5","texto":"Hay cola en el muelle de la tapa bisagra?"},{"id":"dx2-q6","texto":"Los ángulos del parking están a la altura correcta?"},{"id":"dx2-q7","texto":"El sensor queda centrado y no toca el peine?"},{"id":"dx2-s2","tipo":"seccion","texto":"REVISIÓN FINAL · MECÁNICA"},{"id":"dx2-q8","texto":"La caràtula está bien? (sin rayadas, sin golpes, satinado correcto)"},{"id":"dx2-q9","texto":"La tapa bisagra está centrada y plana respecto a la caratula?"},{"id":"dx2-q10","texto":"El marcage de la caratula es el correcto? (Ver en 3d)"},{"id":"dx2-q11","texto":"Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"},{"id":"dx2-q12","texto":"El movimiento del monitor es correcto? (sin ruidos ni saltos)"},{"id":"dx2-q13","texto":"Supera la prueba de bloqueo?"},{"id":"dx2-q14","texto":"El cristal esta puesto corretamente? (No sobresale de la trasera)"},{"id":"dx2-q15","texto":"La trasera estéticamente está correcta?"},{"id":"dx2-q16","texto":"La trasera tiene logo?"},{"id":"dx2-s3","tipo":"seccion","texto":"REVISIÓN FINAL · ELECTRÓNICA"},{"id":"dx2-q17","texto":"El OSD de la controladora se ve correcto?"},{"id":"dx2-q18","texto":"Los 3 botones de la controladora funcionan? (UP, OK, DOWN)"},{"id":"dx2-q19","texto":"El RS232 funciona? (Ej. Cambiar Backlight desde la controladora)"},{"id":"dx2-q20","texto":"El GPI funciona? (UP / DOWN)"},{"id":"dx2-q21","texto":"La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."},{"id":"dx2-q22","texto":"El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."},{"id":"dx2-q23","texto":"La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"},{"id":"dx2-q24","texto":"Esponde al AhNet? (hacer LOG_FILE)."},{"id":"dx2-q25","texto":"Se conecta al AhLink? (Bluetooth)"},{"id":"dx2-q26","texto":"El sensor IR funciona? (comprobar con el mando)"}]},"rc-db3":{"id":"rc-db3","niveles":["DB3"],"preguntas":[{"id":"db3-s1","tipo":"seccion","texto":"PRIMERA REVISIÓN · MECÁNICA"},{"id":"db3-q1","texto":"Ha superado el Test de fatiga?"},{"id":"db3-q2","texto":"Los tornillos están apretados?"},{"id":"db3-q3","texto":"La presilla del motor está puesta?"},{"id":"db3-q4","texto":"El sensor queda centrado y no toca el peine?"},{"id":"db3-s2","tipo":"seccion","texto":"REVISIÓN FINAL · MECÁNICA"},{"id":"db3-q5","texto":"El veneer está bien? (sin rayadas, sin golpes)"},{"id":"db3-q6","texto":"La tapa venner se ajusta a la plantilla? (centrado y altura)"},{"id":"db3-q7","texto":"Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"},{"id":"db3-q8","texto":"El movimiento del monitor es correcto? (sin ruidos ni saltos)"},{"id":"db3-q9","texto":"Supera la prueba de bloqueo?"},{"id":"db3-q10","texto":"El cristal esta puesto corretamente? (No sobresale de la trasera)"},{"id":"db3-q11","texto":"La trasera estéticamente está correcta?"},{"id":"db3-s3","tipo":"seccion","texto":"REVISIÓN FINAL · ELECTRÓNICA"},{"id":"db3-q12","texto":"El OSD de la controladora se ve correcto?"},{"id":"db3-q13","texto":"Los 3 botones de la controladora funciona? (UP, OK, DOWN)"},{"id":"db3-q14","texto":"El RS232 funciona (Ej. Cambiar Backlight desde la controladora)"},{"id":"db3-q15","texto":"El GPI funcionsa? (UP / DOWN)"},{"id":"db3-q16","texto":"La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."},{"id":"db3-q17","texto":"Se conecta al AhLink? (Bluetooth)"},{"id":"db3-q18","texto":"El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."},{"id":"db3-q19","texto":"La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"},{"id":"db3-q20","texto":"Responde al AhNet? (hacer LOG_FILE)."},{"id":"db3-q21","texto":"El sensor IR funciona? (comprobar con el mando)"},{"id":"db3-q22","texto":"El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}]}}''')

# Contenido actualizado del checklist DB3 (Word «Preguntas DB3 - DVI»),
# con fotos en las preguntas 3, 4 y 6 de la PRIMERA REVISIÓN.
DB3_BASE_V2 = json.loads(r'''[{"id": "db3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "db3-p1", "texto": "Ha superado el Test de fatiga?"}, {"id": "db3-p2", "texto": "Se han repasado las roscas de M6 de los perfiles? (mirar si tiene en «gomet» verde)."}, {"id": "db3-p3", "texto": "Las tuercas del muelle están puestas? (VER IMAGEN)", "imagen": "/static/uploads/db3-tuercas-muelle.jpg", "imagenTitulo": "Tuercas del muelle"}, {"id": "db3-p4", "texto": "Tienen los pasadores en la posición correcta? (VER IMAGEN)", "imagen": "/static/uploads/db3-pasadores.jpg", "imagenTitulo": "Pasadores en la posición correcta"}, {"id": "db3-p5", "texto": "Tiene las 3 ferritas? (2 del cable – 1 del motor)"}, {"id": "db3-p6", "texto": "El pasador del motor de la tapa está puesto? (VER IMAGEN)", "imagen": "/static/uploads/db3-pasador-motor-tapa.jpg", "imagenTitulo": "Pasador del motor de la tapa"}, {"id": "db3-p7", "texto": "El resto de tornillos y tuercas están apretadas?"}, {"id": "db3-p8", "texto": "La presilla del motor DOGA está puesta?"}, {"id": "db3-p9", "texto": "El sensor queda centrado y no toca el peine?"}, {"id": "db3-p10", "texto": "Los perfiles centrales tienen molicote?"}, {"id": "db3-p11", "texto": "Ausencia de ruidos?"}, {"id": "db3-s2", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "db3-q5", "texto": "El veneer está bien? (sin rayadas, sin golpes)"}, {"id": "db3-q6", "texto": "La tapa venner se ajusta a la plantilla? (centrado y altura)"}, {"id": "db3-q7", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}, {"id": "db3-q8", "texto": "El movimiento del monitor es correcto? (sin ruidos ni saltos)"}, {"id": "db3-q9", "texto": "Supera la prueba de bloqueo?"}, {"id": "db3-q10", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "db3-q11", "texto": "La trasera estéticamente está correcta?"}, {"id": "db3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "db3-q12", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "db3-q13", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "db3-q14", "texto": "El RS232 funciona (Ej. Cambiar Backlight desde la controladora)"}, {"id": "db3-q15", "texto": "El GPI funcionsa? (UP / DOWN)"}, {"id": "db3-q16", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "db3-q17", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "db3-q18", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "db3-q19", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "db3-q20", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "db3-q21", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "db3-q22", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}]''')
DB3_SHARE_V2 = json.loads(r'''[{"id": "db3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "db3-p1", "texto": "Ha superado el Test de fatiga?"}, {"id": "db3-p2", "texto": "Se han repasado las roscas de M6 de los perfiles? (mirar si tiene en «gomet» verde)."}, {"id": "db3-p3", "texto": "Las tuercas del muelle están puestas? (VER IMAGEN)", "imagen": "/static/uploads/db3-tuercas-muelle.jpg", "imagenTitulo": "Tuercas del muelle"}, {"id": "db3-p4", "texto": "Tienen los pasadores en la posición correcta? (VER IMAGEN)", "imagen": "/static/uploads/db3-pasadores.jpg", "imagenTitulo": "Pasadores en la posición correcta"}, {"id": "db3-p5", "texto": "Tiene las 3 ferritas? (2 del cable – 1 del motor)"}, {"id": "db3-p6", "texto": "El pasador del motor de la tapa está puesto? (VER IMAGEN)", "imagen": "/static/uploads/db3-pasador-motor-tapa.jpg", "imagenTitulo": "Pasador del motor de la tapa"}, {"id": "db3-p7", "texto": "El resto de tornillos y tuercas están apretadas?"}, {"id": "db3-p8", "texto": "La presilla del motor DOGA está puesta?"}, {"id": "db3-p9", "texto": "El sensor queda centrado y no toca el peine?"}, {"id": "db3-p10", "texto": "Los perfiles centrales tienen molicote?"}, {"id": "db3-p11", "texto": "Ausencia de ruidos?"}, {"id": "db3-s2", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "db3-q5", "texto": "El veneer está bien? (sin rayadas, sin golpes)"}, {"id": "db3-q6", "texto": "La tapa venner se ajusta a la plantilla? (centrado y altura)"}, {"id": "db3-q7", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}, {"id": "db3-q8", "texto": "El movimiento del monitor es correcto? (sin ruidos ni saltos)"}, {"id": "db3-q9", "texto": "Supera la prueba de bloqueo?"}, {"id": "db3-q10", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "db3-q11", "texto": "La trasera estéticamente está correcta?"}, {"id": "db3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "db3-q12", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "db3-q13", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "db3-q14", "texto": "El RS232 funciona (Ej. Cambiar Backlight desde la controladora)"}, {"id": "db3-q15", "texto": "El GPI funcionsa? (UP / DOWN)"}, {"id": "db3-q16", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "db3-q17", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "db3-q18", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "db3-q19", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "db3-q20", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "db3-q21", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "db3-q22", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}, {"id": "sh-sec-elec", "tipo": "seccion", "texto": "SHARE · ELECTRÓNICA"}, {"id": "sh-q1", "texto": "Has configurado la controladora 477 a Share (loop)?"}, {"id": "sh-q2", "texto": "El número de serie de la controladora 477 coincide?"}, {"id": "sh-q3", "texto": "Has conectado el equipo al sistema Share? (con otros equipos. 1 tiene que ser Master)"}, {"id": "sh-q4", "texto": "Has comprobado las 3 entradas? (si no lleva retráctil solo 2 entradas)"}, {"id": "sh-q5", "texto": "Has comprobado que comparte imagen?"}]''')
# Para instalaciones nuevas, la semilla del DB3 ya trae el contenido nuevo.
REVSEED['rc-db3']['preguntas'] = DB3_BASE_V2
# Nuevo checklist de revisión TALK (Talk acoplado), un solo nivel ["TALK"], sin subniveles.
REVSEED['rc-talk'] = json.loads(r'''{"id": "rc-talk", "niveles": ["TALK"], "preguntas": [{"id": "talk-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "talk-m1", "texto": "Estan apretados todos los tornillos y tuercas?"}, {"id": "talk-m2", "texto": "El carro sube sin ruidos?"}, {"id": "talk-m3", "texto": "El carro baja sin ruidos?"}, {"id": "talk-m4", "texto": "La malla baja sin riesgo de atrapamientos?"}, {"id": "talk-m5", "texto": "El traslúcido sube recto y centrado?"}, {"id": "talk-m6", "texto": "El igus lleva Molicote?"}, {"id": "talk-m7", "texto": "El lector del sensor esta centrado con el Sensor? (mirar con cámara)"}, {"id": "talk-m8", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "talk-m9", "texto": "Tiene el tornillo del tensor?"}, {"id": "talk-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "talk-e1", "texto": "La controladora lleva los 2 Jumper? (Motor con encoder con Jumper, motor sin, sin Jumper)"}, {"id": "talk-e2", "texto": "El botón UP / DOWN funciona?"}, {"id": "talk-e3", "texto": "Los botones Mute y free funcionan? (comprobar con GPI)"}, {"id": "talk-e4", "texto": "Has comprobado el audio? (ruidos/Mute)"}, {"id": "talk-e5", "texto": "Los leds del traslícido se encienden? (ROJO / VERDE)."}, {"id": "talk-e6", "texto": "Has comprobado el AhNet?"}]}''')
# Nueva familia D3 (Word «Preguntas D3 - DVI»). Como el DB3: D3 › STD/SHARE › STD/TS.
# SHARE añade la sección SHARE · ELECTRÓNICA; TS añade las preguntas de táctil.
REVSEED.update(json.loads(r'''{"rc-d3": {"id": "rc-d3", "niveles": ["D3", "STD", "STD"], "preguntas": [{"id": "d3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "d3-pm1", "texto": "Ha superado el Test de fatiga?"}, {"id": "d3-pm2", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-pm3", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-pm4", "texto": "La botonera funtiona? (UP / MEMORY / DOWN)."}, {"id": "d3-pm5", "texto": "Hace correctamente el auto-ajuste inclinación?"}, {"id": "d3-pm6", "texto": "Ausencia de ruidos?"}, {"id": "d3-pm7", "texto": "El cristal está bien ajustado con la trasera? (No sobresale)"}, {"id": "d3-pm8", "texto": "Estan puestas las arandelas de fijación rápida en el pistón?"}, {"id": "d3-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "d3-pe1", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "d3-pe2", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "d3-pe3", "texto": "El RS232 funciona? (Ej. Cambiar Backlight desde la controladora)"}, {"id": "d3-pe4", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-pe5", "texto": "Los cables de video tiene ferrita?"}, {"id": "d3-pe6", "texto": "Esta bien embridado el cableado sin riesgo de atrapamiento?"}, {"id": "d3-pe7", "texto": "Estan bien soldados los cables del motor elevación?"}, {"id": "d3-pe8", "texto": "Estan bien soldados los cables del motor de rotación?"}, {"id": "d3-pe9", "texto": "El GPI funciona? (UP / DOWN)"}, {"id": "d3-pe10", "texto": "La tapa seguridad funciona?"}, {"id": "d3-pe11", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe12", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "d3-pe13", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe14", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "d3-fm1", "texto": "La alineación de los aluiminios es correcta?"}, {"id": "d3-fm2", "texto": "El marcaje es correcto? (logos, flechas…)"}, {"id": "d3-fm3", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-fm4", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-fm5", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "d3-fm6", "texto": "La trasera estéticamente está correcta?"}, {"id": "d3-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "d3-fe1", "texto": "La tapa seguridad funciona?"}, {"id": "d3-fe2", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe3", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe4", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-fe5", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "d3-fe6", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-fe7", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}, {"id": "d3-fe8", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}]}, "rc-d3-ts": {"id": "rc-d3-ts", "niveles": ["D3", "STD", "TS"], "preguntas": [{"id": "d3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "d3-pm1", "texto": "Ha superado el Test de fatiga?"}, {"id": "d3-pm2", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-pm3", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-pm4", "texto": "La botonera funtiona? (UP / MEMORY / DOWN)."}, {"id": "d3-pm5", "texto": "Hace correctamente el auto-ajuste inclinación?"}, {"id": "d3-pm6", "texto": "Ausencia de ruidos?"}, {"id": "d3-pm7", "texto": "El cristal está bien ajustado con la trasera? (No sobresale)"}, {"id": "d3-pm8", "texto": "Estan puestas las arandelas de fijación rápida en el pistón?"}, {"id": "ts-mec1", "texto": "El cable de la táctil está bien embridado?"}, {"id": "d3-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "d3-pe1", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "d3-pe2", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "d3-pe3", "texto": "El RS232 funciona? (Ej. Cambiar Backlight desde la controladora)"}, {"id": "d3-pe4", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-pe5", "texto": "Los cables de video tiene ferrita?"}, {"id": "d3-pe6", "texto": "Esta bien embridado el cableado sin riesgo de atrapamiento?"}, {"id": "d3-pe7", "texto": "Estan bien soldados los cables del motor elevación?"}, {"id": "d3-pe8", "texto": "Estan bien soldados los cables del motor de rotación?"}, {"id": "d3-pe9", "texto": "El GPI funciona? (UP / DOWN)"}, {"id": "d3-pe10", "texto": "La tapa seguridad funciona?"}, {"id": "d3-pe11", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe12", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "d3-pe13", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe14", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "d3-fm1", "texto": "La alineación de los aluiminios es correcta?"}, {"id": "d3-fm2", "texto": "El marcaje es correcto? (logos, flechas…)"}, {"id": "d3-fm3", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-fm4", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-fm5", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "d3-fm6", "texto": "La trasera estéticamente está correcta?"}, {"id": "d3-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "d3-fe1", "texto": "La tapa seguridad funciona?"}, {"id": "d3-fe2", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe3", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe4", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-fe5", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "d3-fe6", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-fe7", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}, {"id": "d3-fe8", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}, {"id": "ts-elec1", "texto": "La táctil dibuja uniformemente sin saltos? (Comprobar en el PAINT)"}, {"id": "ts-elec2", "texto": "La táctil está bien calibrada? (Tocar las esquinas de la pantalla)"}]}, "rc-d3-share": {"id": "rc-d3-share", "niveles": ["D3", "SHARE", "STD"], "preguntas": [{"id": "d3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "d3-pm1", "texto": "Ha superado el Test de fatiga?"}, {"id": "d3-pm2", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-pm3", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-pm4", "texto": "La botonera funtiona? (UP / MEMORY / DOWN)."}, {"id": "d3-pm5", "texto": "Hace correctamente el auto-ajuste inclinación?"}, {"id": "d3-pm6", "texto": "Ausencia de ruidos?"}, {"id": "d3-pm7", "texto": "El cristal está bien ajustado con la trasera? (No sobresale)"}, {"id": "d3-pm8", "texto": "Estan puestas las arandelas de fijación rápida en el pistón?"}, {"id": "d3-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "d3-pe1", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "d3-pe2", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "d3-pe3", "texto": "El RS232 funciona? (Ej. Cambiar Backlight desde la controladora)"}, {"id": "d3-pe4", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-pe5", "texto": "Los cables de video tiene ferrita?"}, {"id": "d3-pe6", "texto": "Esta bien embridado el cableado sin riesgo de atrapamiento?"}, {"id": "d3-pe7", "texto": "Estan bien soldados los cables del motor elevación?"}, {"id": "d3-pe8", "texto": "Estan bien soldados los cables del motor de rotación?"}, {"id": "d3-pe9", "texto": "El GPI funciona? (UP / DOWN)"}, {"id": "d3-pe10", "texto": "La tapa seguridad funciona?"}, {"id": "d3-pe11", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe12", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "d3-pe13", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe14", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "d3-fm1", "texto": "La alineación de los aluiminios es correcta?"}, {"id": "d3-fm2", "texto": "El marcaje es correcto? (logos, flechas…)"}, {"id": "d3-fm3", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-fm4", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-fm5", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "d3-fm6", "texto": "La trasera estéticamente está correcta?"}, {"id": "d3-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "d3-fe1", "texto": "La tapa seguridad funciona?"}, {"id": "d3-fe2", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe3", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe4", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-fe5", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "d3-fe6", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-fe7", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}, {"id": "d3-fe8", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}, {"id": "sh-sec-elec", "tipo": "seccion", "texto": "SHARE · ELECTRÓNICA"}, {"id": "sh-q1", "texto": "Has configurado la controladora 477 a Share (loop)?"}, {"id": "sh-q2", "texto": "El número de serie de la controladora 477 coincide?"}, {"id": "sh-q3", "texto": "Has conectado el equipo al sistema Share? (con otros equipos. 1 tiene que ser Master)"}, {"id": "sh-q4", "texto": "Has comprobado las 3 entradas? (si no lleva retráctil solo 2 entradas)"}, {"id": "sh-q5", "texto": "Has comprobado que comparte imagen?"}]}, "rc-d3-share-ts": {"id": "rc-d3-share-ts", "niveles": ["D3", "SHARE", "TS"], "preguntas": [{"id": "d3-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "d3-pm1", "texto": "Ha superado el Test de fatiga?"}, {"id": "d3-pm2", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-pm3", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-pm4", "texto": "La botonera funtiona? (UP / MEMORY / DOWN)."}, {"id": "d3-pm5", "texto": "Hace correctamente el auto-ajuste inclinación?"}, {"id": "d3-pm6", "texto": "Ausencia de ruidos?"}, {"id": "d3-pm7", "texto": "El cristal está bien ajustado con la trasera? (No sobresale)"}, {"id": "d3-pm8", "texto": "Estan puestas las arandelas de fijación rápida en el pistón?"}, {"id": "ts-mec1", "texto": "El cable de la táctil está bien embridado?"}, {"id": "d3-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "d3-pe1", "texto": "El OSD de la controladora se ve correcto?"}, {"id": "d3-pe2", "texto": "Los 3 botones de la controladora funciona? (UP, OK, DOWN)"}, {"id": "d3-pe3", "texto": "El RS232 funciona? (Ej. Cambiar Backlight desde la controladora)"}, {"id": "d3-pe4", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-pe5", "texto": "Los cables de video tiene ferrita?"}, {"id": "d3-pe6", "texto": "Esta bien embridado el cableado sin riesgo de atrapamiento?"}, {"id": "d3-pe7", "texto": "Estan bien soldados los cables del motor elevación?"}, {"id": "d3-pe8", "texto": "Estan bien soldados los cables del motor de rotación?"}, {"id": "d3-pe9", "texto": "El GPI funciona? (UP / DOWN)"}, {"id": "d3-pe10", "texto": "La tapa seguridad funciona?"}, {"id": "d3-pe11", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe12", "texto": "Se conecta al AhLink? (Bluetooth)"}, {"id": "d3-pe13", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-pe14", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "d3-fm1", "texto": "La alineación de los aluiminios es correcta?"}, {"id": "d3-fm2", "texto": "El marcaje es correcto? (logos, flechas…)"}, {"id": "d3-fm3", "texto": "La pantalla tiene un movimiento uniforme? (Sin saltos)"}, {"id": "d3-fm4", "texto": "Supera la prueba de bloqueo?"}, {"id": "d3-fm5", "texto": "El cristal esta puesto corretamente? (No sobresale de la trasera)"}, {"id": "d3-fm6", "texto": "La trasera estéticamente está correcta?"}, {"id": "d3-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "d3-fe1", "texto": "La tapa seguridad funciona?"}, {"id": "d3-fe2", "texto": "La entrada DVI-2 se ve correctamente? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe3", "texto": "El encuadre de la pantalla con VGA es correcto? (Sin ruido electrónico, sin pixeles, sin impurezas)."}, {"id": "d3-fe4", "texto": "La entrada DVI-1 se ve correctamente? (Sin ruido electrónico)"}, {"id": "d3-fe5", "texto": "Responde al AhNet? (hacer LOG_FILE)."}, {"id": "d3-fe6", "texto": "El sensor IR funciona? (comprobar con el mando)"}, {"id": "d3-fe7", "texto": "El botón de pánico funciona (hacer la prueba con el equipo totalmente inclinado)."}, {"id": "d3-fe8", "texto": "Las tapas exteriores están bien? (no presentan rayadas ni aboyaduras)"}, {"id": "ts-elec1", "texto": "La táctil dibuja uniformemente sin saltos? (Comprobar en el PAINT)"}, {"id": "ts-elec2", "texto": "La táctil está bien calibrada? (Tocar las esquinas de la pantalla)"}, {"id": "sh-sec-elec", "tipo": "seccion", "texto": "SHARE · ELECTRÓNICA"}, {"id": "sh-q1", "texto": "Has configurado la controladora 477 a Share (loop)?"}, {"id": "sh-q2", "texto": "El número de serie de la controladora 477 coincide?"}, {"id": "sh-q3", "texto": "Has conectado el equipo al sistema Share? (con otros equipos. 1 tiene que ser Master)"}, {"id": "sh-q4", "texto": "Has comprobado las 3 entradas? (si no lleva retráctil solo 2 entradas)"}, {"id": "sh-q5", "texto": "Has comprobado que comparte imagen?"}]}}'''))
# Nuevo checklist AHDCL (Cámara NEAT), familia estándar única ["AHDCL"], sin subniveles.
REVSEED['rc-ahdcl'] = json.loads(r'''{"id": "rc-ahdcl", "niveles": ["AHDCL"], "preguntas": [{"id": "ahd-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "ahd-pm1", "texto": "La tapa de apertura está centrada?"}, {"id": "ahd-pm2", "texto": "Estan apretados todos los tornillos y tuercas?"}, {"id": "ahd-pm3", "texto": "El carro sube sin ruidos?"}, {"id": "ahd-pm4", "texto": "El carro baja sin ruidos y sin temblar? (poner utillage con peso)"}, {"id": "ahd-pm5", "texto": "El igus lleva Molicote?"}, {"id": "ahd-pm6", "texto": "El lector del sensor esta centrado con el Sensor?"}, {"id": "ahd-pm7", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "ahd-pm8", "texto": "Tiene el tornillo del tensor?"}, {"id": "ahd-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "ahd-pe1", "texto": "El botón UP / DOWN funciona?"}, {"id": "ahd-pe2", "texto": "Los cables están libres de atrapameinto?"}, {"id": "ahd-pe3", "texto": "Has comprobado el AhNet?"}, {"id": "ahd-pe4", "texto": "Has comprobado el AhLink?"}, {"id": "ahd-pe5", "texto": "Has comprobado los RJ45? (A,B,C)"}, {"id": "ahd-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "ahd-fm1", "texto": "La tapa de apertura está centrada?"}, {"id": "ahd-fm2", "texto": "La tapa de apertura sube y baja uniformemente?"}, {"id": "ahd-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "ahd-fe1", "texto": "Has hecho Log File? (Comprueba el número de serie AhNet)"}, {"id": "ahd-fe2", "texto": "Se conecta al AhLink?"}, {"id": "ahd-fe3", "texto": "Has comprobado los RJ45? (A,B,C)"}]}''')





def init_db():
    with db_lock:
        c = conn.cursor()
        c.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios(
            usuario TEXT PRIMARY KEY, nombre TEXT, rol TEXT, activo INTEGER DEFAULT 1, hash TEXT);
        CREATE TABLE IF NOT EXISTS ofs(
            id TEXT PRIMARY KEY, eje TEXT, serie TEXT, codigo TEXT, articulo TEXT,
            descripcion TEXT, cantidad REAL, estado TEXT, partes TEXT DEFAULT '[]',
            series TEXT DEFAULT '[]', updated TEXT);
        CREATE TABLE IF NOT EXISTS tiempos(
            id TEXT PRIMARY KEY, ofId TEXT, ofCodigo TEXT, operario TEXT,
            operarioNombre TEXT, inicio TEXT, fin TEXT, segundos REAL, fecha TEXT, horaIni TEXT,
            subfase TEXT, unidades REAL, reproceso REAL DEFAULT 0, reprocesos TEXT DEFAULT '[]', es_reproceso INTEGER DEFAULT 0,
            referencia TEXT DEFAULT '', fin_tipo TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS botones(
            id INTEGER PRIMARY KEY AUTOINCREMENT, orden INTEGER, grupo TEXT DEFAULT '', label TEXT, appear TEXT, disappear TEXT, serie TEXT, nivel INTEGER DEFAULT 0, esclavos TEXT DEFAULT '', otros TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS checklists(
            subfase TEXT PRIMARY KEY, preguntas TEXT DEFAULT '[]', updated TEXT);
        CREATE TABLE IF NOT EXISTS instrucciones(
            subfase TEXT PRIMARY KEY, items TEXT DEFAULT '[]', updated TEXT);
        CREATE TABLE IF NOT EXISTS controles(
            id TEXT PRIMARY KEY, ofId TEXT, ofCodigo TEXT, subfase TEXT, modo TEXT,
            referencia TEXT, respuestas TEXT DEFAULT '{}', observaciones TEXT, resultado TEXT,
            operario TEXT, operarioNombre TEXT, tiempoId TEXT, fecha TEXT, creado TEXT, vinculos TEXT DEFAULT '{}');
        CREATE TABLE IF NOT EXISTS activos(
            operario TEXT PRIMARY KEY, operarioNombre TEXT, ofId TEXT, ofCodigo TEXT,
            subfase TEXT, referencia TEXT, modo TEXT, inicio TEXT);
        CREATE TABLE IF NOT EXISTS meta(clave TEXT PRIMARY KEY, valor TEXT);
        CREATE TABLE IF NOT EXISTS revchecklist(
            id TEXT PRIMARY KEY, preguntas TEXT DEFAULT '[]', updated TEXT);
        CREATE TABLE IF NOT EXISTS revchecklists(
            id TEXT PRIMARY KEY, niveles TEXT DEFAULT '[]', preguntas TEXT DEFAULT '[]', updated TEXT);
        CREATE TABLE IF NOT EXISTS revisiones(
            id TEXT PRIMARY KEY, serie TEXT, resultado TEXT, estado TEXT,
            respuestas TEXT DEFAULT '{}', observaciones TEXT,
            operario TEXT, operarioNombre TEXT, fecha TEXT, creado TEXT, actualizado TEXT,
            reparaciones TEXT DEFAULT '[]', reparacionActiva TEXT DEFAULT '',
            ofId TEXT DEFAULT '', ofCodigo TEXT DEFAULT '', checklistId TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS comentarios(
            id TEXT PRIMARY KEY, ofId TEXT, ofCodigo TEXT, subfase TEXT, referencia TEXT,
            texto TEXT, operario TEXT, operarioNombre TEXT, fecha TEXT, creado TEXT, alcance TEXT DEFAULT 'unidad');
        """)
        # Bases de datos ya existentes: añadir columnas nuevas si faltan.
        try: c.execute("ALTER TABLE tiempos ADD COLUMN subfase TEXT")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN unidades REAL")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN reproceso REAL DEFAULT 0")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN reprocesos TEXT DEFAULT '[]'")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN es_reproceso INTEGER DEFAULT 0")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN referencia TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE tiempos ADD COLUMN fin_tipo TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE usuarios ADD COLUMN eliminado INTEGER DEFAULT 0")
        except Exception: pass
        try: c.execute("ALTER TABLE botones ADD COLUMN nivel INTEGER DEFAULT 0")
        except Exception: pass
        try: c.execute("ALTER TABLE botones ADD COLUMN esclavos TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE botones ADD COLUMN grupo TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE botones ADD COLUMN otros TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE controles ADD COLUMN vinculos TEXT DEFAULT '{}'")
        except Exception: pass
        try: c.execute("ALTER TABLE comentarios ADD COLUMN alcance TEXT DEFAULT 'unidad'")
        except Exception: pass
        try: c.execute("ALTER TABLE revisiones ADD COLUMN ofId TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE revisiones ADD COLUMN ofCodigo TEXT DEFAULT ''")
        except Exception: pass
        try: c.execute("ALTER TABLE revisiones ADD COLUMN checklistId TEXT DEFAULT ''")
        except Exception: pass
        conn.commit()
        # Semilla de usuarios (contraseñas de ejemplo: admin/1234, operari1/1111,
        # tecnic1/2222, qualitat1/3333). Se pueden cambiar desde Administración.
        if c.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
            seed_users = [
                ("admin","Jordi (Admin)","administracio",1,"f8e68e8d44bfb5314974a97f787d017ff6ac9d0046083f28665fcf96f0cef80c"),
                ("tecnic1","Laia Tècnica","oficina_tecnica",1,"a631b59e8aec0af24fd0302fef3e58e046dfbb64c58d7a0963d1dce4f6678064"),
                ("qualitat1","Pau Qualitat","qualitat",1,"9712ee5b552283d2e5556f9a966a0e1522a787bc71099358326b72dfddcd1c6c"),
                ("operari1","Marc Operari","operari",1,"2576e9dd1e430ddfa8fff2461f7acb847a0257ae31248555d9dbf5c0eb306bb9"),
            ]
            c.executemany("INSERT INTO usuarios(usuario,nombre,rol,activo,hash) VALUES(?,?,?,?,?)", seed_users)
        # Semilla de 3 OF de ejemplo (para poder probar sin Kais)
        if c.execute("SELECT COUNT(*) FROM ofs").fetchone()[0] == 0:
            demo = [
                ("of-2026-1-359","2026","1","2026/1/359","1461C0000.01","AH17DB2 v3.0 B",2,"En Curs",
                 ["Preparación de materiales","Montaje de pantalla","Conexionado electrónico","Test funcional","Embalaje"],[]),
                ("of-2026-12-73","2026","12","2026/12/73","C012PSU016","SUB. FUE. 12V 6A FSP075-DIBAN2",160,"Pendent",
                 ["Preparación","Ensamblaje de fuente","Verificación de tensión","Etiquetado"],[]),
                ("of-2026-1-305","2026","1","2026/1/305","1401C1010","KIT pantalla 17DB3 4K TS",2,"Aparcada",
                 ["Preparación de kit","Montaje mecánico","Ajuste TS","Control final"],[]),
            ]
            for d in demo:
                c.execute("INSERT INTO ofs(id,eje,serie,codigo,articulo,descripcion,cantidad,estado,partes,series,updated)"
                          " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                          (d[0],d[1],d[2],d[3],d[4],d[5],d[6],d[7],json.dumps(d[8],ensure_ascii=False),"[]",now_iso()))
        # Semilla de los checklists de revisión (DX2 y DB3). Solo se crean si no existen ya;
        # si se editan desde Calidad, los cambios se conservan (no se sobrescriben al arrancar).
        for cid, obj in REVSEED.items():
            c.execute("""INSERT OR IGNORE INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)""",
                      (cid, json.dumps(obj.get("niveles",[]),ensure_ascii=False),
                       json.dumps(obj.get("preguntas",[]),ensure_ascii=False), now_iso()))
        # Migración única: DB3 pasa a niveles ["DB3","STD"] y se crea la variante ["DB3","SHARE"]
        # con las mismas preguntas del STD más 5 preguntas de electrónica propias de Share.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_db3_std_share'").fetchone():
            row = c.execute("SELECT niveles,preguntas FROM revchecklists WHERE id='rc-db3'").fetchone()
            if row:
                c.execute("UPDATE revchecklists SET niveles=?, updated=? WHERE id='rc-db3'",
                          (json.dumps(["DB3","STD"], ensure_ascii=False), now_iso()))
                if not c.execute("SELECT 1 FROM revchecklists WHERE id='rc-db3-share'").fetchone():
                    try: base_preg = json.loads(row["preguntas"] or "[]")
                    except Exception: base_preg = []
                    new_preg = []
                    for i, qq in enumerate(base_preg):
                        nq = dict(qq); nq["id"] = "sh-" + str(i) + "-" + str(qq.get("id") or "x"); new_preg.append(nq)
                    new_preg.append({"id": "sh-sec-elec", "tipo": "seccion", "texto": "SHARE · ELECTRÓNICA"})
                    share_qs = [
                        "Has configurado la controladora 477 a Share (loop)?",
                        "El número de serie de la controladora 477 coincide?",
                        "Has conectado el equipo al sistema Share? (con otros equipos. 1 tiene que ser Master)",
                        "Has comprobado las 3 entradas? (si no lleva retráctil solo 2 entradas)",
                        "Has comprobado que comparte imagen?",
                    ]
                    for i, t in enumerate(share_qs):
                        new_preg.append({"id": "sh-q" + str(i + 1), "texto": t})
                    c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)",
                              ("rc-db3-share", json.dumps(["DB3", "SHARE"], ensure_ascii=False),
                               json.dumps(new_preg, ensure_ascii=False), now_iso()))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_db3_std_share','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: contenido DB3 actualizado (Word «Preguntas DB3 - DVI») con
        # fotos en las preguntas 3, 4 y 6 de la PRIMERA REVISIÓN. Reescribe STD y SHARE.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_db3_dvi_v2'").fetchone():
            if c.execute("SELECT 1 FROM revchecklists WHERE id='rc-db3'").fetchone():
                c.execute("UPDATE revchecklists SET preguntas=?, updated=? WHERE id='rc-db3'",
                          (json.dumps(DB3_BASE_V2, ensure_ascii=False), now_iso()))
            if c.execute("SELECT 1 FROM revchecklists WHERE id='rc-db3-share'").fetchone():
                c.execute("UPDATE revchecklists SET preguntas=?, updated=? WHERE id='rc-db3-share'",
                          (json.dumps(DB3_SHARE_V2, ensure_ascii=False), now_iso()))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_db3_dvi_v2','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: variante TS (pantalla táctil) para DX2 y DB3.
        # Añade un nivel más STD/TS: en STD se mantiene el contenido actual; en TS se
        # añaden las preguntas de táctil en PRIMERA REVISIÓN · MECÁNICA y en
        # REVISIÓN FINAL · ELECTRÓNICA. Estructura resultante:
        #   DX2 › STD | TS       DB3 › STD/SHARE › STD | TS
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_ts_variants_v1'").fetchone():
            TS_MEC = [{"id": "ts-mec1", "texto": "El cable de la táctil está bien embridado?"}]
            TS_ELEC = [{"id": "ts-elec1", "texto": "La táctil dibuja uniformemente sin saltos? (Comprobar en el PAINT)"},
                       {"id": "ts-elec2", "texto": "La táctil está bien calibrada? (Tocar las esquinas de la pantalla)"}]
            def _con_ts(preguntas):
                # Inserta las preguntas de táctil al final de cada sección correspondiente.
                extras = {"PRIMERA REVISIÓN · MECÁNICA": list(TS_MEC),
                          "REVISIÓN FINAL · ELECTRÓNICA": list(TS_ELEC)}
                out = []; cur = None
                for q in preguntas:
                    if q.get("tipo") == "seccion":
                        if cur in extras: out.extend(extras.pop(cur))
                        cur = q.get("texto")
                    out.append(q)
                if cur in extras: out.extend(extras.pop(cur))
                for k in list(extras.keys()): out.extend(extras.pop(k))  # por si faltara la sección
                return out
            def _get_preg(cid):
                r = c.execute("SELECT preguntas FROM revchecklists WHERE id=?", (cid,)).fetchone()
                if not r: return None
                try: return json.loads(r["preguntas"] or "[]")
                except Exception: return []
            def _mk_ts(new_id, niveles, base_preg):
                if not c.execute("SELECT 1 FROM revchecklists WHERE id=?", (new_id,)).fetchone():
                    c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)",
                              (new_id, json.dumps(niveles, ensure_ascii=False),
                               json.dumps(_con_ts(base_preg), ensure_ascii=False), now_iso()))
            for cid, nuevo_niv, ts_id, ts_niv in [
                ("rc-dx2",       ["DX2", "STD"],          "rc-dx2-ts",       ["DX2", "TS"]),
                ("rc-db3",       ["DB3", "STD", "STD"],   "rc-db3-ts",       ["DB3", "STD", "TS"]),
                ("rc-db3-share", ["DB3", "SHARE", "STD"], "rc-db3-share-ts", ["DB3", "SHARE", "TS"]),
            ]:
                base = _get_preg(cid)
                if base is None: continue
                c.execute("UPDATE revchecklists SET niveles=?, updated=? WHERE id=?",
                          (json.dumps(nuevo_niv, ensure_ascii=False), now_iso(), cid))
                _mk_ts(ts_id, ts_niv, base)
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_ts_variants_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: DX2 pasa a familia con características (como DB3/D3): SHARE y SHARE+TS.
        # STD y TS ya existían; se renumeran a 3 niveles y se crean las variantes SHARE.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_dx2_share_v1'").fetchone():
            _TSM=[{"id":"ts-mec1","texto":"El cable de la táctil está bien embridado?"}]
            _TSE=[{"id":"ts-elec1","texto":"La táctil dibuja uniformemente sin saltos? (Comprobar en el PAINT)"},
                  {"id":"ts-elec2","texto":"La táctil está bien calibrada? (Tocar las esquinas de la pantalla)"}]
            _SH=[{"id":"sh-sec-elec","tipo":"seccion","texto":"SHARE · ELECTRÓNICA"},
                 {"id":"sh-q1","texto":"Has configurado la controladora 477 a Share (loop)?"},
                 {"id":"sh-q2","texto":"El número de serie de la controladora 477 coincide?"},
                 {"id":"sh-q3","texto":"Has conectado el equipo al sistema Share? (con otros equipos. 1 tiene que ser Master)"},
                 {"id":"sh-q4","texto":"Has comprobado las 3 entradas? (si no lleva retráctil solo 2 entradas)"},
                 {"id":"sh-q5","texto":"Has comprobado que comparte imagen?"}]
            def _conts(preguntas):
                extras={"PRIMERA REVISIÓN · MECÁNICA":list(_TSM),"REVISIÓN FINAL · ELECTRÓNICA":list(_TSE)}
                out=[]; cur=None
                for q in preguntas:
                    if q.get("tipo")=="seccion":
                        if cur in extras: out.extend(extras.pop(cur))
                        cur=q.get("texto")
                    out.append(q)
                if cur in extras: out.extend(extras.pop(cur))
                for k in list(extras): out.extend(extras.pop(k))
                return out
            def _conshare(preguntas): return list(preguntas)+[dict(x) for x in _SH]
            _rowdx=c.execute("SELECT preguntas FROM revchecklists WHERE id='rc-dx2'").fetchone()
            if _rowdx:
                try: _basedx=json.loads(_rowdx["preguntas"] or "[]")
                except Exception: _basedx=[]
                c.execute("UPDATE revchecklists SET niveles=?, updated=? WHERE id='rc-dx2'",
                          (json.dumps(["DX2","STD","STD"],ensure_ascii=False), now_iso()))
                if c.execute("SELECT 1 FROM revchecklists WHERE id='rc-dx2-ts'").fetchone():
                    c.execute("UPDATE revchecklists SET niveles=?, updated=? WHERE id='rc-dx2-ts'",
                              (json.dumps(["DX2","STD","TS"],ensure_ascii=False), now_iso()))
                if not c.execute("SELECT 1 FROM revchecklists WHERE id='rc-dx2-share'").fetchone():
                    c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)",
                              ("rc-dx2-share", json.dumps(["DX2","SHARE","STD"],ensure_ascii=False),
                               json.dumps(_conshare(_basedx),ensure_ascii=False), now_iso()))
                if not c.execute("SELECT 1 FROM revchecklists WHERE id='rc-dx2-share-ts'").fetchone():
                    c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)",
                              ("rc-dx2-share-ts", json.dumps(["DX2","SHARE","TS"],ensure_ascii=False),
                               json.dumps(_conshare(_conts(_basedx)),ensure_ascii=False), now_iso()))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_dx2_share_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: el TALK pasa a tener 3 opciones (características): Acoplado,
        # Sin acoplar con carátula y Bosch. "Acoplado" sustituye al TALK estándar anterior.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_talk_opciones_v1'").fetchone():
            _TK=json.loads(r'''{"acoplado": [{"id": "talk-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "talk-m1", "texto": "Estan apretados todos los tornillos y tuercas?"}, {"id": "talk-m2", "texto": "El carro sube sin ruidos?"}, {"id": "talk-m3", "texto": "El carro baja sin ruidos?"}, {"id": "talk-m4", "texto": "La malla baja sin riesgo de atrapamientos?"}, {"id": "talk-m5", "texto": "El traslúcido sube recto y centrado?"}, {"id": "talk-m6", "texto": "El igus lleva Molicote?"}, {"id": "talk-m7", "texto": "El lector del sensor esta centrado con el Sensor? (mirar con cámara)"}, {"id": "talk-m8", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "talk-m9", "texto": "Tiene el tornillo del tensor?"}, {"id": "talk-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "talk-e1", "texto": "La controladora lleva los 2 Jumper? (Motor con encoder con Jumper, motor sin, sin Jumper)"}, {"id": "talk-e2", "texto": "El botón UP / DOWN funciona?"}, {"id": "talk-e3", "texto": "Los botones Mute y free funcionan? (comprobar con GPI)"}, {"id": "talk-e4", "texto": "Has comprobado el audio? (ruidos/Mute)"}, {"id": "talk-e5", "texto": "Los leds del traslícido se encienden? (ROJO / VERDE)."}, {"id": "talk-e6", "texto": "Has comprobado el AhNet?"}, {"id": "talk-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "talk-fm1", "texto": "La tapa de apertura está centrada?"}, {"id": "talk-fm2", "texto": "La tapa de apertura sube y baja uniformemente?"}, {"id": "talk-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "talk-fe1", "texto": "AhNet se conecta? Comprobar con APP Hercules)"}, {"id": "talk-fe2", "texto": "Se conecta al AhLink?"}], "sincar": [{"id": "tsc-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "tsc-m1", "texto": "La caratula esta sin rayaduras?"}, {"id": "tsc-m2", "texto": "El satinado es correcto? (si es pintada comprobar tonos de color de caratula y tapa apertura)"}, {"id": "tsc-m3", "texto": "Están apretados todos los tornillos y tuercas?"}, {"id": "tsc-m4", "texto": "El carro sube sin ruidos?"}, {"id": "tsc-m5", "texto": "El carro baja sin ruidos?"}, {"id": "tsc-m6", "texto": "La malla baja sin riesgo de atrapamientos?"}, {"id": "tsc-m7", "texto": "El traslúcido sube recto y centrado?"}, {"id": "tsc-m8", "texto": "El igus lleva Molicote?"}, {"id": "tsc-m9", "texto": "El lector del sensor esta centrado con el Sensor? (mirar con cámara)"}, {"id": "tsc-m10", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "tsc-m11", "texto": "Tiene el tornillo del tensor?"}, {"id": "tsc-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "tsc-e1", "texto": "La controladora lleva los 2 Jumper? (Motor con encoder con Jumper, motor sin, sin Jumper)"}, {"id": "tsc-e2", "texto": "Los botones del OSD funcionan? (UP/OK/DOWN. Comprobar cambio de Address)"}, {"id": "tsc-e3", "texto": "El botón UP / DOWN funciona?"}, {"id": "tsc-e4", "texto": "Los botones Mute y free funcionan? (comprobar con GPI)"}, {"id": "tsc-e5", "texto": "Has comprobado el audio? (ruidos/Mute)"}, {"id": "tsc-e6", "texto": "Los leds del traslúcido se encienden? (ROJO / VERDE)."}, {"id": "tsc-e7", "texto": "Has comprobado el AhNet?"}, {"id": "tsc-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "tsc-fm1", "texto": "La tapa de apertura está centrada?"}, {"id": "tsc-fm2", "texto": "La tapa de apertura sube y baja uniformemente?"}, {"id": "tsc-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "tsc-fe1", "texto": "AhNet se conecta? Comprobar con APP Hercules)"}, {"id": "tsc-fe2", "texto": "Se conecta al AhLink?"}], "bosch": [{"id": "tbo-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "tbo-m1", "texto": "Has comprobado si se encalla el botón? (No puede encallarse)"}, {"id": "tbo-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "tbo-e1", "texto": "El led verde del micro y del botón se enciende? (solo visible cuando arranca el sistema)"}, {"id": "tbo-e2", "texto": "El led del botón de enciende? (Blanco / Rojo)"}, {"id": "tbo-e3", "texto": "El audio funciona? (configurado como CONF. No hace Mute)"}, {"id": "tbo-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "tbo-fm1", "texto": "Has comprobado si se encalla el botón? (No puede encallarse)"}, {"id": "tbo-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "tbo-fe1", "texto": "El led verde del micro y del botón se enciende? (solo visible cuando arranca el sistema)"}, {"id": "tbo-fe2", "texto": "El led del botón de enciende? (Blanco / Rojo)"}, {"id": "tbo-fe3", "texto": "El audio funciona? (configurado como CONF. No hace Mute)"}]}''')
            if c.execute("SELECT 1 FROM revchecklists WHERE id='rc-talk'").fetchone():
                c.execute("UPDATE revchecklists SET niveles=?, preguntas=?, updated=? WHERE id='rc-talk'",
                          (json.dumps(["TALK","Acoplado"],ensure_ascii=False), json.dumps(_TK["acoplado"],ensure_ascii=False), now_iso()))
            for _cid,_niv,_k in [("rc-talk-sincar",["TALK","Sin acoplar con carátula"],"sincar"),
                                 ("rc-talk-bosch",["TALK","Bosch"],"bosch")]:
                if not c.execute("SELECT 1 FROM revchecklists WHERE id=?",(_cid,)).fetchone():
                    c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)",
                              (_cid, json.dumps(_niv,ensure_ascii=False), json.dumps(_TK[_k],ensure_ascii=False), now_iso()))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_talk_opciones_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única v2: Acoplado SIN revisión final; Bosch pasa a ser una característica
        # aditiva (sus preguntas se añaden a la base elegida). Se elimina el Bosch independiente.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_talk_opciones_v2'").fetchone():
            _TK2=json.loads(r'''{"acoplado": [{"id": "talk-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "talk-m1", "texto": "Estan apretados todos los tornillos y tuercas?"}, {"id": "talk-m2", "texto": "El carro sube sin ruidos?"}, {"id": "talk-m3", "texto": "El carro baja sin ruidos?"}, {"id": "talk-m4", "texto": "La malla baja sin riesgo de atrapamientos?"}, {"id": "talk-m5", "texto": "El traslúcido sube recto y centrado?"}, {"id": "talk-m6", "texto": "El igus lleva Molicote?"}, {"id": "talk-m7", "texto": "El lector del sensor esta centrado con el Sensor? (mirar con cámara)"}, {"id": "talk-m8", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "talk-m9", "texto": "Tiene el tornillo del tensor?"}, {"id": "talk-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "talk-e1", "texto": "La controladora lleva los 2 Jumper? (Motor con encoder con Jumper, motor sin, sin Jumper)"}, {"id": "talk-e2", "texto": "El botón UP / DOWN funciona?"}, {"id": "talk-e3", "texto": "Los botones Mute y free funcionan? (comprobar con GPI)"}, {"id": "talk-e4", "texto": "Has comprobado el audio? (ruidos/Mute)"}, {"id": "talk-e5", "texto": "Los leds del traslícido se encienden? (ROJO / VERDE)."}, {"id": "talk-e6", "texto": "Has comprobado el AhNet?"}], "sincar": [{"id": "tsc-s1", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · MECÁNICA"}, {"id": "tsc-m1", "texto": "La caratula esta sin rayaduras?"}, {"id": "tsc-m2", "texto": "El satinado es correcto? (si es pintada comprobar tonos de color de caratula y tapa apertura)"}, {"id": "tsc-m3", "texto": "Están apretados todos los tornillos y tuercas?"}, {"id": "tsc-m4", "texto": "El carro sube sin ruidos?"}, {"id": "tsc-m5", "texto": "El carro baja sin ruidos?"}, {"id": "tsc-m6", "texto": "La malla baja sin riesgo de atrapamientos?"}, {"id": "tsc-m7", "texto": "El traslúcido sube recto y centrado?"}, {"id": "tsc-m8", "texto": "El igus lleva Molicote?"}, {"id": "tsc-m9", "texto": "El lector del sensor esta centrado con el Sensor? (mirar con cámara)"}, {"id": "tsc-m10", "texto": "Has realizado la prueba de bloqueo? (subida y bajada)"}, {"id": "tsc-m11", "texto": "Tiene el tornillo del tensor?"}, {"id": "tsc-s2", "tipo": "seccion", "texto": "PRIMERA REVISIÓN · ELECTRÓNICA"}, {"id": "tsc-e1", "texto": "La controladora lleva los 2 Jumper? (Motor con encoder con Jumper, motor sin, sin Jumper)"}, {"id": "tsc-e2", "texto": "Los botones del OSD funcionan? (UP/OK/DOWN. Comprobar cambio de Address)"}, {"id": "tsc-e3", "texto": "El botón UP / DOWN funciona?"}, {"id": "tsc-e4", "texto": "Los botones Mute y free funcionan? (comprobar con GPI)"}, {"id": "tsc-e5", "texto": "Has comprobado el audio? (ruidos/Mute)"}, {"id": "tsc-e6", "texto": "Los leds del traslúcido se encienden? (ROJO / VERDE)."}, {"id": "tsc-e7", "texto": "Has comprobado el AhNet?"}, {"id": "tsc-s3", "tipo": "seccion", "texto": "REVISIÓN FINAL · MECÁNICA"}, {"id": "tsc-fm1", "texto": "La tapa de apertura está centrada?"}, {"id": "tsc-fm2", "texto": "La tapa de apertura sube y baja uniformemente?"}, {"id": "tsc-s4", "tipo": "seccion", "texto": "REVISIÓN FINAL · ELECTRÓNICA"}, {"id": "tsc-fe1", "texto": "AhNet se conecta? Comprobar con APP Hercules)"}, {"id": "tsc-fe2", "texto": "Se conecta al AhLink?"}]}''')
            _BOSCH={
              "PRIMERA REVISIÓN · MECÁNICA":[{"id":"tbo-m1","texto":"Has comprobado si se encalla el botón? (No puede encallarse)"}],
              "PRIMERA REVISIÓN · ELECTRÓNICA":[
                {"id":"tbo-e1","texto":"El led verde del micro y del botón se enciende? (solo visible cuando arranca el sistema)"},
                {"id":"tbo-e2","texto":"El led del botón de enciende? (Blanco / Rojo)"},
                {"id":"tbo-e3","texto":"El audio funciona? (configurado como CONF. No hace Mute)"}],
              "REVISIÓN FINAL · MECÁNICA":[{"id":"tbo-fm1","texto":"Has comprobado si se encalla el botón? (No puede encallarse)"}],
              "REVISIÓN FINAL · ELECTRÓNICA":[
                {"id":"tbo-fe1","texto":"El led verde del micro y del botón se enciende? (solo visible cuando arranca el sistema)"},
                {"id":"tbo-fe2","texto":"El led del botón de enciende? (Blanco / Rojo)"},
                {"id":"tbo-fe3","texto":"El audio funciona? (configurado como CONF. No hace Mute)"}],
            }
            def _con_bosch(preguntas):
                # Añade las preguntas Bosch al final de cada sección que YA exista en la base.
                extras={k:list(v) for k,v in _BOSCH.items()}
                out=[]; cur=None
                for q in preguntas:
                    if q.get("tipo")=="seccion":
                        if cur in extras: out.extend(extras.pop(cur))
                        cur=q.get("texto")
                    out.append(q)
                if cur in extras: out.extend(extras.pop(cur))
                return out  # sin fallback: las secciones que no existen (p. ej. FINAL en Acoplado) se descartan
            def _up(cid,niv,preg):
                c.execute("INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?) "
                          "ON CONFLICT(id) DO UPDATE SET niveles=excluded.niveles,preguntas=excluded.preguntas,updated=excluded.updated",
                          (cid, json.dumps(niv,ensure_ascii=False), json.dumps(preg,ensure_ascii=False), now_iso()))
            _up("rc-talk", ["TALK","Acoplado"], _TK2["acoplado"])
            _up("rc-talk-sincar", ["TALK","Sin acoplar con carátula"], _TK2["sincar"])
            _up("rc-talk-acoplado-bosch", ["TALK","Acoplado","Bosch"], _con_bosch(_TK2["acoplado"]))
            _up("rc-talk-sincar-bosch", ["TALK","Sin acoplar con carátula","Bosch"], _con_bosch(_TK2["sincar"]))
            c.execute("DELETE FROM revchecklists WHERE id='rc-talk-bosch'")  # Bosch ya no es opción independiente
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_talk_opciones_v2','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: añadir preguntas a la PRIMERA REVISIÓN de todos los checklists de DX2.
        # 3 mecánicas al final de PRIMERA·MECÁNICA + nueva sección PRIMERA·ELECTRÓNICA con 2 eléctricas.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_dx2_primera_v1'").fetchone():
            _MECN=[{"id":"dx2-pm-n1","texto":"Has revisado los tornillos de la pantalla? (están situados por debajo)"},
                   {"id":"dx2-pm-n2","texto":"Las tuercas de los rodillos están apretadas?"},
                   {"id":"dx2-pm-n3","texto":"Las tuercas del tensor están apretadas?"}]
            _PESEC={"id":"dx2-pe-sec","tipo":"seccion","texto":"PRIMERA REVISIÓN · ELECTRÓNICA"}
            _ELECN=[{"id":"dx2-pe-n1","texto":"Los conectores del cableado están bien insertados?"},
                    {"id":"dx2-pe-n2","texto":"Ausencia de atrapamiento de los cables?"}]
            def _add_dx2(preguntas):
                tiene_pe=any(q.get("tipo")=="seccion" and q.get("texto")=="PRIMERA REVISIÓN · ELECTRÓNICA" for q in preguntas)
                out=[]; cur=None
                for q in preguntas:
                    if q.get("tipo")=="seccion":
                        if cur=="PRIMERA REVISIÓN · MECÁNICA":
                            out.extend({**x} for x in _MECN)
                            if not tiene_pe:
                                out.append({**_PESEC}); out.extend({**x} for x in _ELECN)
                        if cur=="PRIMERA REVISIÓN · ELECTRÓNICA":
                            out.extend({**x} for x in _ELECN)
                        cur=q.get("texto")
                    out.append(q)
                if cur=="PRIMERA REVISIÓN · MECÁNICA":
                    out.extend({**x} for x in _MECN)
                    if not tiene_pe: out.append({**_PESEC}); out.extend({**x} for x in _ELECN)
                elif cur=="PRIMERA REVISIÓN · ELECTRÓNICA":
                    out.extend({**x} for x in _ELECN)
                return out
            for _cid in ("rc-dx2","rc-dx2-ts","rc-dx2-share","rc-dx2-share-ts"):
                _r=c.execute("SELECT preguntas FROM revchecklists WHERE id=?",(_cid,)).fetchone()
                if not _r: continue
                try: _pr=json.loads(_r["preguntas"] or "[]")
                except Exception: _pr=[]
                c.execute("UPDATE revchecklists SET preguntas=?, updated=? WHERE id=?",
                          (json.dumps(_add_dx2(_pr),ensure_ascii=False), now_iso(), _cid))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_dx2_primera_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: en los checklists SHARE la entrada de vídeo es HDMI, no DVI.
        # Sustituye «DVI» por «HDMI» en el texto de las preguntas de las variantes SHARE.
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_share_hdmi_v1'").fetchone():
            for _cid in ("rc-db3-share","rc-db3-share-ts","rc-dx2-share","rc-dx2-share-ts","rc-d3-share","rc-d3-share-ts"):
                _r=c.execute("SELECT preguntas FROM revchecklists WHERE id=?",(_cid,)).fetchone()
                if not _r: continue
                try: _pr=json.loads(_r["preguntas"] or "[]")
                except Exception: _pr=[]
                _ch=False
                for _q in _pr:
                    _t=_q.get("texto")
                    if isinstance(_t,str) and "DVI" in _t:
                        _q["texto"]=_t.replace("DVI","HDMI"); _ch=True
                if _ch:
                    c.execute("UPDATE revchecklists SET preguntas=?, updated=? WHERE id=?",
                              (json.dumps(_pr,ensure_ascii=False), now_iso(), _cid))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_share_hdmi_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        # Migración única: en DX2, «El sensor IR funciona?» va justo después de «El RS232 funciona?».
        if not c.execute("SELECT valor FROM meta WHERE clave='mig_dx2_ir_tras_rs232_v1'").fetchone():
            def _es_rs232(q):
                _t=q.get("texto") if isinstance(q.get("texto"),str) else ""
                return q.get("id")=="dx2-q19" or "RS232 funciona" in _t
            def _es_ir(q):
                _t=q.get("texto") if isinstance(q.get("texto"),str) else ""
                return q.get("id")=="dx2-q26" or "sensor IR funciona" in _t
            for _row in c.execute("SELECT id,preguntas FROM revchecklists WHERE id LIKE 'rc-dx2%'").fetchall():
                try: _pr=json.loads(_row["preguntas"] or "[]")
                except Exception: _pr=[]
                _ri=next((i for i,q in enumerate(_pr) if _es_rs232(q)),-1)
                _ii=next((i for i,q in enumerate(_pr) if _es_ir(q)),-1)
                if _ri<0 or _ii<0 or _ii==_ri+1: continue
                _irq=_pr.pop(_ii)
                _ri=next((i for i,q in enumerate(_pr) if _es_rs232(q)),-1)
                if _ri<0: continue
                _pr.insert(_ri+1,_irq)
                c.execute("UPDATE revchecklists SET preguntas=?, updated=? WHERE id=?",
                          (json.dumps(_pr,ensure_ascii=False), now_iso(), _row["id"]))
            c.execute("INSERT INTO meta(clave,valor) VALUES('mig_dx2_ir_tras_rs232_v1','1') ON CONFLICT(clave) DO UPDATE SET valor='1'")
        conn.commit()
    # Recargar los botones de subfase desde el Excel en cada arranque (se mantienen sincronizados).
    try: importar_botones()
    except Exception as e: print("Aviso: no se pudieron cargar los botones:", e)

def now_iso(): return datetime.now().isoformat(timespec="seconds")

# ----------------------------------------------------------------------------
# Botones de subfase (máster en el Excel "Botones equipos")
# ----------------------------------------------------------------------------
# (label, aparece si, desaparece si, serie, esclavos)  — '//' en aparece/desaparece significa "o"
BOTONES_FALLBACK = [
    ("Preparación","Premontaje del motor","AHDTL","D X2","No",""),
    ("Montaje","Ensamblar","AHDTL","D X2","No",""),
    ("Test","Programar","AHDTL","D X2","Kais",""),
]

def importar_botones():
    """Lee el Excel de botones y reemplaza la tabla.
    Columnas: A=grupo, B=botón, C=aparece si, D=desaparece si, E=nº de serie, F=botones esclavos.
    En C y D, '//' significa 'o' y '&' significa 'y'. En F, los esclavos se separan por ';'.
    El grupo se arrastra hacia abajo (celdas combinadas o vacías heredan el grupo anterior).
    Las subfases mantienen el orden del Excel (orden de fabricación). Si no se puede leer, usa el ejemplo."""
    ruta = cfg_get("botones","ruta")
    filas = []
    try:
        import openpyxl
        wb = openpyxl.load_workbook(ruta, data_only=True)
        ws = wb.active
        primera = True
        ultimo_grupo = ""
        for row in ws.iter_rows(values_only=True):
            vals = (list(row) + [None]*7)[:7]
            g,a,b,c,d,e,f = vals   # g=grupo(A), a=botón(B), b=aparece(C), c=desaparece(D), d=nº serie(E), e=esclavos(F), f=otros(G)
            la = str(a).strip() if a is not None else ""
            if not la: continue
            low = la.lower()
            # saltar la fila de cabecera (Grupo / Botón / Qué debe llevar…)
            if primera and (low in ("botón","boton","talk") or str(g or "").strip().lower() in ("grupo","grup")):
                primera=False; continue
            primera=False
            if low.startswith("qu") and "debe" in low: continue
            g_str = str(g).strip() if g else ""
            if g_str: ultimo_grupo = g_str
            else: g_str = ultimo_grupo
            filas.append((g_str, la,
                          (str(b).strip() if b else ""),
                          (str(c).strip() if c else ""),
                          (str(d).strip() if d else ""),
                          (str(e).strip() if e else ""),
                          (str(f).strip() if f else "")))
    except Exception as ex:
        print("Aviso leyendo el Excel de botones:", ex); filas=[]
    if not filas:
        # No se pudo leer el Excel: si ya había botones cargados, se conservan (no se borran).
        try: hay = conn.execute("SELECT COUNT(*) FROM botones").fetchone()[0]
        except Exception: hay = 0
        if hay: return hay
        filas = list(BOTONES_FALLBACK)
    with db_lock:
        cur = conn.cursor(); cur.execute("DELETE FROM botones")
        for i,fila in enumerate(filas):
            lg,la,lb,lc,ld,le = fila[:6]; lo = fila[6] if len(fila)>6 else ""
            cur.execute("INSERT INTO botones(orden,grupo,label,appear,disappear,serie,esclavos,otros) VALUES(?,?,?,?,?,?,?,?)",
                        (i,lg,la,lb,lc,ld,le,lo))
        conn.commit()
    return len(filas)

def of_to_dict(r):
    return {"id":r["id"],"eje":r["eje"],"serie":r["serie"],"codigo":r["codigo"],
            "articulo":r["articulo"],"descripcion":r["descripcion"],"cantidad":r["cantidad"],
            "estado":r["estado"],"partes":json.loads(r["partes"] or "[]"),
            "series":json.loads(r["series"] or "[]")}

# ----------------------------------------------------------------------------
# Sincronización con Kais (SQL Server)  — SOLO LECTURA
# ----------------------------------------------------------------------------
def kais_connect():
    import pyodbc
    serv = cfg_get("conexion","servidor"); base = cfg_get("conexion","base_datos")
    auth = cfg_get("conexion","autenticacion","sql").lower()
    drv  = cfg_get("conexion","driver") or next((d for d in [
        "ODBC Driver 18 for SQL Server","ODBC Driver 17 for SQL Server","SQL Server Native Client 11.0","SQL Server"]
        if d in pyodbc.drivers()), None)
    if not drv: raise RuntimeError("No hay driver ODBC de SQL Server instalado.")
    p = [f"DRIVER={{{drv}}}", f"SERVER={serv}", f"DATABASE={base}"]
    if auth == "sql":
        p.append("UID="+cfg_get("conexion","usuario")); p.append("PWD="+cfg_get("conexion","contrasena"))
    else:
        p.append("Trusted_Connection=yes")
    if drv.lower().startswith("odbc driver"):
        p += ["Encrypt=no","TrustServerCertificate=yes"]
    return pyodbc.connect(";".join(p)+";", timeout=15, readonly=True)

def sync_kais():
    """Descarga OF (no cerradas) y números de serie (matrículas) de Kais."""
    res = {"ofs":0, "series":0}
    cn = kais_connect(); cur = cn.cursor()
    ejes = ",".join("'%s'" % e for e in EJERCICIOS) or "'2026'"

    # --- OF (cabeceras) no cerradas ---
    cur.execute(f"""SELECT eje_ejercicio, Ofs_Codigo, Ofa_Codigo, art_codi, Ofa_DescrArtic,
                           Ofa_CantPrevista, Ofa_DescrEstado
                    FROM PrOrdFab
                    WHERE eje_ejercicio IN ({ejes})
                      AND LTRIM(RTRIM(Ofa_DescrEstado)) <> 'Tancada'""")
    ofs = cur.fetchall()
    with db_lock:
        c = conn.cursor()
        for eje, serie, cod, art, desc, cant, estado in ofs:
            eje=str(eje).strip(); serie=str(serie).strip(); cod=str(cod).strip()
            try: serie_i=str(int(serie))
            except: serie_i=serie
            try: cod_i=str(int(cod))
            except: cod_i=cod
            oid=f"of-{eje}-{serie_i}-{cod_i}"; codigo=f"{eje}/{serie_i}/{cod_i}"
            cant=float(cant) if cant is not None else 0
            estado=(estado or "").strip()
            row=c.execute("SELECT id FROM ofs WHERE id=?", (oid,)).fetchone()
            if row:
                c.execute("UPDATE ofs SET articulo=?,descripcion=?,cantidad=?,estado=?,eje=?,serie=?,codigo=?,updated=? WHERE id=?",
                          (str(art or "").strip(), str(desc or "").strip(), cant, estado, eje, serie_i, codigo, now_iso(), oid))
            else:
                c.execute("INSERT INTO ofs(id,eje,serie,codigo,articulo,descripcion,cantidad,estado,partes,series,updated)"
                          " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                          (oid,eje,serie_i,codigo,str(art or "").strip(),str(desc or "").strip(),cant,estado,"[]","[]",now_iso()))
            res["ofs"]+=1
        conn.commit()

    # --- Números de serie (matrículas, origen PR = producción) ---
    import re
    cur.execute(f"""SELECT eje_ejercicioentrada, mtc_serieentrada, mtc_documentoentrada, mtc_matricula
                    FROM Matric
                    WHERE mtc_origen='PR' AND eje_ejercicioentrada IN ({ejes})""")
    por_of = {}
    for eje, serie, doc, mat in cur.fetchall():
        eje=str(eje).strip()
        try: serie_i=str(int(serie))
        except: serie_i=str(serie).strip()
        m=re.search(r"(\d+)", str(doc) or "")
        if not m: continue
        oid=f"of-{eje}-{serie_i}-{int(m.group(1))}"
        por_of.setdefault(oid, []).append(str(mat).strip())
    with db_lock:
        c = conn.cursor()
        for oid, sns in por_of.items():
            row=c.execute("SELECT series FROM ofs WHERE id=?", (oid,)).fetchone()
            if not row: continue   # OF cerrada o no sincronizada; se omite
            series=json.loads(row["series"] or "[]")
            existentes={s["sn"] for s in series}
            for sn in sns:
                if sn and sn not in existentes:
                    series.append({"sn":sn,"estado":"pendiente","hoja":None}); existentes.add(sn); res["series"]+=1
            series.sort(key=lambda s: (len(s["sn"]), s["sn"]))
            c.execute("UPDATE ofs SET series=? WHERE id=?", (json.dumps(series,ensure_ascii=False), oid))
        conn.commit()
    cn.close()

    set_meta("ultima_sync", now_iso())
    set_meta("ultima_sync_result", f"{res['ofs']} OF · {res['series']} nº de serie nuevos")
    return res

def set_meta(k,v):
    with db_lock:
        conn.execute("INSERT INTO meta(clave,valor) VALUES(?,?) ON CONFLICT(clave) DO UPDATE SET valor=?", (k,v,v))
        conn.commit()
def get_meta(k,default=""):
    r=conn.execute("SELECT valor FROM meta WHERE clave=?", (k,)).fetchone()
    return r["valor"] if r else default

# ----------------------------------------------------------------------------
# Planificador: ejecuta la sync a las horas configuradas
# ----------------------------------------------------------------------------
def scheduler_loop():
    while True:
        try:
            hhmm=datetime.now().strftime("%H:%M")
            marca=f"{date.today().isoformat()} {hhmm}"
            if hhmm in HORAS_SYNC and get_meta("ultima_marca_auto")!=marca:
                set_meta("ultima_marca_auto", marca)
                try:
                    r=sync_kais(); print(f"[sync auto {hhmm}] {r}")
                except Exception as e:
                    set_meta("ultima_sync_result", f"ERROR: {e}"); print("[sync auto] ERROR:", e)
        except Exception as e:
            print("scheduler:", e)
        time.sleep(20)

# ----------------------------------------------------------------------------
# Autenticación por token (en memoria)
# ----------------------------------------------------------------------------
tokens = {}   # token -> usuario
def sha256(t): return hashlib.sha256(t.encode()).hexdigest()
def user_by_token():
    tok=request.headers.get("X-Token","")
    u=tokens.get(tok)
    if not u: return None
    r=conn.execute("SELECT usuario,nombre,rol,activo FROM usuarios WHERE usuario=?", (u,)).fetchone()
    return dict(r) if r else None

# ----------------------------------------------------------------------------
# App web + API
# ----------------------------------------------------------------------------
app = Flask(__name__, static_folder=os.path.join(BASE,"static"))

app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0  # no cachear archivos estáticos

@app.after_request
def _no_cache(resp):
    # Evita que el navegador de los tablets/PC guarde en caché las respuestas de la API.
    # Así, al editar el Excel y pulsar "recargar botones" (o al sincronizar), los datos
    # nuevos (orden incluido) se ven siempre, sin tener que vaciar la caché del tablet.
    try:
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            resp.headers["Pragma"] = "no-cache"
            resp.headers["Expires"] = "0"
    except Exception:
        pass
    return resp

@app.route("/")
def index():
    resp = send_from_directory(app.static_folder, "index.html")
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp

@app.post("/api/login")
def api_login():
    d=request.get_json(force=True)
    u=str(d.get("usuario","")).strip().lower(); p=str(d.get("pin",""))
    r=conn.execute("SELECT * FROM usuarios WHERE lower(usuario)=?", (u,)).fetchone()
    if not r or r["hash"]!=sha256(u+":"+p): return jsonify({"error":"Usuario o contraseña incorrectos."}),401
    if ("eliminado" in r.keys() and r["eliminado"]): return jsonify({"error":"Usuario o contraseña incorrectos."}),401
    if not r["activo"]: return jsonify({"error":"Usuario desactivado."}),403
    tok=secrets.token_hex(16); tokens[tok]=r["usuario"]
    return jsonify({"token":tok,"user":{"usuario":r["usuario"],"nombre":r["nombre"],"rol":r["rol"]}})

@app.get("/api/data")
def api_data():
    me=user_by_token()
    if not me: return jsonify({"error":"no-auth"}),401
    us=[{"usuario":r["usuario"],"nombre":r["nombre"],"rol":r["rol"],"activo":bool(r["activo"])}
        for r in conn.execute("SELECT * FROM usuarios WHERE COALESCE(eliminado,0)=0 ORDER BY nombre")]
    ofs=[of_to_dict(r) for r in conn.execute("SELECT * FROM ofs")]
    ti=[]
    for r in conn.execute("SELECT * FROM tiempos ORDER BY inicio DESC"):
        d=dict(r)
        try: d["reprocesos"]=json.loads(d.get("reprocesos") or "[]")
        except Exception: d["reprocesos"]=[]
        ti.append(d)
    bt=[{"grupo":(r["grupo"] if "grupo" in r.keys() and r["grupo"] else ""),
         "label":r["label"],"appear":r["appear"],"disappear":r["disappear"],"serie":r["serie"],
         "esclavos":(r["esclavos"] if "esclavos" in r.keys() and r["esclavos"] else ""),
         "otros":(r["otros"] if "otros" in r.keys() and r["otros"] else "")}
        for r in conn.execute("SELECT * FROM botones ORDER BY orden")]
    cl={}
    for r in conn.execute("SELECT * FROM checklists"):
        cl[r["subfase"]]={"subfase":r["subfase"],"preguntas":json.loads(r["preguntas"] or "[]")}
    ins={}
    for r in conn.execute("SELECT * FROM instrucciones"):
        try: ins[r["subfase"]]={"subfase":r["subfase"],"items":json.loads(r["items"] or "[]")}
        except Exception: pass
    co=[{"id":r["id"],"ofId":r["ofId"],"ofCodigo":r["ofCodigo"],"subfase":r["subfase"],"modo":r["modo"],
         "referencia":r["referencia"],"respuestas":json.loads(r["respuestas"] or "{}"),
         "observaciones":r["observaciones"],"resultado":r["resultado"],
         "operario":r["operario"],"operarioNombre":r["operarioNombre"],"tiempoId":r["tiempoId"],
         "fecha":r["fecha"],"creado":r["creado"],
         "vinculos":json.loads((r["vinculos"] if "vinculos" in r.keys() and r["vinculos"] else "{}") or "{}")}
        for r in conn.execute("SELECT * FROM controles ORDER BY creado DESC")]
    ac=[dict(r) for r in conn.execute("SELECT * FROM activos ORDER BY inicio")]
    # Checklist de revisión de equipos (definición global) y revisiones registradas.
    rc={"preguntas":[]}
    row=conn.execute("SELECT preguntas FROM revchecklist WHERE id='global'").fetchone()
    if row:
        try: rc["preguntas"]=json.loads(row["preguntas"] or "[]")
        except Exception: rc["preguntas"]=[]
    # Checklists de revisión (varios, con niveles)
    rcl=[]
    for r in conn.execute("SELECT * FROM revchecklists"):
        try: niv=json.loads(r["niveles"] or "[]")
        except Exception: niv=[]
        try: pr=json.loads(r["preguntas"] or "[]")
        except Exception: pr=[]
        rcl.append({"id":r["id"],"niveles":niv,"preguntas":pr})
    rev=[]
    for r in conn.execute("SELECT * FROM revisiones ORDER BY actualizado DESC"):
        try: resp=json.loads(r["respuestas"] or "{}")
        except Exception: resp={}
        try: reps=json.loads(r["reparaciones"] or "[]")
        except Exception: reps=[]
        k=r.keys()
        rev.append({"id":r["id"],"serie":r["serie"],"resultado":r["resultado"],"estado":r["estado"],
                    "respuestas":resp,"observaciones":r["observaciones"],"operario":r["operario"],
                    "operarioNombre":r["operarioNombre"],"fecha":r["fecha"],"creado":r["creado"],
                    "actualizado":r["actualizado"],"reparaciones":reps,"reparacionActiva":r["reparacionActiva"],
                    "ofId":(r["ofId"] if "ofId" in k else ""),"ofCodigo":(r["ofCodigo"] if "ofCodigo" in k else ""),
                    "checklistId":(r["checklistId"] if "checklistId" in k else "")})
    com=[{"id":r["id"],"ofId":r["ofId"],"ofCodigo":r["ofCodigo"],"subfase":r["subfase"],"referencia":r["referencia"],
          "texto":r["texto"],"operario":r["operario"],"operarioNombre":r["operarioNombre"],"fecha":r["fecha"],"creado":r["creado"],
          "alcance":(r["alcance"] if "alcance" in r.keys() and r["alcance"] else "unidad")}
         for r in conn.execute("SELECT * FROM comentarios ORDER BY creado DESC")]
    return jsonify({"user":me,"usuarios":us,"ofs":ofs,"tiempos":ti,"botones":bt,"checklists":cl,"instrucciones":ins,"controles":co,"activos":ac,
                    "revcheck":rc,"revchecklists":rcl,"revisiones":rev,"comentarios":com,
                    "sync":{"ultima":get_meta("ultima_sync"),"resultado":get_meta("ultima_sync_result"),
                            "horas":HORAS_SYNC}})

@app.post("/api/save")
def api_save():
    me=user_by_token()
    if not me: return jsonify({"error":"no-auth"}),401
    d=request.get_json(force=True); coll=d.get("coll"); doc=d.get("doc") or {}
    with db_lock:
        c=conn.cursor()
        if coll=="ofs":
            c.execute("""INSERT INTO ofs(id,eje,serie,codigo,articulo,descripcion,cantidad,estado,partes,series,updated)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?)
                         ON CONFLICT(id) DO UPDATE SET articulo=excluded.articulo,descripcion=excluded.descripcion,
                           cantidad=excluded.cantidad,estado=excluded.estado,partes=excluded.partes,
                           series=excluded.series,codigo=excluded.codigo,updated=excluded.updated""",
                      (doc.get("id"),doc.get("eje",""),doc.get("serie",""),doc.get("codigo",""),
                       doc.get("articulo",""),doc.get("descripcion",""),doc.get("cantidad",0),doc.get("estado","Pendent"),
                       json.dumps(doc.get("partes",[]),ensure_ascii=False),
                       json.dumps(doc.get("series",[]),ensure_ascii=False),now_iso()))
        elif coll=="usuarios":
            usuario=(doc.get("usuario") or "").strip().lower()
            # La contraseña llega como 'pin' en texto; se guarda SOLO su hash.
            # Si no viene 'pin' (p. ej. al editar nombre/rol o activar), se conserva la actual.
            h = sha256(usuario+":"+str(doc.get("pin"))) if doc.get("pin") else None
            c.execute("""INSERT INTO usuarios(usuario,nombre,rol,activo,hash) VALUES(?,?,?,?,?)
                         ON CONFLICT(usuario) DO UPDATE SET nombre=excluded.nombre,rol=excluded.rol,
                           activo=excluded.activo,hash=COALESCE(excluded.hash,usuarios.hash)""",
                      (usuario,doc.get("nombre"),doc.get("rol"),1 if doc.get("activo",True) else 0,h))
        elif coll=="tiempos":
            c.execute("""INSERT OR REPLACE INTO tiempos(id,ofId,ofCodigo,operario,operarioNombre,inicio,fin,segundos,fecha,horaIni,subfase,unidades,reproceso,reprocesos,es_reproceso,referencia,fin_tipo)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (doc.get("id"),doc.get("ofId"),doc.get("ofCodigo"),doc.get("operario"),doc.get("operarioNombre"),
                       doc.get("inicio"),doc.get("fin"),doc.get("segundos"),doc.get("fecha"),doc.get("horaIni"),doc.get("subfase",""),doc.get("unidades"),
                       doc.get("reproceso",0),json.dumps(doc.get("reprocesos",[]),ensure_ascii=False),(1 if doc.get("es_reproceso") else 0),
                       doc.get("referencia",""),doc.get("fin_tipo","")))
        elif coll=="checklists":
            # Definición del checklist de una subfase (solo calidad / OT / administración).
            if me["rol"] not in ("administracio","qualitat","oficina_tecnica"):
                return jsonify({"error":"No tienes permiso para editar checklists."}),403
            sub=(doc.get("subfase") or "").strip()
            if not sub: return jsonify({"error":"subfase vacía"}),400
            c.execute("""INSERT INTO checklists(subfase,preguntas,updated) VALUES(?,?,?)
                         ON CONFLICT(subfase) DO UPDATE SET preguntas=excluded.preguntas,updated=excluded.updated""",
                      (sub, json.dumps(doc.get("preguntas",[]),ensure_ascii=False), now_iso()))
        elif coll=="instrucciones":
            if me["rol"] not in ("administracio","oficina_tecnica"):
                return jsonify({"error":"Solo Oficina técnica o Administración pueden editar instrucciones."}),403
            sub=(doc.get("subfase") or "").strip()
            if not sub: return jsonify({"error":"subfase vacía"}),400
            c.execute("""INSERT INTO instrucciones(subfase,items,updated) VALUES(?,?,?)
                         ON CONFLICT(subfase) DO UPDATE SET items=excluded.items,updated=excluded.updated""",
                      (sub, json.dumps(doc.get("items",[]),ensure_ascii=False), now_iso()))
        elif coll=="controles":
            # Checklist rellenado por el operario al parar producción.
            c.execute("""INSERT OR REPLACE INTO controles(id,ofId,ofCodigo,subfase,modo,referencia,respuestas,
                           observaciones,resultado,operario,operarioNombre,tiempoId,fecha,creado,vinculos)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (doc.get("id"),doc.get("ofId"),doc.get("ofCodigo"),doc.get("subfase"),doc.get("modo"),
                       doc.get("referencia",""),json.dumps(doc.get("respuestas",{}),ensure_ascii=False),
                       doc.get("observaciones",""),doc.get("resultado",""),
                       doc.get("operario"),doc.get("operarioNombre"),doc.get("tiempoId"),
                       doc.get("fecha"),now_iso(),json.dumps(doc.get("vinculos",{}),ensure_ascii=False)))
        elif coll=="revchecklist":
            # (Compatibilidad) checklist de revisión único antiguo.
            if me["rol"] not in ("administracio","qualitat"):
                return jsonify({"error":"Solo Calidad o Administración pueden editar el checklist de revisión."}),403
            c.execute("""INSERT INTO revchecklist(id,preguntas,updated) VALUES('global',?,?)
                         ON CONFLICT(id) DO UPDATE SET preguntas=excluded.preguntas,updated=excluded.updated""",
                      (json.dumps(doc.get("preguntas",[]),ensure_ascii=False), now_iso()))
        elif coll=="revchecklists":
            # Checklist de revisión (con niveles). Solo calidad / administración.
            if me["rol"] not in ("administracio","qualitat"):
                return jsonify({"error":"Solo Calidad o Administración pueden editar los checklists de revisión."}),403
            rid=(doc.get("id") or "").strip()
            if not rid: return jsonify({"error":"id vacío"}),400
            c.execute("""INSERT INTO revchecklists(id,niveles,preguntas,updated) VALUES(?,?,?,?)
                         ON CONFLICT(id) DO UPDATE SET niveles=excluded.niveles,preguntas=excluded.preguntas,updated=excluded.updated""",
                      (rid, json.dumps(doc.get("niveles",[]),ensure_ascii=False),
                       json.dumps(doc.get("preguntas",[]),ensure_ascii=False), now_iso()))
        elif coll=="revchecklists_delete":
            if me["rol"] not in ("administracio","qualitat"):
                return jsonify({"error":"Solo Calidad o Administración pueden borrar checklists de revisión."}),403
            c.execute("DELETE FROM revchecklists WHERE id=?", (doc.get("id") or "",))
        elif coll=="revisiones":
            # Revisión de un equipo (la rellena calidad) y reparaciones (las añaden los montadores).
            rid=(doc.get("id") or "").strip()
            if not rid: return jsonify({"error":"id vacío"}),400
            c.execute("""INSERT INTO revisiones(id,serie,resultado,estado,respuestas,observaciones,
                           operario,operarioNombre,fecha,creado,actualizado,reparaciones,reparacionActiva,
                           ofId,ofCodigo,checklistId)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                         ON CONFLICT(id) DO UPDATE SET serie=excluded.serie,resultado=excluded.resultado,
                           estado=excluded.estado,respuestas=excluded.respuestas,observaciones=excluded.observaciones,
                           operario=excluded.operario,operarioNombre=excluded.operarioNombre,fecha=excluded.fecha,
                           actualizado=excluded.actualizado,reparaciones=excluded.reparaciones,
                           reparacionActiva=excluded.reparacionActiva,ofId=excluded.ofId,ofCodigo=excluded.ofCodigo,
                           checklistId=excluded.checklistId""",
                      (rid,doc.get("serie",""),doc.get("resultado",""),doc.get("estado",""),
                       json.dumps(doc.get("respuestas",{}),ensure_ascii=False),doc.get("observaciones",""),
                       doc.get("operario"),doc.get("operarioNombre"),doc.get("fecha"),
                       doc.get("creado") or now_iso(),now_iso(),
                       json.dumps(doc.get("reparaciones",[]),ensure_ascii=False),doc.get("reparacionActiva",""),
                       doc.get("ofId",""),doc.get("ofCodigo",""),doc.get("checklistId","")))
        elif coll=="comentarios":
            # Comentario de producción (cualquier operario). Solo se crean (no se editan).
            cid=(doc.get("id") or "").strip()
            if not cid: return jsonify({"error":"id vacío"}),400
            if not (doc.get("texto") or "").strip(): return jsonify({"error":"comentario vacío"}),400
            c.execute("""INSERT OR REPLACE INTO comentarios(id,ofId,ofCodigo,subfase,referencia,texto,operario,operarioNombre,fecha,creado,alcance)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                      (cid,doc.get("ofId",""),doc.get("ofCodigo",""),doc.get("subfase",""),doc.get("referencia",""),
                       doc.get("texto",""),doc.get("operario"),doc.get("operarioNombre"),doc.get("fecha"),now_iso(),
                       doc.get("alcance","unidad")))
        else:
            return jsonify({"error":"coll desconocida"}),400
        conn.commit()
    return jsonify({"ok":True})

@app.post("/api/import_botones")
def api_import_botones():
    me=user_by_token()
    if not me or me["rol"]!="administracio": return jsonify({"error":"solo administración"}),403
    try:
        n=importar_botones(); return jsonify({"ok":True,"resultado":f"{n} botones cargados del Excel"})
    except Exception as e:
        return jsonify({"ok":False,"error":str(e)}),500

def _hms(seg):
    seg=int(seg or 0); return "%02d:%02d:%02d"%(seg//3600,(seg%3600)//60,seg%60)

def construir_excel():
    """Genera un libro Excel con los tiempos, los controles de calidad y un resumen."""
    import io, openpyxl
    from openpyxl.styles import Font
    # Mapa (subfase, idPregunta) -> texto de la pregunta, para que el checklist sea legible
    qtext={}
    for r in conn.execute("SELECT subfase,preguntas FROM checklists"):
        try:
            for q in json.loads(r["preguntas"] or "[]"):
                qtext[(r["subfase"], q.get("id"))]=q.get("texto","")
        except Exception: pass
    wb=openpyxl.Workbook()
    def encabezar(ws, cols):
        ws.append(cols)
        for c in ws[1]: c.font=Font(bold=True)
        ws.freeze_panes="A2"
    # --- Tiempos ---
    ws=wb.active; ws.title="Tiempos"
    encabezar(ws, ["Fecha","Hora inicio","Operario","OF","Subfase","Nº serie/unidad","Fin","Tiempo (hh:mm:ss)","Segundos","Unidades",
                   "Reproceso (hh:mm:ss)","Motivos reproceso","¿Es reproceso?"])
    reproc_rows=[]
    for r in conn.execute("SELECT * FROM tiempos ORDER BY inicio"):
        rk=r.keys()
        rep=(r["reproceso"] if "reproceso" in rk and r["reproceso"] is not None else 0)
        try: lista=json.loads((r["reprocesos"] if "reprocesos" in rk and r["reprocesos"] else "[]") or "[]")
        except Exception: lista=[]
        motivos="; ".join((x.get("motivo","") or "") for x in lista)
        esrep=("Sí" if ("es_reproceso" in rk and r["es_reproceso"]) else "")
        refv=(r["referencia"] if "referencia" in rk and r["referencia"] else "")
        fintipo=("Pausa" if ("fin_tipo" in rk and r["fin_tipo"]=="pausa") else ("Final" if ("fin_tipo" in rk and r["fin_tipo"]=="final") else ""))
        ws.append([r["fecha"],r["horaIni"],r["operarioNombre"],r["ofCodigo"],r["subfase"],refv,fintipo,
                   _hms(r["segundos"]), int(r["segundos"] or 0),
                   (r["unidades"] if r["unidades"] is not None else ""),
                   _hms(rep), motivos, esrep])
        for x in lista:
            reproc_rows.append([r["fecha"],r["horaIni"],r["operarioNombre"],r["ofCodigo"],r["subfase"],
                                x.get("motivo",""), _hms(x.get("segundos",0)), int(x.get("segundos",0) or 0)])
    # --- Controles de calidad ---
    ws2=wb.create_sheet("Controles calidad")
    encabezar(ws2, ["Fecha","Operario","OF","Subfase","Nº serie/unidad","Resultado","Checklist","Observaciones","Componentes"])
    for r in conn.execute("SELECT * FROM controles ORDER BY creado"):
        if (r["resultado"] or "")=="EN CURSO": continue   # pausas sin checklist
        try: resp=json.loads(r["respuestas"] or "{}")
        except Exception: resp={}
        chk="; ".join((qtext.get((r["subfase"],qid), qid)+": "+("Sí" if v=="si" else "No"))
                      for qid,v in resp.items())
        try: vinc=json.loads((r["vinculos"] if "vinculos" in r.keys() and r["vinculos"] else "{}") or "{}")
        except Exception: vinc={}
        comp="; ".join(k+": "+str(v) for k,v in vinc.items())
        ws2.append([r["fecha"],r["operarioNombre"],r["ofCodigo"],r["subfase"],r["referencia"],
                    r["resultado"],chk,r["observaciones"],comp])
    # --- Reprocesos (tiempo perdido) ---
    wsr=wb.create_sheet("Reprocesos")
    encabezar(wsr, ["Fecha","Hora","Operario","OF","Subfase","Motivo","Tiempo (hh:mm:ss)","Segundos"])
    for row in reproc_rows: wsr.append(row)
    # --- Resumen por OF y subfase ---
    ws3=wb.create_sheet("Resumen")
    encabezar(ws3, ["OF","Subfase","Nº registros","Tiempo total (hh:mm:ss)","Segundos","Unidades"])
    for r in conn.execute("""SELECT ofCodigo, subfase, COUNT(*) n, SUM(segundos) seg, SUM(COALESCE(unidades,0)) uds
                             FROM tiempos GROUP BY ofCodigo, subfase ORDER BY ofCodigo, subfase"""):
        ws3.append([r["ofCodigo"],r["subfase"],r["n"],_hms(r["seg"]),int(r["seg"] or 0),r["uds"]])
    # Anchos de columna aproximados
    for ws_ in wb.worksheets:
        for col in ws_.columns:
            w=max((len(str(c.value)) for c in col if c.value is not None), default=10)
            ws_.column_dimensions[col[0].column_letter].width=min(max(w+2,10),48)
    bio=io.BytesIO(); wb.save(bio); bio.seek(0); return bio

@app.get("/api/export")
def api_export():
    me=user_by_token()
    if not me or me["rol"]!="administracio": return jsonify({"error":"solo administración"}),403
    from flask import send_file
    try:
        bio=construir_excel()
    except Exception as e:
        return jsonify({"error":"No se pudo generar el Excel: "+str(e)}),500
    fname="ERP_Albiral_datos_"+date.today().isoformat()+".xlsx"
    return send_file(bio, as_attachment=True, download_name=fname,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.post("/api/activo")
def api_activo():
    # Registra / borra la producción activa del operario (para el módulo Tiempo real).
    me=user_by_token()
    if not me: return jsonify({"error":"no-auth"}),401
    d=request.get_json(force=True); acc=(d.get("accion") or "").lower()
    with db_lock:
        if acc=="start":
            conn.execute("""INSERT OR REPLACE INTO activos(operario,operarioNombre,ofId,ofCodigo,subfase,referencia,modo,inicio)
                            VALUES(?,?,?,?,?,?,?,?)""",
                         (me["usuario"], me["nombre"], d.get("ofId",""), d.get("ofCodigo",""),
                          d.get("subfase",""), d.get("referencia",""), d.get("modo",""), d.get("inicio") or now_iso()))
        else:
            conn.execute("DELETE FROM activos WHERE operario=?", (me["usuario"],))
        conn.commit()
    return jsonify({"ok":True})

@app.post("/api/delete_user")
def api_delete_user():
    # "Elimina" un usuario de la vista (soft-delete): no se borra de la base de datos,
    # así se conservan sus registros de tiempos y controles. Solo administración.
    me=user_by_token()
    if not me or me["rol"]!="administracio": return jsonify({"error":"solo administración"}),403
    d=request.get_json(force=True); u=(d.get("usuario") or "").strip().lower()
    if not u: return jsonify({"error":"usuario vacío"}),400
    if u=="admin": return jsonify({"error":"No se puede eliminar el usuario admin."}),400
    with db_lock:
        conn.execute("UPDATE usuarios SET eliminado=1, activo=0 WHERE lower(usuario)=?", (u,))
        conn.commit()
    # Cierra cualquier sesión abierta de ese usuario
    for tok,usr in list(tokens.items()):
        if usr==u: tokens.pop(tok, None)
    return jsonify({"ok":True})

@app.post("/api/upload")
def api_upload():
    # Sube una imagen (base64) para una pregunta de checklist. Solo calidad / OT / admin.
    me=user_by_token()
    if not me or me["rol"] not in ("administracio","qualitat","oficina_tecnica"):
        return jsonify({"error":"No tienes permiso para subir imágenes."}),403
    d=request.get_json(force=True)
    m=_re.match(r"data:(image/[A-Za-z0-9.+-]+|application/pdf);base64,(.+)$", d.get("dataUrl",""), _re.S)
    if not m: return jsonify({"error":"Archivo no válido."}),400
    mime=m.group(1).lower()
    if mime=="application/pdf":
        ext="pdf"; limite=20*1024*1024; pre="doc-"
    else:
        ext=mime.split("/")[1].replace("jpeg","jpg")
        if ext not in ("png","jpg","gif","webp"): ext="png"
        limite=6*1024*1024; pre="img-"
    try: raw=base64.b64decode(m.group(2))
    except Exception: return jsonify({"error":"Archivo no válido."}),400
    if len(raw)>limite: return jsonify({"error":"El archivo es demasiado grande (máx. %d MB)."%(limite//(1024*1024))}),400
    fname=pre+uuid.uuid4().hex[:12]+"."+ext
    with open(os.path.join(UPLOAD_DIR,fname),"wb") as f: f.write(raw)
    return jsonify({"ok":True,"url":"/static/uploads/"+fname})

@app.post("/api/sync")
def api_sync():
    me=user_by_token()
    if not me or me["rol"]!="administracio": return jsonify({"error":"solo administración"}),403
    try:
        r=sync_kais(); return jsonify({"ok":True,"resultado":f"{r['ofs']} OF · {r['series']} nº de serie nuevos"})
    except Exception as e:
        return jsonify({"ok":False,"error":str(e)}),500

# ----------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    ip_hint = "http://localhost:%d  (desde las tabletas: http://IP-DE-ESTE-PC:%d)" % (PUERTO, PUERTO)
    print("="*64)
    print(" ERP Albiral — servidor local en marcha")
    print(" Abre:", ip_hint)
    print(" Sincronización automática a las:", ", ".join(HORAS_SYNC))
    print(" Base de datos:", DB_PATH)
    print(" (Ctrl+C para parar)")
    print("="*64)
    if waitress_serve:
        waitress_serve(app, host="0.0.0.0", port=PUERTO, threads=12)
    else:
        app.run(host="0.0.0.0", port=PUERTO, threaded=True)
