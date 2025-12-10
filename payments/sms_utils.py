import africastalking
from django.conf import settings
import os

def send_sms(phone_number, message):
    """
    Sends SMS using Africa's Talking API.
    If API Keys are missing or 'mock' is in them, it simulates the SMS.
    """
    username = os.environ.get('AT_USERNAME', 'sandbox')
    api_key = os.environ.get('AT_API_KEY', 'mock')
    
    if 'mock' in api_key.lower() or not api_key:
        print(f"SMS Sent to {phone_number}: {message}")
        return {"status": "success", "message": "Mock SMS sent"}
    
    try:
        africastalking.initialize(username, api_key)
        sms = africastalking.SMS
        response = sms.send(message, [phone_number])
        print(f"[REAL SMS] Response: {response}")
        return response
    except Exception as e:
        print(f"[SMS ERROR] {str(e)}")
        return {"status": "error", "message": str(e)}
