# Ejecutar solo en el entorno del custodio. La petición nunca contiene rutas.
check <- function(cond) {
  if (!isTRUE(cond)) stop("Contrato rechazado", call. = FALSE)
}
fields <- function(x, keys) {
  check(is.list(x) && !anyDuplicated(names(x)) && setequal(names(x), keys))
}
code <- function(x) is.character(x) && length(x)==1L && !is.na(x) &&
  grepl("^[a-z][a-z0-9_]{0,39}$", x, perl=TRUE) && !grepl("[^a-z0-9_]",x)
parse_file <- function(path) {
  check(file.info(path)$size <= 65536)
  s <- paste(readLines(path, warn=FALSE, encoding="UTF-8"), collapse="\n")
  check(jsonlite::validate(s))
  jsonlite::parse_json(s, simplifyVector=FALSE)
}
validate_query <- function(p, q) {
  fields(p, c("id","version","variables"))
  fields(q, c("id","version","operacion","variables"))
  check(code(p$id) && code(p$version) && identical(q$id,p$id) &&
        identical(q$version,p$version) && code(q$operacion))
  v <- p$variables
  check(length(v)>0 && length(names(v))==length(v) && !anyDuplicated(names(v)) &&
        all(vapply(names(v),code,logical(1))))
  for (t in v) check(code(t) && t %in% c("categoria","intervalo","binaria","periodo","continua"))
  x <- q$variables
  check(is.list(x) && is.null(names(x)) && length(x)<=5 && all(vapply(x,code,logical(1))))
  x <- unname(vapply(x,identity,character(1)))
  check(!anyDuplicated(x) && all(x %in% names(v)))
  templates <- list(frecuencia="categoria", distribucion="intervalo",
                    inclusion="binaria", eventos="binaria", poblacion=character(),
                    tendencia=c("binaria","periodo"), estratos=c("binaria","categoria"))
  op <- q$operacion
  types <- unname(vapply(v[x],identity,character(1)))
  check(if(op=="conjunta") length(x)>=2 else op %in% names(templates) &&
          identical(types,templates[[op]]))
  x
}

aggregate_query <- function(x, op) {
  file <- normalizePath("maestro.parquet",winslash="/",mustWork=TRUE)
  check(!grepl("[*?\\[\\]]",file,perl=TRUE) && !startsWith(file,"//"))
  con <- DBI::dbConnect(duckdb::duckdb(shared_home=FALSE,config=list(autoinstall_known_extensions="false",
    autoload_known_extensions="false",allow_unsigned_extensions="false", max_temp_directory_size="0B")))
  on.exit(DBI::dbDisconnect(con,shutdown=TRUE))
  path <- as.character(DBI::dbQuoteString(con,file))
  DBI::dbExecute(con,paste0("SET allowed_paths = [",path,"]"))
  DBI::dbExecute(con,"SET enable_external_access=false")
  cols <- as.character(DBI::dbQuoteIdentifier(con,x))
  group <- if(op %in% c("frecuencia","distribucion")) cols[1] else
    if(op %in% c("tendencia","estratos")) cols[2] else "CAST(0 AS INTEGER)"
  event <- op %in% c("tendencia","estratos","eventos","inclusion")
  hit <- if(event) paste0(cols[1]," = 1") else if(op=="conjunta")
    paste(paste0(cols," IS NOT NULL"),collapse=" AND ") else "TRUE"
  bad <- if(event) paste0(cols[1]," IS NULL OR ",cols[1]," NOT IN (0,1)") else "FALSE"
  sql <- sprintf(paste("SELECT %s AS grupo, count(*) AS n, count(*) FILTER (WHERE %s) AS casos,",
                       "count(*) FILTER (WHERE %s) AS invalidos FROM read_parquet(%s)",
                       "GROUP BY 1 ORDER BY 1 LIMIT 21"),group,hit,bad,path)
  DBI::dbGetQuery(con,sql)
}

protect <- function(d, op) {
  # Suprimir el bloque completo, incluidos totales y etiquetas.
  if(!nrow(d) || nrow(d)>20 || anyNA(d) || !is.numeric(d$grupo) ||
     any(d$grupo != floor(d$grupo) | d$grupo<0 | d$grupo>9999) ||
     any(d$invalidos>0) || any(d$n<30) ||
     (op %in% c("eventos","inclusion","conjunta","estratos","tendencia") &&
      any(d$casos<10 | d$n-d$casos<10))) return(NULL)
  d[c("grupo","n","casos")]
}

broker <- function() {
  check(dir.create("bloqueo",showWarnings=FALSE))
  on.exit(unlink("bloqueo",recursive=TRUE),add=TRUE)
  p <- parse_file("politica.json")
  q <- parse_file("solicitud.json")
  x <- validate_query(p,q)
  # Una reserva por variable en todo el historial, incluso tras supresión o fallo.
  used <- if(file.exists("historial.jsonl")) {
    lines <- readLines("historial.jsonl")
    check(length(lines)>0)
    lapply(lines,jsonlite::parse_json,simplifyVector=FALSE)
  } else list()
  for(u in used) {
    fields(u,c("fecha","hash","solicitud"))
    previous <- validate_query(p,u$solicitud)
    check(length(x)>0 && length(previous)>0 && !length(intersect(x,previous)))
  }
  check(length(used)<5)
  hash <- digest::digest(jsonlite::toJSON(q,auto_unbox=TRUE),algo="sha256",serialize=FALSE)
  record <- list(fecha=format(Sys.time(),tz="UTC",usetz=TRUE),hash=hash,solicitud=q)
  cat(jsonlite::toJSON(record,auto_unbox=TRUE),"\n",file="historial.jsonl",append=TRUE,sep="")
  d <- protect(aggregate_query(x,q$operacion),q$operacion)
  response <- c(record,list(estado=if(is.null(d)) "suprimido" else "revision_pendiente",tabla=d))
  jsonlite::write_json(response,paste0(hash,".privado.json"),auto_unbox=TRUE,null="null")
  invisible(response)
}
if(sys.nframe()==0L) broker()
