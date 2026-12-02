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

import importlib
import logging

LOGGER = logging.getLogger(__name__)


def get_package_version() -> str:
    """
    Helper function to get package version

    :returns: `str` of version of package
    """

    return importlib.metadata.version('wmo-resource-catalogue')


def validate_centre_id(topic: str, record_id: str) -> bool:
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
