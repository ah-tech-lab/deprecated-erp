# ERP Albiral — Servidor local (primer ejemplo real)

Aplicación web que corre en **tu ordenador**, con **base de datos local** (archivo
`erp.db`), accesible desde el PC y hasta 5 tabletas por el navegador. Sincroniza
las OF y los números de serie de **Kais** automáticamente a las **06:00** y **10:00**
(y con el botón "Sincronizar ahora"), y guarda todo lo que introducen los operarios.

> No depende de Claude. Todo se ejecuta en tu red. De Kais **solo lee** (SELECT).

---

## 1. Preparación (solo la primera vez, en el PC servidor)

1. **Python 3** instalado (marca *"Add Python to PATH"*).
2. **Driver ODBC de SQL Server** (para la sincronización con Kais). Si Kais ya
   funciona en ese PC, lo normal es que esté. Si no, instala *"ODBC Driver 17 for
   SQL Server"* de Microsoft.
3. Doble clic en **`Instalar_dependencias.bat`** (o en una ventana de CMD en esta
   carpeta: `pip install -r requirements.txt`).

## 2. Arrancar el servidor

Doble clic en **`Iniciar_ERP.bat`** (o `python server.py`). Déjalo abierto: esa
ventana es el servidor. Para pararlo, ciérrala o pulsa Ctrl+C.

## 3. Abrir la aplicación

- **En el propio PC:** navegador → `http://localhost:8000`
- **En las tabletas (misma red/WiFi):** `http://IP-DEL-PC:8000`
  - Averigua la IP del PC con `ipconfig` (es algo como `192.168.0.45`).
  - La primera vez, Windows puede pedir permitir el acceso en el **cortafuegos**:
    acéptalo (redes privadas).
  - Truco: crea un acceso directo a esa dirección en la pantalla de inicio de la tableta.

## 4. Primera carga de datos

Entra como **admin / 1234**, ve a **Administración → Sincronización con Kais** y
pulsa **"Sincronizar ahora"**. Descargará las OF (no cerradas) del año configurado
y sus números de serie. A partir de ahí se repite solo a las 06:00 y 10:00.

## Usuarios de ejemplo

| Usuario | Contraseña | Rol |
|---|---|---|
| admin | 1234 | Administración |
| tecnic1 | 2222 | Oficina técnica |
| qualitat1 | 3333 | Calidad |
| operari1 | 1111 | Operario |

(Crea y gestiona los reales desde **Administración → Usuarios**.)

## Configuración (`config.ini`)

- `puerto` — puerto del servidor (por defecto 8000).
- `horas_sync` — horas de sincronización automática (p. ej. `06:00,10:00`).
- `ejercicios` — años de OF a sincronizar (p. ej. `2026`).
- Sección `[conexion]` — datos de conexión a Kais.

## A tener en cuenta

- El **PC servidor debe estar encendido** a las 06:00 y 10:00 para la sincronización
  automática (si no, se hará en el siguiente arranque / al pulsar el botón).
- Todos los datos están en **`erp.db`**. Haz **copias de seguridad** de ese archivo.
- **Seguridad:** la conexión a Kais usa el usuario `sa`. Pide a informática un
  **usuario de SOLO LECTURA** y cámbialo en `config.ini`.
- Esto es el primer ejemplo real con SQLite (vale de sobra para el PC + 5 tabletas).
  Para ~30 usuarios concurrentes migraremos a un servidor de base de datos.
