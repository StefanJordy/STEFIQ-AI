source("R/dna_importer.R")
root <- tempfile("export-",tmpdir=".tmp")
dir.create(root)
src <- file.path(root,"input")
dir.create(src)
put <- function(f,...) writeLines(c(...),file.path(src,f))
put("dictionary.csv","variable,variable_original,significado,unidad,tipo_sql,origen,regla_o_limitacion",
    "peso,PESO,Weight,g,DOUBLE,source,Check units",
    "zona,ZONA,Zone,,VARCHAR,source,",
    "evento,EV,Event,,BOOLEAN,derived,")
put("annual_trends.csv","anio,bajo_peso_pct,prematuridad_pct,cesarea_pct",
    "2025,6.4,8.1,40","2026,7,,41")
put("categories_review.csv","variable,categoria,n_aprox,porcentaje_aprox","zona,A,80,40")
put("coverage_rounded.csv","anio,meses_disponibles,primer_mes,ultimo_mes,registros","2026,6,1,6,200")
put("event_map_review.csv","estratificador,categoria,desenlace,registros_aprox,evaluables_aprox,casos_aprox,porcentaje_aprox",
    "zona,A,evento,80,65,20,31")
put("joint_availability.csv","variable_1,variable_2,porcentaje_aprox","peso,evento,88")
put("numeric_summary.csv","variable,p05,mediana,p95","peso,1200,3000,4000")
put("outcomes_rounded.csv","variable,casos_aprox,evaluables_aprox,porcentaje_aprox","evento,50,180,28")
put("profile_summary.csv","variable,tipo,valores_unicos_aprox,codigo_menos_1_pct,ignorados_pct",
    "peso,numeric,40,0,2.1")
put("README.md","secret text")
put("relationships.md","private@example.invalid")
m <- list(dataset_id="demo",version="v1",layer="test",institution="example",
  unit_of_observation="record",rows=200,original_columns=2,derived_columns=1,
  period=list(start="2025-01",end="2026-06"),source_file="never-open",source_md5="private",
  repaired_records=0,deleted_records=0,imputed_records=0,validation=list(ok=TRUE),
  sharing_status="private",counts_in_context=FALSE,query_status="off")
save_meta <- function() jsonlite::write_json(m,file.path(src,"metadata.json"),auto_unbox=TRUE)
save_meta()
run <- function(name,...) importar_dna(src,file.path(root,name),"demo","v1",columnas=3,...)
ok <- run("ok")
stopifnot(ok$resultado=="candidato",ok$formato=="stefiq_r_dna_v1",
          ok$aprobacion=="pendiente",length(ok$entradas_sha256)==12)
read_candidate <- function(name) jsonlite::read_json(file.path(root,name,"candidato.privado.json"))
a <- read_candidate("ok")
topics <- function(a) vapply(a$hechos,function(h)
  if(is.list(h$valor)) h$valor$indicador else "",character(1))
stopifnot(all(names(dna_topics) %in% topics(a)),sum(topics(a)=="annual_trends")==5)
m$dataset_id <- "other"
m$version <- "export1"
save_meta()
r <- run("conflict")
stopifnot(r$resultado=="bloqueado",r$identidad$confirmacion_necesaria,
          !file.exists(file.path(root,"conflict","candidato.privado.json")))
stopifnot(run("mapped",confirmar_identidad=r$identidad$mapeo)$resultado=="candidato")
m$version <- "different"
save_meta()
stopifnot(run("stale",confirmar_identidad=r$identidad$mapeo)$resultado=="bloqueado")
m$dataset_id <- "example_registry"
m$version <- "v1"
save_meta()
registry_fixture <- function(name) importar_dna(src,file.path(root,name),"example_registry","v1",
  columnas=4L,formato="stefiq_r_dna_v1")
stopifnot(registry_fixture("wrong_size")$resultado=="bloqueado")
m$rows <- 400
m$original_columns <- 3
m$derived_columns <- 1
save_meta()
stopifnot(registry_fixture("declared")$resultado=="candidato")
put("coverage_rounded.csv","anio,meses_disponibles,primer_mes,ultimo_mes,registros","2026,12,1,12,200")
stopifnot(registry_fixture("wrong_period")$resultado=="bloqueado")
put("coverage_rounded.csv","anio,meses_disponibles,primer_mes,ultimo_mes,registros","2026,6,1,6,200")
m$rows <- 200
m$original_columns <- 2
m$derived_columns <- 1
m$dataset_id <- "demo"
m$version <- "v1"
save_meta()
put("categories_review.csv","variable,categoria,n_aprox,porcentaje_aprox","zona,B,4,2","zona,A,196,98")
put("outcomes_rounded.csv","variable,casos_aprox,evaluables_aprox,porcentaje_aprox","evento,<10,180,4")
put("numeric_summary.csv","variable,p05,mediana,p95","peso,,3000,4000")
stopifnot(run("risk")$resultado=="candidato")
b <- read_candidate("risk")
stopifnot(!any(c("categories_review","outcomes_rounded") %in% topics(b)),
  is.null(b$hechos[[which(topics(b)=="numeric_summary")]]$valor$p05))
cat(normalizePath(file.path(root,"ok","candidato.privado.json"),winslash="/"),"\n",sep="")
