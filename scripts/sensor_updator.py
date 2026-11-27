import logging
import os
from datetime import datetime

import requests

from const import *


class SensorUpdator:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url[:-1] if base_url.endswith("/") else base_url
        self.token = token

    def update(self, sensorName: str, present_date: str or None, sensorState: float, sensorUnit: str, month=False):
        token = os.getenv("SUPERVISOR_TOKEN") if self.base_url == SUPERVISOR_URL else self.token
        try:
            request_timeout = float(os.getenv("HA_REQUEST_TIMEOUT", "30"))
        except ValueError:
            request_timeout = 30.0
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token,
        }
        if month:
            last_updated = datetime.now().strftime("%Y-%m")
        else:
            last_updated = datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f%z")
        if present_date:
            request_body = {
                "state": sensorState,
                "attributes": {"present_date": present_date, "unit_of_measurement": sensorUnit},
            }
        else:
            request_body = {
                "state": sensorState,
                "unique_id": sensorName,
                "attributes": {"unit_of_measurement": sensorUnit},
            }

        url = self.base_url + API_PATH + sensorName
        try:
            response = requests.post(
                url, json=request_body, headers=headers, timeout=request_timeout
            )
            logging.debug(
                f"Homeassistant REST API invoke, POST on {url}. response[{response.status_code}]: {response.content}"
            )
            if not 200 <= int(response.status_code) < 300:
                raise requests.HTTPError(f"Home Assistant returned HTTP {response.status_code}")
            logging.info(f"Homeassistant sensor {sensorName} state updated: {sensorState}{sensorUnit}")
        except Exception as e:
            logging.error(f"Homeassistant REST API invoke failed, reason is {e}")
            raise
