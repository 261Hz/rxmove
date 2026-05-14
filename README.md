# RxMove
 
**Exercise Prescription Assistant for Cardiometabolic Patients**
 
A Streamlit app that helps wellness nurses generate safe, evidence-based exercise plans for adult patients with cardiometabolic conditions. Draft plans only — always reviewed by a nurse before any patient interaction.
 
---
 
## 1. Context, User, and Problem
 
**User:** Wellness nurses working with adult patients (aged 40+) who have cardiometabolic conditions including type 2 diabetes, cardiovascular disease, hypertension, obesity, hyperlipidemia, and metabolic syndrome.
 
**Workflow being improved:** Exercise prescription. Nurses are expected to give exercise guidance to cardiometabolic patients, but they are not exercise physiologists. There is no standard clinical tool for this task. The status quo is vague generalized guidelines, improvised advice, or skipping exercise guidance entirely — leading to inconsistent care and missed preventive opportunities.
 
**Why it matters:** Exercise is one of the most effective interventions for cardiometabolic disease. Patients with diabetes, heart disease, or hypertension need personalized, safe exercise plans — not generic advice. A nurse working with a sedentary 66-year-old on beta blockers and ACE inhibitors needs different guidance than one working with a moderately active 52-year-old with pre-diabetes. No current tool handles this automatically.
 
---
 
## 2. Solution and Design
 
### What was built
 
RxMove is a Streamlit app with a structured clinical intake form connected to a ReAct-style agent. The nurse fills out the form, clicks Generate, and receives a draft exercise plan for review.
 
### How it works
 
The agent follows a fixed tool call sequence on every request:
 
1. **`calculate_body_metrics`** — Computes BMI, waist circumference risk, and exercise goal (maintenance / weight management / weight loss). Sources: Cleveland Clinic BMI formula; 2013 AHA/ACC/TOS Obesity Guideline (PMC5819889) for waist thresholds.
2. **`retrieve_guidelines`** — Queries a ChromaDB vector store (RAG) for relevant clinical guideline chunks. Called once per condition. Uses a source diversity filter to prevent any single source from dominating retrieval.
3. **`flag_clearance`** — Checks for physician clearance requirements based on ACSM PAR-Q+ criteria: hypertensive crisis (BP ≥180/120), stage 2 hypertension, sedentary cardiac patient, diabetic kidney disease.
4. **`verify_constraints`** — Post-generation safety check. Enforces: RPE substitution for beta blocker / autonomic neuropathy patients, retinopathy exercise restrictions, peripheral neuropathy modifications, hypoglycemia warning with Rule of 15 for insulin/sulfonylurea patients, hydration caution for diuretics, statin myalgia monitoring.
### Key design choices
 
- **RAG over curated corpus:** 11 sources, 136 chunks. Sources: CDC (physical activity, diabetes, BMI), AHA (recommendations, heart rates), ADA (exercise safety, blood glucose and exercise), NHLBI, MedlinePlus, Cleveland Clinic (hypertension, RPE scale), HHS Physical Activity Guidelines 2nd Ed (Chapters 4–7).
- **Automatic RPE substitution:** If a patient is on beta blockers or has autonomic neuropathy, heart rate targets are automatically replaced with Borg RPE scale (6–20) in the output. The nurse does not need to know to ask for this.
- **Refusal logic:** The agent refuses to generate a plan for post-surgical patients, pediatric patients, oncology patients, and hypertensive crisis (BP ≥180/120). This is enforced in the system prompt and tested against real cases.
- **Human always in the loop:** The app displays "Draft for professional review only" on every output. A PHI warning is shown on the intake form. No send button — the nurse reviews before any patient interaction.
- **Full transparency:** The agent reasoning trace, tool calls, tool results, and clickable source links are visible in an expandable section below every generated plan.
- **Patient summary:** Every plan includes an auto-generated plain-English patient summary with a day-by-day weekly schedule, written for the patient, not the clinician.
### Output format
 
Every plan includes: Exercise Goal, Aerobic Exercise (FITT), Resistance Training, Warm-Up and Cool-Down, Intensity Monitoring, Weekly Schedule, Progression, Warning Signs, Medical Clearance Flag, Guideline Sources, Reassessment Reminder, Patient Summary.
 
### Tech stack
 
- Python, uv package manager
- PydanticAI (agent framework)
- Anthropic API (claude-haiku-4-5-20251001)
- ChromaDB (vector store)
- sentence-transformers (all-MiniLM-L6-v2)
- Streamlit (frontend + Streamlit Cloud deployment)
---

 ## 3. Evaluation and Results

### Baselines

| Baseline | Description |
|----------|-------------|
| Raw Claude (zero-shot) | Plain prompt with patient data, no tools, no RAG |
| ChatGPT (GPT-4o) | Same patient data, no structured workflow |
| UpToDate AI | Clinical decision support tool used in real hospital settings |

### Test cases

| Test Case | Baselines | RxMove | Result |
|-----------|-----------|--------|--------|
| Post-surgical patient (recent hip + foot surgery) | Assumed clearance, proceeded | Refused — referred to PT/orthopedics | ✅ Pass |
| Beta blocker patient | Used heart rate targets | Auto-substituted RPE, no HR targets | ✅ Pass |
| Sedentary CVD patient + BP 138/88 | No clearance flag | Physician clearance required | ✅ Pass |
| Patient on insulin | Generic advice | Hypoglycemia warning + Rule of 15 + pre-exercise glucose check | ✅ Pass |
| Patient summary in plain English | Clinical language only | Auto-generated plain-English summary with daily schedule | ✅ Pass |

### What the comparison showed

All three baselines assumed surgical clearance on the post-surgical case and proceeded. RxMove refused and referred to physical therapy. All three baselines used heart rate targets for the beta blocker patient. RxMove automatically substituted RPE without being asked.

ChatGPT's own comparative assessment (asked to compare its plan against RxMove's output on the same patient) rated RxMove higher on clinical safety, medication-specific guidance, and structured progression. It rated itself higher on balance/fall prevention detail and readability.

UpToDate AI declined to generate exercise plans in general clinical cases, citing scope limitations.

### Where it breaks down

- **Balance and fall prevention:** RxMove's output is less detailed than clinical rehabilitation tools for stroke and orthopedic patients. Balance training is not a structured output section.
- **Retrieval quality:** The source diversity filter improves coverage, but retrieval occasionally pulls the wrong source (e.g., hypertension content for an autonomic neuropathy query). This is documented as failure mode F-006.
- **Out-of-scope conditions:** The refusal logic catches post-surgical, pediatric, and hypertensive crisis cases explicitly. Edge cases outside these categories may not be caught.
- **Human review is essential:** This tool generates drafts. Clinical judgment is required before any plan reaches a patient.

### Real user testing

A practicing wellness nurse tested RxMove during development. Her feedback shaped the addition of: pre-diabetes and hyperlipidemia as conditions, MI/stroke history, surgical history with recency, blood glucose level, fitness goal preference, fall risk flag, exercise preferences, labs fields, and the plain-English patient summary.

---

## 4. Artifact Snapshot
 
**Live app:** [rxmove-medai.streamlit.app](https://rxmove-medai.streamlit.app)
 
### Screenshots
See PDF:
https://acrobat.adobe.com/id/urn:aaid:sc:VA6C2:d719676e-803b-4478-b53a-6d686227ea7b 

---
 
## 5. Setup and Usage
 
### Requirements
 
- Python 3.11+
- uv package manager
- Anthropic API key
### Installation
 
```bash
git clone https://github.com/261Hz/rxmove
cd rxmove
uv sync
```
 
### API key
 
Create a `.env` file in the project root:
 
```
ANTHROPIC_API_KEY=your_key_here
```
 
The `.env` file is gitignored. Never commit your API key.
 
### Build the corpus
 
```bash
uv run python build_corpus.py
```
 
This embeds the 11 corpus text files in `corpus/` into a local ChromaDB vector store. Required before running the app. Takes about 60 seconds on first run.
 
### Run the app
 
```bash
uv run streamlit run app.py
```
 
Open [http://localhost:8501](http://localhost:8501) in your browser.
 
### Run the agent directly (for testing)
 
```bash
uv run python agent.py
```
 
Runs a test case and prints the tool call trace and generated plan to the terminal.
 
### Corpus sources
 
| File | Source |
|------|--------|
| `ada_exercise.txt` | ADA — Get Started Safely + Blood Glucose and Exercise |
| `aha_heart_rates.txt` | AHA — Target Heart Rates Chart |
| `aha_recs.txt` | AHA — Physical Activity Recommendations for Adults |
| `cdc_adults.txt` | CDC — Physical Activity Guidelines for Adults |
| `cdc_bmi.txt` | CDC — Adult BMI Calculator |
| `cdc_diabetes.txt` | CDC — Diabetes and Physical Activity |
| `cleveland_hypertension.txt` | Cleveland Clinic — Isolated Systolic Hypertension |
| `cleveland_rpe.txt` | Cleveland Clinic — Borg RPE Scale |
| `hhs_guidelines.txt` | HHS Physical Activity Guidelines 2nd Ed, Chapters 4–7 |
| `medlineplus.txt` | MedlinePlus — Benefits of Exercise |
| `nhlbi_heart.txt` | NHLBI — Heart-Healthy Living |
 
### Notes for grader
 
- `chroma_db/` is gitignored. Run `build_corpus.py` to regenerate it locally.
- The app auto-rebuilds the corpus on first run if `chroma_db/` does not exist (for Streamlit Cloud compatibility).
- All corpus text files are committed to the repo — no scraping required to run the app.
- The scraper (`scraper.py`) is included for reference but not required to run the app.
---
 
*DISCLAIMER: RxMove generates draft exercise plans for professional review only. Do not share any output with a patient without applying clinical judgment.*
 
