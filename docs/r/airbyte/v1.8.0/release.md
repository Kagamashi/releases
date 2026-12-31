# Airbyte v1.8.0

Airbyte v1.8.0: airbyte-webapp removed, Helm chart V2 introduced, pagination and reverse ETL added

- airbyte-webapp is removed and merged into airbyte-server; no webapp image is published anymore
- Helm chart V2 is available; migration is optional now but will become mandatory in a future version
- Pagination added to Sources, Destinations, Connections, and define-source/destination pages
- Early access data activation / reverse ETL with Customer.io and HubSpot destinations; enterprise-only Salesforce destination added
- Several fixes including CDC refresh failures from stale stream state and state not cleared on Incremental to Full Refresh switch

## Breaking changes
- airbyte-webapp removed and merged into airbyte-server; no webapp image published and webapp is no longer independently deployable
- Helm users must update ingress controller rules that route to airbyte-webapp
- abctl must be compatible with Airbyte 1.8 when deploying with abctl

Source: https://github.com/airbytehq/airbyte/releases/tag/v1.8.0
Permalink: https://kagamashi.github.io/release-radar/r/airbyte/v1.8.0/
