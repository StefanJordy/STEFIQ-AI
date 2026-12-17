import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inteligencia as i
import stefiq


def rechaza(fn, *args):
    try:
        fn(*args)
    except (ValueError, OSError):
        return
    raise AssertionError("Se aceptó entrada inválida")


pendiente = i.catalogo(i.leer(Path("catalogo.json")))["example_registry.v1"]
rechaza(i.catalogo, [pendiente, pendiente])
rechaza(i.catalogo, [dict(pendiente, fin="2026-13")])
rechaza(i.catalogo, [{}])
rechaza(i.perfil, pendiente, Path(".tmp"))
with tempfile.TemporaryDirectory(dir=".tmp") as tmp:
    folder = Path(tmp)
    p = folder / "demo.v1.json"
    raw = Path("tests/demo.v1.json").read_bytes()
    d = dict(pendiente, id="demo", nombre="Artificial", filas=120, columnas=6,
             inicio="2019-01", fin="2020-06", aprobacion="aprobada",
             sha256=hashlib.sha256(raw).hexdigest())
    rechaza(i.perfil, d, folder)
    p.write_bytes(b"{}")
    rechaza(i.perfil, d, folder)
    rechaza(i.perfil, dict(d,sha256=hashlib.sha256(b"{}").hexdigest()), folder)
    p.write_bytes(raw)
    (folder / "catalogo.json").write_text(json.dumps([dict(d, aprobacion="pendiente", sha256=None)]))
    assert i.catalogo_local(folder)["demo.v1"]["aprobacion"] == "pendiente"
    (folder / "gold").mkdir()
    local = folder / "gold" / "aprobaciones.json"
    permiso = dict(aprobacion="aprobada", sha256=d["sha256"])
    local.write_text(json.dumps({"demo.v1": permiso}))
    assert i.catalogo_local(folder)["demo.v1"] == d
    local.write_text(json.dumps({"demo.v1": dict(permiso, consultable=True)}))
    rechaza(i.catalogo_local, folder)
    local.write_text(json.dumps({"otra.v1": permiso}))
    rechaza(i.catalogo_local, folder)
    a = i.perfil(d, folder)
    if "--solicitud" in sys.argv:
        print(json.dumps(i.solicitud(a,"eventos",["evento"])))
    assert a["extremos_parciales"] == ["fin"] and a["evidencia"]["desconocida"]
    assert a["evidencia"]["observada"][0]["valor"]["proporcion"] == 0.5
    h = dict(tema="distribucion", variables=["medida"], estado="observada",
             valor=dict(n=80,p25=60,p50=80,p75=100))
    i.estadistica(h)
    h["valor"]["p50"] = 110
    rechaza(i.estadistica,h)
    rechaza(i.estadistica,dict(h,tema="eventos",valor=dict(grupo="A",n=79,denominador=80)))
    assert i.solicitud(a,"estratos",["evento","zona"])["id"] == "demo"
    for op, xs in [("filas",[]),("eventos",["edad"]),("eventos",["otra"]),
                   ("frecuencia",["zona;SELECT"]),("conjunta",["zona","zona"])]:
        rechaza(i.solicitud,a,op,xs)
    f = i.leer(Path("docs/plantillas/viabilidad.json"))
    r = i.viabilidad(a,f)
    assert r["estado"] == "pendiente"
    doc = i.leer(Path("tests/salud.json"))
    assert stefiq.evaluar(doc["datos"],dict(doc["propuestas"][0],viabilidad=r))["estado"]=="condicional"
    for c in f["controles"].values():
        c.update(estado="ok", razon="Ejemplo artificial")
    for k,n in zip(("conjunta","eventos","subgrupo"),(80,40,40)):
        f[k].update(n=n,minimo=30,respaldo="Simulación")
    assert i.viabilidad(a,f)["estado"]=="ok"
    f["subgrupo"]["n"]=10
    assert "subgrupo" in i.viabilidad(a,f)["pendientes"]
    f["controles"]["seleccion"]["estado"]="incompatible"
    assert i.viabilidad(a,f)["estado"]=="incompatible"
    f["eventos"]["n"]=90
    rechaza(i.viabilidad,a,f)
if "--solicitud" not in sys.argv:
    print("Catalog, Profile, Query, Feasibility OK")
