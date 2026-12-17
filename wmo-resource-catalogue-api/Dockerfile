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

FROM geopython/pygeoapi:latest

LABEL maintainer="Tom Kralidis <tomkralidis@gmail.com>"

ENV PYGEOAPI_CONFIG=/pygeoapi/local.config.yml
ENV PYGEOAPI_OPENAPI=/pygeoapi/local.openapi.yml
ENV WMO_RESOURCE_CATALOGUE_WIS2_GDC_METADATA_ARCHIVE_ZIPFILE=/data/wis2-discovery-metadata-archive.zip
ENV WMO_RESOURCE_CATALOGUE_WIGOS_GOFC_METADATA_ARCHIVE_ZIPFILE=/data/wigos-observing-facility-metadata-archive.zip

RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

COPY ./app.py /pygeoapi/pygeoapi/app.py
COPY ./self_.py /pygeoapi/pygeoapi/self_.py
COPY ./pygeoapi_provider_elasticsearch_2025-03-30.py /pygeoapi/pygeoapi/provider/elasticsearch_.py
COPY ./requirements.txt /app/docker/wmo-resource-catalogue-api/requirements.txt
COPY ./docker/entrypoint.sh /app/docker/wmo-resource-catalogue-api/entrypoint.sh
COPY ./docker/self.mcf.yml /app/docker/wmo-resource-catalogue-api/self.mcf.yml
COPY ./docker/wmo-resource-catalogue-api.yml /pygeoapi/local.config.yml
COPY ./docker/wis2-gdc.yml.inc /tmp/wis2-gdc.yml.inc
COPY ./docker/wigos-gofc.yml.inc /tmp/wigos-gofc.yml.inc
COPY ./templates/collections/items/index.html /pygeoapi/pygeoapi/templates/collections/items/index.html
COPY ./templates/collections/items/item.html /pygeoapi/pygeoapi/templates/collections/items/item.html
COPY ./templates/jobs/job.html /pygeoapi/pygeoapi/templates/jobs/job.html

RUN /venv/bin/pip3 install --no-cache-dir -r /app/docker/wmo-resource-catalogue-api/requirements.txt && \
    /venv/bin/pip3 install "gunicorn<24" && \
    /venv/bin/pip3 install "fsspec>=2026.6.0" && \
    /venv/bin/pywcmp bundle sync && \
    /venv/bin/pywmdr bundle sync && \
    cp -rp /root/.pywcmp / && \
    cp -rp /root/.pywmdr / && \
    chmod +x /app/docker/wmo-resource-catalogue-api/entrypoint.sh

RUN chgrp -R 0 /pygeoapi && \
    chmod -R g=u /pygeoapi

# FIXME: fix upstream in pygeoapi
RUN sed -i 's/default=json_serial/default=json_serial, ensure_ascii=False/' /pygeoapi/pygeoapi/util.py

USER 1001

ENTRYPOINT [ "/app/docker/wmo-resource-catalogue-api/entrypoint.sh" ]
