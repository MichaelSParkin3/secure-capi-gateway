import time
from facebook_business.adobjects.serverside.event import Event
from facebook_business.adobjects.serverside.event_request import EventRequest
from facebook_business.adobjects.serverside.user_data import UserData
from facebook_business.adobjects.serverside.custom_data import CustomData
from facebook_business.adobjects.serverside.action_source import ActionSource  # <--- NEW IMPORT
from facebook_business.api import FacebookAdsApi

class CapiTransmitter:
    def __init__(self, access_token, pixel_id):
        self.access_token = access_token
        self.pixel_id = pixel_id
        if access_token:
            FacebookAdsApi.init(access_token=access_token)

    def send_event(self, event_name, user_data_hash, custom_data=None, event_id=None):
        """
        Sends the event to Meta.
        """
        if not self.access_token:
            return {"status": "skipped", "message": "No Access Token"}

        user_data = UserData(
            email=user_data_hash.get('em'),
            phone=user_data_hash.get('ph'),
            city=user_data_hash.get('ct'),
            state=user_data_hash.get('st'),
        )

        meta_custom_data = None
        if custom_data:
            meta_custom_data = CustomData(
                currency='usd',
                value=custom_data.get('amount', 0)
            )

        event = Event(
            event_name=event_name,
            event_time=int(time.time()),
            user_data=user_data,
            custom_data=meta_custom_data,
            event_id=event_id, # <--- Added Deduplication Key
            action_source=ActionSource.WEBSITE, # <--- FIXED (No quotes, uses Enum)
        )

        event_request = EventRequest(
            events=[event],
            pixel_id=self.pixel_id,
        )

        try:
            event_response = event_request.execute()
            return {
                "status": "success",
                "events_received": event_response.events_received
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e)
            }
