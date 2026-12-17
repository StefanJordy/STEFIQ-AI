from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sintetizar import render,keys
r=[dict(pmid="1",fuente="PubMed",doi="")]
a=dict.fromkeys(keys,"TEST")
a.update(pmid="1",result="=SUM(1)")
s=dict(question="Test",language="en",evidence=[a],sections=[dict(title="Review",claims=[dict(text="Test",kind="evidence",refs=["1"])])])
with tempfile.TemporaryDirectory(dir=".tmp") as d:
    p=Path(d)
    render(s,r,p/"en")
    assert "self-review" in (p/"en/informe.md").read_text(encoding="utf8")
    assert "'=SUM" in (p/"en/matriz.csv").read_text(encoding="utf-8-sig")
    s["language"]="es"
    render(s,r,p/"es")
    assert "Autorrevisión" in (p/"es/informe.md").read_text(encoding="utf8")
    for change in [dict(evidence=[a,a]),dict(evidence=[dict(a,doi="error")]),dict(evidence=[]),dict(sections=[dict(title="X",claims=[dict(text="X",kind="evidence",refs=["2"])])])]:
        try: render(dict(s,**change),r,p/"bad")
        except ValueError: pass
        else: raise AssertionError()
print("7 controles de síntesis OK")
