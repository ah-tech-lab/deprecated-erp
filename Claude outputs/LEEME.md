# Extractor de OF de Kais (SQL Server)

Herramienta para leer las **órdenes de fabricación (OF)** desde la base de datos
de Kais (Factory evo) y exportarlas a Excel/CSV/JSON. Será la base del módulo de
lectura del ERP nuevo.

> **Solo lectura.** Estos programas únicamente ejecutan consultas `SELECT`.
> No escriben ni modifican absolutamente nada en Kais.

---

## Dónde ejecutarlo

En **un ordenador de vuestra red** que tenga acceso al servidor `SERWIN1`
(por ejemplo tu propio PC, que ya usa Kais). No funciona desde fuera de la
red de la empresa.

---

## Preparación (solo la primera vez)

1. **Python 3** instalado (marca *"Add Python to PATH"* en el instalador).

2. **Driver ODBC de SQL Server.** Si no está ya instalado, descarga de
   Microsoft *"ODBC Driver 17 for SQL Server"* (o el 18) e instálalo.

3. Abre el símbolo del sistema (CMD) en esta carpeta y ejecuta:

   ```
   pip install -r requirements.txt
   ```

---

## Paso 1 — Configurar la conexión

Abre `config.ini` y rellena:

- `servidor` → normalmente `SERWIN1`, o `SERWIN1\INSTANCIA` si Kais usa una
  instancia con nombre (p. ej. `SERWIN1\SQLEXPRESS`).
- `base_datos` → si no sabes el nombre, **déjalo vacío** de momento.
- `autenticacion` → deja `windows` si Kais te abre sin pedir usuario/contraseña
  de SQL. Si tenéis un usuario de SQL Server, pon `sql` y rellena `usuario` y
  `contrasena`.

> Lo ideal para producción es pedir a informática un **usuario de SQL Server de
> solo lectura** dedicado a esto, en vez de usar credenciales personales.

---

## Paso 2 — Explorar (descubrir dónde están las OF)

```
python kais_explorar.py
```

- Si dejaste `base_datos` vacío, te **listará las bases de datos** disponibles.
  Copia la de Kais en `config.ini` y vuelve a ejecutar el comando.
- Cuando haya base de datos, generará el archivo **`informe_esquema_kais.xlsx`**
  con todas las tablas, columnas y las **candidatas a contener las OF**.

**Envíame ese `informe_esquema_kais.xlsx`** y con él te preparo la consulta
exacta de las OF (tablas, campos y filtro de "en marcha").

---

## Paso 3 — Extraer las OF

Una vez ajustada la consulta en `kais_extraer_of.py` (lo haremos con el informe):

```
python kais_extraer_of.py
```

Genera **`of_kais.xlsx`**, **`of_kais.csv`** y **`of_kais.json`** con las OF.

---

## Archivos de esta carpeta

| Archivo | Para qué sirve |
|---|---|
| `config.ini` | Datos de conexión (lo rellenas tú) |
| `requirements.txt` | Librerías de Python necesarias |
| `kais_conexion.py` | Conexión compartida (no hay que tocarlo) |
| `kais_explorar.py` | **Paso 2:** descubre las tablas de OF |
| `kais_extraer_of.py` | **Paso 3:** exporta las OF |

---

## Si algo falla

- **No conecta / timeout** → revisa el nombre del servidor/instancia y que el
  equipo tenga acceso de red a `SERWIN1`.
- **"Login failed"** → el usuario no tiene permiso; usa autenticación Windows o
  pide un usuario de SQL con permiso de lectura.
- **"Data source name not found" / no hay driver** → falta el driver ODBC de
  SQL Server (punto 2 de la preparación).

Cualquier mensaje de error, cópiamelo tal cual y te digo cómo resolverlo.
