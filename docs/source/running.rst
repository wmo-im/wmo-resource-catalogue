.. _running:

Running
=======

wmo-resource-catalogue is an event driven service which listens to WIS2 Global Broker services in order to manage discovery metadata and observing facilty metadata publication.

Interactive discovery metadata workflows (WIS2 GDC/WCMP2)
---------------------------------------------------------

To register metadata manually, login to the ``wmo-resource-catalogue-management`` container and run the following commands:

.. code-block::

   # loading metadata manually (single file)
   wmo-resource-catalogue wis2-gdc register /path/to/wcmp2-file.json

   # loading metadata manually (directory of .json files)
   wmo-resource-catalogue wis2-gdc register /path/to/dir/of/wcmp2-files

   # loading metadata manually (from URL)
   wmo-resource-catalogue wis2-gdc register https://example.org/wcmp2-file.json

   # deleting metadata by identifier
   wmo-resource-catalogue wis2-gdc unregister "urn:wmo:md:ca-eccc-msc:id123"

   # load all WCMP2 metadata from known wis2box deployments (https://demo.wis2box.wis.wmo.int)
   wmo-resource-catalogue wis2-gdc sync wis2box

   # create a metadata archive zipfile
   wmo-resource-catalogue wis2-gdc archive foo.zip

   # restore from a metadata archive zipfile
   wmo-resource-catalogue wis2-gdc restore foo.zip

Interactive observing facility metadata workflows (WIGOS GOFC/WMDR2)
--------------------------------------------------------------------

To register metadata manually, login to the ``wmo-resource-catalogue-management`` container and run the following commands:

.. code-block::

   # loading metadata manually (single file)
   wmo-resource-catalogue wigos-gofc register /path/to/wmdr2-file.json

   # loading metadata manually (directory of .json files)
   wmo-resource-catalogue wigos-gofc register /path/to/dir/of/wmdr2-files

   # loading metadata manually (from URL)
   wmo-resource-catalogue wigos-gofc register https://example.org/wmdr2-file.json

   # deleting metadata by identifier
   wmo-resource-catalogue wigos-gofc unregister "0-20008-0-THE"

   # create a metadata archive zipfile
   wmo-resource-catalogue wigos-gofc archive foo.zip

   # restore from a metadata archive zipfile
   wmo-resource-catalogue wigos-gofc restore foo.zip

Scheduled jobs
--------------

The following jobs run on schedule as part of wmo-resource-catalogue management:

Hourly
^^^^^^

- WIS2 GDC schemas, codelists, and topics sync
- WIGOS GOFC schemas, codelists, and topics sync

Daily
^^^^^

- WIS2 GDC metadata archive zipfile generation
- WIGOS GOFC metadata archive zipfile generation
- WIS2 GDC metric analysis / generation
- WIS2 GDC WCMP2 service metadata record publishing
- WIGOS GOFC WCMP2 service metadata record publishing

.. note::

   Scheduled jobs are defined by the crontab in ``wmo-resource-catalogue-management/docker/wmo-resource-management.cron``

Services
--------

The following publically facing services are running when wmo-resource-catalogue is started:

- API (port 80)
- Broker (port 1883)

TLS/SSL
-------

To enable SSL, it is advised to setup SSL on a proxy server and "proxy pass" to wmo-resource-catalogue services accordingly.

Below are examples of adding HTTP (port 443) and MQTT (port 8883) proxies to Nginx:

HTTP
^^^^

.. code-block:: nginx

   server {
           listen 443 ssl default_server;
           listen [::]:443 ssl default_server;
   
           ssl_certificate /path/to/fullchain.pem;
           ssl_certificate_key /path/to/privkey.pem;
   
           root /var/www/html;
   
           server_name gdc.hostname;
           server_tokens off;
   
           location / {
                   proxy_pass http://localhost:5001/;
           }
   
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Host $server_name;
   
           add_header 'Access-Control-Allow-Origin' '*';
           add_header 'Access-Control-Allow-Methods' 'GET, POST, OPTIONS';
           add_header 'Access-Control-Allow-Headers' 'DNT,X-CustomHeader,Keep-Alive,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type';
           add_header Content-Security-Policy "default-src 'self' *;";
           add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
   }

MQTT
^^^^

.. code-block:: nginx

   stream {
           upstream broker {
                   server 127.0.0.1:1883 fail_timeout=1s max_fails=1;
           }
           server {
                   ssl_certificate /etc/letsencrypt/live/wmo-resource-catalogue.wis2dev.io/fullchain.pem;
                   ssl_certificate_key /etc/letsencrypt/live/wmo-resource-catalogue.wis2dev.io/privkey.pem;
                   ssl_protocols TLSv1.2;
                   listen 8883 ssl;
                   proxy_pass broker;
                   proxy_connect_timeout 1s;
           }
   }

.. note::

   It is strongly recommended to run services using TLS/SSL to offer HTTPS and MQTTS

Traefik
-------

By default, wmo-resource-catalogue does not assume public services and does not provide a web proxy.  `Traefik`_ is an application proxy that also configures HTTPS and TLS, as well as automated certificate management via `Let's Encrypt`_.

To use wmo-resource-catalogue with Traefik:

* edit ``docker-compose.traefik.yml``, replacing ``HOSTNAME`` with your desired hostname/DNS entry
* set an environment variable named ``ACME_EMAIL`` with an email address (required for Let's Encrypt)
* apply ``docker-compose.traefik.yml`` as part of ``docker compose up``.  A convenience target is available in ``Makefile`` via ``make traefik`` (use ``make clean`` to reset changes made by ``make traefik`` to the default setup)

.. _`Traefik`: https://traefik.io/traefik
.. _`Let's Encrypt`: https://letsencrypt.org 
