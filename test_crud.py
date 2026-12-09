from database.crud import save_analysis

sample_test_data = {
    "object_name": "TEST_BICYCLE_001",
    "category": "Test Vehicle",
    "summary": "Temporary test record to verify save_analysis() transaction.",
    "confidence": "Medium",
    "confidence_score": 0.85,
    "model_source_type": "test",
    "components": [
        {
            "component_name": "TEST_PEDAL_001",
            "description": "Foot pedal used to apply force.",
            "material": "Plastic and metal",
            "function": "Transfers foot force to crank arm.",
            "confidence": "High",
            "confidence_score": 0.92,
            "visibility_status": "visible",
            "relationship_description": "Connects to the crank arm.",
        },
        {
            "component_name": "TEST_CHAIN_001",
            "description": "Linked metal chain.",
            "material": "Steel",
            "function": "Transfers rotation from front gear to rear wheel.",
            "confidence": "High",
            "confidence_score": 0.90,
            "visibility_status": "visible",
            "relationship_description": "Loops around front chainring and rear sprocket.",
        },
    ],
    "working_steps": [
        {
            "step_number": 1,
            "step_title": "Pedaling",
            "description": "Rider pushes pedals to turn the front gear.",
        },
        {
            "step_number": 2,
            "step_title": "Chain Drive",
            "description": "The chain pulls the rear sprocket to spin the back wheel.",
        },
    ],
}

new_id = save_analysis(sample_test_data)
print("Saved test analysis with ID:", new_id)
from database.crud import get_analysis

fetched = get_analysis(new_id)
print("Fetched analysis:", fetched["analysis"]["object_name"])
print("Components count:", len(fetched["components"]))
print("Working steps count:", len(fetched["working_steps"]))
from database.crud import get_all_analyses

all_records = get_all_analyses()
print("Total saved analyses:", len(all_records))
for item in all_records:
    print(" -", item["id"], item["object_name"], "|", item["category"])

    from database.crud import update_analysis

updated = update_analysis(
    new_id,
    {
        "object_name": "TEST_BICYCLE_001_UPDATED",
        "confidence_score": 0.95,
    },
)
print("Updated test record:", updated)

after_update = get_analysis(new_id)
print("Updated object_name in DB:", after_update["analysis"]["object_name"])
print("Updated confidence_score in DB:", after_update["analysis"]["confidence_score"])

from database.crud import delete_analysis

deleted = delete_analysis(new_id)
print("Deleted test record:", deleted)
print("After delete, get_analysis(new_id):", get_analysis(new_id))

from database.crud import get_chat_messages, save_chat_message

chat_test_id = save_analysis(
    {
        "object_name": "TEST_CHAT_OBJECT_001",
        "category": "Test Category",
        "summary": "Temporary session for testing chat functions.",
    }
)

save_chat_message(chat_test_id, "user", "TEST_QUESTION: What does this part do?")
save_chat_message(chat_test_id, "assistant", "TEST_ANSWER: It moves the part smoothly.")

messages = get_chat_messages(chat_test_id)
print("Saved test chat messages count:", len(messages))
for msg in messages:
    print(" -", msg["role"], ":", msg["message"])

delete_analysis(chat_test_id)
print("Cleaned up temporary chat test session:", chat_test_id)

from database.crud import save_ai_analysis_result

proposed_ai_sample = {
    "object_name": "TEST_AI_CONTRACT_001",
    "category": "Test Appliance",
    "description": "Temporary test payload mimicking Member 2's proposed AI JSON.",
    "overall_confidence": 0.88,
    "components": [
        {
            "component_name": "TEST_SWITCH_001",
            "purpose": "Opens or closes the electrical circuit.",
            "material": "Plastic and metal",
            "visibility_status": "visible",
            "confidence": 0.91,
            "description": "Toggle or push switch on the housing.",
        }
    ],
    "working_steps": [
        {
            "step_number": 1,
            "step_title": "Activation",
            "description": "User switches the device on.",
        }
    ],
}

ai_test_id = save_ai_analysis_result(proposed_ai_sample)
fetched_ai = get_analysis(ai_test_id)
print("Saved AI contract test ID:", ai_test_id)
print("Mapped summary:", fetched_ai["analysis"]["summary"])
print("Mapped overall confidence_score:", fetched_ai["analysis"]["confidence_score"])
print("Mapped component function:", fetched_ai["components"][0]["function"])
print("Mapped component confidence_score:", fetched_ai["components"][0]["confidence_score"])

delete_analysis(ai_test_id)
print("Cleaned up temporary AI contract test ID:", ai_test_id)