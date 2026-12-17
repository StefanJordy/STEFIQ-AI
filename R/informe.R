informe <- function(d, pesos, carpeta = "output") {
  tablas <- list(crudas = tasas(d, "anio"), especificas = tasas(d, claves),
                 ajustadas = directa(d, pesos, "anio"))
  if (!dir.exists(carpeta)) dir.create(carpeta, recursive = TRUE)
  for (k in names(tablas))
    write.csv(tablas[[k]], file.path(carpeta, paste0(k, ".csv")), row.names = FALSE)
  z <- tablas$ajustadas
  pdf(file.path(carpeta, "mortalidad.pdf"), width = 8, height = 5)
  on.exit(dev.off())
  plot(z$anio, z$tasa, type = "b", pch = 19, col = "#00665F",
       ylim = c(0, max(z$superior)), xaxt = "n", xlab = "Periodo anual",
       ylab = "Muertes por 100 000 habitantes",
       main = "Mortalidad ajustada por edad (IC 95%) - Datos sinteticos")
  axis(1, z$anio)
  segments(z$anio, z$inferior, z$anio, z$superior, col = "#00665F")
  invisible(tablas)
}
