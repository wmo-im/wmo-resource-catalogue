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

import logging
import os
from pathlib import Path

import requests

from pygeometa.core import read_mcf
from pygeometa.schemas.wmo_wcmp2 import WMOWCMP2OutputSchema

API_URL = os.getenv('WMO_RESOURCE_CATALOGUE_API_URL')
API_URL_DOCKER = os.getenv('WMO_RESOURCE_CATALOGUE_API_URL_DOCKER')
WIGOS_GOFC_CENTRE_ID = os.getenv('WMO_RESOURCE_CATALOGUE_WIGOS_GOFC_CENTRE_ID')
WIS2_GDC_CENTRE_ID = os.getenv('WMO_RESOURCE_CATALOGUE_WIS2_GDC_CENTRE_ID')

LOGGER = logging.getLogger(__name__)

MCF_BASE = Path('/app/docker/wmo-resource-catalogue-api/self.mcf.yml')


class Self:
    def __init__(self, mode):
        self.mode = mode
        self.api_collection = None

        if self.mode == 'wis2-gdc':
            centre_id_ = WIS2_GDC_CENTRE_ID
            self.api_collection = 'wis2-discovery-metadata'
        elif self.mode == 'wigos-gofc':
            centre_id_ = WIGOS_GOFC_CENTRE_ID
            self.api_collection = 'wigos-observing-facility-metadata'

        self.identifier = f'urn:wmo:md:{centre_id_}:{self.mode}'

    def publish(self) -> dict:
        """
        Publish discovery metadata record

        :returns: `dict` of WCMP2 record
        """

        LOGGER.debug('Loading base MCF')
        self.mcf = read_mcf(MCF_BASE)

        LOGGER.debug('Updating MCF')
        self.mcf['metadata']['identifier'] = self.identifier

        url = f'{API_URL_DOCKER}/collections/{self.api_collection}'
        record = requests.get(url).json()

        self.mcf['identification']['title'] = record['title']
        self.mcf['identification']['abstract'] = record['description']
        self.mcf['identification']['keywords']['default'] = {
            'keywords': record['keywords']
        }

        phone = self.mcf['contact']['host']['phone']
        if isinstance(phone, int):
            self.mcf['contact']['host']['phone'] = f'+{phone}'

        fax = self.mcf['contact']['host']['fax']
        if isinstance(fax, int):
            self.mcf['contact']['host']['fax'] = f'+{fax}'

        postalcode = self.mcf['contact']['host']['postalcode']
        if isinstance(postalcode, int):
            self.mcf['contact']['host']['postalcode'] = f'{postalcode}'

        self.mcf['distribution'] = {
            'canonical': {
                'url': f'{API_URL}/collections/{self.api_collection}/items',
                'type': 'application/json',
                'rel': 'search',
                'function': 'search',
                'name': record['title'],
                'description': record['description']
            }
        }

        return WMOWCMP2OutputSchema().write(self.mcf)
