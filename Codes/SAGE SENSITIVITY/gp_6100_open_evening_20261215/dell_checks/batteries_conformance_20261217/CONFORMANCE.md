# Conformance of the sensitivity manuscript and its SI with the rules of Batteries (MDPI)

Checked on DELL-17, 17 December 2026, on copies, in the accepted view. Nothing was changed in the live files or in EndNote.

| File | SHA-256 begins | Note |
|---|---|---|
| Main | 8f1e73793185a85d | Unchanged in the live folder at 10:57 |
| SI, first copy | af273582fa52fe53 | Copied at 10:49 |
| SI, second copy | 91c4e41fcb1f402c | Installed by the main session at 10:51. One paragraph of Section S9 (run times) differs. Every finding below holds for both. |

## How the rules were read

All pages were opened on 17 December 2026. MDPI did not refuse any of them.

| Key | Page | How it was read |
|---|---|---|
| T | [Batteries Word template][T], copyright line 2026 | Full text read directly (`sources/batteries_template_text.txt`) |
| G | [Reference guide, 12th edition, December 2026][G] | Full text read directly (`sources/mdpi_acs_reference_guide_v12.txt`) |
| I | [Batteries Instructions for Authors][I] | Read through a fetch tool that returns short quotes and paraphrases, not the whole page |
| L | [MDPI layout guide][L] | Same as I |
| E | [MDPI ethics and data policies][E] | Same as I |
| A | [MDPI article types][A] | Same as I |

Words in quotation marks are MDPI's. "Yes" in the Read column means the rule was read on that page. "Yes, paraphrase" means the fetch tool gave the meaning but not the exact sentence.

**Free format at first submission (I).** "We do not have strict formatting requirements, but all manuscripts must contain the required sections." "Your references may be in any style, provided that you use the consistent formatting throughout." The journal format is requested at the revision stage. Rows marked "free now" can therefore wait until revision. I did not find the 200-word abstract limit among the things that are free.

## (a) Departures from a stated rule, most important first

| No. | Rule | Source | Read | Status | Location | Changes | Fix |
|---|---|---|---|---|---|---|---|
| 1 | Abstract: "A single paragraph of about 200 words maximum." The layout guide says "up to 200 words". | [T], [I], [L] | Yes | **363 words.** One paragraph, no citations: correct. | "Grid-battery service life and revenue depend..." | Wording | Text 1 (198 words) |
| 2 | Data Availability Statement is mandatory and must say where the data can be found, "including links to publicly archived datasets". | [T], [I] | Yes | **Incomplete.** It says the package is "stored locally" and that details "must be completed before submission". | "A review package contains the study design..."; SI Section S9, "The SHA-256 hash of the executed notebook..." | Wording, after a deposit | Text 2 |
| 3 | New computer code should be released in a public repository or as supplementary material. | [I] | Yes | **Not yet met.** No public code location is given. | Same paragraphs | Wording, after a deposit | Text 2 |
| 4 | Methods must "disclose details of how generative artificial intelligence (GenAI) has been used", including text, data, graphics, study design, analysis and interpretation. | [T], [I] | Yes | **Partly met.** Methods mention only analysis code. The Acknowledgments also list drafting, checking numbers and literature search. | Section 2.5, last sentence of "We also tested whether simpler calculations..." | Wording | Text 3 |
| 5 | The Acknowledgments statement must give "[tool name, version information]". | [T], [I] | Yes | **Versions are missing** for all five tools. | "During the preparation of this manuscript and study..." | Wording | Text 4 |
| 6 | "Any AI tools that were used must be declared in the cover letter on submission." A cover letter is required. | [E], [I] | Yes | **No cover letter found** in `SAGE sensitivity`, `_ops` or `SAGE\_ops` (three folder levels searched). | Not applicable | New text | Text 5 |
| 7 | "Citations and references in the Supplementary Materials are permitted provided that they also appear in the reference list here." | [T], [I], [L] | Yes | **One source fails.** The SimSES source archive (DOI 10.14459/2021mp1633017) is cited in the SI and is in neither list. SI references S1 and S2 are main references 2 and 68: correct. | SI Section S1, "The aging formulation is from Gasper, Collath..." | Wording and a new reference | Text 6 |
| 8 | References need author, title, source, year, volume and pages. | [I] | Yes, paraphrase | **Six entries are incomplete or malformed**: 11, 17, 34, 39, 52, 54. This applies even in free format. | Reference list | Reference data in EndNote | Reference table below |
| 9 | "Include the digital object identifier (DOI) for all references where available." | [T], [G] | Yes | **20 of 68 have no DOI**: 1 to 7, 9, 11, 13, 14, 17, 32, 33, 38 to 40, 54, 61, 65. | Reference list | Reference data in EndNote | Fill the DOI field for those that have one |
| 10 | Supplementary statement must name each item: "Figure S1: title; Table S1: title". | [T], [I] | Yes | **Titles missing**, and a bracketed placeholder remains. | "The following supporting information can be downloaded with this article {link..." | Wording | Text 7 |
| 11 | "Supplementary Materials must be mentioned in main text." | [L] | Yes | **Met as a whole, not item by item.** Tables S2, S3, S4 and Figure S2 appear only in the Supplementary Materials statement. I found no rule that demands a citation of each item. | Sections 1.1, 3.1 and 3.5 | Wording | Text 8 |
| 12 | Required section name "Materials and Methods". | [T], [I] | Yes | Headed "2. METHODS". | Heading of Section 2 | Heading | "2. Materials and Methods" |
| 13 | Funding: "This research was funded by NAME OF FUNDER, grant number XXX". | [T] | Yes | **No grant or contract number.** | "This material is based upon work supported by..." | Wording | Text 9 |
| 14 | Any role of the funders "must be declared in this section. If there is no role, please state" the fixed sentence. | [T] | Yes | **Sentence missing.** | "The authors declare no conflicts of interest." | Wording | Text 10 |
| 15 | Place figures and tables "after the paragraph of its first citation" (I) and "shortly after the first time they are cited" (L). | [I], [L], [T] | Yes | **Three items.** Table 2 and Figure 1 are first cited in Section 2.4 and stand in Section 3.1. Table 4 stands before the paragraph that first cites it. | "To measure an input's effect..."; "Five of the six outcomes met..." | Two sentences; one table moved | Text 11 |
| 16 | Figures "preferably no less than 600 dpi" in PNG, JPEG or TIFF. | [I], [L] | Yes | **Below the preferred value.** Effective resolution as placed: Figures 1, 2, 3 are 230, 330, 230 dpi; Figures S1, S2 are 221, 249 dpi. | All five figures | Formatting | Redraw with `savefig.dpi` 600. No data change. |
| 17 | Panels "should be labeled a, b, c, d", each described in the caption. Letters are recommended in place of "left, right". | [L], [T] | Yes | **Figures 1, 2, 3 and S2 have no panel letters.** The Figure 3 caption says "left panel". Figure S1 has letters, but its caption does not list them. | Figure captions | Figures and captions | Text 12 |
| 18 | Author Contributions: "The following statements should be used", with "writing—original draft preparation" and "writing—review and editing". | [T] | Yes | Two role names differ from the fixed form. | "Conceptualization, S.J.H. and M.M.N...." | Wording | Text 13 |
| 19 | The introduction should "briefly mention the main aim of the work and highlight the principal conclusions". | [T] | Yes | The aim is stated. The conclusions are not. | End of Section 1.2, "We study the simulator as it was built..." | Wording | Text 14 |
| 20 | State the type of the paper above the title. | [T] | Yes | Missing. | First line | One word | "Article" |
| 21 | Title: "avoid abbreviations and jargon that those outside of your field may not understand." | [L] | Yes | "SAGE" is in the title without explanation. This is advice, so the author decides. | Title, main and SI | Wording | "...A Sensitivity Study with the SAGE Simulator" |
| 22 | Citations: "Arabic numbers within square brackets", before the punctuation, with an en dash for ranges. | [G], [T] | Yes | **Free now.** Citations are superscripts and ranges use a hyphen (6-11). Placement before punctuation is correct. | All citations | Formatting | Switch the EndNote output style: [4,5], [6–11] |
| 23 | Reference format: number with a period, "Journal Abbreviation Year, Volume, pages", no issue number, DOI as a link. | [G] | Yes | **Free now.** The list shows "(1)", full journal names, 25 issue numbers and "DOI:". | Reference list | Formatting | The same change of output style |
| 24 | "Headings are written using title case." Levels are numbered 1., 1.1., 1.1.1. | [L], [T] | Yes | **Free now.** Level 1 is in capitals. Level 2 is in sentence case without the second period. | All numbered headings | Formatting | Heading list below |
| 25 | Equations are cited as "Equation (1)". | [L] | Yes | **Free now.** | "Equation 1 measures the service delivered..." | Formatting | "Equation (1) measures" |
| 26 | "Numbers 0–9 should be written as words unless they are a measurement." | [L] | Yes | **Free now.** Five counts in the main text and at least two in the SI. | "Meeting the prediction requirements..."; "We also increased calendar-loss scale..."; SI "We made the stricter refit..." and "Increasing calendar-loss scale..." | Wording, small | Text 15 |
| 27 | In Word, use "the Microsoft Equation Editor or the MathType add-on". | [I] | Yes | Main Equation 1 and SI Equations S1 to S10 are correct. The cycling law in S3 and the calendar law in S13 are typed as text with ^ signs. | SI "At constant depth of discharge...", "Let D* = 0.60...", "At constant temperature and state of charge..." | Formatting | Rebuild as Word equations with the same symbols |

## Exact replacement text

**Text 1, abstract (198 words, longest sentence 33).** It is the short abstract of 14 December with one sentence updated. All its numbers match the accepted main text.

> Grid-battery service life and revenue depend on parameters that describe aging, operation and electricity prices. We simulated 1,320 fleets of 100 grid storage systems, which we call modules, and fitted Gaussian process statistical models to measure the effects of ten parameters under fixed and changing daily price patterns. We counted each module's service until its energy capacity fell to 80% or the 25-year simulation ended. The amount of calendar aging (loss associated with time), the operating temperature and two parameters describing cycling aging (loss associated with charging and discharging) had the largest effects on average service. Additional simulations changed one parameter at a time. In 14 of 20 comparisons, the simulated change fell within the models' 90% uncertainty interval. The other six changes were smaller than predicted, and five concerned parameters with small effects. The way calendar loss grows with time also affected service, so the loss after one year did not determine service life. The scenario with a changing price pattern, which also has higher average prices, gave 0.498 more years of service and $527,000 more revenue per module. The models did not reliably rank the parameters by their effects on differences in service time among modules.

**Text 2, Data Availability Statement.** Items in square brackets are for the author.

> The study design, outcome records, fitted models, analysis scripts and SAGE source code used in this study are openly available in [repository name] at [https://doi.org/...]. Supplementary Section S9 describes the contents and the steps for reproducing the results.

In SI Section S9, change "The local review package keeps" to "The data package keeps". Replace "These local path names identify package contents and do not imply public access; a public repository identifier or review-access URL has not yet been issued." with "The package is available in [repository name] at [https://doi.org/...]."

**Text 3, last sentence of Section 2.5.** Replace "We used generative AI tools to help write and check the analysis code, as the Acknowledgments describe." with:

> We used generative AI tools to draft and edit text, to write and check the analysis code, to check reported numbers against the simulation records, and to search the literature. The Acknowledgments give the tools and versions. [Add here, if true: the tools also helped design the additional checks, draw the figures or interpret the results.]

**Text 4, Acknowledgments.**

> During the preparation of this manuscript and study, the authors used Claude [version] and Claude Code [version] (Anthropic) and ChatGPT [version] and Codex [version] (OpenAI) for the purposes of drafting and editing text, writing and checking analysis code, and verifying reported numbers against the simulation records. They used Undermind [version or access dates] for literature search. The authors have reviewed and edited the output and take full responsibility for the content of this publication.

**Text 5, points the cover letter must contain.**

1. The statement that begins "We confirm that neither the manuscript nor any parts of its content are currently under consideration". Copy its ending from the Instructions page, because the fetch tool cut it off.
2. "All authors have approved the manuscript and agree with its submission to Batteries."
3. The AI tools of Text 4.
4. Any earlier submission to an MDPI journal, with its manuscript number.
5. Suggested, with no rule found: say that the model paper (reference 2) is a separate manuscript, and give its status.

**Text 6, SimSES source.** In Section 2.1, after the sentence that begins "The aging laws use the formulation of Gasper et al.", insert:

> The rule for continuing calendar loss when temperature or state of charge changes comes from the SimSES source archive [new citation].

Add the archive to EndNote as Collath, N.; Gasper, P.; Jossen, A.; Smith, K.; Hesse, H., with its DOI. Take the title and year from the DOI page; I did not look them up. It becomes reference 67, and the present 67 and 68 become 68 and 69.

**Text 7, Supplementary Materials.**

> The following supporting information can be downloaded at https://www.mdpi.com/article/doi/s1, Figure S1: Emulator predictions compared with simulator results at the 60 withheld settings in each price scenario; Figure S2: Simulated mean service within 25 years against each leading input; Table S1: Meaning and basis of the ten input ranges; Table S2: Designs and responses in the studies discussed in the main literature review; Table S3: Effects on fifth-percentile service time; Table S4: Effects on the fraction of modules still operating at 25 years; Table S5: Effects on mean revenue; Table S6: Effects on revenue per service year; Table S7: Predicted outcomes for different discharge durations on fixed hardware; Table S8: Effects calculated from the mean prediction alone; Table S9: Effects measured by additional SAGE runs compared with emulator estimates. Sections S1 to S16 describe the simulator, the fitting and the additional checks.

MDPI fills in the link. The address above is the template's own.

**Text 8, citations of the four items.**

- Section 1.1, after "These studies examine how cells respond; they do not examine when the modules of a fleet retire.", add: "Supplementary Table S2 compares the designs of several of the studies cited here."
- Section 3.1, after "manufacturing spread ranks third in both scenarios, after calendar-loss scale and container temperature", add "(Supplementary Table S3)".
- Section 3.1, replace "The Supplementary Information records the estimated rankings" with "Supplementary Table S4 records the estimated rankings".
- Section 3.5, after "at 220 of the evolving-price settings", add "(Supplementary Figure S2)".

**Text 9, Funding.**

> This research was funded by the U.S. Department of Energy, Office of Electricity, Energy Storage Division, grant number [number].

**Text 10, Conflicts of Interest, if true.**

> The authors declare no conflicts of interest. The funders had no role in the design of the study; in the collection, analyses, or interpretation of data; in the writing of the manuscript; or in the decision to publish the results.

**Text 11, Section 2.4 and Table 4.**

- Replace "The effects in Table 2 are therefore in years of service per full input range." with "Effects on average service are therefore in years per full input range."
- Replace "Figure 1 and Supplementary Table S8 give both summaries, and Supplementary Section S11 gives their equations." with "Section 3.1 compares both summaries, and Supplementary Section S11 gives their equations."
- Move Table 4 and its caption below the paragraph that begins "Five of the six outcomes met the planned requirements".

The first citations of Table 2 and Figure 1 then fall in Section 3.1, directly before the items. Supplementary Table S8 is still cited in Section 3.1.

**Text 12, captions.** Add panel letters to the images, then insert after the first sentence of each caption:

- Figures 1 and 2: "(a) Static prices. (b) Evolving prices."
- Figure 3: "(a) Average service time. (b) Revenue." Change "The tallest bar in the left panel" to "The tallest bar in (a)".
- Figure S1: "(a) Average service time. (b) Fifth-percentile service time. (c) Standard deviation of service time. (d) Log mean revenue. (e) Fraction operating at 25 years. (f) Log revenue per service year."
- Figure S2: "(a–d) Static prices. (e–h) Evolving prices. In each row the inputs are, in order, calendar-loss scale, container temperature, cycling exponent and cycling-loss ratio."

**Text 13, Author Contributions.** Change "writing (original draft)" to "writing—original draft preparation" and "writing (review and editing)" to "writing—review and editing". The dashes belong to MDPI's fixed wording.

**Text 14, end of Section 1.2.**

> In both price scenarios, calendar-loss scale, container temperature, the cycling exponent and the cycling-loss ratio at the reference condition had the largest effects on average service. Calendar loss after one year did not by itself determine service life.

**Text 15, counts.**

- "at 9 static-price settings and 7 evolving-price settings" becomes "at nine static-price settings and seven evolving-price settings".
- "at 5 and 7 settings" becomes "at five and seven settings".
- "at 7 steps" becomes "at seven steps", in the main text and in SI Section S14.
- SI Section S5: "6 of 18 starts" becomes "six of 18 starts".

**Headings for row 24.** 1. Introduction; 1.1. Literature Review; 1.2. Approach; 2. Materials and Methods; 2.1. Simulated Modules and the Inputs Varied; 2.2. Simulation Design and Measures of Service and Revenue; 2.3. Gaussian-Process Fitting and Predictive Checks; 2.4. Comparing How Much Each Input Changes the Outcomes; 2.5. Designs of the Additional Checks; 3. Results; 3.1. Which Inputs Most Influence Service and Revenue; 3.2. Changes to the Calendar Aging Curve; 3.3. Price Scenario and Discharge Duration Comparisons; 3.4. Consequences of Simplifying the Fleet; 3.5. How Well the Emulators Predicted the Simulations; 3.6. Checking Predicted Changes in Average Service Time; 4. Discussion; 5. Conclusions; References. Delete the empty heading paragraph before "Supplementary Materials".

## Reference entries to correct in EndNote

| No. | Problem |
|---|---|
| 2 | Says "submitted" and names no journal. Use the true status. MDPI accepts "submitted", "accepted" and "in press" (T), and the Instructions also name "in preparation" (I). SI reference S1 says the same and must match. |
| 11 | Shown as a preprint without a DOI. The first author is given as "Gratiet, L. L."; I believe the family name is "Le Gratiet" (from general knowledge, please check). |
| 17 | Book chapter without editors, publisher city or DOI. |
| 34 | The link runs into the DOI: "https://arxiv.org/abs/2607.22421DOI". |
| 39 | Conference paper without pages or paper number. |
| 44 | "Gallachóir, B. Ó."; I believe this should be "Ó Gallachóir, B." (from general knowledge, please check). |
| 52 | No page or article number after "16 (2)". |
| 54 | No publisher, report number or link. |
| 1, 7 | Books without publisher city and country. |
| 65 | "IEEE: pp 701" lacks the publisher city. |

Cosmetic only: 12 DOIs contain a stray capital, for example "10.1016/j.Jpowsour" (23, 24, 35, 42 to 45, 48, 50, 51, 55, 56). DOIs do not depend on capitals, so the links should still work.

## (b) Only the author can supply

1. The repository, its DOI and licence, and a decision on releasing the SAGE code and the model manuscript in the same package.
2. The grant or contract number. An older model-paper file (`SAGE\SAGE NEW.Gasper.Harris.copy.docx`) gives Contract No. DE-AC02-05CH11231. I have not confirmed that it applies here.
3. Whether the funder also pays the publication charge. The Instructions ask for this (I, paraphrase).
4. Agreement of coauthor Marcus M. Noack to this version, to the submission, and to the sentence "All authors have read and agreed to the published version of the manuscript."
5. The true status of the model paper. The manuscript says submitted; the request for this check says it is in preparation.
6. Versions of the AI tools, and whether they helped with study design, figures or interpretation.
7. Confirmation that neither author has a conflict and that the funder had no role.
8. Whether anyone else who wrote SAGE code should be thanked. MDPI says contributors who are not authors "should be listed in the acknowledgments" (E). The paper credits software to S.J.H. alone, and the repository notes also name Esquivel for the code.
9. Three suggested reviewers (I), and ORCID numbers. The Instructions say only that an ORCID icon is added to the published paper. I found no statement that an ORCID is required.

## (c) Preferences, or work the MDPI production team does

- Commas in four-digit numbers (1,320). The rule asks for commas from five digits (L, I), and I found nothing that forbids them at four. No change needed.
- MDPI's Word template, page size, fonts and journal abbreviations. MDPI abbreviates journal names when the full title is left ([reference page](https://www.mdpi.com/authors/references)).
- An Abbreviations list. The layout guide calls it optional.
- In the SI text, Figure S1 and Table S7 are not cited individually near where they stand. Table S2 names its studies without main reference numbers. All of those studies are in the main list.
- The supplementary tables are first cited in the main text in the order S1, S8, S5, S6, S7, S9. The rule on order was read for main figures and tables. I found no statement that it covers supplementary items.
- Accept all tracked changes and remove the replaced figures before upload. I found no rule, but readers of the file would otherwise see the deleted text.

## Checked and correct

| Item | Result |
|---|---|
| Citation order | Extracted from the EndNote display text: 41 citation groups, first appearances run 1 to 68 without a gap or reversal. All 68 entries are cited. None is cited only in a table or caption. |
| SI citations | S1 and S2 are both in the main list |
| Authors, affiliations, emails, corresponding author | Match the template and layout guide |
| Keywords | Eight (three to ten allowed), separated by semicolons |
| Section order and back-matter order | Match the template, apart from the name of Section 2 |
| Institutional Review Board and Informed Consent | Not needed, since no humans or animals are involved. The current Batteries template has no such headings, and the layout guide lets authors exclude them. |
| Main figures and tables | Figures 1 to 3 and Tables 1 to 4 are first cited in order. Table captions stand above, figure captions below. |
| Tables | Editable Word tables at 9 pt (minimum 8 pt) |
| Numbers and units | Spaces before units, none before %, true minus signs, commas from five digits, 24-hour times. No exceptions found. |
| Figure text | English, decimal points, true minus signs. I found no minimum text size for figures. |
| Supplementary numbering | Figures S1 and S2, Tables S1 to S9 and Equations S1 to S10 run in order. I found no rule for the file name. |
| Length | No limit found in I or A. The main text has about 11,300 words before the references, tables included. |
| File size | 2.6 MB in all (limit 120 MB) |
| Preprints | Allowed if not peer reviewed. Any posting must be disclosed with its DOI and licence (E). |
| Overlap with the model paper | I found rules against parallel submission and uncredited reuse of one's own text, and none on related manuscripts. Compared with `SAGE\SAGE.docx`, shared runs of ten or more words are 0.74% of the main text, all in Funding and Acknowledgments, and 0.08% of the SI. |

## The possible replacement abstract of 14 December

`_ops\manuscript_review_20261214\short_abstract_20261214.txt` has **203 words**. The template says "about 200", and the layout guide says "up to 200". It was not edited.

| In the short abstract | In the accepted main text |
|---|---|
| "0.680 more years of service" | The main result is now **0.498** years (abstract, Sections 3.3 and 4, Table 3). The value 0.680 remains only as the result under the old 21:00 rule. |
| "$313,000 more revenue per module" | The main result is now **$527,000**. The value $313,000 remains only under the old rule. |
| "when discharge had to end by 21:00" | The rule now applies only to the static-price runs (Section 2.1). |

Every other number still matches: 1,320 fleets, 100 modules, ten parameters, 80%, 25 years, two cycling parameters, 14 of 20, 90%, six, five and one year.

## Not checked

- The full wording of some sentences in the Instructions, layout and ethics pages, because the fetch tool shortens them.
- The submission website itself, including any fields it requires.
- Whether an MDPI output style is installed in EndNote. The library was not opened.
- Whether each missing DOI exists. No manuscript text was sent to a search service.
- The final page layout. Word was not used.

Scripts and their outputs are in this folder: `extract.py`, `check_refs.py`, `check_reflist.py`, `check_text.py`, `check_figs.py`, `check_overlap.py`, `read_template.py`, `read_pdf.py`.

[T]: https://www.mdpi.com/files/word-templates/batteries-template.dot
[G]: https://mdpi-res.com/data/the-mdpi-acs-reference-list-and-citations-style-guide-v12.pdf
[I]: https://www.mdpi.com/journal/batteries/instructions
[L]: https://www.mdpi.com/authors/layout
[E]: https://www.mdpi.com/ethics
[A]: https://www.mdpi.com/about/article_types
