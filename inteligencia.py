"""Contratos Gold. Sin conexión a bases ni lectura de rutas en solicitudes."""
import hashlib
import json
import re
from pathlib import Path

TIPOS = "categoria intervalo periodo binaria continua".split()
ESTADOS = "observada documentada inferida desconocida".split()
RIESGOS = "medicion temporalidad confusion seleccion informacion ajuste denominador inferencia fuentes".split()


def exigir(ok):
    if not ok:
        raise ValueError("Contrato incompleto, no autorizado o inconsistente")


def claves(d, campos):
    exigir(type(d) is dict and set(d) == set(campos.split()))


def texto(s):
    return type(s) is str and 0 < len(s.strip()) <= 500


def codigo(s):
    return texto(s) and re.fullmatch("[a-z][a-z0-9_]{0,39}", s)


def entero(n):
    return type(n) is int and n >= 0


def unico(pares):
    exigir(len(dict(pares)) == len(pares))
    return dict(pares)


def leer(p):
    exigir(p.suffix == ".json" and p.is_file() and not p.is_symlink()
           and p.stat().st_size <= 2_000_000)
    return json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=unico)


def catalogo(registros):
    exigir(type(registros) is list and registros)
    indice = {}
    for d in registros:
        claves(d, "id version nombre fuente unidad inicio fin filas columnas geografia calidad dna acceso limites aprobacion sha256")
        for k in "nombre fuente unidad geografia calidad acceso limites".split():
            exigir(texto(d[k]))
        exigir(codigo(d["id"]) and codigo(d["version"]))
        for k in ("inicio", "fin"):
            exigir(texto(d[k]) and re.fullmatch(r"[12][0-9]{3}-(0[1-9]|1[012])", d[k]))
        exigir(d["inicio"] <= d["fin"])
        for k in ("filas", "columnas"):
            exigir(d[k] is None or entero(d[k]) and d[k] > 0)
        exigir(type(d["dna"]) is bool and d["aprobacion"] in ("pendiente", "rechazada", "aprobada"))
        if d["aprobacion"] == "aprobada":
            exigir(d["dna"] and texto(d["sha256"]) and re.fullmatch("[0-9a-f]{64}", d["sha256"]))
        else:
            exigir(d["sha256"] is None)
        key = d["id"] + "." + d["version"]
        exigir(key not in indice)
        indice[key] = d
    return indice


DNA_V1 = {
    "annual_trends": ("tiempo", 0, "anio serie porcentaje denominador"),
    "coverage_rounded": ("tiempo", 0, "anio meses_disponibles primer_mes ultimo_mes registros"),
    "numeric_summary": ("distribucion", 1, "p05 p50 p95 n"),
    "categories_review": ("frecuencias", 1, "grupo n_aprox porcentaje_aprox denominador"),
    "joint_availability": ("conjunta", 2, "porcentaje_aprox denominador"),
    "profile_summary": ("calidad", 1, "tipo valores_unicos_aprox codigo_menos_1_pct ignorados_pct"),
    "outcomes_rounded": ("eventos", 1, "casos_aprox evaluables_aprox porcentaje_aprox"),
    "event_map_review": ("eventos", 2, "grupo registros_aprox casos_aprox evaluables_aprox porcentaje_aprox"),
}


def indicador_dna(h):
    v = h["valor"]
    k = v["indicador"]
    exigir(texto(k) and k in DNA_V1 and h["estado"] == "observada")
    tema, cantidad, campos = DNA_V1[k]
    claves(v, "indicador " + campos)
    exigir(h["tema"] == tema and len(h["variables"]) == len(set(h["variables"])) == cantidad)
    exigir(v.get("denominador") is None and v.get("n") is None)
    for key, x in v.items():
        if key.endswith("_pct") or key.startswith("porcentaje"):
            exigir(x is None or type(x) in (int, float) and 0 <= x <= 100)
    if "anio" in v:
        exigir(entero(v["anio"]) and 1000 <= v["anio"] <= 2999)
    if "grupo" in v:
        exigir(texto(v["grupo"]))
    if k == "annual_trends":
        exigir(v["serie"] in ("bajo_peso_pct", "prematuridad_pct", "cesarea_pct"))
        exigir(v["porcentaje"] is not None)
    elif k == "coverage_rounded":
        a, b, m, n = (v[c] for c in ("primer_mes", "ultimo_mes", "meses_disponibles", "registros"))
        exigir(all(entero(x) for x in (a, b, m, n)))
        exigir(1 <= a <= b <= 12 and 1 <= m <= b-a+1 and n >= 30)
    elif k == "numeric_summary":
        q = [v[c] for c in ("p05", "p50", "p95") if v[c] is not None]
        exigir(q and all(type(x) in (int, float) and -1e30 < x < 1e30 for x in q))
        exigir(q == sorted(q))
    elif k == "joint_availability":
        exigir(v["porcentaje_aprox"] is not None)
    elif k == "categories_review":
        exigir(entero(v["n_aprox"]) and v["n_aprox"] >= 10)
    elif k == "profile_summary":
        n = v["valores_unicos_aprox"]
        exigir(texto(v["tipo"]) and (n is None or entero(n) and n >= 10))
    else:
        n, total = v["casos_aprox"], v["evaluables_aprox"]
        exigir(entero(n) and entero(total) and total >= 30 and 10 <= n <= total-10)
        if k == "event_map_review":
            exigir(entero(v["registros_aprox"]) and v["registros_aprox"]-total >= 10)


def estadistica(h):
    """Agregados opcionales con denominador común dentro de cada hecho."""
    valor = h["valor"]
    if h["estado"] == "desconocida":
        exigir(valor is None)
        return
    if texto(valor):
        return
    if type(valor) is dict and "indicador" in valor:
        return indicador_dna(h)
    exigir(h["estado"] == "observada" and h["variables"])
    if h["tema"] == "distribucion":
        claves(valor, "n p25 p50 p75")
        q = [valor[k] for k in ("p25", "p50", "p75")]
        exigir(entero(valor["n"]) and valor["n"] >= 30)
        exigir(all(type(x) in (int, float) and -1e30 < x < 1e30 for x in q))
        exigir(q == sorted(q))
    else:
        exigir(h["tema"] in ("frecuencias", "eventos", "calidad", "conjunta", "tiempo", "geografia"))
        claves(valor, "grupo n denominador")
        n, total = valor["n"], valor["denominador"]
        exigir(texto(valor["grupo"]) and entero(n) and entero(total))
        exigir(total >= 30 and 10 <= n <= total - 10)
        valor["proporcion"] = n / total


def perfil(d, carpeta):
    catalogo([d])
    exigir(d["aprobacion"] == "aprobada")
    p = carpeta / (d["id"] + "." + d["version"] + ".json")
    exigir(not p.is_symlink() and p.stat().st_size <= 2_000_000)
    raw = p.read_bytes()
    exigir(hashlib.sha256(raw).hexdigest() == d["sha256"])
    a = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unico)
    claves(a, "id version variables hechos")
    exigir(all(a[k] == d[k] for k in ("id", "version")))
    vs = a["variables"]
    exigir(type(vs) is dict and vs and (not d["columnas"] or len(vs) <= d["columnas"]))
    for nombre, v in vs.items():
        claves(v, "tipo definicion estado fuente especiales consultable")
        exigir(codigo(nombre) and v["tipo"] in TIPOS and v["estado"] in ESTADOS)
        exigir(all(texto(v[k]) for k in ("definicion", "fuente", "especiales")))
        exigir(type(v["consultable"]) is bool)
        exigir(not v["consultable"] or v["estado"] in ESTADOS[:2])
    exigir(type(a["hechos"]) is list and a["hechos"])
    grupos = {k: [] for k in ESTADOS}
    for h in a["hechos"]:
        claves(h, "tema variables estado valor fuente")
        exigir(h["tema"] in "frecuencias distribucion calidad tiempo geografia conjunta eventos relacion restriccion".split())
        exigir(type(h["variables"]) is list and all(x in vs for x in h["variables"]))
        exigir(h["estado"] in grupos and texto(h["fuente"]))
        estadistica(h)
        grupos[h["estado"]].append(h)
    return dict(dataset=d, variables=vs, evidencia=grupos,
                sin_evidencia=sorted(set("frecuencias distribucion calidad tiempo geografia conjunta eventos relacion restriccion".split())
                                    - {h["tema"] for h in a["hechos"]}),
                extremos_parciales=[x for x in ("inicio", "fin")
                                     if not d[x].endswith("01" if x == "inicio" else "12")])


def solicitud(a, op, xs):
    vs = a["variables"]
    tipos = dict(frecuencia=["categoria"], distribucion=["intervalo"],
                 eventos=["binaria"], inclusion=["binaria"], tendencia=["binaria", "periodo"],
                 estratos=["binaria", "categoria"], poblacion=[])
    exigir(type(xs) is list and all(x in vs and vs[x]["consultable"] for x in xs))
    exigir(len(set(xs)) == len(xs))
    if op == "conjunta":
        exigir(2 <= len(xs) <= 5)
        xs = sorted(xs)
    else:
        exigir(op in tipos and [vs[x]["tipo"] for x in xs] == tipos[op])
    d = a["dataset"]
    return dict(id=d["id"], version=d["version"], operacion=op, variables=xs)


def viabilidad(a, f):
    claves(f, "exposicion desenlace covariables controles conjunta eventos subgrupo")
    claves(f["controles"], " ".join(RIESGOS))
    dudas, fallos = [], []
    exigir(type(f["covariables"]) is list)
    xs = [f["exposicion"], f["desenlace"], *f["covariables"]]
    exigir(all(codigo(x) for x in xs) and len(set(xs)) == len(xs))
    for x in xs:
        v = a["variables"].get(x)
        if not v or v["estado"] not in ESTADOS[:2]:
            dudas.append(x)
    for k, c in f["controles"].items():
        claves(c, "estado razon")
        exigir(c["estado"] in ("ok", "pendiente", "incompatible") and texto(c["razon"]))
        if c["estado"] != "ok":
            (fallos if c["estado"] == "incompatible" else dudas).append(k)
    for k in ("conjunta", "eventos", "subgrupo"):
        c = f[k]
        claves(c, "n minimo respaldo")
        exigir(texto(c["respaldo"]))
        exigir(c["minimo"] is None or entero(c["minimo"]) and c["minimo"] > 0)
        n = c["n"]
        exigir(n is None or entero(n))
        if n is None or c["minimo"] is None or n < c["minimo"]:
            dudas.append(k)
        if k != "conjunta" and n is not None and f["conjunta"]["n"] is not None:
            exigir(n <= f["conjunta"]["n"])
    return dict(dataset=a["dataset"]["id"], version=a["dataset"]["version"],
                sha256=a["dataset"]["sha256"],
                estado="incompatible" if fallos else "pendiente" if dudas else "ok",
                fallos=fallos, pendientes=dudas, requiere=xs, revision_humana=True)


def catalogo_local(raiz):
    indice = catalogo(leer(raiz / "catalogo.json"))
    ruta = raiz / "gold" / "aprobaciones.json"
    if ruta.exists():
        permisos = leer(ruta)
        exigir(type(permisos) is dict)
        for clave, permiso in permisos.items():
            claves(permiso, "aprobacion sha256")
            exigir(clave in indice and indice[clave]["aprobacion"] == "pendiente")
            exigir(permiso["aprobacion"] == "aprobada")
            indice[clave].update(permiso)
        return catalogo(list(indice.values()))
    return indice


def ejecutar(args):
    raiz = Path(__file__).resolve().parent
    indice = catalogo_local(raiz)
    if not args:
        return indice
    a = perfil(indice[args[0]], raiz / "gold")
    if len(args) == 1:
        return a
    if args[1] == "viabilidad":
        exigir(len(args) == 3 and re.fullmatch("[0-9a-f]{32}", args[2]))
        return viabilidad(a, leer(raiz / "output" / ("estudio-" + args[2]) / "viabilidad.json"))
    return solicitud(a, args[1], args[2:])
