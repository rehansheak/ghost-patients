import numpy as np
import pandas as pd
import pytest

from ghost_patients import inspect, text_report, verdict
from ghost_patients.checks import blended_rows
from ghost_patients import QUESTIONS, risk
from ghost_patients.checks import body_links, impossible, random_columns, recognize


def random_patients(n=1500, seed=1):
    """Every column drawn on its own, the way the careless datasets are made."""
    r = np.random.default_rng(seed)
    return pd.DataFrame({
        "PatientID": np.arange(n), "Age": r.integers(60, 91, n), "BMI": r.uniform(15, 40, n),
        "SystolicBP": r.integers(90, 180, n), "Cholesterol": r.uniform(150, 300, n),
        "Sex": r.integers(0, 2, n), "Smoker": r.integers(0, 2, n), "Diet": r.choice(["good", "fair", "poor"], n)})


def body_patients(n=1500, seed=1):
    """A crude body: pressure rises with age and weight, and illness follows both."""
    r = np.random.default_rng(seed)
    age = np.clip(r.normal(58, 14, n), 20, 95).round()
    bmi = r.normal(27, 4.5, n).round(1)
    sbp = (92 + 0.5 * age + 0.9 * (bmi - 27) + r.normal(0, 13, n)).round()
    chol = (150 + 0.8 * age + r.normal(0, 32, n)).round()
    sick = (r.random(n) < 1 / (1 + np.exp(-(sbp - 150) / 10))).astype(int)
    smoker = (r.random(n) < np.where(age < 50, .28, .12)).astype(int)
    meds = (r.random(n) < .1 + .6 * sick).astype(int)
    return pd.DataFrame({"Age": age, "BMI": bmi, "SystolicBP": sbp, "Cholesterol": chol,
                         "Heart disease": sick, "Smoker": smoker, "On medication": meds})


@pytest.mark.parametrize("seed", range(5))
def test_columns_drawn_separately_are_caught(seed):
    t = random_patients(seed=seed)
    assert verdict(inspect(t), len(t)) == "Looks generated"


@pytest.mark.parametrize("seed", range(5))
def test_columns_that_move_together_are_not_accused(seed):
    t = body_patients(seed=seed)
    assert verdict(inspect(t), len(t)) == "No sign found"


def test_small_tables_get_no_verdict():
    t = random_patients(120)
    assert verdict(inspect(t), len(t)) == "Too few rows to tell"


def test_row_order_does_not_change_the_verdict():
    t = random_patients(5000)
    assert verdict(inspect(t.sample(frac=1, random_state=3)), len(t)) == "Looks generated"


def test_missing_values_and_text_columns_do_not_break_it():
    t = body_patients()
    t.loc[::7, "BMI"] = np.nan
    t["Name"] = [f"person {i}" for i in range(len(t))]
    t["Empty"] = np.nan
    assert "No sign found" in text_report("t", t)


def test_a_careful_fake_gets_through():
    """A known blind spot, kept as a test so nobody forgets it."""
    r, real = np.random.default_rng(0), body_patients()
    copy = real.sample(len(real), replace=True, random_state=1).reset_index(drop=True)
    copy["SystolicBP"] += r.normal(0, 2, len(copy)).round()
    assert verdict(inspect(copy), len(copy)) == "No sign found"


def test_a_table_with_too_few_columns_gets_no_all_clear():
    rng = np.random.default_rng(3)
    table = pd.DataFrame({"age": rng.normal(50, 9, 500).round(1), "bmi": rng.normal(26, 4, 500).round(1)})
    assert verdict(inspect(table), len(table)) == "Not enough columns to tell"


def decimal_patients(n=600, seed=5):
    """Real-looking people with lab values stored to three decimals."""
    r = np.random.default_rng(seed)
    age = np.clip(r.normal(55, 13, n), 20, 95).round()
    return pd.DataFrame({"Age": age, "BMI": r.normal(27, 4, n).round(1), "Glucose": (70 + .6 * age + r.normal(0, 20, n)).round(),
                         "Creatinine": r.lognormal(0, .3, n).round(3), "Albumin": r.normal(3.6, .4, n).round(3),
                         "Bilirubin": r.lognormal(0, .8, n).round(3)})


def pad(table, invented, chop=(), seed=9):
    """Padding the way SMOTE does it: stop part of the way between two rows, the same part in every column."""
    r = np.random.default_rng(seed)
    x = table.to_numpy(float)
    a, b = r.integers(0, len(x), invented), r.integers(0, len(x), invented)
    new = pd.DataFrame(x[a] + r.random((invented, 1)) * (x[b] - x[a]), columns=table.columns)
    for c in chop:
        new[c] = np.floor(new[c])
    return pd.concat([table, new], ignore_index=True)


def test_padding_is_found_and_measured():
    share, _, (row, one, two, part) = blended_rows(pad(decimal_patients(), 300), look=300)
    assert share == pytest.approx(1 / 3, abs=.08)
    assert row > 600 and 0 < part < 1


def test_padding_is_found_when_whole_numbers_were_chopped():
    assert blended_rows(pad(decimal_patients(), 300, chop=["Age", "Glucose"]), look=200)[0] > .2


def test_honest_rows_are_not_called_blended():
    assert blended_rows(decimal_patients(2000), look=300)[0] == 0


def test_one_date_stored_four_ways_is_not_padding():
    r = np.random.default_rng(2)
    day = np.sort(r.random(900))
    t = pd.DataFrame({f"date {k}": day + .5 * k * (r.random(900) > .7) for k in range(5)} | {"age": r.integers(18, 80, 900)})
    assert blended_rows(t, look=200)[0] == 0


def test_rounding_hides_padding():
    """A known blind spot: with one decimal there is nothing left to measure."""
    assert blended_rows(pad(decimal_patients(), 300).round(1), look=200)[0] < .05


def test_verdict_names_the_padding():
    table = pad(decimal_patients(), 300)
    assert verdict(inspect(table), len(table)) == "Padded with invented rows"
    assert "of the way from row" in text_report("x", table)


def two_clouds(n=4000, seed=6):
    """A fake that fooled the first version: sick people get higher numbers, but each number is drawn at random."""
    r = np.random.default_rng(seed)
    sick = r.random(n) < .3
    return pd.DataFrame({"sugar": 80 + 10 * r.integers(0, 18, n) + 60 * sick, "hba1c": (np.where(sick, 57, 35) + r.integers(0, 30, n)) / 10,
                         "age": r.normal(50 + 10 * sick, 12).round(), "bmi": r.normal(27 + 3 * sick, 4).round(1), "diabetes": sick.astype(int)})


def test_random_numbers_inside_groups_are_found():
    table = two_clouds()
    assert random_columns(table) == (["sugar", "hba1c"], "diabetes")
    assert verdict(inspect(table), len(table)) == "Some columns look generated"


def test_linked_measurements_are_not_called_random():
    table = two_clouds()
    table["hba1c"] = (3 + table["sugar"] / 45 + np.random.default_rng(1).normal(0, .6, len(table))).round(1)
    assert random_columns(table)[0] == []


def test_one_random_looking_column_is_not_enough():
    """A day of the month is spread evenly and unrelated to anything, and there is nothing wrong with it."""
    table = decimal_patients(2000)
    table["Day"] = np.random.default_rng(8).integers(1, 29, 2000)
    assert random_columns(table)[0] == ["Day"]
    assert not next(f for f in inspect(table) if f.check == "Random columns").flagged


def test_impossible_blood_pressures_are_counted_but_do_not_accuse():
    table = decimal_patients(1000)
    table["SystolicBP"] = (90 + .6 * table.Age).round()
    table["DiastolicBP"] = (table.SystolicBP * .65).round()
    table.loc[:49, "DiastolicBP"] = 200
    assert impossible(table)[0][:2] == (50, 1000)
    assert verdict(inspect(table), 1000) == "No sign found"


def lab_table(n=1500, seed=9, real=True):
    """Blood results. In the real version each number follows from the others. In the fake one they are drawn separately."""
    r = np.random.default_rng(seed)
    hb = r.normal(14, 1.5, n)
    t = pd.DataFrame({"Hemoglobin": hb, "Hematocrit": 3 * hb + r.normal(0, .8, n), "LDL": r.normal(120, 30, n), "HDL": r.normal(52, 12, n)})
    t["Triglycerides"] = np.exp(4.8 - .02 * (t.HDL - 52) + r.normal(0, .4, n))
    t["Total Cholesterol"] = t.LDL + t.HDL + t.Triglycerides / 5
    if not real:
        t = t.apply(lambda c: r.permutation(c.to_numpy()))
    return t.round(1)


def test_real_blood_results_pass_and_shuffled_ones_break():
    assert not any(bad for *_, bad in body_links(lab_table()))
    broken = [name for name, *_, bad in body_links(lab_table(real=False)) if bad]
    assert {"hemoglobin and hematocrit", "total cholesterol and LDL", "LDL and the formula it comes from"} <= set(broken)


def test_links_can_be_wrong_even_when_there_are_plenty_of_them():
    """Everything here is tied to age, so nothing looks unrelated. The blood still makes no sense."""
    t = lab_table(real=False)
    age = np.random.default_rng(3).normal(60, 12, len(t))
    t["Age"] = age.round()
    for c in ("LDL", "Triglycerides", "HDL", "Hemoglobin"):
        t[c] = (t[c] + t[c].std() * (age - 60) / 25).round(1)
    t["Hematocrit"] = (42 - (age - 60) / 25 * 4 + np.random.default_rng(4).normal(0, 3, len(t))).round(1)
    assert verdict(inspect(t), len(t)) == "Doesn't add up medically"


def test_waist_to_hip_ratio_is_not_a_waist():
    assert not recognize(pd.DataFrame({"waisthip": np.random.default_rng(0).random(500)}))


def test_risk_needs_a_name_even_when_the_numbers_are_perfect():
    everything = dict.fromkeys(QUESTIONS, True)
    assert risk("No sign found", everything)[0] == "Low"
    assert risk("No sign found", everything | {"who": False})[0] == "High"
    assert risk("No sign found", everything | {"how": False, "paper": False})[0] == "Medium"
    assert risk("Looks generated", everything)[0] == "High"


def test_survey_weight_is_not_body_weight():
    """Round four: a real CDC table was accused because its "weight" column counts the people each person stands for."""
    r = np.random.default_rng(2)
    bmi = r.normal(28, 5, 1000)
    assert "weight" not in recognize(pd.DataFrame({"weight": r.uniform(5_000, 200_000, 1000), "BMI": bmi}))
    assert "weight" in recognize(pd.DataFrame({"weight": bmi * 2.9, "BMI": bmi}))
