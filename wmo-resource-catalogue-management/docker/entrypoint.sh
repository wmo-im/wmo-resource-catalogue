#!/bin/bash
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

# wmo-resource-catalogue entry script

echo "START /entrypoint.sh"

echo "Caching WTH, WNM and WME schemas and codelists bundle"
/venv/bin/pywis-pubsub bundle sync

echo "Preparing pywis-pubsub subscription"
cat /app/docker/pywis-pubsub.yml.in > /app/docker/pywis-pubsub.yml

if [[ "${WMO_RESOURCE_CATALOGUE_WIS2_GDC_ENABLED}" == "true" ]]; then
    echo "WIS2 GDC enabled"
    echo "Caching WCMP schemas"
    /venv/bin/pywcmp bundle sync
    echo "Adding WIS2 discovery metadata topic subscription to pywis-pubsub configuration"
    cat /app/docker/pywis-pubsub-subscribe-wis2-gdc.yml.inc >> /app/docker/pywis-pubsub.yml
    echo "Setting up WIS2 GDC discovery metadata backend"
    /venv/bin/wmo-resource-catalogue wis2-gdc setup -y
fi

if [[ "${WMO_RESOURCE_CATALOGUE_WIGOS_GOFC_ENABLED}" == "true" ]]; then
    echo "WIGOS GOFC enabled"
    echo "Caching WMDR schemas"
    /venv/bin/pywmdr bundle sync
    echo "Adding WIGOS observing facility metadata topic subscription to pywis-pubsub configuration"
    cat /app/docker/pywis-pubsub-subscribe-wigos-gofc.yml.inc >> /app/docker/pywis-pubsub.yml
    echo "Setting up WIGOS GOFC observing facility metadata backend"
    /venv/bin/wmo-resource-catalogue wigos-gofc setup -y
fi

echo "Starting cron"
/usr/local/bin/supercronic /app/docker/wmo-resource-catalogue-management.cron &

echo "END /entrypoint.sh"
exec "$@"
