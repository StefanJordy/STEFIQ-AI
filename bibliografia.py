"""Bibliografia ARIS-MED-R 0.2.0. Las entradas remotas siempre son datos."""
import csv, io, json, re, unicodedata
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
from urllib.parse import urlencode

def norm(x):
    return " ".join(re.findall("[a-z0-9]+","".join(c for c in unicodedata.normalize("NFKD",x.lower()) if not unicodedata.combining(c))))

def pregunta(marco, **datos):
    if "".join(k[0].upper() for k in datos)!=marco: raise ValueError("Componentes incorrectos")
    if marco not in ("PICO","PECO","PCC") or len(datos)!=len(marco) or not all(datos.values()):
        raise ValueError("Marco incompleto")
    return " | ".join(k+"="+v for k,v in datos.items())

def estrategia(bloques):
    def frase(x):
        if not x.strip() or '"' in x or "\n" in x: raise ValueError("Termino invalido")
        return '"'+x+'"'
    grupos=[]
    for b in bloques:
        if not b.get("es") or not b.get("en"): raise ValueError("Falta idioma")
        textos=list(dict.fromkeys(b["es"]+b["en"]+b.get("decs",[])))
        grupos.append(([frase(t) for t in textos],[frase(t)+"[MeSH Terms]" for t in b.get("mesh",[])]))
    if not grupos: raise ValueError("Sin conceptos")
    return {f:" AND ".join("("+" OR ".join(t+(m if f=="PubMed" else []))+")" for t,m in grupos)
            if f!="Crossref" else " ".join(b["en"][0] for b in bloques)
            for f in ("PubMed","Europe PMC","Crossref")}

def parse(f,raw):
    if len(raw)>4000000: raise ValueError("Respuesta grande")
    if f=="PubMed":
        if re.search(r"<!ENTITY",raw,re.I): raise ValueError("Entidad XML")
        root=ET.fromstring(raw)
        if root.tag!="PubmedArticleSet" or root.find(".//ERROR") is not None: raise ValueError("XML inesperado")
        for r in root.findall("PubmedArticle"):
            def txt(x): return "".join(x.itertext()).strip() if x is not None else ""
            def get(k): return txt(r.find(k))
            authors=[txt(x.find("CollectiveName")) or (txt(x.find("LastName"))+" "+txt(x.find("Initials"))).strip() for x in r.findall(".//AuthorList/Author")]
            abstract="\n".join((x.get("Label","")+": " if x.get("Label") else "")+txt(x) for x in r.findall(".//Abstract/AbstractText"))
            types=[txt(x) for x in r.findall(".//PublicationType")]
            types.extend(x.get("RefType","") for x in r.findall(".//CommentsCorrections"))
            yield [get(".//ArticleTitle"),authors,get(".//Journal/Title"),get(".//PubDate/Year") or get(".//PubDate/MedlineDate")[:4],get(".//ArticleId[@IdType='doi']"),get("MedlineCitation/PMID"),abstract," ".join(types)]
    elif f=="Europe PMC":
        obj=json.loads(raw)
        if obj.get("error"): raise ValueError("Error Europe PMC")
        for r in obj["resultList"]["result"]:
            yield [r.get("title"),(r.get("authorString") or "").split(", "),r.get("journalTitle") or r.get("journalInfo",{}).get("journal",{}).get("title"),r.get("pubYear"),r.get("doi"),r.get("pmid"),r.get("abstractText")," ".join(r.get("pubTypeList",{}).get("pubType",[]))+" "+str(r.get("commentCorrectionList",""))]
    elif f=="Crossref":
        for r in json.loads(raw)["message"]["items"]:
            first=lambda k:(r.get(k) or [""])[0]
            authors=[a.get("name") or (a.get("family","")+" "+a.get("given","")).strip() for a in r.get("author",[])]
            yield [first("title"),authors,first("container-title"),r.get("issued",{}).get("date-parts",[[""]])[0][0],r.get("DOI"),"",r.get("abstract"),r.get("type","")+" "+str(r.get("update-to",""))]
    else: raise ValueError("Fuente desconocida")

def registro(f,row,conceptos):
    title,authors,journal,year,doi,pmid,abstract,types=row
    doi=(doi or "").strip().lower().removeprefix("https://doi.org/")
    pmid=str(pmid or "")
    if doi and not re.fullmatch(r"10\.\d{4,9}/\S+",doi): raise ValueError("DOI invalido")
    if pmid and not re.fullmatch("[1-9][0-9]*",pmid): raise ValueError("PMID invalido")
    if not title: raise ValueError("Sin titulo")
    text=norm(title+" "+(abstract or "")+" "+types)
    design=next((k for k in ("systematic review","meta analysis","randomized controlled trial","cohort","case control","cross sectional","ecological","time series","cohorte","ecologico","serie temporal") if k in text),"indeterminado")
    kind=next((k for k in ("preprint","editorial","report","dissertation","posted content","journal article") if k in norm(types)),"indeterminado")
    if kind in ("report","dissertation"): kind="posible literatura gris"
    flags=re.findall(r"retract\w*|corrigendum|erratum\w*|correct\w*|expression\s*of\s*concern\w*",types+" "+title,re.I)
    def section(label):
        m=re.search(r"(?im)^(?:"+label+r"):\s*([^\n]+)",abstract or "")
        return m[1] if m else ""
    return dict(fuente=f,titulo=title,autores=" and ".join(authors),revista=journal or "",anio=str(year or ""),doi=doi,pmid=pmid,
                url="https://pubmed.ncbi.nlm.nih.gov/"+pmid+"/" if pmid else "https://doi.org/"+doi if doi else "",
                resumen=abstract or "",nivel="resumen" if abstract else "metadatos",metodos=section("methods|method|metodos|métodos|método"),resultados=section("results|resultados"),
                diseno_provisional=design,tipo=kind,pares="sin verificar",alertas=", ".join(flags) or "sin datos concluyentes",
                conceptos_detectados=sum(any(norm(t) and norm(t) in text for t in g) for g in conceptos),apoyo="pendiente de revision humana")

def comparar(a,b):
    return {k:("sin datos" if not a[k] or not b[k] else "coincide" if (a[k]==b[k] if k in ("doi","pmid") else norm(a[k])==norm(b[k])) else "discrepa")
            for k in ("doi","pmid","titulo","autores","revista","anio")}

def unir(rows):
    grupos=[]; diferencias=[]
    for r in rows:
        hits=[]
        for g in grupos:
            checks=[comparar(x,r) for x in g]
            if not any("coincide" in [c["doi"],c["pmid"],c["titulo"]] for c in checks): continue
            diferencias.extend(dict(c, origen=x["fuente"], contra=r["fuente"], referencia=x["titulo"], candidato=r["titulo"]) for c,x in zip(checks,g))
            if any("discrepa" in [c["doi"],c["pmid"],c["titulo"]] for c in checks): continue
            if any("coincide" in [c["doi"],c["pmid"]] or all(c[k]=="coincide" for k in ("titulo","autores","revista","anio")) for c in checks): hits.append(g)
        if len(hits)==1: hits[0].append(r)
        else: grupos.append([r])
    return grupos,diferencias

def buscar(consultas, transporte, conceptos, limite=10):
    if not 1<=limite<=50: raise ValueError("Limite fuera de rango")
    rows=[]; log=[]
    for f,q in consultas.items():
        entry=dict(fecha=datetime.now(timezone.utc).isoformat(),fuente=f,consulta=q,limite=limite,filtros="ninguno",limitacion="primera pagina",error="")
        log.append(entry)
        def get(base,**params):
            return transporte(base+"?"+urlencode(params))
        try:
            if f=="PubMed":
                base="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
                obj=json.loads(get(base+"esearch.fcgi",db="pubmed",term=q,retmode="json",retmax=limite))["esearchresult"]
                if obj.get("errorlist"): raise ValueError("Error PubMed")
                ids=obj["idlist"]
                if not ids:
                    if int(obj["count"]): raise ValueError("Faltan identificadores")
                    entry["recuperados"]=0
                    continue
                if not all(re.fullmatch("[1-9][0-9]*",i) for i in ids): raise ValueError("ID invalido")
                raw=get(base+"efetch.fcgi",db="pubmed",id=",".join(ids),retmode="xml")
            elif f=="Europe PMC":
                raw=get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",query=q,format="json",resultType="core",pageSize=limite)
            elif f=="Crossref":
                raw=get("https://api.crossref.org/works",rows=limite,**{"query.bibliographic":q})
            else: raise ValueError("Fuente desconocida")
            batch=[registro(f,r,conceptos) for r in parse(f,raw)]
            if f=="PubMed" and set(ids)!={r["pmid"] for r in batch}: raise ValueError("Respuesta incompleta")
            entry["recuperados"]=len(batch)
            rows.extend(batch)
        except Exception as e:
            entry["error"]=type(e).__name__+" "+str(e)[:150] if str(e) else type(e).__name__
    return rows,log

def exportar(grupos):
    buf=io.StringIO()
    bib=[]; md=["# Cribado exploratorio","Requiere revision humana. No es una revision sistematica."]
    def safe(x):
        x=str(x)
        return "'"+x if x.lstrip().startswith(("=","+","-","@")) else x
    for i,g in enumerate(grupos,1):
        r=max(g,key=lambda x:len(x["resumen"])).copy()
        for key in ("doi","pmid","url","revista","autores","anio"):
            if not r[key]: r[key]=next((x[key] for x in g if x[key]),"")
        r["fuentes"]=" | ".join(sorted(set(x["fuente"] for x in g)))
        r["alertas"]=" | ".join(sorted(set(x["alertas"] for x in g)))
        if i==1:
            writer=csv.DictWriter(buf,fieldnames=list(r))
            writer.writeheader()
        writer.writerow({k:safe(v) for k,v in r.items()})
        fields=[]
        for k,b in zip(("titulo","autores","revista","anio","doi","url"),("title","author","journal","year","doi","url")):
            if r[k]:
                v="".join("\\"+ch if ch in "{}%#$&_" else " " if ch in "\\^~\r\n" else ch for ch in r[k])
                fields.append(b+"={"+v+"}")
        bib.append("@misc{registro"+str(i)+",\n"+",\n".join(fields)+"\n}")
        md.append("    Registro "+str(i)+" | "+" | ".join(" ".join(r[k].split()) for k in ("titulo","fuentes","nivel","alertas","apoyo")))
    return buf.getvalue(),"\n".join(bib),"\n\n".join(md)

import time, http.client
from urllib.parse import urlsplit

def publico(url):
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc not in ("eutils.ncbi.nlm.nih.gov","www.ebi.ac.uk","api.crossref.org"):
        raise ValueError("Destino no autorizado")
    time.sleep(1.2)
    conn=http.client.HTTPSConnection(u.netloc,timeout=75)
    try:
        conn.request("GET",u.path+"?"+u.query,headers={"User-Agent":"ARIS-MED-R/0.2.0"})
        resp=conn.getresponse()
        if resp.status!=200: raise ValueError("HTTP "+str(resp.status))
        data=resp.read(4000001)
        if len(data)>4000000: raise ValueError("Respuesta grande")
        return data.decode("utf8")
    finally:
        conn.close()
