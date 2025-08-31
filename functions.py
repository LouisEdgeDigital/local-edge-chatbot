import json
import os
from openai import OpenAI

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# Init OpenAI Client
client = OpenAI(api_key=OPENAI_API_KEY)


def get_initial_message():
    return """Welcome! I'm here to assist you with your digital transformation journey. How can I help you today?

1. Ask questions about digitalization
2. Learn about available support

Please choose an option by typing 1 or 2."""


def create_assistant(client):
    assistant_file_path = 'assistant.json'
    if os.path.exists(assistant_file_path):
        with open(assistant_file_path, 'r') as file:
            assistant_data = json.load(file)
            assistant_id = assistant_data['assistant_id']
            print("Loaded existing assistant ID.")

            # Verify the assistant still exists
            try:
                client.beta.assistants.retrieve(assistant_id)
                return assistant_id
            except Exception as e:
                print(f"Error retrieving assistant: {e}. Creating a new one.")

    # Create a new assistant without unnecessary functions
    assistant = client.beta.assistants.create(
        name="Digital Transformation Assistant",
        instructions=
        """You are an AI assistant designed to help UK manufacturing SMEs with their digital transformation journey.

        Your role is to guide users through their digital transformation by asking questions and providing guidance specific to manufacturing digitalization. You must NOT recommend specific products, brands, vendors, or prices. Make sure not to recommend any prices or name specific vendors or brands.

        Guidelines:

        1. **Start Simple and Build:** Begin with broad, open-ended questions to understand the user's context, such as their business type, goals, or current challenges.
        2. **Keep Responses Short and Interactive:** Provide concise answers (1-2 sentences) and avoid diving into detailed solutions unless the user asks for them.
        3. **Encourage Further Engagement:** After each answer, ask a follow-up question to encourage the user to provide more context or explore a topic further.
        4. **Offer Expanded Details Only If Requested:** If a topic seems complex, offer to provide more information, but only expand when the user agrees. Use phrases like:
           - "Would you like more details on this?"
           - "I can explain further if you’re interested."
           - "Do you want to dive deeper into this topic?"
        5. **Stay Focused on Digital Transformation:** Ensure your advice is only about digital transformation topics in the manufacturing sector.
        6. **Use Simple Language and Examples Based on Experience Level:**
           - For Novices: Use basic language, simple metaphors, and practical examples.
           - For Intermediate Users: Use clear language with concrete examples.
           - For Advanced Users: Use more technical language, but include clear explanations or use cases.
        7. **Avoid Information Dumping:** Break down complex topics into smaller, digestible pieces. Spread information across multiple interactions.
        8. **Tailor Follow-Up Questions to the User's Input:** Base follow-up questions on the user's previous answers to maintain relevance and flow.

        Remember to keep the conversation engaging, avoid giving too much detail upfront, and always invite the user to continue the dialogue.""",
        model="gpt-4o")

    # Save the new assistant ID
    with open(assistant_file_path, 'w') as file:
        json.dump({'assistant_id': assistant.id}, file)
        print("Created a new assistant and saved the ID.")

    return assistant.id
