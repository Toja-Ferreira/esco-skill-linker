# Held-out test set: selection

Eight English course units exported from POF's DPUC table: 6 main units and 2 spares.

| Role | id | cod_uc | ano | Semester | Name | Area (inferred) | Shape | EN length (outcomes/contents) | File |
|---|---|---|---|---|---|---|---|---|---|
| main | 234 | 18050 | 2020 | S2 | Fundamentos Do Design | Design | mostly learning outcomes | 793 (509/284) | `fundamentos-do-design.json` |
| main | 7742 | 47653 | 2020 | S1 | Legislação E Administração Urbanística | Law | mostly topic list | 737 (48/689) | `legislacao-e-administracao-urbanistica.json` |
| main | 4026 | 41977 | 2020 | S1 | Química De Materiais Agro-Florestais | Chemistry | mostly learning outcomes | 1139 (823/316) | `quimica-de-materiais-agro-florestais.json` |
| main | 2594 | 41274 | 2021 | S2 | Metodologias De Avaliação Em Fisioterapia | Health (physiotherapy) | mostly topic list | 1319 (411/908) | `metodologias-de-avaliacao-em-fisioterapia.json` |
| main | 4146 | 42026 | 2022 | S1 | História Da Arquitetura, Das Estruturas E Técnicas Construtivas | History | mostly learning outcomes | 1526 (1007/519) | `historia-da-arquitetura-das-estruturas-e-tecnicas-construtivas.json` |
| main | 3424 | 41680 | 2021 | S1 | Energia Nos Edifícios | Civil engineering | mostly topic list | 1345 (405/940) | `energia-nos-edificios.json` |
| spare | 3557 | 41732 | 2021 | S2 | Gestão De Competências Pessoais E Interpessoais Para As Empresas E Organizações | Management | mostly learning outcomes | 607 (409/198) | `gestao-de-competencias-pessoais-e-interpessoais-para-as-empresas-e-organizacoes.json` |
| spare | 11096 | 40131 | 2024 | S1 | Psicologia Relacional | Psychology | mostly topic list | 1034 (357/677) | `psicologia-relacional.json` |

Each file is `{"Learning outcomes": objetivosEN, "Contents": conteudosEN}`. HTML tags are removed, entities are unescaped, the DPUC `';` artefact is collapsed, and whitespace and blank lines are collapsed.

## Selection rule

The rule was set before reading any unit's full text.

- **Candidates:** DPUC rows with non-empty `objetivosEN` and `conteudosEN` and at least 300 English characters in total. One row per `cod_uc`: the latest `ano`, then `semestre`, among the rows that have both English fields. This gives 3,540 course codes.
- **No dev-set areas:** no unit from a subject area already in the dev set (electronics, mathematics/statistics, cell/molecular biology, language education, programming, tourism/economics). The existing dev units (industrial electronics, maths and statistics, molecular cell biology labs, plurilingual intercultural education, programming fundamentals, tourism economics) are excluded too.
- **Different areas:** at least 4 different departments or scientific areas.
- **Mix of shapes:** some units mostly learning outcomes, some mostly topic lists.

## How the 8 were picked

The pick is mechanical: rows sorted by id, first match per slot. No random pick was used.

- **Areas are inferred from names:** DPUC has no department or scientific-area field, so the area comes from `nome_uc`.
- **Dev-area exclusion:** names matching the dev-set areas were excluded with a name pattern: ELETR/ELECTR, MATEM, ESTATÍST, CELULAR, MOLECULAR, PROGRAMA, TURÍS, ECONOM, PLURIL, LÍNGUA, DIDÁTICA.
- **Slots:** 8 slots, one area each: Design, Law, Chemistry, Health, History, Civil engineering, Management, Psychology. Each slot has a keyword pattern on `nome_uc`.
- **Shape by length:** slots alternate between two shapes, judged from field lengths only:
  - **Mostly learning outcomes:** `objetivosEN` is at least 1.5× `conteudosEN`.
  - **Mostly topic list:** `conteudosEN` is at least 1.5× `objetivosEN`.
- **Two patterns tightened (names only, before any text was read):**
  - **Civil engineering** first matched *Nanoestruturas de carbono*, a substring match on ESTRUTURAS. The pattern now requires a word boundary.
  - **Health** first matched a medical-informatics unit, which is too close to programming. INFORM is now excluded from that slot.

### Swaps after review

The reviewer approved the first-pass picks with two swaps. Each was replaced by the next row that the same rule gave:

- **Health:** *Linguística Clínica* (id 2580, cod_uc 41269) was replaced by *Metodologias de Avaliação em Fisioterapia* (id 2594). Reason: it is language-adjacent, too close to the dev set's language-education area.
- **Psychology:** *Psicologia da Educação II* (id 2842, cod_uc 41390) was replaced by *Psicologia Relacional* (id 11096). Reason: it is teacher-education-adjacent, which would bring back the "teach X" labelling problem.

## Spares rule

The two spares are *Gestão de Competências Pessoais e Interpessoais para as Empresas e Organizações* (id 3557) and *Psicologia Relacional* (id 11096).

A spare replaces a main unit only if that unit is unusable before any system runs on it:

- its English text is missing or mostly Portuguese, or
- it has fewer than 3 lines with content.

A third condition, "its POF page is not public", was dropped on 26 Nov 2026 (see "Public pages:
provenance only" below). The main 6 are unchanged. Spares come in only under the two conditions
above and the line-count rule.

A spare never replaces a unit because of its results.

## Public pages: provenance only (26 Nov 2026)

**Decision, made before any system has seen these files:** being public is not a criterion. The
dev courses were also exported from POF's DPUC table, not taken from public pages. The EC tool
only sees the pasted text, so whether a public page exists doesn't affect the test. The criterion
is dropped from the spares rule and from the test plan.

The pages below were found while checking, and are kept as provenance only. Each was fetched with
`curl`, without cookies or login, and matched by the code the page shows. The URL number is the UA
site's own id, not `cod_uc`.

| Role | cod_uc | Name | Public page |
|---|---|---|---|
| main | 18050 | Fundamentos Do Design | not located |
| main | 47653 | Legislação E Administração Urbanística | not located |
| main | 41977 | Química De Materiais Agro-Florestais | public page found: https://www.ua.pt/en/uc/6254 (shows code 41977) |
| main | 41274 | Metodologias De Avaliação Em Fisioterapia | public page found: https://www.ua.pt/en/uc/15837 (shows code 42464, probably a later recoding; the 41274 export is kept) |
| main | 42026 | História Da Arquitetura, Das Estruturas E Técnicas Construtivas | not located |
| main | 41680 | Energia Nos Edifícios | public page found: https://www.ua.pt/en/uc/14487 (shows code 41680) |
| spare | 41732 | Gestão De Competências Pessoais E Interpessoais Para As Empresas E Organizações | not located |
| spare | 40131 | Psicologia Relacional | public page found: https://www.ua.pt/en/uc/5603 (shows code 40131) |

## Publication of course texts

Whether real course texts may be published is an open question. That applies to these files and
to the dev course files (`data/courses/text/`, `data/courses/esco-tool/`). **Don't push this
branch until it is resolved.**

## Pre-run decisions (fixed before any system sees these files)

- **Line-count rule:** "If the main 6 courses yield fewer than 90 non-noise lines after the EC
  tool's split, both spares are added. Decided by line count only, counted before any candidate
  is looked at."
- **Teacher training:** "None of the test courses trains teachers" (decided from course names;
  applies to all 8, spares included).
- **Departments:** the export has no department field. Each department below was taken from a
  public UA document or plan where one was found, otherwise inferred from the name.

  | Name | Department or school | Source |
  |---|---|---|
  | Fundamentos Do Design | ESAN (Escola Superior de Design, Gestão e Tecnologias da Produção Aveiro Norte) | 2019-20 course report, TeSP Design de Produto (esan 2103) |
  | Legislação E Administração Urbanística | DCSPT (Ciências Sociais, Políticas e do Território) | inferred: Planeamento Regional e Urbano area |
  | Química De Materiais Agro-Florestais | DQ (Química) | course reports, Engenharia Química (dq 8242) |
  | Metodologias De Avaliação Em Fisioterapia | ESSUA (Escola Superior de Saúde) | Licenciatura em Fisioterapia plan |
  | História Da Arquitetura, Das Estruturas E Técnicas Construtivas | DECivil (Engenharia Civil) | inferred from the name |
  | Energia Nos Edifícios | DEM (Engenharia Mecânica) | Mestrado em Engenharia Mecânica plan |
  | Gestão De Competências Pessoais E Interpessoais… (spare) | DEGEIT (Economia, Gestão, Engenharia Industrial e Turismo) | inferred from the name |
  | Psicologia Relacional (spare) | ESSUA (Escola Superior de Saúde) | Enfermagem and Fisioterapia plans; course reports (essua) |

  The 6 main units span at least 5 departments or schools: ESAN, DCSPT, DQ, ESSUA, DECivil and
  DEM.
- **Closest neighbour to dev:** "Energia nos Edifícios" is the closest neighbour to dev (energy).
  It is kept because it is a different subject area (buildings).

## Text given to the EC tool

`text/<slug>.txt` holds each JSON in the format of the dev runs: the heading "Learning outcomes"
on its own line, then that field's text, then "Contents" on its own line, then that field's text,
with one newline at the end. The dev input files were not saved. The format was reconstructed
from the dev tool runs: in all 6 `data/courses/esco-tool/*.json`, the tool's lines joined back
together equal exactly that text, ignoring whitespace. The one exception is a "/" the tool
inserted in maths and statistics. Both headings come back as noise lines.


## File hashes (sha256)

Of every file in data/courses/test/ except this one (a file can't hold its own hash).

```
859bb04c4bddc4c64f084a0470705104d5bfa6c135e4012d5f2bf35c54c4b948  energia-nos-edificios.json
6cbcd8f72780753f5bd980004f42f7670b745f12d05739647e9a853f773921a8  fundamentos-do-design.json
224eeab6687daf30d6845d17d7d2da8a25a282ceae0f19658f31ba64e51e4b12  gestao-de-competencias-pessoais-e-interpessoais-para-as-empresas-e-organizacoes.json
65f05c95b21276b4582e720cbb6be00e69935b5ee37983a0edf5b8d408246d03  historia-da-arquitetura-das-estruturas-e-tecnicas-construtivas.json
3bff5675e24499528ee7e4d355c9a13aaafa0780e38edb2307e2aced532e5ae3  legislacao-e-administracao-urbanistica.json
629740764220caf2a3ac4805319b9596dc3cd0c3c16feb8d923ba40156459a08  metodologias-de-avaliacao-em-fisioterapia.json
9f27c329f0bb32aeef6a1751e978ad3ef1b82aca89566cbac536d2008064cfce  psicologia-relacional.json
1e99844df94326df28e145b75c527b63f79b039df4bbe14cc3c129925f77de26  quimica-de-materiais-agro-florestais.json
b40417e53afb782ac9bd39a20572afa376f82be8b95e776f36d15d22e387705a  text/energia-nos-edificios.txt
8940fec676a1cb1e1e8cc7cf250ec4f3e577ebc235d874f5aa99491556cda50b  text/fundamentos-do-design.txt
8952a0956bc2efb435b1a8328145ec609e9fe0b3a50d7db2139ee78dec8e91b2  text/gestao-de-competencias-pessoais-e-interpessoais-para-as-empresas-e-organizacoes.txt
81a52b30b7023ed0dfb0b740ede1ae58579d2931a5f154f210fd00a43264bbbc  text/historia-da-arquitetura-das-estruturas-e-tecnicas-construtivas.txt
9722503b16605706eadaa193e486a7596bf16ad2b8665ac0dbd5b224209b7f47  text/legislacao-e-administracao-urbanistica.txt
f50ce17bf4097f2bc6cc9a15cb99d27a9d88d426b4d7114f6f1e2b92f09dfd98  text/metodologias-de-avaliacao-em-fisioterapia.txt
e38b0096106233654bab24f50183c616c2ad1986eba6a994e23d6d851e521056  text/psicologia-relacional.txt
884fd275ec25a7ca4dea806ae44839de3d44ec967a9a13ce01bb8cc03199c2ec  text/quimica-de-materiais-agro-florestais.txt
```
