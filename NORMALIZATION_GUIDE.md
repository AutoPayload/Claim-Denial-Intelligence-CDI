# How to Normalize Data Like This in Python

A beginner's guide written for the files in this project:

- `data/input/claims_index.csv` — a flat table of claims (denials, payments, pending).
- `data/input/835/*.edi` — remittance advice files (what the payer paid/denied).
- `data/input/837/*.edi` — claim files (what the provider submitted).

The goal of this guide is to teach you *how* to normalize inputs like these. You
type the examples yourself in a REPL or a scratch script; none of this is the
solution to your project.

---

## Part 1 — What "normalize" actually means

The word has two meanings in Python. They are not the same thing.

### 1. Data cleaning / consistency

Making every value follow one rule so the data is predictable:

- `19800408` → `1980-04-08`
- `"   GREENFIELD INTERNAL MEDICINE "` → `"GREENFIELD INTERNAL MEDICINE"`
- `843.49` as a string → `843.49` as a number
- empty cells → `None` (or a consistent value)

This is what your claim files mostly need, and it is the focus of this guide.

### 2. Statistical scaling (for machine learning)

Shrinking numeric columns into a fixed range so a model treats them fairly.
Two common methods:

- **Min-max scaling**: `(x - min) / (max - min)` → every value lands between 0 and 1.
- **Z-score (standardization)**: `(x - mean) / std` → values centered around 0.

Do **not** do this to `billed_amount` unless you are feeding the number into a
model that cares about scale. It does not belong in a cleaned CSV you still read
by eye.

---

## Part 2 — Tools: plain Python vs pandas

For a small CSV, plain Python works fine. For anything bigger, `pandas` saves you
a lot of typing. This project already has a `.venv`, so the setup step is:

```powershell
.\.venv\Scripts\Activate.ps1
pip install pandas
```

Both approaches appear in this guide. Use plain Python first — it forces you to
understand what pandas does under the hood.

---

## Part 3 — String normalization

Look at real values in your CSV: payer names, provider names, descriptions.
They are already uppercase but may contain stray spaces, inconsistent spelling,
or invisible characters from copy-paste.

### The three basic string methods

```python
text = "   GREENFIELD INTERNAL MEDICINE   "

text.strip()        # -> "GREENFIELD INTERNAL MEDICINE"  (removes edge whitespace)
text.lower()        # -> all lowercase
text.title()        # -> First Letter Of Each Word Capitalized
```

`strip()` removes whitespace from both ends — not the middle. This matters
because `"AETNA"` and `"  AETNA"` look identical but are **different strings**
to Python, so they will never match in a group-by or a comparison.

### The "one name, one value" rule

Count how your payers actually appear:

```python
import csv

with open("data/input/claims_index.csv") as f:
    rows = list(csv.DictReader(f))

names = sorted({row["payer_name"] for row in rows})
print(names)
```

If `"BLUE CROSS BLUE SHIELD"`, `"BCBS"`, and `"Blue cross"` all show up, they
are three values for the same thing. Normalizing means picking **one** canonical
form and mapping everything to it:

```python
PAYER_ALIASES = {
    "BCBS": "BLUE CROSS BLUE SHIELD",
    "Blue cross": "BLUE CROSS BLUE SHIELD",
}

def normalize_payer(name: str) -> str:
    name = name.strip().upper()
    return PAYER_ALIASES.get(name, name)
```

The point is not the exact function — it is the habit of checking the unique
values, then collapsing them into one spelling.

---

## Part 4 — Dates

Your CSV stores dates like `19800408` (patient DOB) and `20251221` (service
date). That string sorts correctly by accident, but you cannot ask Python
"how old is this patient" or "which claim is oldest" with a string.

### Convert a string to a real date

```python
from datetime import datetime

raw = "19800408"                       # a string, like in your CSV
date = datetime.strptime(raw, "%Y%m%d")  # %Y year, %m month, %d day
print(date)                            # -> 1980-04-08 00:00:00
```

`strptime` = "string parse time". The format string tells Python exactly what
your input looks like. Common ones:

| Format | Input | Output |
|--------|-------|--------|
| `%Y%m%d` | `19800408` | `1980-04-08` |
| `%m/%d/%Y` | `04/08/1980` | `1980-04-08` |
| `%Y-%m-%d` | `1980-04-08` | `1980-04-08` |

### Convert back to a clean string

```python
date.strftime("%Y-%m-%d")   # -> "1980-04-08"
```

Why `YYYY-MM-DD`? Because when stored as text, it sorts the same way dates sort:
year first, then month, then day. `04/08/1980` sorts wrong (month first).

### Guard against bad values

Real data always has a surprise row. Never assume every value parses:

```python
def parse_date(raw: str) -> str | None:
    try:
        return datetime.strptime(raw.strip(), "%Y%m%d").strftime("%Y-%m-%d")
    except ValueError:
        return None          # leave bad dates as missing, not as a crash
```

---

## Part 5 — Numbers

`843.49` in a CSV arrives as the **string** `"843.49"`. You cannot do math on a
string.

```python
billed = "843.49"
total = float(billed)          # -> 843.49  (a real number)
```

### Blank vs zero — a decision, not a default

In your data, `paid_amount` is `0.0` on DENIED and PENDING rows. Is that "the
payer paid zero" or "we do not know yet"? Those are different facts.

- If a claim is pending, `paid_amount` is **unknown** → `None` / `NaN`.
- If a claim is denied, `paid_amount` is genuinely **0** → keep `0.0`.

Decide this once, in one place, and write it down in a comment or docstring. The
normalization is less important than being deliberate about it.

### Rounding

```python
round(10.095, 2)   # -> 10.09  (banker's rounding, be aware)
```

Never round until the end of a computation. Rounding early, then summing, gives
a different total than summing, then rounding.

---

## Part 6 — Missing values

Your CSV has genuinely empty cells — `rarc_code` and `denial_desc` are empty for
every PAID and PENDING row. Empty is a third state you must represent.

### With plain Python

The cell is the empty string `""`. Decide what it means per column:

```python
if row["rarc_code"] == "":
    row["rarc_code"] = None
```

### With pandas

```python
import pandas as pd

df = pd.read_csv("data/input/claims_index.csv")
print(df.isna().sum())      # count of missing values per column

df["rarc_code"] = df["rarc_code"].replace("", pd.NA)
```

`pd.NA` is pandas' way of saying "missing". `NaN` (not a number) is another,
common for numeric columns.

### Drop or fill — when?

- **Drop** a row only when the missing value makes the row useless for your
  purpose (e.g., missing claim ID).
- **Fill** only when you have a defensible value (e.g., fill a missing service
  date with the claim's receive date — never with a made-up number).

Do not blanket-drop or blanket-fill. Look at the column, ask why it is missing,
then decide.

---

## Part 7 — Codes as categories

`denial_code` holds values like `PR-2`, `CO-109`, `CO-18`. These are categorical
(they mean categories, not quantities). Normalizing categories is about
**consistency of spelling and format**, not about changing their value.

```python
code = "CO-109"
parts = code.split("-")            # -> ["CO", "109"]
prefix = parts[0].strip().upper()  # "CO"
number = parts[1].strip()          # "109"
normalized = f"{prefix}-{number}"  # "CO-109"
```

Why bother? Because `"co-109"`, `"CO 109"`, and `"CO-109"` will group as three
different categories. One format → one group.

The description column (`denial_desc`) is a different story: it is free text
(`"Coinsurance amount"`). If you need clean categories, build a mapping from
code → canonical description, and keep your own curated copy:

```python
DENIAL_DESCRIPTIONS = {
    "CO-109": "Not covered by this payer/contractor",
    "PR-1":   "Deductible amount",
    # ...fill in the rest from the code reference you already have
}
```

---

## Part 8 — EDI files (835 and 837)

This is the hardest part, so take it slow. The mental model is the whole trick.

### Step 1 — See the structure

A `.edi` file is **one giant line**. It is built from:

- **Segments** separated by `~`
- **Elements** (fields) inside a segment separated by `*`

So this chunk:

```
CLP*CDI0000001*4*843.49*0.00*0.00*MC*CDI0000001R*11
```

is one segment. Split on `*` and you get:

```
["CLP", "CDI0000001", "4", "843.49", "0.00", "0.00", "MC", "CDI0000001R", "11"]
```

- `CLP` is the segment type: "claim payment".
- `CDI0000001` is the claim control number — the key that links an 835 row back
  to the CSV and to the 837.

### Step 2 — Turn the line into segments

```python
with open("data/input/835/remittance_batch_001.edi") as f:
    content = f.read()

segments = content.split("~")
print(segments[0])          # ISA...
print(segments[1])          # GS...
```

### Step 3 — Turn segments into rows

The pattern for every claim in an 835:

```
CLP...      <- start a new record, claim control number is element 2
NM1*QC...   <- patient
CAS...      <- adjustment reason and amount (the denial)
SVC...      <- service line
DTM*472...  <- service date
LQ*HE...    <- remark code (optional)
```

You want to walk the segments, and each time you hit a `CLP`, start a new record
and collect the fields from the segments that follow it until the next `CLP`.

```python
records = []
current = None

for seg in segments:
    parts = seg.split("*")
    kind = parts[0]

    if kind == "CLP":
        current = {"claim_control_number": parts[1],
                   "status_code": parts[2],
                   "billed_amount": float(parts[3]),
                   "paid_amount": float(parts[4])}
        records.append(current)
    elif kind == "DTM" and current is not None:
        # DTM*472*20251221 -> service date
        current["service_date"] = parts[2]
    elif kind == "CAS" and current is not None:
        # CAS*CO*2*843.49 -> adjustment group, reason, amount
        current["adjustment"] = parts[2]
```

This is a skeleton, not the final answer — but it is the correct shape. You are
building a small state machine: `CLP` resets the state, everything else fills it.

### Step 4 — The 837 is the same game, different segments

The 837 uses `CLM` instead of `CLP`, and it carries more segments per claim
(submitter, patient, payer, diagnosis in `HI`, service line in `SV1`). The
*skill* is identical: split on `~`, split on `*`, recognize segment types, group
by claim control number.

### Step 5 — Merge back to your CSV

Once every file — CSV, 835, 837 — has a column called `claim_control_number`
with the same values (`CDI0000001`), you can join them on that key. In pandas:

```python
merged = csv_df.merge(edi_df, on="claim_control_number", how="left")
```

The reason the whole project works is that one ID connects all three sources.
Normalization is what makes that join possible.

---

## Part 9 — The pipeline order

Normalize in this order, one kind of fix at a time. Each step makes the next
easier:

1. **Strings first** — strip, case, aliases. Clean text before you parse it.
2. **Dates** — only after strings, because `" 19800408 "` must be stripped first.
3. **Numbers** — parse amounts to `float` after strings are clean.
4. **Missing values** — decide per-column meaning of empty/zero.
5. **Codes/categories** — collapse to one format.
6. **Merge** — join sources on `claim_control_number`.
7. **Scale (only if ML)** — min-max or z-score on the numeric columns a model
   will actually consume.

Write each step as a small function that takes the data in and returns it
normalized. Test each one on a few rows before moving on.

---

## Part 10 — Beginner mistakes to avoid

1. **Mutating the list while iterating it.** Build a new list with the results
   instead of changing the one you are looping over.
2. **Calling `.strip()` on `None`.** Check the value is not empty first:
   `value.strip()` crashes on `None`; `(value or "").strip()` does not.
3. **Not reading the unique values first.** Guessing what is in a column beats
   actually printing `set(column)`. Print first, normalize second.
4. **Normalizing the original file.** Read the input, build a **new** output,
   and keep the raw input untouched so you can re-run later.
5. **Rounding early.** Round at the end of a calculation, not during it.
6. **Treating empty and zero as the same thing.** Pending ≠ denied. Decide, and
   encode the decision as `None` vs `0.0`.
7. **Skipping the merge key.** If `claim_control_number` is not identical across
   all three sources, nothing joins. Normalize the key before anything else.

---

## Checklist to take away

- [ ] Print the unique values of every column before normalizing.
- [ ] Strip whitespace and pick one case/alias per categorical value.
- [ ] Parse dates with `strptime` + format, output `YYYY-MM-DD`.
- [ ] Convert amounts to `float`; decide blank-vs-zero per column.
- [ ] Represent missing data explicitly (`None` / `pd.NA`).
- [ ] Collapse code formats to one canonical spelling.
- [ ] Split EDI on `~`, then on `*`, group by `CLP`/`CLM`.
- [ ] Join sources on `claim_control_number`.
- [ ] Keep the raw input files untouched; write normalized output elsewhere.
- [ ] Only apply min-max/z-score if you are actually feeding a model.
