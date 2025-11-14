import requests
import json
import sys

# --- Configuration ---
# Your Flask application URL
BASE_URL = "http://127.0.0.1:5000"
AUDIO_FILE_PATH = "test_reschedule.m4a"

# --- Main Logic ---
def run_action_test():
    """
    Simulates the process: Audio -> Transcribe/Intent -> Schedule/Cancel.
    """
    print(f"--- Starting AI Secretary Workflow Test ---")
    
    # --- Step 1: Send audio for transcription and intent extraction (/transcribe) ---
    print(f"[1/2] Sending audio file: {AUDIO_FILE_PATH} to {BASE_URL}/transcribe...")
    
    try:
        with open(AUDIO_FILE_PATH, "rb") as f:
            transcribe_resp = requests.post(f"{BASE_URL}/transcribe", files={"file": f}).json()
    except requests.exceptions.ConnectionError:
        print("\nERROR: Could not connect to the Flask server.")
        print("Please ensure your 'app.py' server is running at http://127.0.0.1:5000")
        return

    # Check for transcription error
    if "error" in transcribe_resp:
        print("ERROR during transcription:", transcribe_resp["error"])
        return

    # Parse the response
    transcribed_text = transcribe_resp.get("text", "N/A")
    intent_data = json.loads(transcribe_resp.get("intent", "{}"))
    action = intent_data.get("action", "N/A").upper()

    print(f"   -> Transcribed Text: \"{transcribed_text}\"")
    print(f"   -> Extracted Action: {action}")
    
    if action == "N/A":
        print("   -> Could not extract a valid intent. Stopping.")
        return

    # Prepare data for the final action endpoint
    schedule_data = {"intent": intent_data}

    # --- Step 2: Send extracted intent to the action endpoint (/schedule) ---
    print(f"[2/2] Sending extracted intent ({action}) to {BASE_URL}/schedule...")
    
    schedule_resp = requests.post(f"{BASE_URL}/schedule", json=schedule_data).json()

    # --- Step 3: Print Confirmation ---
    print("------------------------------------------")
    if "error" in schedule_resp:
        print(f"[{action} FAILED]")
        print("Error Details:", schedule_resp["error"])
    elif "status" in schedule_resp:
        status = schedule_resp["status"]
        summary = schedule_resp.get("summary")
        start_time = schedule_resp.get("start_time")
        
        print(f"[{action} SUCCESSFUL]")
        print(f"Status: {status}")
        print(f"Event: {summary}")
        
        if status == "Event created":
            end_time = schedule_resp.get("end_time")
            print(f"Start: {start_time}")
            print(f"End:   {end_time}")
        elif status == "Event deleted":
            print(f"Time of deleted event: {start_time}")
    else:
        print("Unknown response from server:", schedule_resp)

if __name__ == '__main__':
    run_action_test()
