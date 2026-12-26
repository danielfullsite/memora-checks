# 8 questions lost their source in the top five

**LanceDB 0.17.0 → 0.42.1** · Full-text search · 300 English questions · 2,067 paragraphs

The number of questions with the expected paragraph in the top five rose from **278 to 282**. That gain hides two shifts. **12** questions gained a source and **8** lost one. Here is where each missing paragraph ranked. The question text matches the original dataset, including spelling.

| Question and expected paragraph | Before | After |
| --- | ---: | ---: |
| How many US presidents are alumni of the school?<br><code>Harvard_University#1350</code> | 2 | 8 |
| Which Panthers RB scored 6 TDs in the 13 games leading up to Super Bowl 50?<br><code>Super_Bowl_50#10</code> | 3 | 10 |
| What has presented problems to the US economy more than other nations?<br><code>Economic_inequality#1412</code> | 4 | >10 |
| The production of what signalling molecules is regulated by the immune system?<br><code>Immune_system#1252</code> | 2 | >10 |
| How much of the greenhouse effect is due to carbon dioxide?<br><code>Intergovernmental_Panel_on_Climate_Change#1652</code> | 4 | 6 |
| What was Frensh military presence at start of war?<br><code>French_and_Indian_War#1988</code> | 2 | >10 |
| What is the yearly cost of some notable prep schools in New England?<br><code>Private_school#1324</code> | 3 | 6 |
| In what episode did Doctor Who acknowledge having had a brother?<br><code>Doctor_Who#1470</code> | 3 | 8 |

**5 of these 8** still have their source in the top ten. **>10** means the source was absent from the ten saved results. Its exact rank is unknown.

## How many passages reach your model?

| Results per query | Before | After | Lost | Gained |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 219 | 238 | 8 | 27 |
| 3 | 263 | 273 | 7 | 17 |
| 5 | 278 | 282 | 8 | 12 |
| 10 | 290 | 289 | 6 | 5 |

Choose the cutoff your app uses to see which questions lost their source. A lost source warrants review. The experiment did not measure whether the model answered correctly.

<details>
<summary>Top 1 · 8 losses</summary>

| Question and expected paragraph | Before | After |
| --- | ---: | ---: |
| What does it take a country with high inequality longer to achieve?<br><code>Economic_inequality#1435</code> | 1 | 2 |
| The southern part of the Amazon forest was mainly impacted by drought in what year?<br><code>Amazon_rainforest#805</code> | 1 | 3 |
| In what year of 20th century, did Harvard release an important document about education in America?<br><code>Harvard_University#1357</code> | 1 | 3 |
| What happens when business underpays their workers?<br><code>Economic_inequality#1404</code> | 1 | 2 |
| What is a reason for the movement to legalize importing medicines from other countries?<br><code>Pharmacy#1217</code> | 1 | 2 |
| When did oil start getting priced in the terms of gold?<br><code>1973_oil_crisis#665</code> | 1 | 2 |
| What color are the numbers in the Super Bowl 50 logo?<br><code>Super_Bowl_50#24</code> | 1 | 2 |
| Which sitcom ended its broadcast run for ABC in 1983?<br><code>American_Broadcasting_Company#1137</code> | 1 | 2 |

</details>

<details>
<summary>Top 3 · 7 losses</summary>

| Question and expected paragraph | Before | After |
| --- | ---: | ---: |
| How many US presidents are alumni of the school?<br><code>Harvard_University#1350</code> | 2 | 8 |
| Which Panthers RB scored 6 TDs in the 13 games leading up to Super Bowl 50?<br><code>Super_Bowl_50#10</code> | 3 | 10 |
| The production of what signalling molecules is regulated by the immune system?<br><code>Immune_system#1252</code> | 2 | >10 |
| What is the most common form of oxygen on the planet?<br><code>Oxygen#635</code> | 3 | 4 |
| What was Frensh military presence at start of war?<br><code>French_and_Indian_War#1988</code> | 2 | >10 |
| What is the yearly cost of some notable prep schools in New England?<br><code>Private_school#1324</code> | 3 | 6 |
| In what episode did Doctor Who acknowledge having had a brother?<br><code>Doctor_Who#1470</code> | 3 | 8 |

</details>

<details>
<summary>Top 10 · 6 losses</summary>

| Question and expected paragraph | Before | After |
| --- | ---: | ---: |
| What has presented problems to the US economy more than other nations?<br><code>Economic_inequality#1412</code> | 4 | >10 |
| Where is the sculpture gallery now located?<br><code>Victoria_and_Albert_Museum#1000</code> | 9 | >10 |
| The production of what signalling molecules is regulated by the immune system?<br><code>Immune_system#1252</code> | 2 | >10 |
| What was the Rhine considered to invaders in WWII?<br><code>Rhine#1806</code> | 9 | >10 |
| On where are most tourist attractions focused in Victoria?<br><code>Victoria_(Australia)#529</code> | 6 | >10 |
| What was Frensh military presence at start of war?<br><code>French_and_Indian_War#1988</code> | 2 | >10 |

</details>

## Reproduce the comparison

From [this directory](./), run the command below. Exit code 1 is expected when a question regresses. Change `--k` to check another cutoff.

```sh
uvx memora-checks@0.1.16 before.jsonl after.jsonl --k 5
```

To verify the table, charts and [interactive demo](README.md#explore-the-300-questions) against the saved ranks, run `python3 rebuild.py --check`. Omit `--check` to regenerate them.

[What changed in the index](README.md) · [Six-library study](../../reports/2026-12-two-year-upgrade/)

Ranks derived from the first saved [before](before.jsonl) and [after](after.jsonl) runs. Questions and paragraph names from [SQuAD 1.1](https://github.com/rajpurkar/SQuAD-explorer) by Rajpurkar et al. Adapted data licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
