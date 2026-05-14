import streamlit as st
import os
from agent import generate_plan

# auto-rebuild corpus if chroma_db doesn't exist (for streamlit cloud)
if not os.path.exists("chroma_db"):
    with st.spinner("Building knowledge base... first run only, takes about 60 seconds"):
        import build_corpus

SOURCE_URLS = {
    "cdc_adults.txt": ("CDC Physical Activity Guidelines", "https://www.cdc.gov/physical-activity-basics/guidelines/adults.html"),
    "cdc_diabetes.txt": ("CDC Diabetes and Physical Activity", "https://www.cdc.gov/diabetes/living-with/physical-activity.html"),
    "nhlbi_heart.txt": ("NHLBI Heart-Healthy Living", "https://www.nhlbi.nih.gov/health/heart-healthy-living/physical-activity"),
    "ada_exercise.txt": ("ADA Get Started Safely", "https://diabetes.org/health-wellness/fitness/getting-started-safely"),
    "aha_recs.txt": ("AHA Physical Activity Recommendations", "https://www.heart.org/en/healthy-living/fitness/fitness-basics/aha-recs-for-physical-activity-in-adults"),
    "medlineplus.txt": ("MedlinePlus Benefits of Exercise", "https://medlineplus.gov/benefitsofexercise.html"),
    "cdc_bmi.txt": ("CDC Adult BMI Calculator", "https://www.cdc.gov/bmi/adult-calculator/index.html"),
    "cleveland_hypertension.txt": ("Cleveland Clinic - Hypertension", "https://my.clevelandclinic.org/health/diseases/24666-isolated-systolic-hypertension"),
    "cleveland_rpe.txt": ("Cleveland Clinic - Borg RPE Scale", "https://my.clevelandclinic.org/health/articles/17450-rated-perceived-exertion-rpe-scale"),
    "hhs_guidelines.txt": ("HHS Physical Activity Guidelines 2nd Ed", "https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf"),
    "aha_heart_rates.txt": ("AHA Target Heart Rates", "https://www.heart.org/en/healthy-living/fitness/fitness-basics/target-heart-rates"),
}

st.set_page_config(page_title="RxMove", page_icon="🏃", layout="wide")

st.title("RxMove")
st.subheader("Exercise Prescription Assistant for Cardiometabolic Patients")
st.caption("For wellness nurses - draft plans only. Always apply clinical judgment before sharing with patients.")

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("Patient Demographics")
    age = st.number_input("Age", min_value=40, max_value=120, value=None, placeholder="e.g. 65")
    sex = st.selectbox("Sex", ["", "female", "male"])
    height_in = st.number_input("Height (inches)", min_value=48, max_value=84, value=None, placeholder="e.g. 65")
    weight_lbs = st.number_input("Weight (lbs)", min_value=80, max_value=500, value=None, placeholder="e.g. 180")
    waist_in = st.number_input("Waist Circumference (inches)", min_value=20, max_value=80, value=None, placeholder="e.g. 38")

    st.subheader("Vitals")
    systolic_bp = st.number_input("Systolic BP (mmHg)", min_value=80, max_value=220, value=None, placeholder="e.g. 125")
    diastolic_bp = st.number_input("Diastolic BP (mmHg)", min_value=50, max_value=140, value=None, placeholder="e.g. 80")

with col2:
    st.subheader("Conditions")
    conditions = st.multiselect(
        "Primary Conditions",
        ["pre-diabetes", "type 2 diabetes", "cardiovascular disease", 
 "history of MI", "history of stroke", "hypertension", "hyperlipidemia",
 "obesity", "metabolic syndrome"]
    )

    complications = st.multiselect(
        "Diabetes Complications",
        ["peripheral neuropathy", "autonomic neuropathy", "severe retinopathy",
         "diabetic kidney disease", "unhealed foot ulcers", "N/A"]
    )

    

    st.subheader("Medications")
    medications = st.multiselect(
        "Current Medications",
        ["metformin", "insulin", "sulfonylurea", "GLP-1 agonist",
         "beta blockers", "ACE inhibitors / ARBs",
         "calcium channel blockers", "diuretics",
         "statins", "none", "other (enter in notes)"],
        default=[]
    )

    st.subheader("Function and Activity")
    mobility = st.selectbox("Mobility Level", ["", "full", "moderate", "limited", "right sided weakness", "left sided weakness"])
    assistive_device = st.selectbox("Assistive Device", ["", "none", "cane", "walker", "wheelchair"])
    activity_level = st.selectbox(
        "Current Activity Level",
        ["", "sedentary", "lightly active", "moderately active", "regularly exercising"]
    )
    fall_risk = st.checkbox("Patient has fall risk concerns")
    fitness_goal = st.selectbox(
        "Primary Fitness Goal",
        ["", "weight loss", "cardiovascular fitness", "maintain current fitness", "improve mobility"]
    )
    exercise_preferences = st.multiselect(
        "Exercise Preferences / Access",
        ["prefers walking", "has pool access", "has gym access", "home only"]
    )
st.subheader("Surgical History")
surgery_history = st.multiselect(
    "Recent Surgeries (select all that apply)",
    ["hip replacement", "knee replacement", "foot/ankle surgery",
     "cardiac surgery", "spinal surgery", "other orthopedic surgery", "none"]
)
surgery_recency = st.selectbox(
    "Most recent surgery was",
    ["", "less than 3 months ago", "3-6 months ago", "6-12 months ago", "more than 1 year ago"]
)

st.subheader("Additional Notes")
notes = st.text_area("Notes (optional)", placeholder="e.g. recently retired, prefers walking outdoors, has knee pain")
st.caption("Do not enter any patient-identifying information (not inclusive to: name, date of birth, MRN, or other PHI). Enter clinical data only.")

st.divider()

if st.button("Generate Exercise Plan", type="primary"):
    if not conditions:
        st.error("Please select at least one condition.")
    elif not age or not height_in or not weight_lbs or not waist_in:
        st.error("Please fill in all demographic fields.")
    elif not sex or not mobility or not activity_level:
        st.error("Please complete all required fields.")
    elif not systolic_bp or not diastolic_bp:
        st.error("Please enter blood pressure values.")
    else:
        with st.spinner("Generating plan..."):
            intake = {
                "age": age,
                "sex": sex,
                "height_in": height_in,
                "weight_lbs": weight_lbs,
                "waist_in": waist_in,
                "conditions": conditions,
                "complications": complications if complications else ["none"],
                "systolic_bp": systolic_bp,
                "diastolic_bp": diastolic_bp,
                "medications": medications if medications else ["none"],
                "mobility": mobility,
                "assistive_device": assistive_device if assistive_device else "none",
                "activity_level": activity_level,
                "notes": notes if notes else "none",
                "surgery_history": surgery_history if surgery_history else ["none"],
                "surgery_recency": surgery_recency if surgery_recency else "none",
                "fall_risk": "yes" if fall_risk else "no",
                "fitness_goal": fitness_goal if fitness_goal else "not specified",
                "exercise_preferences": exercise_preferences if exercise_preferences else ["none specified"],
            }

            plan, trace = generate_plan(intake)

        st.success("Plan generated. Review carefully before sharing with patient.")
        st.markdown(plan)

        with st.expander("Agent reasoning and tool calls"):
            for entry in trace:
                if entry["type"] == "reasoning":
                    with st.expander("Agent reasoning"):
                        st.write(entry["text"])
                elif entry["type"] == "tool_call":
                    with st.expander(f"Tool called: {entry['tool']}"):
                        st.code(entry["input"], language="python")
                elif entry["type"] == "tool_result":
                    with st.expander("Tool result"):
                        result_text = entry["result"]
                        for filename, (label, url) in SOURCE_URLS.items():
                            result_text = result_text.replace(
                                f"[source: {filename}]",
                                f"[source: [{label}]({url})]"
                            )
                        st.markdown(result_text)


st.markdown(
    '<a href="https://info.flagcounter.com/s7x1" style="display:none">'
    '<img src="https://s01.flagcounter.com/count/s7x1/bg_050A05/txt_00CC44/border_050A05/columns_6/maxflags_250/viewers_0/labels_0/pageviews_0/flags_0/percent_0/" alt="Flag Counter" border="0">'
    '</a>',
    unsafe_allow_html=True,
)
