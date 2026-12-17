from pathlib import Path
import re
root=Path(".agents/skills")
names={"ideas","literatura","originalidad","metodo","revision","auditoria"}
for flow in names:
    name="aris-"+flow
    folder=root/name
    skill=(folder/"SKILL.md").read_text(encoding="utf8")
    a,header,body=skill.split("---",2)
    assert not a
    fields=dict(line.split(": ",1) for line in header.strip().splitlines())
    assert fields["name"]==name and re.fullmatch("[a-z0-9-]{1,64}",name)
    assert 0<len(fields["description"])<=1024 and not any(i in fields["description"] for i in ["<",">",": "])
    assert not re.search(r"\bTODO\b",skill) and "docs/CIENCIA.md" in body
    assert "docs/LICENSE-ARIS.txt" in body
    assert len(re.findall(r"^[1-4]\. ",body,re.M))==4
print("Seis habilidades: estructura, pasos y atribución OK")
