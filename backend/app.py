from flask import Flask, request, jsonify
from flask_cors import CORS
from ai_parser import extract_intent
from dotenv import load_dotenv
import os
from openai import OpenAI
from calendar_service import get_calendar_service, create_event, delete_event, reschedule_event, check_for_conflict
from dateutil.parser import parse as parse_datetime
import datetime

calendar_service = get_calendar_service()

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)

CORS(app)

@app.route("/")
def home():
    return jsonify({"status": "AI Secretary backend is running"})

@app.route("/transcribe", methods=["POST"])
def transcribe_audio():
    audio_file = request.files.get("file")
    if not audio_file:
        return jsonify({"error": "No file provided"}), 400

    try:
        # Convert FileStorage to bytes and tuple
        file_tuple = (audio_file.filename, audio_file.read(), audio_file.mimetype)

        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=file_tuple
        )

        text = transcript.text
        intent_json = extract_intent(text)


        return jsonify({
            "text": text,
            "intent": intent_json
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/schedule", methods=["POST"])
def schedule_event():
    data = request.json
    try:
        action = data['intent']['action']
        subject = data['intent']['subject']
        start_time_str = data['intent']['time']
        
        # --- NEW LOGIC FOR CANCELLING EVENTS ---
        if action == "cancel":
            if not start_time_str:
                return jsonify({"error": "No time specified for cancel. Please say 'cancel [event] [on/at time/date]'."}), 400
            
            # The AI intent parser should return a valid time, so we just use the string.
            # We use the raw string to search (Google API is robust with ISO 8601).
            deleted_event = delete_event(
                calendar_service,
                summary=subject,
                start_time=start_time_str
            )
            
            if deleted_event:
                return jsonify({
                    "status": "Event deleted",
                    "summary": deleted_event["summary"],
                    "start_time": deleted_event["start"]["dateTime"] # Use the event's actual start time for confirmation
                })
            else:
                return jsonify({"status": "Error", "message": f"Could not find an event named '{subject}' to delete from {start_time_str} onwards."}), 404

        # --- EXISTING LOGIC FOR SCHEDULING EVENTS ---
        elif action == "schedule":
            if not start_time_str:
                return jsonify({"error": "No time specified"}), 400

            start_dt = parse_datetime(start_time_str)
            end_dt = start_dt + datetime.timedelta(hours=1)  # default 1 hour meeting

            event = create_event(
                calendar_service,
                summary=subject,
                start_time=start_dt.isoformat(),
                end_time=end_dt.isoformat(),
                attendees=[]
            )

            return jsonify({
                "status": "Event created",
                "summary": event["summary"],
                "start_time": event["start"]["dateTime"],
                "end_time": event["end"]["dateTime"]
            })

        # --- NEW LOGIC FOR RESCHEDULING EVENTS ---
        elif action == "reschedule":
            # Reschedule requires a new time and a subject to find the old event
            if not start_time_str:
                return jsonify({"error": "No new time specified for reschedule."}), 400
            
            # For rescheduling, the AI's 'time' key must contain the new time.
            new_start_dt = parse_datetime(start_time_str)
            
            # Assume 1 hour duration unless the AI can provide a duration (not currently implemented)
            new_end_dt = new_start_dt + datetime.timedelta(hours=1)
            
            # Rescheduling needs to know when the *old* event was, but for simplicity, 
            # we'll search from the current time as the 'old_start_time' for the event summary match.
            # A more advanced parser would provide the old date/time.
            # Using the current time (now) as a safe starting search point:
            old_start_time_search = datetime.datetime.now(datetime.timezone.utc).isoformat()
            
            rescheduled_event = reschedule_event(
                calendar_service,
                summary=subject,
                old_start_time=old_start_time_search,
                new_start_time=new_start_dt.isoformat(),
                new_end_time=new_end_dt.isoformat()
            )
            
            if rescheduled_event:
                return jsonify({
                    "status": "Event rescheduled",
                    "summary": rescheduled_event["summary"],
                    "old_start_time_search": old_start_time_search,
                    "new_start_time": rescheduled_event["start"]["dateTime"],
                    "new_end_time": rescheduled_event["end"]["dateTime"]
                })
            else:
                return jsonify({"status": "Error", "message": f"Could not find an event named '{subject}' to reschedule."}), 404
             
        # --- NEW FALLBACK FOR UNIMPLEMENTED ACTIONS ---
        else:
            return jsonify({"error": f"Action '{action}' is not implemented yet."}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True) 
