claves <- c("edad", "sexo", "anio")

sinteticos <- function(semilla = 42L) {
  anterior <- get0(".Random.seed", .GlobalEnv, inherits = FALSE)
  on.exit(if (is.null(anterior)) {
    if (exists(".Random.seed", .GlobalEnv, inherits = FALSE))
      rm(".Random.seed", envir = .GlobalEnv)
  } else assign(".Random.seed", anterior, .GlobalEnv))
  set.seed(semilla)
  d <- expand.grid(edad = c("0-64", "65+"), sexo = c("F","M"),
                   anio = 2021:2025, stringsAsFactors = FALSE)
  d$poblacion <- sample(10000:50000, nrow(d))
  d$muertes <- rbinom(nrow(d), d$poblacion, ifelse(d$edad == "65+", .02, .001))
  d
}

numeros <- function(x) is.numeric(x) && is.null(dim(x)) && all(is.finite(x))

validar <- function(d, esperado = NULL) {
  campos <- c(claves, "muertes", "poblacion")
  if (!is.data.frame(d) || !nrow(d) || anyDuplicated(names(d)) ||
      !all(campos %in% names(d))) stop("Estructura incompleta")
  for (k in claves) {
    x <- d[[k]]
    if (!(is.character(x) || is.factor(x) || numeros(x)) || anyNA(x) ||
        any(!nzchar(trimws(x))) || any(trimws(x) != as.character(x)))
      stop("Clave invalida: ", k)
  }
  if (!numeros(d$anio) || any(d$anio %% 1 != 0)) stop("Anio invalido")
  if (!numeros(d$poblacion) || any(d$poblacion <= 0)) stop("Denominador invalido")
  if (!numeros(d$muertes) || any(d$muertes < 0 | d$muertes %% 1 != 0 |
                                  d$muertes > d$poblacion)) stop("Muertes invalidas")
  if (anyDuplicated(d[claves])) stop("Estrato duplicado")
  if (!is.null(esperado)) {
    if (!is.list(esperado) || !setequal(names(esperado), claves) ||
        length(esperado) != 3L) stop("Esquema esperado invalido")
    for (k in claves)
      if (!setequal(d[[k]], esperado[[k]])) stop("Estratos inesperados o faltantes: ", k)
  }
  if (prod(vapply(d[claves], function(x) length(unique(x)), integer(1))) != nrow(d))
    stop("Estratos faltantes")
  invisible(TRUE)
}

# Agrupar por columnas sin concatenar etiquetas.
agrupar <- function(d, por, calcular) {
  validar(d)
  if (!is.character(por) || anyDuplicated(por) || !all(por %in% claves))
    stop("Agrupacion invalida")
  if (!length(por)) return(calcular(d))
  grupos <- split(seq_len(nrow(d)), lapply(d[por], function(x) as.integer(factor(x))),
                  drop = TRUE)
  res <- do.call(rbind, lapply(grupos, function(i)
    cbind(d[i[1], por, drop = FALSE], calcular(d[i, , drop = FALSE]))))
  rownames(res) <- NULL
  res
}

tasas <- function(d, por = character()) {
  agrupar(d, por, function(g) {
    m <- sum(g$muertes)
    n <- sum(g$poblacion)
    data.frame(muertes = m, poblacion = n, tasa = 1e5*m/n,
      inferior = if (m == 0) 0 else 1e5*qgamma(.025, m)/n,
      superior = 1e5*qgamma(.975, m+1)/n)
  })
}

directa <- function(d, pesos, por = c("sexo","anio")) {
  if ("edad" %in% por) stop("No agrupar por edad al estandarizar")
  if (!numeros(pesos) || is.null(names(pesos)) || anyDuplicated(names(pesos)) ||
      !setequal(names(pesos), as.character(d$edad)) || any(pesos < 0) ||
      abs(sum(pesos)-1) > 1e-10) stop("Pesos invalidos")
  agrupar(d, por, function(g) {
    a <- aggregate(g[c("muertes","poblacion")], list(edad = as.character(g$edad)), sum)
    w <- 1e5 * pesos[a$edad] / a$poblacion
    t <- sum(w*a$muertes)
    v <- sum(w^2*a$muertes)
    h <- max(w)
    data.frame(tasa = t,
      inferior = if (t == 0) 0 else qgamma(.025, t^2/v, scale = v/t),
      superior = qgamma(.975, (t+h)^2/(v+h^2), scale = (v+h^2)/(t+h)))
  })
}
