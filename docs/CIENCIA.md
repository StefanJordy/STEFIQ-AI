# STEFIQ AI · Arquitectura científica · 0.5.1

Para fuentes registradas sigue [Data Intelligence](DATA.md) antes de la revisión bibliográfica. Conserva el vínculo entre perfil, propuesta y evidencia de viabilidad.

STEFIQ Core orquesta los seis flujos históricos y las habilidades $stefiq-data y $stefiq-publish según AGENTS.md. Ver [manual de expedientes, filtro y ponderación](MANUAL.md). Las consultas solo pueden usar las fuentes públicas permitidas en AGENTS.md.

El médico plantea una pregunta en lenguaje natural y decide si acepta el protocolo y los juicios de evidencia. Codex interpreta el pedido, consulta las habilidades del repositorio y redacta en español o inglés. Los programas de Python hacen recuperación y cotejo deterministas para una captura concreta. No hay servidor, clave ni modelo adicional.

## Activación

Abrir la raíz STEFIQ-AI en una sesión nueva de Codex. Escribir una línea por solicitud. Si el selector aún no muestra la habilidad, pedir por ejemplo «Lee .agents/skills/aris-originalidad/SKILL.md y aplica ese flujo a mi propuesta». Los nombres con $ se escriben en el chat, no en PowerShell.

```text
$aris-ideas Propón tres investigaciones viables sobre adherencia al tratamiento del asma en atención primaria en Perú. Compara con Latinoamérica y el mundo.
$aris-originalidad Evalúa la originalidad de una propuesta sobre asma.
$aris-literatura Revisa a fondo la evidencia sobre ecografía pulmonar en neumonía pediátrica. Busca en español e inglés y entrega el informe en inglés.
$aris-metodo Refina un estudio de exactitud diagnóstica de ecografía pulmonar en niños con sospecha de neumonía. Señala sesgos y condiciones de viabilidad.
$aris-revision Somete la propuesta anterior a dos rondas de crítica y refinamiento. Busca evidencia contraria y registra qué cambió.
$aris-auditoria Verifica cada afirmación contra su fuente.
```

No hace falta indicar una habilidad si el objetivo es claro. Ejemplo en inglés: “Review this proposal for bias, identify contradictory studies and write the report in English.” Para combinar flujos, trabajar con una sola copia de cada referencia y un historial de las modificaciones. El investigador, el revisor y el refinador son roles sucesivos de Codex. No se asigna una revisión independiente sin identificar a otro evaluador y el alcance real de su intervención.

## Contrato de trabajo

1. Crear dentro de output una carpeta nueva por investigación. Conservar la petición desidentificada, marco, criterios y restricciones. Los planes públicos contienen únicamente términos bibliográficos, nunca datos de casos, claves, contactos o archivos. Si hay información clínica identificable, no enviarla. El filtro de cadenas solo previene algunos errores.
2. Copiar la estructura de [originalidad.json](../originalidad.json). Cambiar pregunta, conceptos (listas de sinónimos), rondas (objetivo y consultas específicas de cada servicio), semillas (PMID públicos opcionales) y límite. Añadir opcionalmente `"portales": "(asthma OR asma) AND Peru"` para solicitar SciELO y la BVS filtrada por LILACS. Si devuelven páginas HTML, los enlaces exigen comprobación manual de dominio, inclusión en la base y pertinencia antes de incorporarlos. Ante bloqueo, registrar el fallo y evitar eludirlo.
3. Ejecutar la vista previa. Verificar sintaxis, autorización, términos, filtros y exclusiones. Las búsquedas clínicas deben adaptarse a la especialidad. Comprobar términos controlados en sus vocabularios. Revisar los primeros resultados antes de preparar la segunda pasada como en [contraste.json](../contraste.json). Limitarse a la primera página por consulta implica cobertura parcial. No inferir que un tema es inédito por falta de coincidencias.
4. Revisar por separado los registros de cada pasada. Conservar relaciones entre consultas y registros, eliminar duplicados entre pasadas al construir la síntesis y no sumar recuentos como si fueran estudios únicos. Revisar conflictos en título, autores, revista, versión y año. Cruzar los PMID seleccionados con verificar.py. Un campo ausente no es una discordancia.
5. Preservar versiones del informe, matriz de comparadores, búsquedas fallidas, evidencias que contradicen la hipótesis y revisión humana pendiente. No prometer publicación. Recomendar modalidad de artículo y público según la contribución.

### Comandos reproducibles desde PowerShell

```powershell
$py="python"
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TMPDIR=$env:TEMP=$env:TMP="$PWD\.tmp"
& $py -I -B -S -X utf8 explorar.py originalidad.json
& $py -I -B -S -X utf8 explorar.py originalidad.json --consultar
& $py -I -B -S -X utf8 explorar.py contraste.json --consultar
# verificar.py --consultar <PMID>
```

Las tres últimas órdenes hacen consultas HTTPS públicas. Para un estudio nuevo sustituir los planes y PMID. Explorar admite de una a seis rondas por archivo, 1 a 50 registros por consulta y hasta cuatro semillas. Recupera la primera página de diez referencias y diez citas por semilla en Europe PMC y busca hasta 50 PMID combinados en PubMed. Las respuestas parciales se conservan. No reutilizar una carpeta de ejecución ni ejecutar búsquedas concurrentes. Si hay un 429 respetar la espera indicada antes de otra corrida.

En output/revision-UTC se guardan plan, registro, registros normalizados, grupos, comparaciones, cribado CSV, candidatos Markdown y BibTeX. La posición en el registro de consultas comienza en 1. El orden del cribado usa cobertura léxica, presencia de PMID, tipo de artículo y diversidad de fuentes. Es una ayuda para leer. Confirmar en las fichas la indexación y revisión por pares. En output/verificacion-UTC se guardan consultas, fichas y cotejo de hasta 20 PMID. No hay descarga automática de PDF ni evaluación automática de causalidad. Las secciones de resúmenes se extraen solo si pueden identificarse.

### Informe que debe entregar Codex

En español usar Pregunta, Alcance, Evidencia a favor y en contra, Aporte diferencial, Método y viabilidad, Cambios tras la revisión, Limitaciones y Referencias. En inglés usar Research question, Scope, Supporting and conflicting evidence, Contribution, Design and feasibility, Revisions, Limitations, References. Adaptar secciones al flujo. Vincular cada afirmación relevante con identificador y sección, nivel de acceso y juicio de respaldo. Separar lo publicado del razonamiento del asistente.

## Procedencia y adaptación funcional

Fuente local de solo lectura en `Auto-claude-code-research-in-sleep/skills/skills-codex/`. Cada nombre original se verificó en el archivo `<nombre>/SKILL.md`. Copyright 2026 wanshuiyin, [MIT](LICENSE-ARIS.txt).

| Habilidad local | Originales | Procedimiento adaptado |
|---|---|---|
| aris-ideas | idea-discovery, idea-creator | Panorama, cartera, filtro de factibilidad y validación de la mejor opción |
| aris-originalidad | novelty-check | Descomponer afirmaciones, reformular búsqueda y contrastar antecedentes |
| aris-literatura | research-lit | Fuentes, capturas por ronda, agrupación y análisis |
| aris-metodo | research-refine | Conservar objetivo, criticar, rediseñar y reevaluar |
| aris-revision | research-review, auto-review-loop | Objeciones, resolución, criterio de parada y registro |
| aris-auditoria | citation-audit, citation-crosscheck | Pares cita-afirmación, comparación de campos y veredicto separado |

Se adaptaron instrucciones de trabajo. Se reutiliza bibliografia.py de v0.2.0 para evitar duplicar la recuperación y la deduplicación. Los experimentos automáticos y revisores externos de ARIS quedan fuera. El motor R y los scripts de v0.2.0 permanecen disponibles por separado.

## Síntesis con control de referencias

Véase tests/sintetizar.py para el formato sintético de la matriz, las citas y el informe. Revisar manualmente cada afirmación.
