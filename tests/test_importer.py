"""Only consume the synthetic fixture from tests/importer.R in this invocation."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inteligencia

r = shutil.which("Rscript") or "Rscript"
tmp = Path(".tmp").resolve()
result = subprocess.run([r, "--vanilla", "tests/importer.R"], check=True,
                        env=dict(os.environ, TMPDIR=str(tmp), TMP=str(tmp), TEMP=str(tmp)),
                        stdout=subprocess.PIPE, text=True)
p = Path(result.stdout.strip()).resolve()
assert p.is_relative_to(tmp) and p.name == "candidato.privado.json"
report = json.loads((p.parent / "revision.privado.json").read_bytes())
assert report["aprobacion"] == "pendiente"
assert report["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
assert len(report["entradas_sha256"]) == 12
assert any("diferencia" in a["motivo"] for a in report["alertas"])
with tempfile.TemporaryDirectory(dir=tmp) as directory:
    folder = Path(directory)
    shutil.copyfile(p, folder / "demo.v1.json")
    fixture = dict(id="demo", version="v1", nombre="Demo", fuente="Synthetic",
                   unidad="observation", inicio="2019-01", fin="2020-12",
                   filas=120, columnas=4, geografia="demo", calidad="demo",
                   acceso="test", limites="test", dna=True,
                   aprobacion="aprobada", sha256=report["sha256"])
    profile = inteligencia.perfil(fixture, folder)
    assert len(profile["variables"]) == 3
    assert len(profile["evidencia"]["observada"]) == 5
    assert all(not v["consultable"] for v in profile["variables"].values())
print("R DNA -> Python Profile OK")

result = subprocess.run([r, "--vanilla", "tests/dna_v1.R"], check=True,
                        env=dict(os.environ, TMPDIR=str(tmp), TMP=str(tmp), TEMP=str(tmp)),
                        stdout=subprocess.PIPE, text=True)
p = Path(result.stdout.strip()).resolve()
assert p.is_relative_to(tmp) and p.name == "candidato.privado.json"
report = json.loads((p.parent / "revision.privado.json").read_bytes())
assert report["formato"] == "stefiq_r_dna_v1" and report["aprobacion"] == "pendiente"
assert b"never-open" not in p.read_bytes() and b"private@" not in p.read_bytes()
with tempfile.TemporaryDirectory(dir=tmp) as directory:
    folder = Path(directory)
    shutil.copyfile(p, folder / "demo.v1.json")
    fixture.update(inicio="2025-01", fin="2026-06", filas=200, columnas=3,
                   sha256=report["sha256"])
    profile = inteligencia.perfil(fixture, folder)
    observed = profile["evidencia"]["observada"]
    facts = {h["valor"]["indicador"]: h for h in observed}
    assert set(facts) == set(inteligencia.DNA_V1)
    assert all(not v["consultable"] for v in profile["variables"].values())
    assert profile["variables"]["evento"]["tipo"] == "binaria"
    assert facts["coverage_rounded"]["tema"] == "tiempo"
    assert facts["coverage_rounded"]["valor"]["meses_disponibles"] == 6
    assert facts["profile_summary"]["tema"] == "calidad"
    assert facts["profile_summary"]["valor"]["codigo_menos_1_pct"] == 0
    assert facts["joint_availability"]["variables"] == ["peso", "evento"]
    assert facts["joint_availability"]["valor"]["porcentaje_aprox"] == 88
    assert facts["numeric_summary"]["valor"] == dict(
        indicador="numeric_summary", p05=1200, p50=3000, p95=4000, n=None)
    assert facts["annual_trends"]["valor"]["denominador"] is None
    assert facts["outcomes_rounded"]["valor"]["casos_aprox"] == 50
    for key, change in [("numeric_summary", dict(p25=1200)),
                        ("numeric_summary", dict(p95=1500)),
                        ("joint_availability", dict(porcentaje_aprox=110)),
                        ("annual_trends", dict(denominador=200)),
                        ("outcomes_rounded", dict(casos_aprox=2)),
                        ("event_map_review", dict(evaluables_aprox=78))]:
        h = facts[key]
        try:
            inteligencia.estadistica(dict(h, valor=h["valor"] | change))
        except ValueError:
            continue
        raise AssertionError(key)
print("stefiq_r_dna_v1 -> Profile OK")
