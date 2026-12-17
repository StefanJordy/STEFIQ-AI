import sys
import json
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stefiq as s

doc = json.loads(Path("tests/salud.json").read_text(encoding="utf8"))
datos, p = doc["datos"], doc["propuestas"][0]
base = s.evaluar(datos, p)
assert base["estado"] == "viable" and "total" not in base and base["pendientes"]
notas = dict.fromkeys(s.PESOS, 3)
notas["originalidad"] = 5
plena = dict(p, novedad="defendible", notas=notas,
             respaldo=dict.fromkeys(notas, "simulación de evidencia"))
for cambio, estado, razon in [
    (dict(requiere=["ingreso"]), "inviable", "ingreso"),
    (dict(requiere=["educacion"]), "condicional", "educacion"),
    (dict(requiere=["otra"]), "condicional", "otra"),
    (dict(seguimiento=True), "inviable", "seguimiento"),
    (dict(periodos=12), "inviable", "periodos"),
    (dict(eventos=200), "condicional", "eventos"),
    (dict(causal=True), "inviable", "causal"),
    (dict(duplicada_de="P0"), "inviable", "redundante con P0"),
    (dict(metodo="incompatible"), "inviable", "metodo"),
    (dict(novedad="refutada"), "inviable", "novedad refutada"),
    (dict(etica="pendiente"), "condicional", "etica"),
]:
    r = s.evaluar(datos, plena | cambio)
    assert r["estado"] == estado and razon in r["fallos"] + r["pendientes"]
    assert "total" not in r
assert "total" not in s.evaluar(datos, plena | dict(respaldo={}))
otra = dict(plena, id="otra", notas=dict(notas, originalidad=3, viabilidad=5))
a, b = s.cartera(dict(datos=datos, propuestas=[otra, plena]))
assert a["total"] == 70 and b["total"] == 68
assert a["sensibilidad"] == 68 and b["sensibilidad"] == 70
for nombre in ("stefiq-data", "stefiq-publish"):
    skill = Path(".agents/skills", nombre, "SKILL.md").read_text(encoding="utf8")
    inicio, meta, cuerpo = skill.split("---", 2)
    assert not inicio and meta.startswith("\nname: " + nombre + "\ndescription: ")
    assert nombre in Path("AGENTS.md").read_text(encoding="utf8")
    assert "docs/CIENCIA.md" in cuerpo
with tempfile.TemporaryDirectory(dir=".tmp") as tmp:
    import shutil
    shutil.copytree(s.ROOT/"docs/plantillas", Path(tmp)/"docs/plantillas")
    s.ROOT = Path(tmp)
    uno, dos = s.crear(), s.crear()
    assert uno != dos and (uno/"editorial.csv").exists()
    assert s.cartera(json.loads((dos/"cartera.json").read_text()))[0]["estado"] == "condicional"
print("STEFIQ OK: filtro, incertidumbre, inversión del orden, estructura y aislamiento")
