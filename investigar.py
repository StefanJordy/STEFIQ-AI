from pathlib import Path
import sys
from bibliografia import *

def ejecutar(config):
    plan=pregunta(config["marco"],**config["datos"])
    bloques=config["bloques"]
    queries=estrategia(bloques)
    conceptos=[b["es"]+b["en"] for b in bloques]
    carpeta=Path("output")/datetime.now(timezone.utc).strftime("busqueda-%Y%m%d-%H%M%S")
    carpeta.mkdir(parents=True)
    def guardar(nombre,obj):
        (carpeta/nombre).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8")
    guardar("plan.json",config)
    rows,log=buscar(queries,publico,conceptos,config["limite"])
    guardar("registro.json",log)
    guardar("originales.json",rows)
    grupos,diff=unir(rows)
    guardar("comparaciones.json",diff)
    for nombre,contenido in zip(("matriz.csv","referencias.bib","informe.md"),exportar(grupos)):
        (carpeta/nombre).write_bytes(contenido.encode("utf8"))
    print(plan,carpeta,log)
    if any(x["error"] for x in log): sys.exit(1)

if __name__=="__main__":
    if sys.argv[1:]!=["--consultar"]: sys.exit("Revise piloto.json y use --consultar")
    ejecutar(json.loads(Path("piloto.json").read_text(encoding="utf8")))
