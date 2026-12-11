import pyodbc

# Datos de conexión obtenidos
SERVIDOR = "SERWIN1"
USUARIO = "sa"
# Si la cuenta 'sa' tiene contraseña en tu empresa, escríbela entre las comillas.
# Si entra por autenticación de Windows sin contraseña, déjala vacía.
CONTRASENA = "" 

def probar_conexion():
    print(f"Intentando conectar al servidor '{SERVIDOR}'...")
    
    # Intentamos primero con Autenticación de Windows
    try:
        cadena_conexion = (
            f"DRIVER={{SQL Server}};"
            f"SERVER={SERVIDOR};"
            f"DATABASE=master;"
            f"Trusted_Connection=yes;"
        )
        conn = pyodbc.connect(cadena_conexion, timeout=5)
        print("\n¡Conexión con Autenticación de Windows exitosa!")
    except Exception as e1:
        print(f"\nNo se pudo conectar con Autenticación de Windows: {e1}")
        print("Intentando con usuario 'sa'...")
        try:
            cadena_conexion = (
                f"DRIVER={{SQL Server}};"
                f"SERVER={SERVIDOR};"
                f"DATABASE=master;"
                f"UID={USUARIO};"
                f"PWD={CONTRASENA};"
            )
            conn = pyodbc.connect(cadena_conexion, timeout=5)
            print("\n¡Conexión con usuario 'sa' exitosa!")
        except Exception as e2:
            print(f"\nError al conectar con usuario 'sa': {e2}")
            return

    # Si la conexión ha tenido éxito, listamos las bases de datos
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sys.databases")
        print("\n--- BASES DE DATOS ENCONTRADAS EN SERWIN1 ---")
        for row in cursor.fetchall():
            # Filtramos bases de datos del sistema estándar
            if row[0] not in ['master', 'tempdb', 'model', 'msdb']:
                print(f" -> {row[0]}")
        print("---------------------------------------------")
        conn.close()
    except Exception as e:
        print(f"Error al listar bases de datos: {e}")

if __name__ == "__main__":
    probar_conexion()