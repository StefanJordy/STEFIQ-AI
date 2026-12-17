# ARIS provenance

## Adaptación de ARIS

Origen local de solo lectura en Auto-claude-code-research-in-sleep. Copyright (c) 2026 wanshuiyin. Se conserva el [texto MIT original](LICENSE-ARIS.txt). Rutas relativas al origen. Cada habilidad también tiene variante en skills/skills-codex/<nombre>/SKILL.md.

| Habilidad original | Dependencias o herramientas originales | Adaptación local |
|---|---|---|
| skills/analyze-results/SKILL.md | Bash, lectura, búsqueda y edición de archivos de resultados | Identificar unidades y condiciones, comparar tasas y rastrear resultados hasta tablas y código R |
| skills/experiment-audit/SKILL.md | Revisores externos, MCP y selección de backend mediante reviewer_route.py | Controles de integridad, ejemplos independientes y revisión humana |
| skills/result-to-claim/SKILL.md | Codex MCP o revisores alternativos y archivos de experimentos | Separar hallazgos descriptivos de interpretaciones y exigir aprobación humana |

Se adaptaron criterios de trabajo en AGENTS.md y en los controles del proyecto. El motor R es propio. No se importaron ni ejecutaron habilidades, scripts, plugins o servicios de ARIS. El inventario es una selección documental y no certifica la seguridad de esos componentes.
