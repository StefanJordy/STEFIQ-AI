source("R/motor.R")
source("R/informe.R")
n <- 0L
probar <- function(ok) {
  stopifnot(isTRUE(ok))
  n <<- n + 1L
}
error <- function(expr, patron) {
  probar(tryCatch({force(expr); FALSE}, error = function(e) grepl(patron, conditionMessage(e))))
}
d <- data.frame(edad = c("A","B"), sexo = "F", anio = 2024,
                muertes = c(10,40), poblacion = c(10000,20000))
p <- c(A = .6, B = .4)
probar(directa(d,p)$tasa == 140)
probar(directa(d,rev(p))$tasa == 140)
probar(abs(tasas(d)$tasa - 500/3) < 1e-10)
probar(all(tasas(d,claves)$tasa == c(100,200)))
z <- transform(d, muertes = 0)
probar(tasas(z)$inferior == 0)
probar(abs(tasas(z)$superior + log(.025)*10/3) < 1e-9)
probar(directa(z,p)$inferior == 0)
probar(abs(directa(z,p)$superior + 6*log(.025)) < 1e-9)
# Invertir la CDF Poisson mediante suma finita, sin cuantiles gamma.
cdf <- function(k, lambda) sum(exp(-lambda)*lambda^(0:k)/factorial(0:k))
a <- directa(d[1,], c(A=1))
probar(abs(cdf(9,a$inferior/10)-.975) < 1e-9)
probar(abs(cdf(10,a$superior/10)-.025) < 1e-9)
error(tasas(rbind(d,d)), "duplicado")
for (v in c(0,-1,NA,Inf)) error(tasas(transform(d,poblacion=v)), "Denominador")
for (v in c(-1,1.5,NA,Inf,30000)) error(tasas(transform(d,muertes=v)), "Muertes")
for (w in list(c(A=.3,B=.4), c(A=1.2,B=-.2), c(A=1), c(A=.6,A=.4),
               c(.6,.4), c(A=NA,B=.4))) error(directa(d,w), "Pesos")
set.seed(123)
antes <- .Random.seed
s <- sinteticos()
probar(identical(antes,.Random.seed))
probar(identical(s,sinteticos()))
error(validar(s[-1,]), "faltantes")
error(validar(s[s$anio != 2021,], lapply(s[claves],unique)), "faltantes")
error(directa(d,p,"edad"), "agrupar")
probar(nrow(directa(s,c("0-64"=.6,"65+"=.4))) == 10)
ruta <- file.path(tempdir(),"prueba")
tablas <- informe(s,c("0-64"=.6,"65+"=.4),ruta)
probar(all(vapply(tablas,nrow,integer(1)) == c(5,20,5)))
probar(all(vapply(tablas,function(x) all(x$inferior <= x$tasa & x$tasa <= x$superior),logical(1))))
probar(all(file.size(file.path(ruta,c("mortalidad.pdf","crudas.csv","especificas.csv","ajustadas.csv"))) > 0))
probar(abs(directa(d,p)$inferior - 98.92064275165922) < 1e-8)
probar(abs(directa(d,p)$superior - 195.71020186442638) < 1e-8)
cat(n,"pruebas OK\n")
