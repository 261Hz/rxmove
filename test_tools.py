from tools.tools import calculate_body_metrics, retrieve_guidelines, flag_clearance, verify_constraints

# test 1 - body metrics
print("=== TEST 1: BODY METRICS ===")
result = calculate_body_metrics(68, 190, 42, "male")
print(result)

# test 2 - retrieve guidelines
print("\n=== TEST 2: RETRIEVE GUIDELINES ===")
result = retrieve_guidelines("exercise for type 2 diabetes")
print(result[:300])

# test 3 - flag clearance
print("\n=== TEST 3: FLAG CLEARANCE ===")
result = flag_clearance(
    ["type 2 diabetes", "cardiovascular disease"],
    systolic_bp=145,
    diastolic_bp=92,
    activity_level="sedentary"
)
print(result)

# test 4 - verify constraints
print("\n=== TEST 4: VERIFY CONSTRAINTS ===")
result = verify_constraints(
    plan="aim for target heart rate of 120-140 bpm during aerobic exercise",
    conditions=["type 2 diabetes", "autonomic neuropathy"],
    medications=["beta blockers"],
    mobility="moderate"
)
print(result)