# Benchmark

## Tables that should pass

[Rdatasets](https://github.com/vincentarelbundock/Rdatasets) collects the example data shipped with R packages. I used every table with at least 300 rows and 5 columns that the checker could judge: 858 tables from 93 packages. Of those, 12 have titles saying they are simulated, hypothetical or fake, which leaves 846.

| Verdict | Tables | Share |
|---|---:|---:|
| Looks generated | 1 | 0.1% |
| Some columns look generated | 2 | 0.2% |
| Look closer | 6 | 0.7% |
| No sign found | 837 | 98.9% |

The table that "looks generated" and the six to "look closer" at are a rapeseed field trial, class sizes in Tennessee (STAR), food delivery times, two tables of US births per day, childhood cancer in Portugal and an energy survey. The verdict for every table is in `real_tables.csv`. Titles do not always admit that data is simulated, so a few of the 846 may not be real.

**That happened once.** The two "some columns" tables are a beet field laid out in rows and columns, which is a false alarm, and `attrition`, a table of 1,470 employees whose title says nothing. Its [help page](https://github.com/vincentarelbundock/Rdatasets/blob/master/doc/modeldata/attrition.html) quotes IBM calling it "a fictional data set". The check picked out the daily and hourly pay rates.

**These numbers are a little flattering.** I set the cut-offs while looking at these tables. I also demoted three signs to notes after seeing them fire on honest data.

## Health tables

| Table | What it is | Pairs related | Verdict |
|---|---|---:|---|
| Healthcare dataset (55,500) | Declared synthetic | 0% | Looks generated |
| Asthma disease data (2,392) | Kaggle | 0% | Looks generated |
| Alzheimer's disease data (2,149) | Declared synthetic | 1% | Looks generated |
| Heart attack risk (8,763) | Kaggle | 1% | Looks generated |
| Thyroid cancer risk (212,691)* | Kaggle | 9% | Look closer |
| Lung cancer survey (309) | Kaggle | 31% | No sign found |
| Sleep health and lifestyle (374) | Declared synthetic | 98% | **No sign found (missed)** |
| Stroke (4,981) | Origin questioned in print | 69% | **No sign found** |
| Obesity levels (2,111)* | 77% synthetic, by its authors | 85% | **No sign found (missed)** |
| Heart, Cleveland (303) | Real | 37% | No sign found |
| Pima diabetes (768) | Real | 72% | No sign found |
| BRFSS 2015 survey (253,680) | Real | 56% | No sign found |
| Framingham teaching data (4,240)* | Real | 55% | No sign found |
| Cirrhosis, Mayo Clinic (418)* | Real | 46% | No sign found |
| Breast cancer, Wisconsin (569)* | Real | 88% | No sign found |
| Fetal heart monitoring (2,126)* | Real | 96% | No sign found |
| NHANES subset (2,278)* | Real | 69% | No sign found |

\* Not looked at until the checks were written.

## Round two: ten tables it had never seen

The list, and what each page claims, was committed before anything was run ([a43ac8b](https://github.com/sheakrehan02-pixel/ghost-patients/commit/a43ac8b)). No cut-off was changed afterwards. Everything is in `round_two.csv`.

| Table | Its page says | Pairs related | Verdict | Looking by hand |
|---|---|---:|---|---|
| Medical insurance costs (1,338) | Synthetic | 29% | **No sign found (missed)** | 137 people are 18 or 19; every other age has 22 to 29 |
| Smoker status, Kaggle S3E24 (159,256) | Synthetic | 61% | **No sign found (missed)** | Made by a model that learned the real links |
| Heart failure (918) | Real | 82% | No sign found | 172 people have a cholesterol of 0, probably blanks |
| Cardiovascular disease (70,000) | Real | 48% | No sign found | 1,236 impossible blood pressures, some plainly typing slips |
| Indian liver patients (583) | Real | 69% | No sign found | Nothing odd |
| Hepatitis C blood tests (615) | Real | 60% | No sign found | Nothing odd |
| Maternal health risk (1,014) | Real | 100% | No sign found | 562 rows are copies, and two heart rates are 7 |
| Diabetes prediction (100,000) | No source | 67% | **No sign found** | **Looks generated** |
| Student depression (27,901) | No source | 30% | No sign found | Can't tell |
| Gym members (973) | No source | 37% | **No sign found** | **Heart rates look generated** |

*This is how the tool did on the day, before it could look inside groups. For what changed, see round three.*

So the tool accused none of the five tables described as real, and it missed both that are declared synthetic. Ten out of ten came back "No sign found". That is a much worse score than round one, where four Kaggle tables were filled in one column at a time.

I could not open the Kaggle pages from the machine that ran this. Rows and columns match the sizes quoted elsewhere for each table, but nobody has compared the files with the Kaggle downloads byte for byte.

**The diabetes table.** Two of its columns are blood sugar and HbA1c, which is a three-month average of blood sugar. [In real people the average and the HbA1c go up together](https://doi.org/10.2337/dc08-0545). Here:

- Among the 8,500 people with diabetes, the correlation between the two is -0.01. Among the 91,500 without, it is 0.00.
- Those two counts are exact round numbers.
- HbA1c takes 18 different values in 100,000 people. Each value is about equally common within each group.
- 25,495 people share a BMI of 27.32. That may only be how blanks were filled in.

Overall the two columns do look related (0.17), because people with diabetes get higher numbers in both. That is what fooled the check.

**The gym table.** Resting, average and highest heart rate have nothing to do with each other or with age (every correlation is between -0.04 and 0.06). All of them are spread flat between two limits, and 28 people have an average heart rate as high as their highest. Its other columns are linked, so the table as a whole passes.

## Round three: a new check, then eight more tables

Round two showed what was missing, so I built it. The new check holds one category still, such as diabetes yes or no, and looks at people who share it. A measurement counts as random when it is spread evenly over its values and unrelated to every other column. Two such measurements raise "Some columns look generated".

It now flags the diabetes table (HbA1c and blood sugar) and the gym table (age, highest and resting heart rate). **That proves little, because I built it while looking at those two.** So I committed a new list and the finished check together ([3cf9bc4](https://github.com/sheakrehan02-pixel/ghost-patients/commit/3cf9bc4)), then ran it once. Nothing was changed afterwards. The list is in `round_three.csv`.

| Table | Its page says | Pairs related | Verdict |
|---|---|---:|---|
| Diabetes health data (1,879) | Synthetic | 0% | Looks generated |
| Heart disease, Kaggle S6E2 (630,000) | Synthetic | 57% | **No sign found (missed)** |
| Synthea stroke patients (16,055) | Synthetic | 33% | **No sign found (missed)** |
| Synthea lung cancer patients (4,221) | Synthetic | 64% | **No sign found (missed)** |
| Diabetes in 130 US hospitals (101,766) | Real | 19% | No sign found |
| Kidney stones, NHANES (9,208) | Real | 34% | No sign found |
| Chronic kidney disease (400) | Real | 84% | No sign found |
| National Poll on Healthy Aging (714) | Real | 29% | No sign found |

One of four synthetic tables caught, and none of four real ones accused. The one it caught would have been caught before too, so **the new check has not yet found anything on a table nobody had looked at.** No table in this round has two random clouds in it, which is the one thing it was built for.

The three misses were built by careful tools. Synthea simulates whole lives, one illness leading to the next. The Kaggle table came from a model trained on real patients. Their links are there because somebody put them there, and a checker that looks for missing links has nothing to find.

**An idea that failed.** A model trained on a small table might copy its bumps: lots of people with a cholesterol of 234, few with 235. I measured bumps between neighbouring values. Real tables turned out to be just as bumpy, because people round, ages repeat and working hours cluster at 40. I threw it out.

**Two smaller fixes.** The tool now counts people whose blood pressure numbers are upside down or whose BMI doesn't match their height and weight. Real tables have typing slips too (the 70,000-person heart table has 1,236), so this never accuses on its own. And it used to say "0% copied rows" for a table with few columns without having looked. The maternal health table is 55% copies, and it now says so.

## Round four: asking for links that every body has

Round three missed Synthea because its patients have plenty of links. So the new check doesn't count links. It looks for specific ones. Hemoglobin is what fills red blood cells, so hematocrit has to follow it. In 10,739 American adults the two move together almost perfectly (0.97). In the Synthea stroke table it's 0.10.

There are 12 such links, plus two formulas (LDL and cell size are worked out from other columns). Each limit is **half of the weakest link found in any group** of that survey, by sex, age, diabetes or obesity. `links.py` works them out. Ten of the 858 ordinary tables have columns it can check, and none of their 14 links came out broken.

I committed the finished check and a list of nine new tables together ([26bc7b9](https://github.com/sheakrehan02-pixel/ghost-patients/commit/26bc7b9)), then ran them once.

| Table | Its page says | Verdict |
|---|---|---|
| Full body heart checkup (3,000) | Synthetic, built to keep the real links | **Look closer.** Triglycerides and HDL ignore each other (-0.03; real: -0.50) |
| Healthcare warehouse (5,000) | Synthetic | Looks generated |
| Synthea, 13 columns (2,859) | Synthetic | Looks generated |
| Pregnancy blood clotting (300) | Synthetic, from a small real group | **No sign found (missed)** |
| Heart and kidney survey, NHANES (2,023) | Real | **Doesn't add up medically (false alarm)** |
| Emergency room blood counts, Italy (11,052) | Real | No sign found |
| Anemia, Lucknow (374) | Real | No sign found |
| Anemia (15,300) | Doesn't say | No sign found |
| Blood health (486) | Doesn't say | Looks generated |

**Good:** three of four synthetic tables caught. The first one is the best catch so far. Its makers wrote that they kept the real links, and the old version would have passed it.

**Bad:** it accused a real CDC survey. That table has a column called `weight`, which isn't body weight. It's the number of Americans each person stands for. The tool now skips a "weight" that no human could have. That fix came **after** the test, so the false alarm stays in the count.

**All locked rounds together, as they came out on the day:** 4 of 10 synthetic tables caught, and 1 of 12 real ones accused. Today's version also catches both Synthea tables from round three, but it was built after seeing them.

## How careful does a fake have to be?

`careful_fakes.py` takes eight real tables and copies each one four ways. Every copy uses only real values, so no single number looks odd.

| How the fake was made | Accused, of 8 |
|---|---:|
| The real table | 0 |
| 1. Each column shuffled on its own | 8 |
| 2. Shuffled inside each diagnosis | 6 |
| 3. Keeping the strength of every pair (Gaussian copula) | 1 |
| 4. Learned from the real table (decision trees) | **0** |

I had already used some of these eight tables while building the tool, so read this as a picture and not as a score.

**This is the wall.** Once software has learned the links from real patients, these checks have nothing left to find. The one thing a careful fake can't have is a hospital that says "yes, those are our patients." So the tool now asks six questions about the source too, and a table nobody will put their name to is rated high risk however good it looks.

## Blended rows

Five real tables, padded with `imbalanced-learn` 0.14.2 (seed 0). Each number is the share of 200 sampled rows that the check called invented. 5% raises the flag.

| Table | Method | Really invented | As saved | 4 decimals | 3 decimals | 2 decimals | 1 decimal |
|---|---|---:|---:|---:|---:|---:|---:|
| Pima diabetes | SMOTE | 23% | 7% | 0% | 0% | 0% | 0% |
| | BorderlineSMOTE | 23% | 8% | 0% | 0% | 0% | 0% |
| | ADASYN | 21% | 5% | 0% | 0% | 0% | 0% |
| Framingham | SMOTE | 41% | 39% | 34% | 29% | 7% | 0% |
| | BorderlineSMOTE | 41% | 40% | 34% | 30% | 9% | 0% |
| | ADASYN | 41% | 42% | 35% | 30% | 11% | 0% |
| Breast cancer | SMOTE | 20% | 22% | 2% | 0% | 0% | 0% |
| | BorderlineSMOTE | 20% | 21% | 2% | 1% | 0% | 0% |
| | ADASYN | 21% | 21% | 1% | 1% | 1% | 0% |
| Cirrhosis | SMOTE | 41% | 38% | 38% | 31% | 6% | 0% |
| | BorderlineSMOTE | 41% | 41% | 38% | 31% | 6% | 0% |
| | ADASYN | 41% | 41% | 40% | 34% | 6% | 0% |
| Fetal monitoring | SMOTE | 57% | 41% | 25% | 27% | 18% | 3% |
| | BorderlineSMOTE | 57% | 52% | 46% | 38% | 26% | 7% |
| | ADASYN | 57% | 45% | 37% | 34% | 27% | 9% |

Pima is hard because only two of its eight columns have decimals, so there is little to check. Its ADASYN result sits right at the 5% line.

**False alarms:** 0 of the 586 ordinary and simulated tables that could be judged (four or more separate number columns, 200 or more rows). The cut-off was chosen with these tables in view. Each table had 200 rows tested. Only two had any suspicious rows, both below the 5% line: `Pollen` (2.5%), which is itself a made-up dataset from 1986, and `psid1` (0.5%).

**Found in the wild:** a public asthma project. Its padded training file scored 35% and its padded test file scored 20%. The unpadded pair scored 0%.

**Not caught:** the obesity table, 77% synthetic by its authors' own account. Its invented rows don't sit on straight lines. The authors used Weka, and I think it picks a new fraction for every column, but I haven't confirmed that in its code.

## What it cannot see

- **Fakes with links built in.** All 12 labelled simulations in Rdatasets got through, and so did six of the ten declared ones in the locked rounds.
- **Random numbers that aren't spread evenly.** The new check wants flat columns. Bell-shaped numbers drawn at random inside each group still pass.
- **Copies of real data with noise added.** `tests/test_checks.py` keeps this blind spot as a test.
- **Padding that was rounded** to one or two decimals, or made by a method other than straight-line blending.
- **Planned experiments.** A balanced design has unrelated columns on purpose.
- **Fewer than 300 rows.**

## Prior work

The R package [integrity](https://cran.r-project.org/package=integrity) covers clinical trial data and asks the user to describe the trial. [SynthEval](https://github.com/msdakot/syntheval) and similar tools compare a synthetic table with the real one it came from. This checker is for the case where all you have is one file from the internet.
