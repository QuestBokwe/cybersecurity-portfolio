# Lab 06 Evidence

All times are UTC on 2026-11-27 (evening of 2026-11-26 local, EST). Times for requests come from my SCIM server's `requests.log`, which records every request Entra sent and the status code returned. A `~` means the time is approximate. UPNs are shortened to `fiona.finance@`, etc. The tunnel hostname, tenant domain, object IDs and SCIM resource IDs are omitted, and the secret token is never shown.

## Endpoint and connection

|Time (UTC)|Request|Status|What it was|
|-|-|-|-|
|03:31:56|`GET /scim/v2/Users` (no token)|401|My check that the token is enforced, through the tunnel|
|03:31:56|`GET /scim/v2/Users` (with token)|200|Empty `ListResponse`|
|~03:33|n/a|n/a|Created non-gallery enterprise app **lab-scim-app**|
|03:35:20|`GET /Users?filter=userName eq "<random GUID>"`|200|**Test connection** from Entra. One filtered query, zero results|
|~03:36|n/a|n/a|Provisioning configuration created (Bearer auth, Tenant URL `https://<tunnel-host>/scim/v2`); fiona, pat, dana assigned|

Every later on-demand run and the regular cycle also started with a `GET ?filter=userName eq "<random GUID>"` (03:37:20, 03:38:34, 03:39:28, 03:40:19, 03:41:40), which is a health check before the real work.

## Lifecycle (fiona, Provision on demand)

|Time (UTC)|Step|Requests|Status|Result|
|-|-|-|-|-|
|03:37:21|Assign → provision (surname blank)|`GET ?filter=userName eq "fiona.finance@…"` → `POST /Users`|200 → **400**|`Missing required attribute name.familyName`. POST body had userName, displayName, externalId, active, **no `name`, no `emails`**|
|~03:38|Fix source data|n/a|n/a|fiona: First name *Fiona*, Last name *Finance*|
|03:38:35|Provision again|`GET ?filter=…` → `POST /Users`|200 → **201**|Created with `name.givenName`, `name.familyName`, `name.formatted = "Fiona Finance"`, `active = true`|
|~03:39|Change attributes|n/a|n/a|Job title *Finance Analyst*, Department *Finance*|
|03:39:29|Provision again|`GET /Users/<id>` → `PATCH /Users/<id>`|200 → **200**|Operations: `Add title`, `Add urn:…:enterprise:2.0:User:department`. Only the changed attributes were sent|
|~03:40|Unassign|n/a|n/a|Removed fiona from lab-scim-app → Users and groups|
|03:40:20|Provision again|`GET /Users/<id>` → `PATCH /Users/<id>`|200 → **200**|Operation: `Replace active = "False"` (string, not boolean). Record kept, `active: false`|

## Regular provisioning cycle

|Time (UTC)|Step|Requests|Status|Result|
|-|-|-|-|-|
|~03:40|Fix source data|n/a|n/a|pat: First name *Pat*, Last name *Standard*. dana left blank on purpose|
|~03:41|Overview → Start provisioning → Yes|n/a|n/a|Toast: "Start successful"|
|03:41:41|dana|`GET ?filter=userName eq "dana.dev@…"` → `POST /Users`|200 → **400**|Missing `name.familyName`|
|03:41:42|pat|`GET ?filter=userName eq "pat.standard@…"` → `POST /Users`|200 → **201**|Created|

## Target app state after the tests

|User|In app|active|name.familyName|title / department|
|-|-|-|-|-|
|fiona|Yes|**false** (unassigned)|Finance|Finance Analyst / Finance|
|pat|Yes|true|Standard|n/a|
|dana|**No**|n/a|n/a (create failed)|n/a|

## Provisioning log timing

|Check (UTC)|Entries visible in Entra → Provisioning logs|
|-|-|
|~03:41|None, although my server had already logged 4 on-demand runs|
|~03:44|fiona Create (03:38:35) and Update (03:39:29)|
|~03:50|Also fiona Disable (03:40:19, Success) and the first Create (03:37:21, **Failure**: `SystemForCrossDomainIdentityManagementServiceIncompatible`, detail `Missing required attribute name.familyName`). Regular-cycle entries for pat and dana not yet visible|

The portal shows these times in local EST (for example 10:37:21 PM = 03:37:21 UTC).
