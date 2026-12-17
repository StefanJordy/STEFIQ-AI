from pathlib import Path
import sys,json,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from explorar import rastrear,plan_seguro
p=dict(limite=3,conceptos=[["asthma","asma"]],rondas=[dict(objetivo="A",PubMed="asthma"),dict(objetivo="B",PubMed="asma")],semillas=["1"],portales="asma")
def mock(url):
    if "esearch" in url: return '{"esearchresult":{"idlist":["1"]}}'
    if "efetch" in url: return "<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article><ArticleTitle>Asthma TEST</ArticleTitle></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"
    if "references" in url: return '{"hitCount":1,"referenceList":{"reference":[{"id":"1","source":"MED"}]}}'
    if "citations" in url: return '{"hitCount":0}'
    raise AssertionError()
def reg(q): return [dict(fuente=f,error="403") for f in ("SciELO","LILACS")]
with tempfile.TemporaryDirectory(dir=".tmp") as t:
    out=Path(t)/"sim"
    r,l=rastrear(p,out,mock,reg)
    assert len(r)==3 and len(l)==7
    assert l[4]["pmid"]==["1"] and l[5]["total"]==0
    assert len(json.loads((out/"grupos.json").read_text()))==1
    assert all(x["conceptos_detectados"]==1 for x in r)
    def deny(url): raise ValueError("HTTP 429")
    r,l=rastrear(p,Path(t)/"fail",deny,reg)
    assert not r and "Omitida" in l[1]["error"]
for change in (dict(limite=51),dict(semillas=["bad"]),dict(portales="test@example.com"),dict(rondas=[dict(objetivo="a",Otro="b")])):
    try: plan_seguro(dict(p,**change))
    except ValueError: pass
    else: raise AssertionError()
print("9 controles sin red OK")
