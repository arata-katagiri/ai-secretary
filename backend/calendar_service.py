from __future__ import print_function
from datetime import datetime, timezone
import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_calendar_service():
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    # If no valid credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    service = build('calendar', 'v3', credentials=creds)
    return service

def create_event(service, summary, start_time, end_time, attendees=[]):
    event = {
        'summary': summary,
        'start': {'dateTime': start_time, 'timeZone': 'Asia/Bishkek'},
        'end': {'dateTime': end_time, 'timeZone': 'Asia/Bishkek'},
        'attendees': [{'email': email} for email in attendees],
    }
    event = service.events().insert(calendarId='primary', body=event).execute()
    return event

def delete_event(service, summary, start_time):
    """
    Finds and deletes a calendar event based on summary and start time.
    For simplicity, it finds the next single event matching the summary after the given start_time.
    """
    # Fix: Use the non-deprecated method to get a timezone-aware UTC time
    now = datetime.now(timezone.utc).isoformat()
    # Note: The Google API requires the 'Z' (Zulu time) suffix, which .isoformat() provides for timezone-aware objects.
    
    # 1. Search for the event
    events_result = service.events().list(
        calendarId='primary',
        timeMin=now,  # <-- Use the actual current time in UTC
        q=summary,
        maxResults=1,
        singleEvents=True,
        orderBy='startTime'
    ).execute()

    events = events_result.get('items', [])

    if not events:
        return None # Event not found

    # 2. Get the event ID of the first match
    event_to_delete = events[0]
    event_id = event_to_delete['id']

    # 3. Delete the event
    service.events().delete(
        calendarId='primary',
        eventId=event_id
    ).execute()
    
    # Return the summary of the deleted event for confirmation
    return event_to_delete

def reschedule_event(service, summary, old_start_time, new_start_time, new_end_time):
    """
    Finds the next single event matching the summary after old_start_time 
    and updates its start and end times to the new times.
    """
    # Use the old_start_time as the minimum time to start searching from
    now = old_start_time
    
    # 1. Search for the event to be rescheduled (similar to delete_event)
    events_result = service.events().list(
        calendarId='primary',
        timeMin=now,
        q=summary,
        maxResults=1,
        singleEvents=True,
        orderBy='startTime'
    ).execute()

    events = events_result.get('items', [])

    if not events:
        return None # Event not found

    # 2. Get the event ID and the existing event body
    event_to_update = events[0]
    event_id = event_to_update['id']
    
    # 3. Update the event body with new times (and timeZone)
    event_to_update['start'] = {'dateTime': new_start_time, 'timeZone': 'Asia/Bishkek'}
    event_to_update['end'] = {'dateTime': new_end_time, 'timeZone': 'Asia/Bishkek'}

    # 4. Execute the update call
    updated_event = service.events().update(
        calendarId='primary', 
        eventId=event_id, 
        body=event_to_update
    ).execute()
    
    return updated_event

def check_for_conflict(service, start_time, end_time, calendar_id='primary'):
    # ... (Conflict check function from previous step)
    """
    Checks if the primary calendar is busy during the specified time range.
    Returns True if busy (conflict), False if free.
    """
    body = {
        "timeMin": start_time,
        "timeMax": end_time,
        "items": [
            {
                "id": calendar_id
            }
        ]
    }

    free_busy_result = service.freebusy().query(body=body).execute()
    busy_times = free_busy_result['calendars'][calendar_id].get('busy', [])

    if busy_times:
        return True, busy_times
    
    return False, []