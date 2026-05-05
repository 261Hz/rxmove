import chromadb
from chromadb.utils import embedding_functions

# initialize chromadb connection
client = chromadb.PersistentClient(path="./chroma_db")
ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
collection = client.get_collection(name="guidelines", embedding_function=ef)


def calculate_body_metrics(height_in: float, weight_lbs: float, 
                           waist_in: float, sex: str) -> dict:
    """Calculate BMI, waist risk, and exercise goal."""
    bmi = (weight_lbs / (height_in ** 2)) * 703
    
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
    results = collection.query(
        query_texts=[condition],
        n_results=2
    )
    output = ""
    for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
        output += f"[source: {meta['source']}]\n{doc}\n\n"
    return output


def flag_clearance(conditions: list, systolic_bp: int, 
                   diastolic_bp: int, activity_level: str) -> dict:
    """Check if patient requires physician clearance before exercise."""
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
    """Verify generated plan against safety constraints."""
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
    
    return {
        "safe": len(warnings) == 0,
        "warnings": warnings,
        "modifications": modifications
    }