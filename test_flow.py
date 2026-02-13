"""Quick test: question generation + response mapping."""
import json
import sys
sys.path.insert(0, ".")

from question_generator import generate_questions_from_checklist, map_responses_to_checklist

# Load checklist
items = json.load(open("data/checklists/0a1c19f9.json"))
questions = generate_questions_from_checklist(items)
print(f"Generated {len(questions)} questions from {len(items)} checklist items:\n")
for q in questions:
    print(f"  [{q['checklist_item_id']}] {q['prompt'][:90]}...")
    print(f"    Options: {q['options']}")
    print()

# Simulate call responses (already resolved to labels by /gather)
fake_responses = [
    {"question": questions[0]["prompt"], "answer": "Yes"},
    {"question": questions[1]["prompt"], "answer": "No"},
    {"question": questions[2]["prompt"], "answer": "Partially"},
    {"question": questions[3]["prompt"], "answer": "Not applicable"},
    {"question": questions[4]["prompt"], "answer": "Yes"},
]

mapped = map_responses_to_checklist(questions, fake_responses)
print("--- Mapped responses ---")
for m in mapped:
    print(f"  [{m['checklist_item_id']}] Answer: {m['answer']}")

# Test checklist update
from checklist_engine import update_checklist_from_responses
updated, changes = update_checklist_from_responses(items, mapped)
print(f"\n--- Checklist changes ({len(changes)}) ---")
for c in changes:
    print(f"  {c}")

print("\nAll tests passed!")
