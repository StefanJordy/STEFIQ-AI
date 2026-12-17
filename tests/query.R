source("R/query.R")
run <- function(){
  args <- commandArgs(trailingOnly=TRUE)
  policy <- parse_file("tests/politica_demo.json")
  generated <- if(length(args)) parse_file(args[1]) else NULL
  tmp <- tempfile(tmpdir=".tmp")
  stopifnot(dir.create(tmp))
  old <- setwd(tmp)
  on.exit(setwd(old))
  con <- DBI::dbConnect(duckdb::duckdb(shared_home=FALSE))
  DBI::dbExecute(con,paste("COPY (SELECT i%2 AS evento, (i//2)%2 AS zona,",
    "2019+(i//2)%2 AS periodo, (i//2)%2 AS banda,",
    "CASE WHEN i<40 THEN NULL ELSE i END AS medida FROM range(120) t(i))",
    "TO 'maestro.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)"))
  DBI::dbDisconnect(con,shutdown=TRUE)
  p <- policy
  request <- function(op,...) list(id="demo",version="v1",operacion=op,variables=list(...))
  q <- request("eventos","evento")
  if(length(args)) {
    stopifnot(identical(generated,q))
    q <- generated
  }
  fails <- function(expr) inherits(try(force(expr),silent=TRUE),"try-error")
  for(bad in list(request("filas"),request("eventos","evento; DROP TABLE z"),
      request("eventos","id"),request("eventos","zona"),request("conjunta","zona"),
      request("estratos","evento","zona","periodo"),c(q,list(sql="SELECT *"))))
    stopifnot(fails(validate_query(p,bad)))
  for(a in list(q,request("poblacion"),request("frecuencia","zona"),
       request("distribucion","banda"),request("tendencia","evento","periodo"),
       request("estratos","evento","zona"),request("inclusion","evento"),
       request("conjunta","evento","medida"))){
    x <- validate_query(p,a)
    d <- protect(aggregate_query(x,a$operacion),a$operacion)
    stopifnot(!is.null(d),sum(d$n)==120,sum(d$casos)==switch(a$operacion,
      conjunta=80,eventos=60,inclusion=60,tendencia=60,estratos=60,120))
  }
  for(pair in list(c(29,15),c(60,9),c(60,51)))
    stopifnot(is.null(protect(data.frame(grupo=1:2,n=c(60,pair[1]),
      casos=c(30,pair[2]),invalidos=0),"estratos")))
  jsonlite::write_json(p,"politica.json",auto_unbox=TRUE)
  jsonlite::write_json(q,"solicitud.json",auto_unbox=TRUE)
  result <- broker()
  stored <- parse_file(paste0(result$hash,".privado.json"))
  stopifnot(result$tabla$casos==60,stored$estado=="revision_pendiente",
            stored$tabla[[1]]$n==120,stored$tabla[[1]]$casos==60,fails(broker()))
  jsonlite::write_json(request("inclusion","evento"),"solicitud.json",auto_unbox=TRUE)
  stopifnot(fails(broker()))
  jsonlite::write_json(request("frecuencia","zona"),"solicitud.json",auto_unbox=TRUE)
  stopifnot(nrow(broker()$tabla)==2)
  print(sessionInfo())
}
run()
