# STEFIQ AI v0.5.1 — Dataset DNA Importer

Herramienta de custodia externa. El script [dna_importer.R](../R/dna_importer.R) no carga el proyecto, no consulta bases ni invoca servicios externos. Trabaja con doce nombres fijos. No se ejecuta al cargarlo. El candidato y el informe siguen siendo privados incluso cuando todas las comprobaciones pasan.

## RStudio en el equipo del investigador

1. Usa una sesión local limpia de RStudio fuera de Codex, sin red ni sincronización, sin restaurar .RData ni guardar el espacio de trabajo. Revisa el script y copia únicamente ese archivo a una carpeta privada, por ejemplo `C:/STEFIQ-local/dna_importer.R`. Mantén el directorio de resultados fuera del proyecto y del alcance del modelo.
2. Comprueba que los doce nombres corresponden a agregados y documentación reales, sin enlaces, archivos sustituidos, unidades remotas ni filas individuales. El código no puede certificar que un CSV mal rotulado sea agregado. No apuntes al maestro ni a su carpeta. No edites entradas durante la ejecución.
3. Ejecuta en la consola de RStudio. Se sustituye solo el script externo, sin tocar carpetas de resultados. El ejemplo requiere jsonlite y digest ya disponibles.

```r
stopifnot(requireNamespace("jsonlite", quietly=TRUE),
          requireNamespace("digest", quietly=TRUE))
origen <- "R/dna_importer.R"
destino <- "C:/STEFIQ-local/dna_importer.R"
stopifnot(file.copy(origen, destino, overwrite=TRUE))
stopifnot(identical(digest::digest(file=origen, algo="sha256"),
                    digest::digest(file=destino, algo="sha256")))
source("C:/STEFIQ-local/dna_importer.R", encoding="UTF-8")
entrada <- "C:/STEFIQ-local/example_registry/dna_v1"
nueva_salida <- function() tempfile("revision-dna-", tmpdir="C:/STEFIQ-local")
salida <- nueva_salida()
ejecutar <- function(salida, confirmacion=NULL) importar_dna(
  entrada, salida, id="example_registry", version="v1", columnas=4L,
  formato="stefiq_r_dna_v1", confirmar_identidad=confirmacion)
revision <- ejecutar(salida)
print(salida)
print(revision$resultado)
print(revision$identidad)
print(revision$alertas)
print(revision$cabeceras)
```

4. Abre localmente `revision.privado.json`. Si el resultado es bloqueado, no hay candidato válido. Examina los nombres de archivo, las cabeceras originales y los campos faltantes. Ajusta solo equivalencias que puedas documentar. La ubicación de cada fila es el ordinal del registro de datos sin cabecera, o la línea para Markdown. Las listas de filas se limitan a las primeras 100 por alerta.
5. Si la identidad difiere, verifica localmente dataset_id y version de la exportación, capa, fuente, unidad, periodo, dimensiones, políticas de divulgación y destino. Solo si has comprobado que el mapeo es correcto, ejecuta el bloque separado. La confirmación vincula los bytes de metadata.json al destino y no aprueba la divulgación.

```r
stopifnot(isTRUE(revision$identidad$confirmacion_necesaria))
mapeo <- revision$identidad$mapeo
print(mapeo)
stopifnot(identical(readline("Escribe CONFIRMO si verificaste el mapeo: "), "CONFIRMO"))
salida <- nueva_salida()
revision <- ejecutar(salida, mapeo)
print(salida)
print(revision$resultado)
print(revision$alertas)
```

## Formato stefiq_r_dna_v1

Se reconoce automáticamente por las siete columnas de dictionary.csv o se selecciona explícitamente como arriba. Las nueve cabeceras deben coincidir con dna_v1_schema sin duplicados. Cada indicador queda pendiente de revisión dentro del candidato privado. Su valor lleva el nombre de la tabla en indicador. La huella y la aprobación de Gold siguen siendo obligatorias. Revisar todos los indicadores antes de permitir cualquier traslado. Si faltan garantías, retener el candidato completo.

| Tabla | Interpretación |
|---|---|
| dictionary | significado define la variable. tipo_sql se mapea explícitamente a una escala provisional inferida. INTEGER puede codificar categorías. Revisar antes de usar. Se filtran unidad, origen y regla. No se copian nombres originales |
| annual_trends | Una observación por año y serie disponible, con el porcentaje publicado y denominador null |
| categories_review | grupo, n_aprox y porcentaje_aprox. Sin reconstruir complementos ni denominadores |
| coverage_rounded | Tiempo, meses presentes, primero, último y registros publicados. Meses enteros de 1 a 12. No se garantiza precisión exacta ni exhaustividad |
| event_map_review | Estratificador y desenlace en ese orden, grupo y cantidades aproximadas. Se retiene la tabla cuando el complemento de evaluables es inferior a diez, incluso cero |
| joint_availability | Dos variables, porcentaje_aprox y denominador null |
| numeric_summary | p05, p50 y p95. Los ausentes quedan en null. Sin tamaño muestral verificable, revisar riesgo de extremos |
| outcomes_rounded | Casos, evaluables y porcentaje aproximados. No se recalcula la proporción |
| profile_summary | Calidad. Tipo, cardinalidad y porcentajes de códigos no implican ausencia ni desenlace |

Los campos con sufijo aprox se conservan como aproximados. Para los demás se mantiene la precisión declarada por el exportador sin atribuir exactitud adicional. Las celdas vacías no son ceros. Un marcador de supresión no numérico en un recuento obligatorio retiene la tabla. Se comparan diferencias próximas de recuentos con iguales variables. Las relaciones entre tablas con distintas claves, totales externos y errores de redondeo requieren revisión manual. Evitar liberar porcentajes que permitan recuperar celdas suprimidas.

El adaptador no interpreta estructuras desconocidas de period, validation ni políticas. Verificar localmente enero de 2025 a junio de 2026. Para example_registry.v1 se rechazan discrepancias numéricas de filas y columnas, años fuera de la ventana y último mes numérico posterior a junio de 2026. Se omiten source_file, source_md5 y ambos Markdown completos. No se abre ninguna ruta de los metadatos.

## Formato clásico y mapas personalizados

Para el formato clásico guarda el mapeo en un script local reutilizable. A la izquierda va el campo normalizado y a la derecha la cabecera original exacta. En tipos, la izquierda representa el valor original y la derecha el tipo confirmado. Este ejemplo es artificial.

```r
mapas <- list(
  dictionary.csv=c(variable="Campo", tipo="Clase", definicion="Etiqueta"),
  annual_trends.csv=c(variable="Indicador", grupo="Periodo",
                      n="Numerador", denominador="Poblacion")
)
tipos <- c(binary="binaria", categorical="categoria")
salida <- nueva_salida()
revision <- importar_dna(entrada, salida, "example_registry", "v1",
                          mapas=mapas, tipos=tipos, columnas=4L)
print(revision$resultado)
print(revision$alertas)
```

Elige `separador=";"` si corresponde para todo el lote. Cada corrida exige una ruta de salida nueva con padre existente. La inspección de CSV comienza por la cabecera. Un formato ancho, denominadores ausentes, múltiples columnas para cruces o una codificación diferente pueden requerir adaptar el exportador de agregados en R. Nunca rellenar con el total general sin justificarlo. Conservar el mapeo junto al informe para repetir la conversión en otras versiones.

## Contrato de entrada clásico

CSV UTF-8 con cabecera, coma por defecto y punto decimal. Cada archivo admite hasta 10 MB. Máximo 50 000 registros por CSV. Se omiten tablas estadísticas de más de 1 000 filas. Los nombres de variable se normalizan a minúsculas, con letras ASCII, números y guion bajo, empezando por letra. Los duplicados normalizados bloquean. El número de columnas declarado es un máximo, pues el perfil puede ser parcial.

| Archivo | Campos o tratamiento |
|---|---|
| dictionary.csv | variable, tipo, definicion y opcionalmente especiales. Tipos categoria, intervalo, periodo, binaria o continua. Sin inferir códigos |
| annual_trends.csv | variable, grupo, n, denominador. Tema tiempo |
| categories_review.csv | Mismos campos. Tema frecuencias |
| coverage_rounded.csv | Mismos campos. Tema geografia. Verificar que se trata de cobertura geográfica antes de utilizar |
| outcomes_rounded.csv | Mismos campos. Tema eventos |
| profile_summary.csv | Mismos campos. Tema calidad |
| joint_availability.csv | Mismos campos. Dos o más nombres separados por barra vertical en variable |
| numeric_summary.csv | variable, n, p25, p50, p75. Se excluyen mínimos y máximos |
| event_map_review.csv | variable y definicion documentada, o los cuatro campos de recuento si no existe definicion |
| metadata.json | Objeto. Si hay id o version deben coincidir. Se conservan unidad, inicio y fin textuales o unit, start y end |
| README.md | Solo líneas marcadas literalmente con `STEFIQ: ` como restricciones documentadas |
| relationships.md | Mismo marcador para relaciones documentadas |

También se admiten los alias explícitos de dna_headers, entre ellos variable_name, type, definition, special_codes, count, denominator, group, median, q1 y q3. Campos adicionales se omiten con aviso. El texto narrativo no marcado permanece fuera del candidato. Si se necesita incorporarlo, marcar únicamente frases revisadas en una copia privada de los agregados. No se deduce que una relación sea causal. Los recuentos redondeados requieren confirmar la base de redondeo y el significado del denominador antes de aprobarlos. Un porcentaje no es un recuento.

## Qué revisar

- El informe incluye estado pendiente, fecha UTC, cabeceras, mapas, hashes de archivos procesados, advertencias y huella del candidato. Los valores desconocidos no se imputan. Las variables con tipos sin mapear se omiten. Los códigos especiales retenidos se indican como información no verificable. Todas las variables quedan con consultable=false.
- Revisar texto libre, definiciones, identificadores indirectos, fórmulas, etiquetas y combinaciones únicas. El filtro es heurístico y puede producir falsos positivos o dejar pasar datos sensibles. No detecta automáticamente todos los nombres ni instrucciones incrustadas.
- En recuentos se exige denominador de al menos 30 y 10 casos y no casos. Una fila inválida suprime toda la tabla. Se retienen como máximo 50 filas por variable en tablas agrupadas. Se buscan diferencias de 1 a 9 entre recuentos con iguales variables y denominador. Los cuantiles deben ser finitos y ordenados con n de al menos 30. Verificar plausibilidad por variable, riesgo de inferencia con otras versiones, cruces y totales publicados. No hay garantía de anonimización.
- El candidato solo contiene id, version, variables y hechos. Debe medir menos de 2 MB. Una salida parcial exige revisar qué se omitió, periodos, población, cobertura y correspondencia con el diccionario y el contrato de Profile. La prueba cruzada sintética no valida el esquema real del registro sintético.

## Huella y aprobación posterior

```r
stopifnot(identical(revision$resultado, "candidato"))
archivo <- file.path(salida, "candidato.privado.json")
huella <- dna_sha256(archivo)
stopifnot(identical(huella, revision$sha256))
print(huella)
```

El hash comprueba integridad. El investigador debe autorizar expresamente la divulgación al modelo en un acta privada con versión, fecha, responsable, restricciones y huella. Si cambia el contenido, repetir conversión y revisión. No enviar al modelo el informe ni candidatos pendientes.

Solo tras aprobación, seguir [alta del registro sintético](DATA.md). El custodio coloca exclusivamente los bytes aprobados como gold/example_registry.v1.json, vuelve a comparar SHA-256, registra la decisión en gold/aprobaciones.json y ejecuta la validación de Profile. El importador nunca modifica el catálogo, concede permisos de consulta ni realiza esa copia. La reutilización con fuentes suspendidas queda pendiente de autorización y revisión específica.
