# STEFIQ 0.5.1. Source only. No database, network, approval or catalog writes.
dna_topics <- c(annual_trends="tiempo", categories_review="frecuencias",
  coverage_rounded="geografia", event_map_review="eventos",
  joint_availability="conjunta", numeric_summary="distribucion",
  outcomes_rounded="eventos", profile_summary="calidad")

dna_required <- c(paste0(c("dictionary",names(dna_topics)), ".csv"),
                  "metadata.json","README.md","relationships.md")

dna_sha256 <- function(path) digest::digest(file=path, algo="sha256",serialize=FALSE)

dna_code <- function(x) is.character(x) && length(x)==1L && !is.na(x) &&
  grepl("^[a-z][a-z0-9_]{0,39}$",x) && !grepl("[^a-z0-9_]",x)

dna_risky <- function(x) {
  any(is.na(x) | !nzchar(trimws(x)) | nchar(x)>500 |
    grepl("@|https?://|[0-9]{7}|[[:cntrl:]]|^[[:space:]]*[=+@-]|[<>]|(dni|telefono|email|nombre|direccion|documento|identificador|id)(_|$| )",
          x,ignore.case=TRUE))
}

dna_headers <- function(x, mapping) {
  if(length(mapping)){
    if(is.null(names(mapping)) || anyDuplicated(mapping) || anyDuplicated(names(mapping)) ||
       !all(mapping %in% x)) stop("mapa incompatible")
    x[match(mapping,x)] <- names(mapping)
  }
  x <- tolower(trimws(x))
  aliases <- c(name="variable",variable_name="variable",type="tipo",
    definition="definicion",description="definicion",special_codes="especiales",
    count="n",denominator="denominador",group="grupo",category="grupo",
    variables="variable",median="p50",q1="p25",q3="p75")
  i <- x %in% names(aliases)
  x[i] <- unname(aliases[x[i]])
  if(anyDuplicated(x) || any(!nzchar(x))) stop("cabeceras ambiguas")
  x
}

dna_v1_schema <- list(
  dictionary="variable variable_original significado unidad tipo_sql origen regla_o_limitacion",
  annual_trends="anio bajo_peso_pct prematuridad_pct cesarea_pct",
  categories_review="variable categoria n_aprox porcentaje_aprox",
  coverage_rounded="anio meses_disponibles primer_mes ultimo_mes registros",
  event_map_review="estratificador categoria desenlace registros_aprox evaluables_aprox casos_aprox porcentaje_aprox",
  joint_availability="variable_1 variable_2 porcentaje_aprox",
  numeric_summary="variable p05 mediana p95",
  outcomes_rounded="variable casos_aprox evaluables_aprox porcentaje_aprox",
  profile_summary="variable tipo valores_unicos_aprox codigo_menos_1_pct ignorados_pct")
dna_v1_schema <- lapply(dna_v1_schema,function(s) strsplit(s," ",fixed=TRUE)[[1]])

importar_dna <- function(entrada, salida, id, version, mapas=list(), tipos=character(),
                         separador=",", columnas=NULL, formato="auto", confirmar_identidad=NULL) {
  stopifnot(formato %in% c("auto","stefiq_r_dna_v1","clasico"))
  identity_map <- NULL
  v1 <- formato=="stefiq_r_dna_v1"
  stopifnot(dna_code(id),dna_code(version),separador %in% c(",", ";","\t"),
    !id %in% c("sinadef","inei"),
    !length(mapas) || all(names(mapas) %in% dna_required),
    !length(tipos) || (!is.null(names(tipos)) && !anyDuplicated(names(tipos))))
  local <- function(p) {
    stopifnot(is.character(p),length(p)==1L,nzchar(p),
      !grepl("^(//|\\\\\\\\|[a-zA-Z]+://)|[[:cntrl:]]",p))
    p
  }
  root <- normalizePath(local(entrada),winslash="/",mustWork=TRUE)
  parent <- normalizePath(dirname(local(salida)),winslash="/",mustWork=TRUE)
  stopifnot(dir.exists(root), !startsWith(root,"//"),!startsWith(parent,"//"),
    !startsWith(tolower(paste0(parent,"/")),tolower(paste0(root,"/"))),
    !file.exists(salida),dir.create(salida,showWarnings=FALSE))
  notes <- list()
  headers <- list()
  hashes <- list()
  add <- function(file, issue, rows=integer()) {
    notes[[length(notes)+1L]] <<- list(archivo=file,motivo=issue,
      filas=as.list(head(rows,100L)),cantidad=length(rows))
  }
  finish <- function(status,hash=NULL) {
    report <- list(importador="0.5.1",id=id,version=version,aprobacion="pendiente",
      resultado=status,fecha=format(Sys.time(),tz="UTC",usetz=TRUE),
      cabeceras=headers,entradas_sha256=hashes,alertas=notes,sha256=hash,
      formato=formato,identidad=identity_map,mapas=mapas,tipos=as.list(tipos),separador=separador)
    jsonlite::write_json(report,file.path(salida,"revision.privado.json"),
      pretty=TRUE,auto_unbox=TRUE,null="null")
    invisible(report)
  }
  inputs <- list()
  blocked <- FALSE
  for(f in dna_required) {
    path <- file.path(root,f)
    obj <- tryCatch({
      stopifnot(file.exists(path),!dir.exists(path),!nzchar(Sys.readlink(path)),
        file.size(path)>0,file.size(path)<=10000000,
        identical(normalizePath(path,winslash="/",mustWork=TRUE),path))
      read_local <- function(n=-1L) {
        lines <- readLines(path,n=n,encoding="UTF-8",warn=FALSE)
        stopifnot(all(validUTF8(lines)),any(nzchar(trimws(lines))))
        lines[1] <- sub("^\ufeff","",lines[1])
        lines
      }
      if(endsWith(f,".csv")){
        csv <- function(lines) read.table(text=lines,header=TRUE,sep=separador,quote='"',
          comment.char="",colClasses="character",check.names=FALSE,
          na.strings=NULL,row.names=NULL,fill=FALSE,stringsAsFactors=FALSE)
        t <- csv(read_local(1L))
        headers[[f]] <- as.list(names(t))
        schema <- dna_v1_schema[[sub(".csv$","",f)]]
        if(formato=="auto" && f=="dictionary.csv"){
          v1 <- setequal(names(t),schema)
          formato <- if(v1) "stefiq_r_dna_v1" else "clasico"
        }
        if(v1) stopifnot(!anyDuplicated(names(t)),setequal(names(t),schema))
        else names(t) <- dna_headers(names(t),mapas[[f]])
        need <- if(v1) schema else switch(f,"dictionary.csv"=c("variable","tipo","definicion"),
          "numeric_summary.csv"=c("variable","n","p25","p50","p75"),
          "event_map_review.csv"=if("definicion" %in% names(t))
            c("variable","definicion") else c("variable","grupo","n","denominador"),
          c("variable","grupo","n","denominador"))
        if(!all(need %in% names(t))) {
          add(f,paste("Faltan",paste(setdiff(need,names(t)),collapse=", ")))
          stop("schema")
        }
        extra <- setdiff(names(t),c(need,if(f=="dictionary.csv") "especiales"))
        if(length(extra)) add(f,"Columnas adicionales excluidas. Revisar texto, extremos y claves")
        if(any(extra %in% c("min","max","minimum","maximum","minimo","maximo")))
          add(f,"Extremos individuales omitidos")
        headers_expected <- names(t)
        t <- csv(read_local())
        if(!v1) names(t) <- dna_headers(names(t),mapas[[f]])
        stopifnot(identical(names(t),headers_expected),nrow(t)>0,nrow(t)<=50000)
        hashes[[f]] <- dna_sha256(path)
        t
      } else if(f=="metadata.json"){
        lines <- read_local()
        hashes[[f]] <- dna_sha256(path)
        s <- paste(lines,collapse="\n")
        stopifnot(jsonlite::validate(s))
        m <- jsonlite::parse_json(s,simplifyVector=FALSE)
        stopifnot(is.list(m),length(names(m))>0,!anyDuplicated(names(m)))
        headers[[f]] <- as.list(names(m))
        if(!v1) for(k in c("id","version")) if(k %in% names(m))
          stopifnot(identical(m[[k]],if(k=="id") id else version))
        add(f,"Metadatos libres excluidos. Verificar identidad, periodo, unidad y dimensiones")
        m
      } else {
        lines <- read_local()
        hashes[[f]] <- dna_sha256(path)
        add(f,"Texto libre excluido salvo lineas marcadas. Revisar manualmente",
            which(vapply(lines,dna_risky,logical(1)) & nzchar(lines)))
        lines
      }
    },error=function(e) NULL)
    if(is.null(obj)){
      add(f,"Ausente, ilegible, demasiado grande o incompatible")
      blocked <- TRUE
    } else inputs[[f]] <- obj
  }
  if(blocked) return(finish("bloqueado"))
  vars <- list()
  facts <- list()
  fact <- function(topic,x,state,value,source)
    list(tema=topic,variables=as.list(unname(x)),estado=state,valor=value,fuente=source)
  d <- inputs[["dictionary.csv"]]
  if(v1){
    m <- inputs[["metadata.json"]]
    scalar <- function(x) (is.character(x) || is.numeric(x)) && length(x)==1L &&
      !is.na(x) && nzchar(trimws(as.character(x)))
    if(!scalar(m[["dataset_id"]]) || !scalar(m[["version"]])){
      add("metadata.json","Identidad original ausente o no escalar")
      return(finish("bloqueado"))
    }
    mapping <- list(dataset_id=m[["dataset_id"]],version_exportacion=m[["version"]],
                    destino=id,version_destino=version,sha256=hashes[["metadata.json"]])
    same <- identical(mapping$dataset_id,id) && identical(mapping$version_exportacion,version)
    identity_map <- list(mapeo=mapping,confirmacion_necesaria=!same,
                         confirmado=identical(confirmar_identidad,mapping))
    if(!same && !identity_map$confirmado){
      add("metadata.json","Confirmar explicitamente el mapeo de identidad y version")
      return(finish("bloqueado"))
    }
    dims <- c("rows","original_columns","derived_columns")
    values <- vapply(dims,function(k){
      z <- m[[k]]
      if(scalar(z) && grepl("^[0-9]+$",as.character(z))) as.numeric(z) else NA_real_
    },numeric(1))
    if(anyNA(values)) add("metadata.json","Dimensiones no verificables. Revisar manualmente")
    if(!is.null(columnas) && nrow(d)!=columnas)
      add("dictionary.csv","Diccionario parcial. Contrastar con el numero esperado de columnas")
    if((id=="example_registry" && version=="v1" && any(values!=c(400,3,1),na.rm=TRUE)) ||
       (!is.null(columnas) && isTRUE(sum(values[2:3])!=columnas))){
      add("metadata.json","Dimensiones contradictorias")
      return(finish("bloqueado"))
    }
    add("metadata.json","Revisar period, sharing_status, counts_in_context y query_status. No conceden permisos")
    d$definicion <- d$significado
    d$tipo <- toupper(trimws(d$tipo_sql))
    d$tipo <- sub("^(DECIMAL|NUMERIC)[(][0-9]+, *[0-9]+[)]$","\\1",d$tipo)
    sql <- c(VARCHAR="categoria",CHAR="categoria",TEXT="categoria",STRING="categoria",
      BOOLEAN="binaria",BOOL="binaria",DATE="periodo",TIMESTAMP="periodo",
      INTEGER="continua",INT="continua",SMALLINT="continua",BIGINT="continua",
      TINYINT="continua",DOUBLE="continua",FLOAT="continua",REAL="continua",DECIMAL="continua",
      NUMERIC="continua",HUGEINT="continua",UINTEGER="continua",UBIGINT="continua")
    tipos <- c(tipos,sql[!names(sql) %in% names(tipos)])
    add("dictionary.csv","Tipo inferido del almacenamiento SQL. Verificar escalas y codigos. Se omiten nombres originales")
  }
  keys <- tolower(trimws(d$variable))
  if(anyDuplicated(keys) || (!is.null(columnas) && nrow(d)>columnas)){
    add("dictionary.csv","Variables duplicadas o exceso de columnas")
    return(finish("bloqueado"))
  }
  for(i in seq_len(nrow(d))){
    k <- keys[i]
    type <- trimws(d$tipo[i])
    if(type %in% names(tipos)) type <- unname(tipos[[type]])
    if(!dna_code(k) || dna_risky(k) || dna_risky(d$definicion[i]) ||
       !type %in% c("categoria","intervalo","periodo","binaria","continua")){
      add("dictionary.csv","Nombre, texto o tipo no admitido. Variable omitida",i)
      next
    }
    special <- if("especiales" %in% names(d)) d$especiales[i] else ""
    if(dna_risky(special)){
      special <- "Sin informacion verificable"
      add("dictionary.csv","Codigos especiales desconocidos o retenidos",i)
    }
    vars[[k]] <- list(tipo=type,definicion=d$definicion[i],estado=if(v1) "inferida" else "documentada",
      fuente=paste0("dictionary.csv#",i),especiales=special,consultable=FALSE)
    if(v1) for(field in c("unidad","origen","regla_o_limitacion")){
      z <- d[[field]][i]
      if(!dna_risky(z) && nchar(z)<470 && !z %in% c("NA","NULL"))
        facts <- c(facts,list(fact("restriccion",k,"documentada",
          paste(field,z),paste0("dictionary.csv#",i))))
    }
  }
  if(!length(vars)){
    add("dictionary.csv","No hay variables compatibles. Revisar tipos y definiciones")
    return(finish("bloqueado"))
  }
  add("dictionary.csv","Revisar definiciones, codigos y etiquetas antes de divulgacion")
  meta <- inputs[["metadata.json"]]
  for(k in if(v1) "unit_of_observation" else c("unidad","inicio","fin","unit","start","end")){
    v <- meta[[k]]
    if(is.character(v) && length(v)==1L && !dna_risky(v) && nchar(v)<480)
      facts <- c(facts,list(fact(if(k %in% c("unidad","unit")) "restriccion" else "tiempo",
        character(),"documentada",paste(k,v),"metadata.json")))
  }
  for(f in c("README.md","relationships.md")){
    lines <- inputs[[f]]
    for(i in if(v1) integer() else grep("^STEFIQ: ",lines)){
      val <- substring(lines[i],9)
      if(!dna_risky(val)) facts <- c(facts,list(fact(
        if(f=="README.md") "restriccion" else "relacion",character(),
        "documentada",val,paste0(f,"#",i))))
    }
  }
  number <- function(z) {
    if(!grepl("^(0|[1-9][0-9]{0,9})$",z)) return(NA_integer_)
    suppressWarnings(as.integer(z))
  }
  seen <- list()
  if(v1){
    if(id=="example_registry" && version=="v1"){
      years <- c(inputs[["annual_trends.csv"]]$anio,inputs[["coverage_rounded.csv"]]$anio)
      coverage <- inputs[["coverage_rounded.csv"]]
      last <- suppressWarnings(as.numeric(coverage$ultimo_mes[coverage$anio=="2026"]))
      if(any(grepl("^[0-9]{4}$",years) & !years %in% as.character(2025:2026)) ||
         any(last>6,na.rm=TRUE)){
        add("coverage_rounded.csv","Periodo contradictorio con example_registry.v1")
        return(finish("bloqueado"))
      }
      add("metadata.json","Contrastar period con enero 2025 a junio 2026. No inferir exhaustividad")
    }
    facts <- c(facts,dna_v1_facts(inputs,vars,add,fact))
  }
  if(!v1) for(stem in names(dna_topics)){
    f <- paste0(stem,".csv")
    t <- inputs[[f]]
    topic <- dna_topics[[stem]]
    baseline <- seen
    block <- list()
    bad <- integer()
    if(nrow(t)>1000L){
      add(f,"Alta cardinalidad. Tabla omitida")
      next
    }
    for(i in seq_len(nrow(t))){
      row <- t[i,,drop=FALSE]
      x <- trimws(strsplit(tolower(row$variable),"|",fixed=TRUE)[[1]])
      ok <- length(x)>0 && !anyDuplicated(x) && all(x %in% names(vars)) &&
        !endsWith(row$variable,"|") && (topic!="conjunta" || length(x)>=2)
      state <- "observada"
      if(stem=="event_map_review" && "definicion" %in% names(row)){
        val <- row$definicion
        ok <- ok && !dna_risky(val)
        state <- "documentada"
      } else if(topic=="distribucion"){
        n <- number(row$n)
        q <- suppressWarnings(as.numeric(unlist(row[c("p25","p50","p75")])))
        ok <- ok && !is.na(n) && n>=30 && all(is.finite(q)) &&
          all(abs(q)<1e30) && !is.unsorted(q)
        val <- list(n=n,p25=q[1],p50=q[2],p75=q[3])
      } else {
        n <- number(row$n)
        total <- number(row$denominador)
        if(anyNA(c(n,total))) add(f,"Recuento o denominador desconocido",i)
        else if(total<30 || n<10 || total-n<10)
          add(f,"Denominador menor de 30, categoria rara o complemento menor de 10",i)
        if(dna_risky(row$grupo)) add(f,"Etiqueta potencialmente sensible",i)
        ok <- ok && !dna_risky(row$grupo) && !anyNA(c(n,total)) &&
          total>=30 && n>=10 && total-n>=10
        if(ok){
          key <- paste(paste(sort(x),collapse="|"),total,sep=":")
          previous <- seen[[key]]
          delta <- abs(previous-n)
          if(any(delta>0 & delta<10)){
            add(f,"Posible reconstruccion por diferencia de recuentos. Bloque omitido",i)
            ok <- FALSE
          }
          seen[[key]] <- c(previous,n)
        }
        val <- list(grupo=row$grupo,n=n,denominador=total)
      }
      if(!ok) bad <- c(bad,i) else
        block[[length(block)+1L]] <- fact(topic,x,state,val,paste0(f,"#",i))
    }
    if("grupo" %in% names(t) && any(table(t$variable)>50))
      bad <- seq_len(nrow(t))
    if(length(bad)){
      seen <- baseline
      add(f,"Tabla suprimida por celda pequena, complemento, texto, cardinalidad, variable o valor invalido",bad)
    } else facts <- c(facts,block)
  }
  add("global","Revisar diferencias y reconstruccion entre tablas, versiones y fuentes. Sin garantia de anonimato")
  if(!length(facts)) return(finish("bloqueado"))
  candidate <- list(id=id,version=version,variables=vars,hechos=facts)
  s <- jsonlite::toJSON(candidate,auto_unbox=TRUE,digits=NA,null="null",pretty=TRUE)
  if(nchar(enc2utf8(s),type="bytes")>1999990 || !jsonlite::validate(s)){
    add("global","JSON invalido o demasiado grande")
    return(finish("bloqueado"))
  }
  dest <- file.path(salida,"candidato.privado.json")
  writeBin(charToRaw(enc2utf8(s)),dest)
  finish("candidato",dna_sha256(dest))
}

# Keep the exported precision in field names. Only private, reviewable facts.
dna_v1_facts <- function(inputs,vars,add,fact){
  out <- list()
  seen <- list()
  parse <- function(z,integer=FALSE){
    z <- trimws(z)
    if(z %in% c("","NA","NULL","NaN")) return(NULL)
    pattern <- if(integer) "^[0-9]+$" else "^-?[0-9]+([.][0-9]+)?$"
    if(!grepl(pattern,z)) stop("suprimido o no numerico")
    v <- as.numeric(z)
    if(!is.finite(v) || abs(v)>=1e30 || (integer && v>2147483647)) stop("fuera de rango")
    if(integer) as.integer(v) else v
  }
  required <- function(v){
    if(is.null(v)) stop("cantidad desconocida")
    v
  }
  for(stem in names(dna_topics)){
    f <- paste0(stem,".csv")
    t <- inputs[[f]]
    if(nrow(t)>1000 || ("categoria" %in% names(t) &&
        any(table(if(stem=="categories_review") t$variable else t$estratificador)>50))){
      add(f,"Alta cardinalidad. Tabla retenida")
      next
    }
    topic <- if(stem=="coverage_rounded") "tiempo" else dna_topics[[stem]]
    baseline <- seen
    block <- list()
    failed <- FALSE
    for(i in seq_len(nrow(t))){
      row <- t[i,,drop=FALSE]
      ref <- paste0(f,"#",i)
      tryCatch({
        fields <- switch(stem,annual_trends=character(),coverage_rounded=character(),
          event_map_review=c("estratificador","desenlace"),
          joint_availability=c("variable_1","variable_2"),"variable")
        x <- tolower(trimws(unname(unlist(row[fields],use.names=FALSE))))
        if(!all(x %in% names(vars)) || anyDuplicated(x)) stop("referencia no verificable")
        emit <- function(z) {
          value <- c(list(indicador=stem),z)
          block[[length(block)+1L]] <<- fact(topic,x,"observada",value,ref)
        }
        num <- function(k) parse(row[[k]])
        count <- function(k) required(parse(row[[k]],TRUE))
        pct <- function(k){
          v <- num(k)
          if(!is.null(v) && (v<0 || v>100)) stop("porcentaje invalido")
          v
        }
        label <- function(k){
          z <- row[[k]]
          if(dna_risky(z) || z %in% c("NA","NULL","*","SUPRIMIDO")) stop("etiqueta retenida")
          z
        }
        if("anio" %in% names(row)){
          year <- count("anio")
          if(year<1000 || year>2999) stop("anio invalido")
        }
        if(stem=="annual_trends"){
          for(k in c("bajo_peso_pct","prematuridad_pct","cesarea_pct")){
            value <- pct(k)
            if(!is.null(value)) emit(list(anio=year,serie=k,porcentaje=value,denominador=NULL))
            else add(f,paste("Porcentaje desconocido",k),i)
          }
        } else if(stem=="numeric_summary"){
          q <- list(p05=num("p05"),p50=num("mediana"),p95=num("p95"))
          if(!length(unlist(q)) || is.unsorted(unlist(q))) stop("percentiles invalidos")
          emit(c(q,list(n=NULL)))
        } else if(stem=="joint_availability"){
          emit(list(porcentaje_aprox=required(pct("porcentaje_aprox")),denominador=NULL))
        } else if(stem=="profile_summary"){
          u <- parse(row$valores_unicos_aprox,TRUE)
          if(!is.null(u) && u<10){
            add(f,"Recuento de valores unicos pequeno retenido. Porcentajes pendientes",i)
            u <- NULL
          }
          emit(list(tipo=label("tipo"),valores_unicos_aprox=u,
            codigo_menos_1_pct=pct("codigo_menos_1_pct"),ignorados_pct=pct("ignorados_pct")))
        } else {
          if(stem=="coverage_rounded"){
            a <- count("primer_mes")
            b <- count("ultimo_mes")
            months <- count("meses_disponibles")
            n <- count("registros")
            if(a<1 || b>12 || months<1 || months>b-a+1 || n<30) stop("cobertura no verificable")
            z <- list(anio=year,meses_disponibles=months,primer_mes=a,ultimo_mes=b,registros=n)
          } else if(stem=="categories_review"){
            n <- count("n_aprox")
            if(n<10) stop("categoria rara")
            z <- list(grupo=label("categoria"),n_aprox=n,porcentaje_aprox=pct("porcentaje_aprox"),denominador=NULL)
          } else {
            n <- count("casos_aprox")
            total <- count("evaluables_aprox")
            if(total<30 || n<10 || total-n<10) stop("casos, complemento o denominador insuficientes")
            z <- list(casos_aprox=n,evaluables_aprox=total,porcentaje_aprox=pct("porcentaje_aprox"))
            if(stem=="event_map_review"){
              records <- count("registros_aprox")
              if(records<total || records-total<10) stop("complemento de evaluables insuficiente")
              z <- c(z,list(grupo=label("categoria"),registros_aprox=records))
            }
          }
          key <- paste0("v:",paste(sort(x),collapse="|"))
          diff <- abs(seen[[key]]-n)
          if(any(diff>0 & diff<10)) stop("riesgo de reconstruccion por diferencia")
          seen[[key]] <- c(seen[[key]],n)
          emit(z)
        }
      },error=function(e){
        failed <<- TRUE
        add(f,conditionMessage(e),i)
      })
    }
    if(failed){
      seen <- baseline
      add(f,"Tabla excluida por supresion complementaria")
    } else {
      add(f,"Divulgacion pendiente. Verificar redondeo, denominadores, percentiles y cruces")
      out <- c(out,block)
    }
  }
  out
}
