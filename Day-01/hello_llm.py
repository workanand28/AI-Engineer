import os
from dotenv import load_dotenv
from google import genai

# Step 1: Load API key from .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

# Step 2: Create Gemini client
client = genai.Client(api_key=api_key)

# Step 3: Send one prompt
response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Explain what Java Spring Boot is in simple words."
)

# Step 4: Print Gemini's reply
print("\n--- GEMINI RESPONSE ---")
print(response.text)

# Step 5: Print token usage
usage = response.usage_metadata

print("\n--- TOKEN USAGE ---")
print("Input tokens:", usage.prompt_token_count)
print("Output tokens:", usage.candidates_token_count)
print("Thinking tokens:", usage.thoughts_token_count)
print("Total tokens:", usage.total_token_count)
