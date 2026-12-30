# Ghost Patients

Some of the "patients" in popular health datasets never existed. This checks a table for signs that a computer made them up.

![Two scatter plots of age against blood pressure. For real people the average climbs with age. In the made-up table it is flat.](benchmark/real_and_made_up.png)

In real people, blood pressure rises with age. If somebody fills in each column separately, that link disappears, however realistic each number looks. The tool looks for missing links like that one.

It matters because people train medical models on these files. In 2026, [Gibson, White and Barnett](https://doi.org/10.1186/s12916-026-04981-y) traced two datasets of doubtful origin into 125 published prediction models.

**It catches careless fakes, and few careful ones.** On 27 health tables listed before testing, it caught 4 of the 10 that say they are synthetic and wrongly accused 1 of the 12 described as real. [What happened and why](benchmark/RESULTS.md#round-four-asking-for-links-that-every-body-has).

## Use it

**In a browser:** open `docs/index.html` and choose a CSV file. Nothing is uploaded. The page has no server.

**In a terminal:**

```
pip install -r requirements.txt
python -m ghost_patients patients.csv
```

```
alzheimers_disease_data.csv: 2,149 rows, 35 columns
Verdict: Looks generated

  [x] Nothing is related: 1% of 528 column pairs are related. In real tables of people, age, weight, blood pressure and illness move together.
  [x] Flat measurements: 15 of 15 measurements are spread evenly from lowest to highest. Bodies bunch around a middle value.
```

## The idea

Bodies are connected. Older people have higher blood pressure, and heavier people have more diabetes. If someone fills each column on its own, those links vanish, and no amount of realistic-looking numbers brings them back.

| Sign | Weight |
|---|---|
| Fewer than 5% of column pairs are related | Strong |
| 5% or more of rows sit exactly between two other rows | Strong |
| Most measurements are flat instead of bell-shaped or skewed | Strong |
| Two or more measurements look like random numbers, even among similar people | Strong |
| Two or more links that every body has are missing, like hemoglobin and hematocrit | Strong |
| Categories have the same number of people in every group | Note only |
| Most measurements carry six or more decimals | Note only |
| 30% or more of rows are copies | Note only |
| Blood pressure upside down, or BMI that doesn't match height and weight | Note only |

A table with fewer than six comparable column pairs gets "Not enough columns to tell".

"Looks generated" needs the first sign and one more. A strong sign alone gives "Look closer", except that padding, random columns and missing medical links get verdicts of their own.

## Does the medicine make sense?

A made-up table can be full of links and still have the wrong ones. So the tool also looks for 12 links that a real body can't help having, and two formulas that labs use. If hematocrit doesn't follow hemoglobin, that isn't blood. The limits come from 10,739 adults in a US national survey, and they are loose on purpose: half of the weakest link found in any group.

## Where did it come from?

Software that learned from real patients can pass every test here. It got [all eight copies](benchmark/RESULTS.md#how-careful-does-a-fake-have-to-be) through. What it can't make up is a hospital that answers the phone.

```
python -m ghost_patients patients.csv --source
```

This also asks six questions, such as who collected the data and whether they wrote about it themselves, and rates the risk of using the table as low, medium or high. If nobody is named, the risk is high, however good the numbers look. The rules are in `ghost_patients/source.py`.

## Looking inside groups

A lazy fake can still look linked. Give everyone with diabetes higher numbers, draw each number at random, and blood sugar and HbA1c seem to rise together. They only do so because sick people sit in one cloud and healthy people in another. Inside each cloud there is nothing.

So the tool holds one category still and looks again. A popular Kaggle table of 100,000 patients passes the first check easily, with 67% of its columns related. Among people with the same diabetes status, its blood sugar and HbA1c have nothing to do with each other or with anything else.

## Invented rows inside a real table

Many projects pad a small group with a method called SMOTE before training a model. It picks two real patients and invents a third part of the way between them. The invented patient stops at the same fraction in every column, and chance doesn't do that. So the tool can point at one: "Row 954 is 67% of the way from row 546 to row 44 in every number."

This matters most when padding happens before the data is split for testing. The model is then graded on patients who don't exist, built from ones it has already seen.

## How well it works

**It rarely accuses honest data.** On 846 tables from 93 R packages, it said "Looks generated" once, "Some columns look generated" twice and "Look closer" six times. The loud mistake was a rapeseed field trial, a planned experiment where columns are meant to be unrelated. One of the other two turned out to be [fictional](benchmark/RESULTS.md#tables-that-should-pass).

**It finds padding and measures it.** I padded five real medical tables with the standard library's three methods. All 15 were caught. In the Framingham data, 41% of rows were invented and the tool said 39%. On 586 ordinary tables that it could judge, it raised no false alarm.

**It found padding nobody told it about.** One public asthma project here has invented rows in its training file and in its test file. Another script in the same project pads first and splits second.

**Rounding hides it.** At three decimals it still caught 9 of the 15. At one decimal it caught only two.

**It only catches careless fakes.** It flagged all four of the Kaggle health tables here whose columns were filled separately. It missed all 12 tables in the same R collection that are labelled simulated or fake, because their authors built the links in on purpose. Three more rounds of new health tables were listed before testing. It wrongly accused 1 of the 12 described as real, a CDC survey whose "weight" column turned out not to be body weight, and that is now fixed. It missed 6 of the 10 that say they are synthetic. It also misses the stroke dataset questioned in the paper above.

So "No sign found" is not a certificate. Details and every miss are in [benchmark/RESULTS.md](benchmark/RESULTS.md).

The browser version repeats the same checks in JavaScript but picks its own random sample of files over 2,000 rows. It gave a different verdict on 1 of the 858 tables in this collection: "Look closer" instead of "No sign found" for a table of German football results.

## Prior work

The Alzheimer's file in the example isn't a new catch. Its own Kaggle page says it's synthetic, and [Chaudhari and colleagues](https://doi.org/10.62441/actainnovations.vi.2024) audited it in 2026. They pointed out the flat columns, plus 186 people whose lower blood pressure number is as high as the upper one or higher.

Ganev and colleagues showed that SMOTE rows can be told apart by their geometry ([SMOTE and Mirrors](https://arxiv.org/abs/2510.15083), ICLR 2026), as a privacy attack. This tool uses the same fact for a different job: checking one unknown file, including files whose whole-number columns were chopped. The R package [integrity](https://cran.r-project.org/package=integrity) checks clinical trial data. For trials there is also the [IPD Integrity Tool](https://doi.org/10.1002/jrsm.1738), a 31-item checklist, and [INSPECT-IPD](https://www.medrxiv.org/content/10.64898/2026.02.06.26345217v1.full), which is still being developed. Those are made for experts looking at randomised trials. This one is for a loose table that somebody found online.

Machine-learning researchers are working on a wider version of the question: can you tell that any table is synthetic, with nothing to compare it to? [Kindji and colleagues](https://arxiv.org/abs/2503.01937) trained detectors on 14 public tables. On tables the detectors had never seen, the best one was only a little better than guessing. A [2025 study](https://www.researchgate.net/publication/391115615_Exploring_Detection_Methods_for_Synthetic_Medical_Datasets_Created_With_a_Large_Language_Model) (abstract only) looked for signs of made-up medical datasets written by GPT-4 and built a chatbot to score them.

So the idea is not new. What seems uncommon is a small open tool for one health table that uses medical facts, asks about the source and publishes its misses.

## What to do with a result

Treat it as a reason to ask the person who posted the data where, when and by whom it was collected. It is not proof of misconduct. Many made-up tables are honest teaching material that somebody else later mistook for patients.
