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
from typing import Union

from pywis_pubsub.mqtt import MQTTPubSubClient
import requests

from wmo_resource_catalogue.env import BROKER_URL, PUBLISH_REPORTS
from wmo_resource_catalogue.util import validate_centre_id
from wmo_resource_catalogue.wme import generate_wme

LOGGER = logging.getLogger(__name__)


class BaseRegistrar:
    def __init__(self):
        """
        Initializer

        :returns: `wmo_resource_catalogue.registrar.BaseRegistrar`
        """

        self.mode = None
        self.broker = None
        self.record_url = None
        self.source = None
        self.metadata = None
        self.backend = None

        if PUBLISH_REPORTS:
            self.broker = MQTTPubSubClient(BROKER_URL)

    def get_record(self, wnm: dict, topic: str) -> Union[dict, None]:
        """
        Helper function to fetch a metadata record from a WNM

        :param wnm: `dict` of WNM
        :param topic: `str` of topic

        :returns: `dict` of metadata record or `None`
        """

        message = {}
        message_failure_reason = None
        is_catalogue = False
        is_catalogue_record = False
        is_self_catalogue_record = False

        centre_id = topic.split('/')[3]

        is_catalogue = centre_id.endswith((
            'global-discovery-catalogue',
            'global-observing-facility-catalogue'))

        is_catalogue_record = wnm['properties'].get(
            'metadata_id', '').endswith(('wis2-gdc', 'wigos-gofc'))

        if is_catalogue and is_catalogue_record:
            is_self_catalogue_record = (centre_id == self.catalogue_centre_id)

        if is_catalogue and not is_self_catalogue_record:
            msg = 'Metadata record republished from another catalogue; not processing'  # noqa
            LOGGER.info(msg)
            return None

        try:
            LOGGER.debug('Fetching canonical URL')
            self.record_url = list(
                filter(lambda d: d['rel'] in ['canonical', 'update'],
                       wnm['links']))[0]['href']
        except (IndexError, KeyError):
            LOGGER.error('No canonical link found')
            raise

        LOGGER.debug(f'Fetching {self.record_url}')

        try:
            r = requests.get(self.record_url)
            r.raise_for_status()
            self.source = r.content
            return r.json()
        except requests.exceptions.HTTPError as err:
            message_failure_reason = err
            LOGGER.warning(err)
        except json.decoder.JSONDecodeError as err:
            message_failure_reason = err
            LOGGER.warning(err)

        LOGGER.debug(f'WCMP2 access failed: {message_failure_reason}')

        message['description'] = str(message_failure_reason)

        LOGGER.info('Publishing URL error report to broker')
        wme = generate_wme(self.catalogue_centre_id, centre_id,
                           'item.download', 'ERROR',
                           'Metadata record access failure',
                           message, [self._get_link()])
        publish_report_topic = f'monitor/a/wis2/{centre_id}'
        self.broker.pub(publish_report_topic, json.dumps(wme))
        self.activity_log.publish(wme)

        return None

    def register(self, metadata: Union[dict, str], topic: str = None) -> None:
        """
        Register a metadata document

        :param metadata: `dict` or `str` of metadata document
        :param topic: `str` of incoming topic (default is `None`)

        :returns: `None`
        """

        return NotImplementedError()

    def delete_record(self, topic: str, wnm: dict) -> None:
        """
        Delete a metadata document

        :param topic: `str` of incoming topic (default is `None`)
        :param wnm: `dict` of WNM

        :returns: `None`
        """

        centre_id = topic.split('/')[3]
        publish_report_topic = f'monitor/a/wis2/{centre_id}'
        severity = 'INFO'

        message = {}

        metadata_id = wnm['properties'].get('metadata_id')

        if metadata_id is None:
            message = {
                'description': 'No metadata id specified in WMN'
            }
            severity = 'ERROR'

            wme = generate_wme(self.catalogue_centre_id, self.centre_id,
                               self.wme_type_ets, 'ERROR', 'No metadata id',
                               message, [self._get_link()])

            self.broker.pub(publish_report_topic, json.dumps(wme))
            self.activity_log.publish(wme)

            return

        if not validate_centre_id(topic, metadata_id):
            LOGGER.warning('Topic mismatch')
            message = {
                'description': 'Topic centre-id mismatch with record centre-id'
            }

            wme = generate_wme(self.catalogue_centre_id, self.centre_id,
                               self.wme_type_ets, 'ERROR', 'Topic mismatch',
                               message, [self._get_link()])

            self.broker.pub(publish_report_topic, json.dumps(wme))
            self.activity_log.publish(wme)

            return
        else:
            LOGGER.debug('Topic and centre-id topics match')
            message['metadata_id'] = metadata_id
            try:
                self.backend.delete_record(metadata_id)
                message['description'] = f'metadata {metadata_id} deleted'
            except Exception:
                message['description'] = f'metadata {metadata_id} not found'
                severity = 'ERROR'

            source_filename = f'{metadata_id}.json'
            source_filename = self.metadata_archive_source / source_filename
            LOGGER.debug(f'Deleting source record {source_filename}')
            source_filename.unlink(missing_ok=True)

        LOGGER.info('Publishing metadata deletion report to broker')
        wme = generate_wme(self.catalogue_centre_id, centre_id,
                           'item.download', severity,
                           f'{self.mode} deletion report', message)
        self.broker.pub(publish_report_topic, json.dumps(wme))
        self.activity_log.publish(wme)

        return

    def publish(self):
        """
        Publish metadata from
        `wmo_resource_catalogue.registrar:BaseRegistrar.metadata` to backend

        :returns: `None`
        """

        LOGGER.info(f'Saving to {self.backend}')
        self.backend.save_record(self.metadata)

    def _get_link(self):
        """
        Generates a link object

        :returns: `dict` of link object
        """

        link = {
            'rel': 'related',
            'type': 'application/geo+json',
            'title': 'WCMP2 discovery metadata record',
            'href': self.record_url
        }

        if self.metadata is not None:
            link['length'] = len(self.metadata)

        return link

    def validate_centre_id(self, topic: str, record_id: str) -> bool:
        """
        Helper function to validate centre id across topic and
        record identifier

        :param topic: topic
        :param record_id: record identifier

        :returns: `bool` of whether centre id's match between
                  topic and record identifier
        """

        LOGGER.info('Comparing centre-id of topic and metadata record')
        topic_centre_id = topic.split('/')[3]
        record_centre_id = record_id.split(':')[3]

        return topic_centre_id == record_centre_id

    def __repr__(self):
        return '<BaseRegistrar>'
