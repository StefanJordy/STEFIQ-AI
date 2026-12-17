# STEFIQ AI

**Research planning and evidence review for secondary data · v0.5.1**

STEFIQ helps researchers document study proposals, check whether available variables support a design, and track evidence behind claims. It combines local Python tools, optional R scripts and instructions for an AI assistant. Researchers select sources, judge evidence and approve conclusions.

## Run two offline examples

Use a local source checkout and Python 3 on your PATH. The examples were checked with Python 3.14 using only the standard library. Run from the project root. No installation, API key, model or dataset download is required for these commands.

```sh
python -I -B -S -X utf8 stefiq.py tests/salud.json
python -I -B -S -X utf8 stefiq.py docs/plantillas/cartera.json
```

| Input | Expected JSON | Interpretation |
| --- | --- | --- |
| Synthetic adult health survey metadata | `estado: viable`, no `total` | The declared variables support the proposal. Originality or score justification is still missing. |
| Blank proposal P1 | `estado: condicional` | Check `pendientes` for missing variables, design details and other requirements. |

To start your own case, run `python -I -B -S -X utf8 stefiq.py` without arguments. It prints the path of a new directory under `output/`. Edit its copy of `cartera.json`, then pass that file as the argument. Keep case files private. Most field names and guides are in Spanish.

## How the components fit together

| Component | Responsibility |
| --- | --- |
| `AGENTS.md` and `.agents/skills/` | Instructions for a compatible assistant such as Codex. Cover discovery, methods, originality, review, evidence checks and editorial fit. |
| `stefiq.py` | Creates case folders, checks declared constraints and ranks eligible proposals using supplied ratings and supporting text. |
| `inteligencia.py` | Checks catalog metadata, approved aggregate profiles and feasibility. Query requests require separate local controls. |
| `bibliografia.py`, `explorar.py`, `verificar.py`, `sintetizar.py` | Support literature searches, record checks and evidence tables. Live searches require network access and public search terms. |
| `R/dna_importer.R` | Converts a defined set of aggregate files into a private candidate profile for custodian review. DNA here means dataset metadata. |
| `R/motor.R` | Optional synthetic examples of crude, stratified and directly standardized rates with confidence intervals. |

For R workflows install R separately and use Rscript with `--vanilla`. The [synthetic guide](docs/R-SYNTHETIC.md) includes an in-memory example. Run the file-writing demo only in a disposable checkout because it replaces existing outputs.

## Boundaries and data handling

- Scores depend on human inputs. A search can miss prior work. Repeated review by one model is self-review.
- Verify source coverage, study design, disclosure risk and conclusions before dissemination. Editorial assessments cannot guarantee acceptance. STEFIQ is not a clinical decision tool.
- The bundled catalog entry is fictional and pending. A custodian must approve each Gold summary locally. Keep raw records, credentials, private reports and approvals outside version control. Query testing has used synthetic fixtures only.
- SINADEF and INEI integrations remain suspended. Historical case files and generated outputs are unnecessary for the offline examples.

See the [manual](docs/MANUAL.md), [scientific workflow](docs/CIENCIA.md), [data guide](docs/DATA.md), [import guide](docs/IMPORTADOR.md) and [changelog](CHANGELOG.md).

## Citation and attribution

Created by Jordy Stefano Ricardo Vílchez Huisa, Peru. Cite [the software](CITATION.cff) with the version used. Record the exact commit, runtime versions, inputs, parameters and human review steps in your methods. Cite underlying studies and datasets separately.

Selected workflows adapt ARIS by wanshuiyin, copyright 2026. Retain the complete [MIT notice](docs/LICENSE-ARIS.txt) with redistributed copies or substantial portions of ARIS. See [provenance](docs/ARIS.md). Original STEFIQ contributions are distributed under the [MIT License](LICENSE).

## Reproduce the offline checks

Use a fresh disposable checkout. Put Python and Rscript on PATH. The full suite requires R with jsonlite, digest, DBI and duckdb already available. No network calls or private files are needed. Run in PowerShell from the repository root.

```powershell
$env:TMPDIR=$env:TEMP=$env:TMP=(New-Item -ItemType Directory .tmp).FullName
$env:LC_ALL=$env:LANG='C'
foreach ($file in Get-ChildItem tests/*.py) {
    python -I -B -S -X utf8 $file.FullName
    if ($LASTEXITCODE) { throw $file.Name }
}
foreach ($file in Get-ChildItem tests/*.R) {
    Rscript --vanilla $file.FullName
    if ($LASTEXITCODE) { throw $file.Name }
}
```

The importer tests leave synthetic files under .tmp. Use a new disposable checkout for each run. The query test builds 120 artificial rows. The fictional example_registry.v1 validation checks a separate 400-row metadata declaration. No approved profiles ship with this release.

Preview a sample search offline with `python -I -B -S -X utf8 explorar.py originalidad.json`. Live searches with `--consultar` send terms to external services. Review terms and permissions first. The historical pilot, its snapshot test and output-specific scripts are excluded. The three search plans in this checkout are generic examples.

Third-party dependencies are installed separately and retain their own licenses. The original ARIS notice is included verbatim.
