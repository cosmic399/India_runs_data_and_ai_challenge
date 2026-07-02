# 🛡️ Candidate Discovery & Ranking Engine — Team Antigravity

This repository contains the candidate discovery and ranking system developed for the **Senior AI Engineer — Founding Team** recruitment challenge (v4). It is designed to rank the top 100 candidates from a pool of 100,000 candidates efficiently and reliably on local CPU.

---

## 🚀 Quick Start / Reproduction Command

To reproduce our ranked submission (`team_submission.csv`) from the raw `candidates.jsonl` dataset, run the following command in your terminal:

```bash
python rank.py --candidates ./candidates.jsonl --out ./team_submission.csv
```

### 🔍 Verification

Once the ranking is completed, you can run the validation script to verify that the format is valid and strictly compliant:

```bash
python validate_submission.py team_submission.csv
```

---

## 🛠️ Architecture & Methodology

Our system uses a **multi-layered, rule-based filtering and scoring pipeline** configured to run entirely offline without deep learning overhead:

1. **Hard Filters (Traps & Honeypots)**:
   - Excludes candidates with invalid education/timeline profiles (timeline fraud detection).
   - Identifies and excludes candidates with "expert" skills but zero usage months.
   - Detects and filters out non-technical roles and keyword-stuffer profiles.
   - Disqualifies service/consulting-only candidates while prioritizing product company backgrounds.

2. **Scoring Formulation (`tech_fit`)**:
   - **Years of Experience (YoE) (20%)**: Prioritizes candidates within the sweet spot ($6.0$ to $8.5$ years).
   - **Title Alignment (20%)**: Higher weight for exact Senior/Founding AI/ML titles.
   - **Core Search/Retrieval Skills (40%)**: Scores core search technologies (Embeddings, Vector DBs, Hybrid search, IR) with weighting based on proficiency, duration, and endorsements.
   - **JD Task Alignment (20%)**: Checks history descriptions for concrete tasks like BM25 migrations, re-ranking systems, evaluation benchmarking, and mentoring.

3. **Behavioral & Location Multipliers**:
   - Location modifiers favor candidates residing in target hubs (Noida, NCR, Pune) or tier-1 cities with relocation willingness.
   - Platform activity and response rates act as active multiplier bonuses.
   - Notice period penalties are applied to long durations ($>60$ days).

4. **Dynamic Reasoning Generation**:
   - Explanations are compiled dynamically based on candidate-specific details.
   - Rank-consistent wording ensures the tone matches the candidate's ranking tier.
   - Hash-based templates prevent identical/redundant explanations.

---

## 📁 Repository Structure

* `rank.py` — The core candidate scoring and ranking code.
* `submission_metadata.yaml` — Submission information (team details, sandbox links, declarations).
* `requirements.txt` — Empty file (no third-party dependencies are required for the ranking script).
* `validate_submission.py` — Official challenge submission validation script.
* `README.md` — Setup, methodology, and reproduction guidelines.

---

## 💻 Compute Specs & Environment

* **Platform**: Local CPU (e.g. Windows/Mac/Linux)
* **Runtime**: ~25 seconds on CPU
* **Memory usage**: <200 MB RAM
* **Network**: Disabled during execution
* **Python version**: Python 3.8+ (using standard libraries only)
