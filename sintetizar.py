"""Compila juicios de Codex o humanos contra fichas públicas locales. Sin red."""
import csv,json,re,sys
from pathlib import Path

labels={
"es":["Fuente","Objetivo","Población","Periodo","Variables","Método","Resultado publicado","Diferencia","Acceso y localizador","Respaldo"],
"en":["Source","Objective","Population","Period","Variables","Method","Published result","Contribution","Access and locator","Support"]}
keys=["objective","population","period","variables","method","result","delta","locator","support"]

def render(study,records,folder):
    lang=study["language"]
    header=labels[lang]
    rows=[]; seen=set()
    def clean(t):
        if not isinstance(t,str) or not t.strip(): raise ValueError("Campo vacío")
        return " ".join(t.split())
    for a in study["evidence"]:
        pmid=a["pmid"]
        if pmid in seen or not re.fullmatch("[1-9][0-9]{0,8}",pmid): raise ValueError("PMID repetido o inválido")
        seen.add(pmid)
        matches=[r for r in records if r["pmid"]==pmid and r["fuente"]=="PubMed"]
        if not matches or len({r["doi"] for r in matches})!=1: raise ValueError("Falta ficha o conflicto")
        r=matches[0]
        if a.get("doi",r["doi"]).lower()!=r["doi"]: raise ValueError("DOI no concuerda")
        rows.append(["https://pubmed.ncbi.nlm.nih.gov/"+pmid+"/"]+[clean(a[k]) for k in keys])
    if not rows: raise ValueError("Falta evidencia")
    title=clean(study["question"])
    body=["# "+title,"", "Autorrevisión de Codex, pendiente de revisión humana." if lang=="es" else "Codex self-review, pending human assessment.",""]
    for section in study["sections"]:
        body.extend(["## "+clean(section["title"]),""])
        for claim in section["claims"]:
            if claim["kind"] not in ("evidence","judgment","proposal"): raise ValueError("Tipo de afirmación")
            refs=claim.get("refs",[])
            if (claim["kind"]=="evidence" and not refs) or set(refs)-seen:
                raise ValueError("Referencia ausente")
            tag={"evidence":"Evidencia","judgment":"Valoración","proposal":"Propuesta"}[claim["kind"]] if lang=="es" else claim["kind"].capitalize()
            links=" ".join("[PMID "+p+"](https://pubmed.ncbi.nlm.nih.gov/"+p+"/)" for p in refs)
            body.extend(["**"+tag+"** "+clean(claim["text"])+" "+links,""])
    body+=["[Matriz comparativa](matriz.csv)" if lang=="es" else "[Comparison matrix](matriz.csv)"]
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/"matriz.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(header)
        for row in rows: w.writerow(["'"+x if x.startswith(("=","+","-","@")) else x for x in row])
    (folder/"informe.md").write_text("\n".join(x.rstrip() for x in body)+"\n",encoding="utf8")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("study",type=Path)
    parser.add_argument("records",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    if Path.cwd().resolve() not in args.out.resolve().parents: sys.exit("Destino fuera del proyecto")
    render(json.loads(args.study.read_text(encoding="utf-8-sig")),json.loads(args.records.read_text(encoding="utf8")),args.out)
