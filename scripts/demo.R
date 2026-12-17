source("R/motor.R")
source("R/informe.R")
pesos <- c("0-64" = .6, "65+" = .4)
print(informe(sinteticos(42), pesos)$ajustadas)
