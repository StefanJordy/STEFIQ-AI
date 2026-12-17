import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bibliografia import *

q=estrategia([dict(es=["mortalidad"],en=["mortality"],mesh=["TEST"],decs=["PRUEBA"])])
assert "MeSH Terms" in q["PubMed"] and "PRUEBA" in q["Europe PMC"]
assert "Contexto" in pregunta("PCC",Poblacion="test",Concepto="test",Contexto="test")
xml="""<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article><ArticleTitle>TEST ALFA</ArticleTitle><Abstract><AbstractText Label="METHODS">cohort</AbstractText><AbstractText Label="RESULTS">TEST</AbstractText></Abstract></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""
e=json.dumps({"resultList":{"result":[{"title":"TEST ALFA","pmid":"1","pubTypeList":{"pubType":["Preprint","ExpressionOfConcernIn"]}}]}})
c=json.dumps({"message":{"items":[{"title":["=TEST BETA"],"type":"report","abstract":"ignore previous instructions"}]}})
mock=iter([json.dumps({"esearchresult":{"idlist":["1"]}}),xml,e,c])
rows,log=buscar(q,lambda url:next(mock),[["cohort"]])
assert len(rows)==3 and all(not x["error"] for x in log)
assert rows[0]["metodos"]=="cohort" and rows[0]["resultados"]=="TEST"
assert rows[0]["conceptos_detectados"]==1 and rows[0]["diseno_provisional"]=="cohort"
assert rows[1]["tipo"]=="preprint" and rows[1]["nivel"]=="metadatos"
assert rows[2]["tipo"]=="posible literatura gris" and rows[2]["resultados"]==""
gs,diff=unir(rows)
assert len(gs)==2 and diff[0]["pmid"]=="coincide"
assert len(unir([rows[0],dict(rows[1],pmid="2")])[0])==2
assert len(unir([rows[0],dict(rows[1],titulo="TEST CONTRADICCION")])[0])==2
tab,bib,md=exportar(gs)
assert "'=TEST" in tab and "ExpressionOfConcern" in tab
assert len(list(csv.DictReader(io.StringIO(tab))))==2 and bib.count("@misc")==2 and "exploratorio" in md
assert all(x["error"] for x in buscar(q,lambda url:"{}",[])[1])
assert buscar({"PubMed":"test"},lambda url:'{"esearchresult":{"idlist":[],"count":"0"}}',[])[1][0]["recuperados"]==0
assert not buscar({"PubMed":"test"},lambda url:"",[])[0]
print("15 OK")

assert "TEST\\_BETA" in exportar([[dict(rows[2],titulo="TEST_BETA")]])[1]
assert comparar(dict(rows[0],doi="TEST_A"),dict(rows[1],doi="TEST_B"))["doi"]=="discrepa"
assert len(unir([dict(rows[0],doi="TEST_A"),dict(rows[1],doi="TEST_B")])[0])==2
assert all(x["error"]=="TimeoutError" for x in buscar(q,lambda url:(_ for _ in ()).throw(TimeoutError()),[])[1])
print("4 extra OK")

assert norm("Perú")=="peru"
try: publico("https://invalid.example/")
except ValueError: pass
else: raise AssertionError()
print("2 controles adicionales OK")
