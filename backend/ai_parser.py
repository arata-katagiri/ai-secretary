from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def extract_intent(text):
    """
    Converts natural scheduling language into structured JSON for calendar actions.
    """
    prompt = f"""
You are an AI assistant that converts short scheduling commands into structured JSON.
Parse the user's intent, subject, time, and participants.

Input: "{text}"

Output JSON format (always valid JSON):
{{
  "action": "schedule / cancel / reschedule / list",
  "subject": "event description",
  "time": "YYYY-MM-DDTHH:MM in ISO 8601 format or null if not given",
  "participants": ["names or empty array"]
}}

Examples:
1. Input: "Schedule a meeting with John tomorrow at 2 PM for 30 minutes"
   Output: {{"action": "schedule", "subject": "Meeting with John", "time": "2025-11-13T14:00", "participants": ["John"]}}

2. Input: "Cancel the 'Team Sync' on Friday"
   Output: {{"action": "cancel", "subject": "Team Sync", "time": "2025-11-15T09:00", "participants": []}} 
   # Note: For a cancel command, the AI must infer and return the most likely ISO 8601 time for the event to be found.
"""
    response = client.chat.completions.create(
        model="gpt-5-nano",  # or "gpt-4o-mini" if "gpt-5-nano" isn't available
        messages=[{"role": "user", "content": prompt}],
    )

    return response.choices[0].message.content