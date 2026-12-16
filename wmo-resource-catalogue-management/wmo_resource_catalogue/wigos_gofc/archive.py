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
from pathlib import Path
import zipfile

import click
import requests
from typing import Union

from pywis_pubsub import cli_options
from pywis_pubsub.mqtt import MQTTPubSubClient
from pywis_pubsub.wnm.publish import create_message, get_url_info

from wmo_resource_catalogue.env import (
    API_URL, API_URL_DOCKER, BROKER_URL, WIGOS_GOFC_CENTRE_ID,
    WIGOS_GOFC_ENABLED)
from wmo_resource_catalogue.wigos_gofc.registrar import WIGOSGOFCRegistrar
from wmo_resource_catalogue.wme import generate_wme

LOGGER = logging.getLogger(__name__)


def archive_metadata(archive_zipfile: str) -> None:
    """
    Archive all discovery metadata from a WIGOS GOFC to an archive zipfile

    :param archive_zipfile: `str` of filename of zipfile

    :returns: `None`
    """

    def _get_next_link(links) -> Union[str, None]:
        """
        Inner helper function to derive rel=next link from WIGOS GOFC response

        :param links: `list` of links array

        :returns: `str` of next link or `None`
        """

        for link in links:
            if link['rel'] == 'next':
                return link['href']

        return None

    end = False
    gdc_items_url = f'{API_URL_DOCKER}/collections/wigos-observing-facility-metadata/items'  # noqa
    metadata_id = f'urn:wmo:md:{WIGOS_GOFC_CENTRE_ID}:wigos-gofc'
    response = None

    with zipfile.ZipFile(archive_zipfile, 'w') as zf:
        while not end:
            if response is None:
                gdc_items_url2 = gdc_items_url
            else:
                gdc_items_url2 = _get_next_link(response['links'])

            LOGGER.info('Replacing with Docker internal hostname')
            gdc_items_url2 = gdc_items_url2.replace(API_URL, API_URL_DOCKER)
            LOGGER.info(f'Querying WIGOS GOFC with {gdc_items_url2}')
            response = requests.get(gdc_items_url2).json()

            for feature in response['features']:
                LOGGER.debug(f"Saving {feature['id']} to archive")
                filename = f"{WIGOS_GOFC_CENTRE_ID}/{feature['id']}.json"
                zf.writestr(filename, json.dumps(feature))

            if _get_next_link(response['links']) is None:
                end = True

    metadata_archive_zipfile_topic = f'origin/a/wigos/{WIGOS_GOFC_CENTRE_ID}/metadata'  # noqa

    n = Path(archive_zipfile).name
    url = f'{API_URL_DOCKER}/{n}'

    LOGGER.info(f"URL: {url}")

    url_info = get_url_info(url)

    message = create_message(
        topic=metadata_archive_zipfile_topic,
        metadata_id=metadata_id,
        content_type='application/zip',
        url_info=url_info,
        identifier=str(uuid.uuid4())
    )

    message = json.dumps(message).replace(API_URL_DOCKER, API_URL)

    m = MQTTPubSubClient(BROKER_URL)
    m.pub(metadata_archive_zipfile_topic, message)
    m.close()


def restore_metadata(archive_zipfile: str) -> None:
    """
    Restore all observing facility metadata from an archive zipfile

    :param archive_zipfile: `str` of filename of zipfile

    :returns: `None`
    """

    r = WIGOSGOFCRegistrar()

    with zipfile.ZipFile(archive_zipfile) as zf:
        for filename in zf.namelist():
            if not zf.getinfo(filename).is_dir():
                LOGGER.debug(f'Reading {filename}')
                metadata = json.loads(zf.read(filename))
                r.metadata = metadata
                LOGGER.debug(f'Publishing {filename}')
                r._publish()

    archive_restore_topic = f'monitor/a/wigos/{WIGOS_GOFC_CENTRE_ID}'

    message = {
        'description': 'Metadata archive restored'
    }

    wme = generate_wme(WIGOS_GOFC_CENTRE_ID, WIGOS_GOFC_CENTRE_ID,
                       'metadata-archive', 'INFO',
                       message['description'], message)

    LOGGER.info('Publishing restore report to broker')
    m = MQTTPubSubClient(BROKER_URL)
    m.pub(archive_restore_topic, json.dumps(wme))
    m.close()


@click.command()
@click.pass_context
@click.argument('archive-zipfile')
@cli_options.OPTION_VERBOSITY
def archive(ctx, archive_zipfile, verbosity='NOTSET'):
    """Archive observing facility metadata records"""

    if not WIGOS_GOFC_ENABLED:
        click.echo('WIGOS GOFC not enabled')
        ctx.exit(1)

    click.echo(f'Archiving metadata from WIGOS GOFC {API_URL} to {archive_zipfile}')  # noqa
    archive_metadata(archive_zipfile)


@click.command()
@click.pass_context
@click.argument('archive-zipfile')
@cli_options.OPTION_VERBOSITY
def restore(ctx, archive_zipfile, verbosity='NOTSET'):
    """Restore observing facility metadata records from an archive zipfile"""

    if not WIGOS_GOFC_ENABLED:
        click.echo('WIGOS GOFC not enabled')
        ctx.exit(1)

    click.echo(f'Restoring metadata {archive_zipfile} to WIGOS GOFC {API_URL}')
    restore_metadata(archive_zipfile)
