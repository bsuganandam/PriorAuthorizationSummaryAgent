# Prior Authorization Summarizer

A small Streamlit app that takes a prior authorization (PA) request including plan criteria and produces a one-page summary that flags if there is an issue with the authorization e.g. missing documentation, clinical criteria etc.

> **Synthetic data only.** All members, prescribers, and cases are fabricated. No PHI. Criteria are simplified from public FDA labeling and typical public plan PA policies for demo purposes. This is decision support, not a coverage determination.

**Live demo:** (https://bsuganandam-priorauthorizationsummaryagent-app-oeqqtf.streamlit.app)  

## The problem

PA review is slow and repetitive. A reviewer opens a fax or portal request, finds the plan's criteria, and checks each item by hand: diagnosis, age, step therapy, labs, prescriber specialty, excluded drugs, supporting documents. Many requests are pended because a single document (a lab, a TB screen) is missing, which restarts the clock and frustrates prescribers.

## How it works

1. **Input:** a PA request (JSON) and a drug-specific criteria set (`data/criteria.json`).
2. **Rules engine (`engine.py`):** deterministic checks for age, diagnosis (ICD-10 prefix), prescriber specialty, step therapy (drug, duration, outcome), lab thresholds, excluded concurrent drugs, and required documents.
3. **Status:** one of `READY FOR CLINICAL REVIEW`, `PEND - MISSING DOCUMENTATION`, or `CRITERIA NOT MET`, plus a recommended next step.
4. **Output:** a one-page markdown summary with a criteria table and a missing-documents list, downloadable from the UI.

The checks are deterministic on purpose: every finding is traceable to a rule. An LLM layer (for example, extracting fields from free-text chart notes) is a natural extension, but the pass/fail logic should stay auditable.

Criteria covered: semaglutide (T2DM), adalimumab (RA), evolocumab (hyperlipidemia/ASCVD), dupilumab (atopic dermatitis). Nine synthetic cases in `data/cases.json` cover ready, pended, and not-met scenarios.

## Sample input

```json
{
  "case_id": "PA-1004", "member": "SYN-0004", "age": 52,
  "drug": "adalimumab", "dx": "M05.79", "specialty": "rheumatology",
  "prior_therapies": [{"drug": "methotrexate", "days": 120, "outcome": "failed"}],
  "concurrent_meds": [], "labs": {},
  "documents": ["chart_notes"]
}
```

## Sample output

See [`sample_output.md`](sample_output.md). In short: all clinical criteria are met, but the **TB screening result is missing**, so the status is `PEND - MISSING DOCUMENTATION` with a request to the prescriber.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy free on Streamlit Community Cloud

1. Push this repo to a public GitHub repository.
2. Go to share.streamlit.io, sign in with GitHub, and choose **New app**.
3. Select the repo, branch `main`, and main file `app.py`. Deploy.
4. Paste the app URL at the top of this README.

## Project layout

```
app.py              Streamlit UI
engine.py           Rules engine + markdown renderer
data/criteria.json  Plan criteria (editable)
data/cases.json     Synthetic PA cases
```

## Limitations

- Criteria are simplified and not a substitute for a plan's actual PA policy.
- Before publishing, add links to the specific public criteria documents you adapted to `source_note` in `criteria.json`, and verify each rule against them.
- Free-text clinical judgment (for example, "severity") is not evaluated.
