# wordreference-python-api

[![Tests](https://github.com/Big-Chungus-Dingus/wordreference-python-api/actions/workflows/tests.yml/badge.svg)](https://github.com/Big-Chungus-Dingus/wordreference-python-api/actions/workflows/tests.yml)

A small Python client for fetching translation data from
[WordReference](https://www.wordreference.com/).

This project is a Python rewrite inspired by the old JavaScript
`wordreference-api` package. It handles WordReference's current cookie challenge
and parses the current translation table layout.

## Install

```sh
pip install -e .
```

## Usage

```python
import wordreference

result = wordreference.translate("rainbow", "en", "es")

print(result.word)
print(result.pronunciation)
print(result.audio)

for section in result.sections:
    print(section.title)
    for entry in section.entries:
        print(entry.source, "=>", [target.text for target in entry.targets])
```

For JSON-ready output:

```python
data = result.to_dict()
```

You can also reuse a client:

```python
from wordreference import WordReferenceClient

client = WordReferenceClient()
result = client.translate("maison", "fr", "en")
```

## WordReference URLs

The client fetches the same public pages you would visit in a browser:

| Method | Example URL |
| --- | --- |
| `translate("rainbow", "en", "es")` | `https://www.wordreference.com/enes/rainbow` |
| `definition("rainbow")` | `https://www.wordreference.com/definition/rainbow` |
| `synonyms("rainbow")` | `https://www.wordreference.com/synonyms/rainbow` |
| `usage("affect")` | `https://www.wordreference.com/EnglishUsage/affect` |
| `collocations("rainbow")` | `https://www.wordreference.com/EnglishCollocations/rainbow` |
| `conjugation("run")` | `https://www.wordreference.com/conj/enverbs.aspx?v=run` |

## Supported Dictionaries

These dictionary codes were parsed from WordReference's homepage dictionary
selector. Translation calls use the two language codes directly:

```python
wordreference.translate("rainbow", "en", "es")  # uses dictionary code "enes"
```

| Code | Dictionary |
| --- | --- |
| `enes` | English-Spanish |
| `esen` | Spanish-English |
| `esfr` | Spanish-French |
| `espt` | Spanish-Portuguese |
| `esit` | Spanish-Italian |
| `esde` | Spanish-German |
| `enfr` | English-French |
| `fren` | French-English |
| `fres` | French-Spanish |
| `enit` | English-Italian |
| `iten` | Italian-English |
| `ites` | Italian-Spanish |
| `ende` | English-German |
| `deen` | German-English |
| `dees` | German-Spanish |
| `ennl` | English-Dutch |
| `nlen` | Dutch-English |
| `ensv` | English-Swedish |
| `sven` | Swedish-English |
| `enis` | English-Icelandic |
| `enru` | English-Russian |
| `ruen` | Russian-English |
| `enpt` | English-Portuguese |
| `pten` | Portuguese-English |
| `ptes` | Portuguese-Spanish |
| `enpl` | English-Polish |
| `plen` | Polish-English |
| `enro` | English-Romanian |
| `roen` | Romanian-English |
| `encz` | English-Czech |
| `czen` | Czech-English |
| `engr` | English-Greek |
| `gren` | Greek-English |
| `entr` | English-Turkish |
| `tren` | Turkish-English |
| `enzh` | English-Chinese |
| `zhen` | Chinese-English |
| `enja` | English-Japanese |
| `jaen` | Japanese-English |
| `enko` | English-Korean |
| `koen` | Korean-English |
| `enar` | English-Arabic |
| `aren` | Arabic-English |

WordReference also exposes these non-translation dictionaries:

| Code | Dictionary |
| --- | --- |
| `enen` | English definition |
| `enthe` | English synonyms |
| `enusg` | English usage |
| `encol` | English collocations |
| `enconj` | English conjugations |
| `eses` | Spanish definition |
| `essin` | Spanish synonyms |
| `esconj` | Spanish conjugations |
| `frconj` | French conjugations |
| `itit` | Italian definition |
| `itconj` | Italian conjugations |
| `caca` | Catalan definition |

## English Reference Pages

```python
import wordreference

definition = wordreference.definition("rainbow")
synonyms = wordreference.synonyms("rainbow")
usage = wordreference.usage("affect")
collocations = wordreference.collocations("rainbow")
conjugation = wordreference.conjugation("run")

print(definition.entries[0].definitions[0].text)
print(synonyms.synonyms)
print(usage.topics[0].notes)
print(collocations.sections[0].phrases)
print(conjugation.forms["simple past"])
```

More implementation detail is in [HOW_IT_WORKS.md](HOW_IT_WORKS.md).

## Tests

Run local parser/unit tests:

```sh
python -m unittest discover -s tests -v
```

Run the live WordReference structure canary:

```powershell
$env:WORDREFERENCE_LIVE_TESTS = "1"
python -m unittest tests.test_live_structure -v
```

The live test fetches real WordReference pages and fails if the key selectors no
longer return translation rows, definitions, synonyms, usage topics,
collocations, or conjugation forms.

## GitHub Scheduled Checks

This repo includes a GitHub Actions workflow at
`.github/workflows/tests.yml`.

It runs:

- local unit tests on every push and pull request;
- the live WordReference structure canary once per month;
- the live canary manually when you choose `Run workflow` in GitHub.

The monthly schedule is:

```yaml
schedule:
  - cron: "17 8 1 * *"
```

GitHub cron times are UTC, so this runs on the first day of each month at
08:17 UTC. Scheduled
workflows only run automatically after the workflow file is pushed to GitHub's
default branch.

The badge at the top of this README links to the workflow and shows whether the
latest run passed or failed. If your GitHub repository path is different from
`Big-Chungus-Dingus/wordreference-python-api`, update the badge URL to match.

To run it manually:

1. Push this repository to GitHub.
2. Open the repository on GitHub.
3. Go to the `Actions` tab.
4. Select `Tests`.
5. Click `Run workflow`.

If WordReference changes its HTML, the `Live WordReference structure canary` job
should fail. Open the failed run in GitHub Actions to see which selector stopped
working.

## Notes

WordReference does not publish an official public API for this HTML interface.
This client scrapes public pages, so selectors may need updates if the site
changes its markup.
