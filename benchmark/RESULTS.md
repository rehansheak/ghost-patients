# Benchmark

## Tables that should pass

[Rdatasets](https://github.com/vincentarelbundock/Rdatasets) collects the example data shipped with R packages. I used every table with at least 300 rows and 5 columns that the checker could judge: 858 tables from 93 packages. Of those, 12 have titles saying they are simulated, hypothetical or fake, which leaves 846.

| Verdict | Tables | Share |
|---|---:|---:|
| Looks generated | 1 | 0.1% |
| Look closer | 6 | 0.7% |
| No sign found | 839 | 99.2% |

The seven are a rapeseed field trial, class sizes in Tennessee (STAR), food delivery times, two tables of US births per day, childhood cancer in Portugal and an energy survey. The verdict for every table is in `real_tables.csv`. Titles do not always admit that data is simulated, so a few of the 846 may not be real.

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

So the tool accused none of the five tables described as real, and it missed both that are declared synthetic. Ten out of ten came back "No sign found". That is a much worse score than round one, where four Kaggle tables were filled in one column at a time.

I could not open the Kaggle pages from the machine that ran this. Rows and columns match the sizes quoted elsewhere for each table, but nobody has compared the files with the Kaggle downloads byte for byte.

**The diabetes table.** Two of its columns are blood sugar and HbA1c, which is a three-month average of blood sugar. [In real people the average and the HbA1c go up together](https://doi.org/10.2337/dc08-0545). Here:

- Among the 8,500 people with diabetes, the correlation between the two is -0.01. Among the 91,500 without, it is 0.00.
- Those two counts are exact round numbers.
- HbA1c takes 18 different values in 100,000 people. Each value is about equally common within each group.
- 25,495 people share a BMI of 27.32. That may only be how blanks were filled in.

Overall the two columns do look related (0.17), because people with diabetes get higher numbers in both. That is what fooled the check.

**The gym table.** Resting, average and highest heart rate have nothing to do with each other or with age (every correlation is between -0.04 and 0.06). All of them are spread flat between two limits, and 28 people have an average heart rate as high as their highest. Its other columns are linked, so the table as a whole passes.

**What would help most:** look inside groups. Split a table by each category, then ask whether the measurements are still related among people in the same group. The diabetes table falls apart the moment you do that. It needs testing on the 846 ordinary tables first, because a real table with a small group could look unrelated by luck.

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

- **Fakes with links built in.** All 12 labelled simulations in Rdatasets got through, and so did both declared ones in round two.
- **Links that only exist between groups.** See the diabetes table above.
- **Copies of real data with noise added.** `tests/test_checks.py` keeps this blind spot as a test.
- **Padding that was rounded** to one or two decimals, or made by a method other than straight-line blending.
- **Planned experiments.** A balanced design has unrelated columns on purpose.
- **Fewer than 300 rows.**

## Prior work

The R package [integrity](https://cran.r-project.org/package=integrity) covers clinical trial data and asks the user to describe the trial. [SynthEval](https://github.com/msdakot/syntheval) and similar tools compare a synthetic table with the real one it came from. This checker is for the case where all you have is one file from the internet.
