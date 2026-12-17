from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verificar import verificar
with tempfile.TemporaryDirectory(dir=".tmp") as t:
    def mock(url):
        if "esearch" in url: return '{"esearchresult":{"idlist":["1"]}}'
        if "efetch" in url: return "<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article><ArticleTitle>TEST</ArticleTitle></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"
        return '{"resultList":{"result":[{"title":"TEST B","pmid":"1"}]}}'
    r=verificar(["1","2"],Path(t)/"sample",mock)
    assert r["1"]["faltantes"]==["Crossref"]
    assert r["1"]["campos"][0]["titulo"]=="discrepa"
    assert len(r["2"]["faltantes"])==3
    try: verificar(["abc"],Path(t)/"bad",mock)
    except ValueError: pass
    else: raise AssertionError()
print("4 controles de cotejo OK")
