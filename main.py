import json
import os
import time
import logging
from flask import Flask, request, jsonify
import openai
import functions
from packaging import version

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Check OpenAI version compatibility
required_version = version.parse("1.1.1")
current_version = version.parse(openai.__version__)
OPENAI_API_KEY = os.environ['OPENAI_API_KEY']
if current_version < required_version:
    raise ValueError(
        f"Error: OpenAI version {openai.__version__} is less than the required version 1.1.1"
    )
else:
    logger.info("OpenAI version is compatible.")

# Create Flask app
app = Flask(__name__)

# Initialize OpenAI client
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# Create or load assistant
assistant_id = functions.create_assistant(client)
logger.info(f"Using assistant with ID: {assistant_id}")

# Store ongoing conversations
conversations = {}


@app.route('/start', methods=['GET'])
def start_conversation():
    logger.info("Starting a new conversation...")
    thread = client.beta.threads.create()
    conversations[thread.id] = {"questions_asked": 0, "responses": []}

    initial_message = functions.get_initial_message()
    client.beta.threads.messages.create(thread_id=thread.id,
                                        role="assistant",
                                        content=initial_message)

    return jsonify({"thread_id": thread.id, "response": initial_message})


@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    thread_id = data.get('thread_id')
    user_input = data.get('message', '')

    if not thread_id:
        logger.error("Error: Missing thread_id")
        return jsonify({"error": "Missing thread_id"}), 400
    if thread_id not in conversations:
        logger.error("Error: Invalid thread_id")
        return jsonify({"error": "Invalid thread_id"}), 400

    logger.info(f"Received message: {user_input} for thread ID: {thread_id}")

    # Add the user's message to the thread
    client.beta.threads.messages.create(thread_id=thread_id,
                                        role="user",
                                        content=user_input)

    # Get the conversation state
    conversation = conversations[thread_id]
    conversation["questions_asked"] += 1

    # Run the Assistant
    run = client.beta.threads.runs.create(thread_id=thread_id,
                                          assistant_id=assistant_id)

    # Check if the Run requires action (function call)
    while True:
        run_status = client.beta.threads.runs.retrieve(thread_id=thread_id,
                                                       run_id=run.id)

        if run_status.status == 'completed':
            break
        elif run_status.status == 'requires_action':
            logger.info("Run requires action, but no tool outputs to submit"
                        )  # No tools defined
        elif run_status.status == 'failed':
            logger.error(f"Run failed: {run_status.last_error}")
            return jsonify({"error": "Assistant run failed"}), 500
        else:
            logger.info(
                f"Waiting for run to complete. Current status: {run_status.status}"
            )

        time.sleep(1)  # Wait for a second before checking again

    # Retrieve and return the latest message from the assistant
    messages = client.beta.threads.messages.list(thread_id=thread_id)
    response = None
    for message in messages.data:
        if message.role == "assistant":
            response = message.content[0].text.value
            break

    if response:
        logger.info(f"Assistant response: {response}")
        return jsonify({"response": response})
    else:
        logger.error("Error: No response from assistant.")
        return jsonify({"error": "No response from assistant"}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
