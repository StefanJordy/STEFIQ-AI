"""ARIS-MED-R: búsqueda iterativa. Solo se transmiten consultas públicas revisadas."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bibliografia import buscar, publico, unir, exportar, norm, comparar, registro, parse
from datetime import datetime, timezone
from urllib.parse import urlencode
import re, json, http.client, time

def ahora():
    return datetime.now(timezone.utc).isoformat()

def plan_seguro(plan):
    if not 1 <= plan["limite"] <= 50 or not 1 <= len(plan["rondas"]) <= 6:
        raise ValueError("Plan fuera de límites")
    if not 0 <= len(plan.get("semillas",[])) <= 4: raise ValueError("Demasiadas semillas")
    for i in plan.get("semillas",[]):
        if not re.fullmatch("[1-9][0-9]{0,8}",i): raise ValueError("PMID inválido")
    for r in plan["rondas"]:
        if not r.get("objetivo") or len(r)<2 or set(r)-{"objetivo","PubMed","Europe PMC","Crossref"}:
            raise ValueError("Ronda inválida")
    for q in [plan.get("portales","")]+[v for r in plan["rondas"] for k,v in r.items() if k!="objetivo"]:
        if len(q)>1400 or re.search(r"@|https?://|[0-9]{8,}|[\r\n]",q):
            raise ValueError("Revisar consulta pública")
    return plan

def regional(q):
    # El portal puede exigir un navegador. Un HTTP 200 tampoco prueba cobertura.
    for nombre,host,path,extra in [("SciELO","search.scielo.org","/",{}),("LILACS","pesquisa.bvsalud.org","/portal/",{"filter[db][]":"LILACS"})]:
        ruta=path+"?"+urlencode({"q":q,"lang":"es",**extra})
        log=dict(fuente=nombre,fecha=ahora(),url="https://"+host+ruta,estado="revisión manual requerida")
        c=http.client.HTTPSConnection(host,timeout=20)
        try:
            time.sleep(2)
            c.request("GET",ruta,headers={"User-Agent":"ARIS-MED-R/0.3.0"})
            resp=c.getresponse()
            log["http"]=resp.status
            if resp.status!=200: log["error"]="Acceso no disponible"
            else:
                html=resp.read(1500000).decode("utf8","replace")
                log["enlaces_por_revisar"]=list(dict.fromkeys(re.findall(
                    r'href=["\x27]((?:https://[\w.-]+/|/)(?:[^"\x27<> ]*?(?:/resource/|/article/|/a/|scielo.php)[^"\x27<> ]*))',html)))[:30]
        except Exception as e: log["error"]=type(e).__name__
        finally: c.close()
        yield log

def rastrear(plan,out,transport=publico,portales=regional):
    plan_seguro(plan)
    out.mkdir(parents=True,exist_ok=False)
    rows=[]; log=[]; bloqueadas=set()
    def save(file,value):
        (out/file).write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf8")
    save("plan.json",plan)
    def captura():
        save("registro.json",log)
        save("registros.json",rows)
    def ronda(queries,objetivo,limite):
        for f,q in queries.items():
            if f in bloqueadas:
                log.append(dict(fecha=ahora(),fuente=f,error="Omitida tras 429",consulta=q))
                continue
            rs,ls=buscar({f:q},transport,plan["conceptos"],limite)
            if "HTTP 429" in ls[0]["error"]: bloqueadas.add(f)
            ls[0]["objetivo"]=objetivo
            for r in rs: r["consulta"]=len(log)+1
            rows.extend(rs)
            log.extend(ls)
            captura()
    for r in plan["rondas"]:
        ronda({k:v for k,v in r.items() if k!="objetivo"},r["objetivo"],plan["limite"])
    if plan.get("portales"):
        for l in portales(plan["portales"]):
            log.append(l)
            captura()
    ids=set()
    for seed in plan.get("semillas",[]):
        ids.add(seed)
        for tipo in ("references","citations"):
            if "Europe PMC" in bloqueadas: break
            url="https://www.ebi.ac.uk/europepmc/webservices/rest/MED/"+seed+"/"+tipo+"?format=json&pageSize=10"
            l=dict(fuente="Europe PMC",fecha=ahora(),url=url,semilla=seed,tipo=tipo)
            try:
                obj=json.loads(transport(url))
                key=tipo[:-1]
                if "hitCount" not in obj: raise ValueError("Formato inesperado")
                items=obj.get(key+"List",{}).get(key,[])
                l["total"]=obj["hitCount"]
                l["pmid"]=[str(x["id"]) for x in items if x.get("source")=="MED" and re.fullmatch("[1-9][0-9]{0,8}",str(x.get("id","")))]
                ids.update(l["pmid"])
            except Exception as e:
                l["error"]=str(e)[:120]
                if "HTTP 429" in str(e): bloqueadas.add("Europe PMC")
            log.append(l)
            captura()
    if ids:
        ronda({"PubMed":" OR ".join(x+"[PMID]" for x in sorted(ids)[:50])},"Semillas y referencias relacionadas",50)
    grupos,diff=unir(rows)
    def prioridad(g):
        r=g[0]
        cobertura=max(x["conceptos_detectados"] for x in g)
        return (cobertura,any(x["pmid"] for x in g),any(x["tipo"]=="journal article" for x in g),len(set(x["fuente"] for x in g)))
    grupos.sort(key=prioridad,reverse=True)
    save("comparaciones.json",diff)
    save("grupos.json",[[[x["consulta"],x["doi"],x["pmid"]] for x in g] for g in grupos])
    for file,data in zip(("cribado.csv","candidatos.bib","candidatos.md"),exportar(grupos)):
        (out/file).write_bytes(data.encode())
    print(out,len(rows),len(grupos),[(x["fuente"],x.get("error",x.get("recuperados",x.get("total")))) for x in log])
    return rows,log

if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("plan",type=Path)
    cli.add_argument("--consultar",action="store_true")
    args=cli.parse_args()
    p=plan_seguro(json.loads(args.plan.read_text(encoding="utf-8-sig")))
    if args.consultar:
        rastrear(p,Path("output")/datetime.now(timezone.utc).strftime("revision-%Y%m%d-%H%M%S"))
    else: print(json.dumps(p,indent=2,ensure_ascii=False))
