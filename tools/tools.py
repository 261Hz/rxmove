import chromadb
from chromadb.utils import embedding_functions

_collection = None

def get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path="./chroma_db")
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        _collection = client.get_collection(name="guidelines", embedding_function=ef)
    return _collection


def calculate_body_metrics(height_in: float, weight_lbs: float,
                           waist_in: float, sex: str) -> dict:
    """Calculate BMI, waist risk, and exercise goal.
    
    BMI formula: standard US conversion (weight_lbs / height_in^2) * 703
    BMI classification: WHO standard thresholds
    Waist risk thresholds: 2013 AHA/ACC/TOS Obesity Guideline (PMC5819889)
    Jensen MD et al. https://pmc.ncbi.nlm.nih.gov/articles/PMC5819889/
    
    Known limitations:
    - BMI does not adjust for age (may underestimate body fat in older adults)
    - BMI does not distinguish muscle from fat (may overestimate risk in muscular patients)
    - BMI may underestimate risk in patients of Asian descent at standard thresholds
    - Waist circumference is used as a complementary measure to address these gaps
    - Final clinical interpretation should account for age, ethnicity, and muscle mass
    """
    # BMI formula (US standard): (weight_lbs / height_in^2) * 703
    # Source: Cleveland Clinic, Body Mass Index (BMI)
    # https://my.clevelandclinic.org/health/articles/9464-body-mass-index-bmi
    bmi = (weight_lbs / (height_in ** 2)) * 703

    # Waist circumference thresholds from 2013 AHA/ACC/TOS Obesity Guideline
    # Men >40 inches, Women >35 inches = elevated cardiometabolic risk
    if sex.lower() == "male":
        waist_risk = "elevated" if waist_in > 40 else "normal"
    else:
        waist_risk = "elevated" if waist_in > 35 else "normal"

    if bmi < 25 and waist_risk == "normal":
        goal = "maintenance"
    elif bmi < 30 or waist_risk == "elevated":
        goal = "weight_management"
    else:
        goal = "weight_loss"

    return {
        "bmi": round(bmi, 1),
        "bmi_category": (
            "underweight" if bmi < 18.5 else
            "healthy" if bmi < 25 else
            "overweight" if bmi < 30 else
            "obese"
        ),
        "waist_risk": waist_risk,
        "exercise_goal": goal
    }


def retrieve_guidelines(condition: str) -> str:
    """Retrieve relevant clinical guideline chunks for a condition."""
    results = get_collection().query(
        query_texts=[condition],
        n_results=6
    )
    seen_sources = set()
    output = ""
    for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
        source = meta['source']
        if source not in seen_sources:
            output += f"[source: {source}]\n{doc}\n\n"
            seen_sources.add(source)
    return output


def flag_clearance(conditions: list, systolic_bp: int,
                   diastolic_bp: int, activity_level: str) -> dict:
    """Check if patient requires physician clearance before exercise.
    
    Clearance logic based on ACSM PAR-Q+ criteria and AHA/ACC guidelines.
    """
    flags = []
    requires_clearance = False

    if systolic_bp >= 180 or diastolic_bp >= 120:
        return {
            "requires_clearance": True,
            "level": "hypertensive_crisis",
            "message": "Blood pressure indicates hypertensive crisis. Do not generate exercise plan. Seek immediate medical attention.",
            "flags": ["hypertensive_crisis"]
        }

    if systolic_bp >= 140 or diastolic_bp >= 90:
        flags.append("stage_2_hypertension")
        requires_clearance = True

    if "cardiovascular disease" in conditions and activity_level == "sedentary":
        flags.append("sedentary_cardiac_patient")
        requires_clearance = True

    if "diabetic kidney disease" in conditions:
        flags.append("advanced_kidney_disease")
        requires_clearance = True

    return {
        "requires_clearance": requires_clearance,
        "level": "standard" if not requires_clearance else "physician_review",
        "message": (
            "Physician clearance recommended before starting exercise program."
            if requires_clearance else
            "No clearance required. Proceed with exercise plan."
        ),
        "flags": flags
    }


def verify_constraints(plan: str, conditions: list,
                       medications: list, mobility: str) -> dict:
    """Verify generated plan against safety constraints.
    
    Sources:
    # RPE substitution source: Cleveland Clinic, Borg RPE Scale
    # https://my.clevelandclinic.org/health/articles/17450-rated-perceived-exertion-rpe-scale
    # Borg RPE 6-20 scale: 12-14 = moderate intensity
    - Beta blocker/autonomic neuropathy RPE substitution: ACSM 2022
    - Retinopathy restrictions: ADA Standards of Care 2025
    - Peripheral neuropathy: ADA Standards of Care 2025
    - Hypoglycemia rule of 15: ADA Standards of Care 2025
      https://diabetesjournals.org/care/article/48/Supplement_1/S128/157561/
    - Diuretics/statins/CCB: AHA/ACC cardiovascular medication guidelines
    """
    warnings = []
    modifications = []

    if "beta blockers" in medications or "autonomic neuropathy" in conditions:
        if "heart rate" in plan.lower() or "bpm" in plan.lower():
            warnings.append("Heart rate targets invalid for this patient.")
            modifications.append(
                "SUBSTITUTE: Use Borg RPE scale (6-20) instead of heart rate targets. "
                "Target RPE 12-14 for moderate intensity."
            )

    if "severe retinopathy" in conditions:
        warnings.append("Retinopathy restrictions apply.")
        modifications.append(
            "REMOVE: Overhead lifting, breath-holding exercises, "
            "head-down positions (yoga inversions, gymnastics)."
        )

    if "peripheral neuropathy" in conditions:
        warnings.append("Peripheral neuropathy restrictions apply.")
        modifications.append(
            "REMOVE: High-impact activities, long-distance running. "
            "PREFER: Cycling, swimming, chair exercises, walking with proper footwear."
        )

    if mobility == "limited":
        modifications.append(
            "ADAPT for limited mobility: chair exercises, seated resistance, "
            "water therapy, tai chi, very gradual progression."
        )

    if "unhealed foot ulcers" in conditions:
        modifications.append("REMOVE: All water activities due to unhealed foot ulcers.")

    if "insulin" in medications or "sulfonylurea" in medications:
        modifications.append(
            "HYPOGLYCEMIA WARNING: Patient on insulin or sulfonylurea. "
            "Add to plan: (1) Check blood glucose before every exercise session. "
            "If below 100 mg/dL, consume 15g fast-acting carbohydrate and wait 15 minutes before starting. "
            "If above 250 mg/dL, do not exercise — contact provider. "
            "(2) Always carry fast-acting carbohydrates during exercise "
            "(glucose tablets, juice box, or regular soda). "
            "(3) Stop exercise immediately if tremor, sweating, palpitations, "
            "dizziness, or confusion occurs. Consume 15g carbohydrate, "
            "recheck in 15 minutes, repeat if still below 70 mg/dL. "
            "(ADA Standards of Care 2025)"
        )

    if "diuretics" in medications:
        modifications.append(
            "CAUTION: Patient on diuretics — ensure adequate hydration before, "
            "during, and after exercise. Monitor for dizziness or orthostasis."
        )

    if "statins" in medications:
        modifications.append(
            "CAUTION: Patient on statins — monitor for unusual muscle pain or "
            "soreness during and after exercise."
        )

    if "calcium channel blockers" in medications:
        modifications.append(
            "NOTE: Calcium channel blockers may blunt heart rate response. "
            "Consider RPE monitoring as primary intensity guide."
        )

    return {
        "safe": len(warnings) == 0,
        "warnings": warnings,
        "modifications": modifications
    }