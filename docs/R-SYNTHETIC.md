# Motor R sintético (uso exclusivo en una copia desechable, la demostración sobrescribe archivos de output)
## Reproducción en PowerShell

Desde la raíz, en una sesión temporal, ejecutar

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TMPDIR=$env:TEMP=$env:TMP="$PWD\.tmp"
$env:LC_ALL=$env:LANG='C'
$r="Rscript"
& $r --vanilla tests/run.R
if ($LASTEXITCODE) { throw 'Fallaron las pruebas' }
& $r --vanilla scripts/demo.R
```

La demostración reemplaza los tres CSV y el PDF de output. Usa semilla 42, el generador aleatorio predeterminado de R y pesos ilustrativos, sin representar una población oficial. Los CSV contienen tasas por 100 000 e IC del 95 % sin redondeo explícito. La gráfica muestra ambos sexos combinados por año.

## Contrato y uso

Una fila por edad (grupo), sexo y anio (entero). Se requieren muertes enteras no negativas y poblacion positiva finita. Se asume una población anual cerrada, con muertes ≤ población. Definir estratos disjuntos y exhaustivos antes del análisis. Un cero observado debe figurar explícitamente. Nunca sustituir un dato ausente por cero.

```r
source("R/motor.R")
d <- sinteticos(42)
validar(d, list(edad=c("0-64","65+"), sexo=c("F","M"), anio=2021:2025))
tasas(d, "anio")
tasas(d, c("edad","sexo","anio"))
directa(d, c("0-64"=.6,"65+"=.4))
```

Cada cálculo valida el producto completo de los niveles observados. Usar validar con el esquema previsto para detectar niveles completamente ausentes. La revisión humana debe descartar solapamientos y filas de totales. El argumento por conserva las dimensiones indicadas y suma conteos y denominadores en las restantes. tasas(d) combina todo. Al combinar años se suman exposiciones anuales, lo que requiere interpretar el denominador como aproximación a personas-año.

## Métodos

Para D muertes y N habitantes, la tasa cruda o específica es 100000 D/N. Se modelan conteos Poisson independientes con exposición fija. El intervalo central exacto de Garwood usa cuantiles gamma de probabilidades 0,025 y 0,975 con formas D y D+1 respectivamente y escala 100000/N. El límite inferior es cero si D es cero.

La estandarización directa suma primero por edad dentro de cada grupo. Los pesos p deben ser proporciones finitas no negativas nombradas por edad, con correspondencia exacta y suma uno (tolerancia 1e-10). Para una población estándar en conteos positivos usar p = conteos/sum(conteos). Con wᵢ = 100000 pᵢ/Nᵢ, la tasa T = Σ wᵢ Dᵢ y la varianza estimada V = Σ wᵢ² Dᵢ.

El IC gamma de Fay–Feuer es aproximado. Para el límite inferior usar el cuantil 0,025 con forma T²/V y escala V/T, o cero si T es cero. Para el superior usar el cuantil 0,975 sustituyendo T por T + max(w) y V por V + max(w)². No modela sobredispersión, dependencia ni incertidumbre en pesos o denominadores.

En el ejemplo de control, 10/10000 y 40/20000 equivalen a 100 y 200 por 100 000. La media ponderada es 0,6 × 100 + 0,4 × 200 = 140. La cruda es 50/30000 × 100000 = 166,6667 aproximadamente. Las pruebas también invierten probabilidades Poisson por suma finita y comprueban límites con cero eventos.

Ver [entorno y procedencia](ARIS.md).
