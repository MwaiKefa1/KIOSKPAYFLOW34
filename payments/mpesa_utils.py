import requests
import base64
from datetime import datetime
from django.conf import settings

def get_access_token():
    # If credentials are mocks, return mock token immediately
    if "mock" in settings.MPESA_CONSUMER_KEY or "mock" in settings.MPESA_SHORTCODE:
        return "sim_access_token"

    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    
    auth_string = f"{consumer_key}:{consumer_secret}"
    encoded_auth = base64.b64encode(auth_string.encode()).decode()
    
    headers = {
        "Authorization": f"Basic {encoded_auth}"
    }
    
    try:
        response = requests.get(api_url, headers=headers)
        response.raise_for_status()
        return response.json().get("access_token")
    except Exception as e:
        if settings.DEBUG:
            return "sim_access_token"
        print(f"Error getting access token: {e}")
        return None

def trigger_stk_push(phone_number, amount, account_reference="WaterKiosk"):
    # Immediate Mock Return if in Mock Mode or if using mock keys
    if "mock" in settings.MPESA_CONSUMER_KEY or "mock" in settings.MPESA_SHORTCODE:
         return {
            "ResponseCode": "0",
            "CheckoutRequestID": f"ws_CO_{datetime.now().timestamp()}",
            "CustomerMessage": "Success. Request accepted."
        }

    access_token = get_access_token()
    if not access_token:
        # Fallback for Debug mode if token fails
        if settings.DEBUG:
             return {
                "ResponseCode": "0",
                "CheckoutRequestID": f"ws_CO_{datetime.now().timestamp()}",
                "CustomerMessage": "Success. Request accepted."
            }
        return {"error": "Failed to get access token"}
    
    # Format phone number to 254...
    if phone_number.startswith("0"):
        phone_number = "254" + phone_number[1:]
    
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    # Handle cases where settings might be None/Empty to prevent crashes
    shortcode = settings.MPESA_SHORTCODE or "174379"
    passkey = settings.MPESA_PASSKEY or "passkey"
    
    password_str = f"{shortcode}{passkey}{timestamp}"
    password = base64.b64encode(password_str.encode()).decode()
    
    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": account_reference,
        "TransactionDesc": f"Payment for {amount} KES water"
    }
    
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    try:
        response = requests.post(api_url, json=payload, headers=headers)
        return response.json()
    except Exception as e:
        # Fallback for Mock/Testing if real API fails
        if settings.DEBUG:
            print(f"M-Pesa API Failed ({e}). Returning Simulation success.")
            return {
                "ResponseCode": "0",
                "CheckoutRequestID": f"ws_CO_{datetime.now().timestamp()}",
                "CustomerMessage": "Success. Request accepted for processing"
            }
        return {"error": str(e)}
