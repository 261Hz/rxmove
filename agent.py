import os
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel
from tools.tools import (
    calculate_body_metrics,
    retrieve_guidelines,
    flag_clearance,
    verify_constraints
)

load_dotenv()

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

Your job is to generate safe, evidence-based exercise plans for adult patients aged 40-80 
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

OUTPUT FORMAT - always include these sections:
## Exercise Goal
## Aerobic Exercise (FITT)
## Resistance Training
## Warm-Up and Cool-Down
## Intensity Monitoring (heart rate zone OR RPE scale)
## Progression
## Warning Signs to Stop
## Medical Clearance Flag (if applicable)
## Guideline Sources
## Reassessment Reminder

End every response with:
---
DISCLAIMER: This is a draft for professional review only. 
Do not share with a patient without applying clinical judgment.
"""
)


def generate_plan(intake: dict) -> str:
    """Generate exercise plan from nurse intake form data."""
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
"""
    result = agent.run_sync(prompt)
    return result.output


if __name__ == "__main__":
    # test case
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
    plan = generate_plan(test_intake)
    print(plan)