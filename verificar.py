"""Contraste por PMID, seguido de cotejo de DOI públicos en Crossref."""
from pathlib import Path
import sys,json,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from explorar import buscar, publico, comparar, registro, parse, urlencode, ahora

def verificar(ids,out,get=publico):
    if not 1<=len(ids)<=20 or not all(re.fullmatch("[1-9][0-9]{0,8}",s) for s in ids):
        raise ValueError("Se requieren de 1 a 20 PMID públicos")
    out.mkdir(parents=True,exist_ok=False)
    rows,log=buscar({"PubMed":" OR ".join(x+"[PMID]" for x in ids),
        "Europe PMC":"SRC:MED AND ("+" OR ".join("EXT_ID:"+x for x in ids)+")"},get,[],len(ids))
    dois=sorted({x["doi"] for x in rows if x["pmid"] in ids and re.fullmatch(r"10\.\d{4,9}/[a-z0-9./_();-]+",x["doi"])})
    if dois:
        params={"filter":",".join("doi:"+x for x in dois),"rows":len(dois)}
        l=dict(fecha=ahora(),consulta=params,fuente="Crossref")
        try:
            extra=[registro("Crossref",x,[]) for x in parse("Crossref",get("https://api.crossref.org/works?"+urlencode(params)))]
            rows.extend(extra)
            l["recuperados"]=len(extra)
        except Exception as e: l["error"]=str(e)[:140]
        log.append(l)
    result={}
    for i in ids:
        grupo=[r for r in rows if r["pmid"]==i]
        grupo.extend(r for r in rows if r["fuente"]=="Crossref" and r["doi"] and any(x["doi"]==r["doi"] for x in grupo))
        result[i]=dict(fuentes=[x["fuente"] for x in grupo],faltantes=sorted({"PubMed","Europe PMC","Crossref"}-{r["fuente"] for r in grupo}),
            alertas=[x["alertas"] for x in grupo],campos=[dict(fuente=x["fuente"],**comparar(grupo[0],x)) for x in grupo[1:]])
    for k,v in (("registro",log),("referencias",rows),("cotejo",result)):
        (out/(k+".json")).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding="utf8")
    print(out,[(i,x["faltantes"]) for i,x in result.items()])
    return result

if __name__=="__main__":
    from datetime import datetime,timezone
    if sys.argv[1:2]!=["--consultar"]: sys.exit("Use --consultar PMID ...")
    verificar(sys.argv[2:],Path("output")/datetime.now(timezone.utc).strftime("verificacion-%Y%m%d-%H%M%S"))
