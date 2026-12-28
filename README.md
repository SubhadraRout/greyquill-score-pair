# Greyquill FDE intern task: score_pair

Part 1 of the Greyquill forward deployed engineer intern application.
`score_pair.py` fills in `score_pair(a, b, plan)` from Greyquill's starter file and keeps the
`FieldComparison` and `MatchResult` classes and the `PLAN` as they were.

## Run it on two records of your choice

Put `customer-records.csv` (from https://www.greyquill.io/careers/fde-intern) in this folder,
then run:

```
python run_pair.py R0087 R0126
```

That prints the confidence, the algorithm and each field score for the pair.

## Libraries

Only the Python standard library: `re`, `unicodedata`, `dataclasses`, `datetime`, `csv`, `sys`.

## How each method scores

- **phonetic (name, weight 0.25):** the name is split into lower-case tokens, so word order,
  punctuation and case do not matter ("Patel, Fatima" equals "fatima patel"). Each token is
  compared with a Soundex code (so "Sanjay"/"Saanjay" and "Deepika"/"Depika" match), a normalised
  edit similarity, and a rule that an initial such as "S." matches any token starting with the
  same letter. The field score is the average of the best token match in each direction.
- **edit_distance (email, weight 0.20):** 1 minus Levenshtein distance divided by the length of
  the longer string, after trimming and lower-casing.
- **normalized_phone (phone, weight 0.20):** digits only after removing +91, a leading 0, spaces
  and hyphens. 1.0 when equal, otherwise 0.0.
- **date (date_of_birth, weight 0.20):** parses `YYYY-MM-DD`, `DD/MM/YYYY`, `DD.MM.YY` and
  `DD-Mon-YYYY`. 1.0 for the same calendar date, otherwise 0.0.
- **exact (pin_code, city, weight 0.10 and 0.05):** 1.0 when equal after trimming and ignoring
  case, otherwise 0.0.

A blank or missing value on either side gives no evidence: that field is left out of
`field_scores` and out of the weighted average. `confidence` is the weighted average of the
compared fields, or 0.0 if nothing was compared.

## The two records I picked

**R0087 and R0126.** Both are named "Nandini Sharma" and both live in gurgaon, and their emails
are almost the same (`nandini.sharma24@example.org` and `NANDINI.SHARMA57@EXAMPLE.NET`). They are
different people: R0126 was born in 1965 and R0087 in 2001, their phone numbers are different, and
their pin codes are 122018 and 122082. The shared name and city are a namesake, not a duplicate.

## AI tools used

I used an AI coding assistant to help write and check this code.
