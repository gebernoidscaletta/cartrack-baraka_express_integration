import requests
import base64
from datetime import datetime, timedelta
import logging
import time

def get_baraka_credentials():
    return {
        "username": "",
        "password": ""
    }

def get_cartrack_credentials():
    return {
        "username": "",
        "password": ""
    }

def get_baraka_api_key():
    auth = f"{get_baraka_credentials()['username']}:{get_baraka_credentials()['password']}"
    auth_bytes = auth.encode('ascii')
    base64_bytes = base64.b64encode(auth_bytes)
    return base64_bytes.decode('ascii')

def get_cartrack_api_key():
    auth = f"{get_cartrack_credentials()['username']}:{get_cartrack_credentials()['password']}"
    auth_bytes = auth.encode('ascii')
    base64_bytes = base64.b64encode(auth_bytes)
    return base64_bytes.decode('ascii')

def get_alerts_data(timestamp_from, timestamp_to):
    url = "https://fleetapi-id.cartrack.com/rest/alerts/notifications"
    headers = {
        "Accept": "application/json",
        "Authorization": f"Basic {get_cartrack_api_key()}"
    }
    params = {
        "filter[date_from]" :  timestamp_from,
        "filter[date_to]" : timestamp_to,
        "filter[alert_type]" : "ZONE_ARRIVE_DEPART",
        "filter[contact_type]" : "RSS",
        "sort_by" : "event_ts",
        "sort_order" : "desc",
        "page": "1",
        "limit": "1000"
    }
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {
            "status": "Error",
            "message": f"Error Fetching Alerts Data: {e}"
        }
    
def format_data_baraka(alerts_data: dict) -> dict:
    registration =alerts_data.get("registration", "")
    notification_msg = alerts_data.get("notification_msg", "")
    geofence_id = alerts_data.get("geofence_id", "")
    event_ts = alerts_data.get("event_ts", "")
    create_ts = alerts_data.get("create_ts", "")
    alerts_data = {
        "registration": registration,
        "notification_msg": notification_msg,
        "geofence_id": geofence_id,
        "event_ts": event_ts,
        "create_ts": create_ts
    }
    return alerts_data

def send_alerts_data(data):
    url = "https://apinternal.opsbarsartama.com/car_track"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Basic {get_baraka_api_key()}"
    }
    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {
            "status": "Error",
            "message": f"Error Sending Alerts Data: {e}"
        }

def main():
    # Configure logging
    log_filename = f"alerts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger(__name__)
    logger.info(f"Log file: {log_filename}")
    
    logger.info("Starting alerts polling service")
    
    try:
        while True:
            # Calculate timestamps
            timestamp_to = datetime.now()
            timestamp_from = timestamp_to - timedelta(seconds=5)
            # timestamp_from = datetime(2026,1,21,0,0,0)
            # timestamp_to = datetime(2026,1,21,23,59,59)
            
            # Format timestamps as YYYY-MM-DD HH:MM:SS
            timestamp_to_str = timestamp_to.strftime("%Y-%m-%d %H:%M:%S")
            timestamp_from_str = timestamp_from.strftime("%Y-%m-%d %H:%M:%S")
            
            logger.info(f"Fetching alerts from {timestamp_from_str} to {timestamp_to_str}")
            
            # Get alerts data
            alerts_response = get_alerts_data(timestamp_from_str, timestamp_to_str)
            
            logger.info(f"Alerts response received: {alerts_response}")
            
            # Process alerts if data is available
            if "data" in alerts_response and alerts_response["data"]:
                logger.info(f"Processing {len(alerts_response['data'])} alert(s)")
                for alert in alerts_response["data"]:
                    # Map to baraka format
                    formatted_data = format_data_baraka(alert)
                    logger.info(f"Formatted alert data: {formatted_data}")
                    
                    # Send formatted data
                    send_result = send_alerts_data(formatted_data)
                    logger.info(f"Send result: {send_result}")
            else:
                logger.info("No new alerts to process")
            
            # Wait 15 minutes before next poll
            logger.info("Waiting 15 minutes before next poll...")
            # time.sleep(900)
            exit()
            
    except KeyboardInterrupt:
        logger.info("Alerts polling service stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error in main loop: {e}", exc_info=True)

if __name__ == "__main__":
    main()