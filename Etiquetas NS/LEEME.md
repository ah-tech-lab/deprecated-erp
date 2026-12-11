# Etiquetas de nº de serie

Imprime en la Zebra (ZPL) las etiquetas 60 x 40 mm de todos los nº de serie de una OF, leyendo Kais en modo solo lectura.

## Primera vez
1. Doble clic en `Instalar_dependencias.bat`.
2. Copia el logo de Albiral en esta carpeta con el nombre `Logo Albiral.png` (el de AH ya está).
3. Doble clic en `Iniciar_Etiquetas.bat`.

## Uso
1. Escribe la OF (`2026/1/359` o solo `359`) y pulsa **Buscar** (o Intro).
   Si hay varias OF con ese número, el programa pregunta cuál.
2. Se rellenan la referencia y la descripción de la OF (se pueden editar) y la lista de nº de serie.
3. Elige logo (AH / Albiral), escribe tensión y potencia, y las copias por etiqueta.
4. Deja seleccionados los nº de serie a imprimir (por defecto, todos).
5. **Vista previa** para comprobar y **Imprimir**.

Las copias salen seguidas: con 2 copias, 132072, 132072, 132073, 132073…

## Contenido del QR
`(93)<referencia>(92)<nº de serie>(91)<descripción>`

## De dónde salen los datos
- OF: tabla `PrOrdFab` (referencia = `art_codi`, descripción = `Ofa_DescrArtic`).
- Nº de serie: matrículas de la tabla `Matric`, enlazadas por ejercicio + serie + nº de OF (`mtc_documentoentrada`) y artículo.

## Ajustes (`config.ini`)
- Tamaño de etiqueta, resolución por defecto (203/300 dpi) y nombres de los logos.
- Impresora por IP si la Zebra no está instalada en Windows.
- **Guardar ZPL…** genera el fichero sin imprimir (útil para pruebas).
