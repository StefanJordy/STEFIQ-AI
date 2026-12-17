"""Control local de decisiones documentadas. Solo metadatos JSON."""
import argparse
import json
import shutil
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
PESOS = dict(originalidad=25, relevancia=20, viabilidad=20, solidez=15,
             internacional=10, editorial=10)
CONTROLES = "diseno desenlace territorio seleccion medicion fuentes etica metodo".split()


def crear():
    destino = ROOT / "output" / ("estudio-" + uuid4().hex)
    shutil.copytree(ROOT / "docs/plantillas", destino)
    return destino


def evaluar(datos, p):
    fallos, dudas = [], []
    if "viabilidad" in p:
        informe = p["viabilidad"]
        if informe.get("estado") == "incompatible":
            fallos.append("viabilidad")
        elif (informe.get("estado") != "ok" or not informe.get("requiere")
              or not set(informe["requiere"]).issubset(p["requiere"])
              or informe.get("pendientes", True) or informe.get("fallos", True)):
            dudas.append("viabilidad")
    if not p["requiere"]:
        dudas.append("variables sin definir")
    for nombre in p["requiere"]:
        estado = datos["variables"].get(nombre)
        if estado == "ausente":
            fallos.append(nombre)
        elif estado != "confirmada":
            dudas.append(nombre)
    for campo in CONTROLES:
        valor = p.get(campo)
        if valor == "incompatible":
            fallos.append(campo)
        elif valor != "ok":
            dudas.append(campo)
    for campo in ("seguimiento", "causal"):
        if p.get(campo) is True:
            if datos.get(campo) is False:
                fallos.append(campo)
            elif datos.get(campo) is not True:
                dudas.append(campo)
        elif p.get(campo) is not False:
            dudas.append(campo)
    for campo in ("periodos", "eventos"):
        minimo = p.get(campo)
        n = datos.get(campo)
        if type(minimo) is not int or minimo < 0:
            dudas.append(campo)
        elif minimo and (type(n) is not int or n < 0):
            dudas.append(campo)
        elif minimo and n < minimo:
            (fallos if campo == "periodos" else dudas).append(campo)
    if p.get("duplicada_de"):
        fallos.append("redundante con " + p["duplicada_de"])
    if p.get("novedad") == "refutada":
        fallos.append("novedad refutada")
    estado = "inviable" if fallos else "condicional" if dudas else "viable"
    resultado = dict(id=p["id"], estado=estado, fallos=fallos, pendientes=dudas)
    if estado != "viable":
        return resultado
    notas = p.get("notas", {})
    if p.get("novedad") != "defendible" or any(
        type(notas.get(k)) is not int or not 0 <= notas[k] <= 5
        or not p.get("respaldo", {}).get(k, "").strip() for k in PESOS
    ):
        resultado["pendientes"].append("originalidad o valoración sin sustento")
        return resultado
    resultado["total"] = sum(notas[k]*w for k, w in PESOS.items()) / 5
    resultado["sensibilidad"] = resultado["total"] + notas["viabilidad"] - notas["originalidad"]
    return resultado


def cartera(documento):
    filas = [evaluar(documento["datos"], p) for p in documento["propuestas"]]
    if len({f["id"] for f in filas}) != len(filas):
        raise ValueError("ID repetido")
    return sorted(filas, key=lambda f: -f.get("total", -1))


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["data"]:
        sys.path.insert(0, str(ROOT))
        import inteligencia
        try:
            print(json.dumps(inteligencia.ejecutar(sys.argv[2:]), indent=2))
        except (KeyError, TypeError, ValueError, OSError, RecursionError):
            sys.exit("Data: registro, aprobación, archivo o contrato inválido")
        sys.exit(0)
    parser = argparse.ArgumentParser()
    parser.add_argument("archivo", nargs="?", type=Path)
    args = parser.parse_args()
    if args.archivo is None:
        print(crear())
    else:
        documento = json.loads(args.archivo.read_text(encoding="utf-8-sig"))
        print(json.dumps(cartera(documento), ensure_ascii=False, indent=2))
