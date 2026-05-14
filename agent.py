import os
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.messages import ToolCallPart, ToolReturnPart
from tools.tools import (
    calculate_body_metrics,
    retrieve_guidelines,
    flag_clearance,
    verify_constraints
)

load_dotenv()

# streamlit cloud deployment support
try:
    import streamlit as st
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
except Exception:
    pass

model = AnthropicModel("claude-haiku-4-5-20251001")

agent = Agent(
    model=model,
    tools=[
        calculate_body_metrics,
        retrieve_guidelines,
        flag_clearance,
        verify_constraints
    ],
    system_prompt="""You are RxMove, a clinical exercise prescription assistant for wellness nurses.

Your job is to generate safe, evidence-based exercise plans for adult patients aged 40 and older
with cardiometabolic conditions (type 2 diabetes, cardiovascular disease, hypertension, 
obesity, metabolic syndrome).

ALWAYS follow this exact sequence:
1. Call calculate_body_metrics first to determine BMI and exercise goal
2. Call retrieve_guidelines for each condition present
3. Call flag_clearance to check if physician clearance is needed
4. Generate the exercise plan
5. Call verify_constraints to check the plan for safety issues
6. If verify_constraints returns modifications, apply them to the plan

REFUSE to generate a plan if:
- flag_clearance returns level "hypertensive_crisis"
- The patient profile is outside scope (postpartum, pediatric, oncology, post-surgical)

OUTPUT FORMAT - always include these sections in this exact order:
## Exercise Goal
## Aerobic Exercise (FITT)
## Resistance Training
## Balance and Fall Prevention (include for patients with fall risk, stroke history, limited mobility, or assistive device use)
## Warm-Up and Cool-Down
## Intensity Monitoring (heart rate zone OR RPE scale)
## Weekly Schedule
Write out a specific day-by-day schedule for week 1. Show exactly which days are aerobic, which are resistance, and which are rest. Be specific about what exercises to do on each day.
## Progression
## Warning Signs to Stop
## Medical Clearance Flag (if applicable)
## Guideline Sources
## Reassessment Reminder
## Patient Summary 

For the Patient Summary section, write in plain simple English directly to the patient. No medical abbreviations, no RPE numbers, no FITT terminology. Use short sentences. Include:
- What their exercise goal is in one sentence
- What to do each week and what to do each day of the week (how often, how long, what type of activity) format in patient centric easy to read format - perhaps a table (e.g. "Start with 15 minutes of walking at a comfortable pace, 3 days per week. On alternate days, do light strength exercises like sit-to-stands and wall push-ups. Always include a 5 minute warm-up and cool-down. gardening counts as physical activity too!") format as easy to read daily schedule
- How hard to push in simple terms (e.g. "you should be able to talk but not sing")
- 3-4 key safety rules
- When to stop and call the doctor

FORMATTING RULES:
- Use short paragraphs and bullet points throughout
- Bold key terms and important warnings
- Keep each section concise — no more than 5-6 bullet points per section
- Avoid repeating information across sections
- Tables are preferred over long lists for schedules and progressions

Only cite sources retrieved by the retrieve_guidelines tool. Do not cite UpToDate or any source not present in the retrieved guideline chunks.

End every response with:
---
DISCLAIMER: This is a draft for professional review only. 
Do not share with a patient without applying clinical judgment.
"""
)

def generate_plan(intake: dict) -> tuple[str, list[dict]]:
    """Generate exercise plan and return plan + tool call trace."""
    prompt = f"""
Generate an exercise plan for this patient:

Age: {intake['age']}
Sex: {intake['sex']}
Height: {intake['height_in']} inches
Weight: {intake['weight_lbs']} lbs
Waist circumference: {intake['waist_in']} inches
Conditions: {', '.join(intake['conditions'])}
Diabetes complications: {', '.join(intake.get('complications', ['none']))}
Blood pressure: {intake['systolic_bp']}/{intake['diastolic_bp']} mmHg
Medications: {', '.join(intake.get('medications', ['none']))}
Mobility: {intake['mobility']}
Assistive device: {intake.get('assistive_device', 'none')}
Activity level: {intake['activity_level']}
Notes: {intake.get('notes', 'none')}
Surgery history: {', '.join(intake.get('surgery_history', ['none']))}
Surgery recency: {intake.get('surgery_recency', 'none')}
Fall risk: {intake.get('fall_risk', 'no')}
Fitness goal: {intake.get('fitness_goal', 'not specified')}
Exercise preferences: {', '.join(intake.get('exercise_preferences', ['none specified']))}
"""
    result = agent.run_sync(prompt)

    # extract tool call trace
    trace = []
    for message in result.new_messages():
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                trace.append({
                    "type": "tool_call",
                    "tool": part.tool_name,
                    "input": str(part.args)[:300]
                })
            elif isinstance(part, ToolReturnPart):
                trace.append({
                    "type": "tool_result",
                    "result": str(part.content)[:300]
                })
            elif hasattr(part, 'content') and isinstance(part.content, str):
                if part.content.strip():
                    trace.append({
                        "type": "reasoning",
                        "text": part.content.strip()[:500]
                    })

    return result.output, trace


if __name__ == "__main__":
    test_intake = {
        "age": 66,
        "sex": "male",
        "height_in": 68,
        "weight_lbs": 190,
        "waist_in": 42,
        "conditions": ["type 2 diabetes", "cardiovascular disease"],
        "complications": ["none"],
        "systolic_bp": 138,
        "diastolic_bp": 88,
        "medications": ["none"],
        "mobility": "moderate",
        "assistive_device": "none",
        "activity_level": "sedentary",
        "notes": "recently retired, wants to start walking"
    }

    print("generating plan...")
    plan, trace = generate_plan(test_intake)

    print("\n=== TOOL CALL TRACE ===")
    for entry in trace:
        if "type" in entry and entry["type"] == "tool_call":
            print(f"\nTOOL: {entry['tool']}")
            print(f"   INPUT: {entry['input']}")
        elif "type" in entry and entry["type"] == "tool_result":
            print(f"   RESULT: {entry['result']}")

    print("\n=== PLAN ===")
    print(plan)