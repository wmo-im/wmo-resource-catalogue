###############################################################################
#
# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
#
###############################################################################

import json
import logging
import uuid

from pywis_pubsub.mqtt import MQTTPubSubClient
from pywis_pubsub.wnm.publish import create_message, get_url_info

from wmo_resource_catalogue.env import (API_URL, API_URL_DOCKER, BROKER_URL,
                                        WIGOS_GOFC_CENTRE_ID,
                                        WIGOS_GOFC_ENABLED,
                                        WIS2_GDC_CENTRE_ID,
                                        WIS2_GDC_ENABLED)

LOGGER = logging.getLogger(__name__)


def publish(mode: str) -> None:
    """
    Publish self metadata record

    :param mode: mode (wis2-gdc or wigos-gofc)

    :returns: `None`
    """

    if mode == 'wis2-gdc':
        centre_id = WIS2_GDC_CENTRE_ID
        is_enabled = WIS2_GDC_ENABLED
    elif mode == 'wigos-gofc':
        centre_id = WIGOS_GOFC_CENTRE_ID
        is_enabled = WIGOS_GOFC_ENABLED
    else:
        raise RuntimeError('Invalid mode')

    if not is_enabled:
        raise RuntimeError(f'{mode} support disabled; not publishing')

    metadata_id = f'urn:wmo:md:{centre_id}:{mode}'
    topic = f'origin/a/wis2/{centre_id}/metadata'

    url = f'{API_URL_DOCKER}/_self/m/{mode}.json'

    LOGGER.info(f"URL: {url}")

    url_info = get_url_info(url)

    message = create_message(
        topic=topic,
        metadata_id=metadata_id,
        content_type='application/json',
        url_info=url_info,
        identifier=str(uuid.uuid4())
    )

    message = json.dumps(message).replace(API_URL_DOCKER, API_URL)

    m = MQTTPubSubClient(BROKER_URL)
    m.pub(topic, message)
    m.close()
