# Lab 06: SCIM Provisioning

## Goal
Provision users from Entra ID to an application with SCIM, document the attribute mappings, and analyze a provisioning failure.

## Environment
Path used: **B: my own SCIM test endpoint over HTTPS.** Same Entra test tenant as Labs 01–05. Completed: 2026-11-26

* **Target app:** [`scim-server/scim_server.py`](scim-server/scim_server.py), a small SCIM 2.0 server I wrote in Python (standard library only). It handles `/scim/v2/Users` (GET with `userName eq` filter, POST, PATCH, PUT, DELETE), checks a bearer token, stores users in `users.json`, and writes every request and response code to `requests.log`. Like many real SaaS apps, it **rejects a user with no last name** (`400 Missing required attribute name.familyName`).
* **HTTPS:** Entra needs a public HTTPS URL, so I ran the server on `127.0.0.1:8085` and exposed it with a Cloudflare quick tunnel (`cloudflared tunnel --url http://127.0.0.1:8085`), which gives a temporary `https://<random>.trycloudflare.com` address with no account.

The secret token, `users.json` and `requests.log` aren't in the repo. The token was generated locally, kept in a file outside the repo, and passed to the server as an environment variable.

## Setup
1. **Endpoint.** Started the server with `SCIM_TOKEN` set, started the tunnel, and checked it from the command line: `GET /scim/v2/Users` without a token → **401**, with the token → **200** and an empty `ListResponse`.
2. **Enterprise app.** Entra admin center → Enterprise applications → New application → **Create your own application** → *Integrate any other application you don't find in the gallery (Non-gallery)* → **lab-scim-app**.
3. **Provisioning.** lab-scim-app → Provisioning → **New configuration**:
   * Authentication method: **Bearer authentication**
   * Tenant URL: `https://<tunnel-host>/scim/v2`
   * Secret token: pasted from my local token file (not shown)
   * **Test connection** → passed → **Create**. My server log shows what the test actually does: one `GET /scim/v2/Users?filter=userName eq "<random GUID>"`, which returned 200 with zero results. Entra is checking that the endpoint answers an authenticated filter query, nothing more.
4. **Scope.** Left at the default, **Sync only assigned users and groups**.
5. **Assignments.** lab-scim-app → Users and groups → Add user/group → **fiona, pat, dana**.

## Attribute mappings
These are the default mappings for a non-gallery SCIM app (Attribute mapping → Users). I didn't change any of them.

| Entra ID attribute | Target attribute | Matching attribute? |
|--------------------|------------------|---------------------|
| userPrincipalName | userName | **Yes** (matching precedence 1) |
| mail | emails[type eq "work"].value | No |
| displayName | displayName | No |
| givenName | name.givenName | No |
| surname | name.familyName | No |
| Join(" ", givenName, surname) | name.formatted | No (expression) |
| mailNickname | externalId | No |
| jobTitle | title | No |
| department | urn:…:enterprise:2.0:User:department | No |
| Switch(IsSoftDeleted, …, "False"→"True", "True"→"False") | active | No (expression) |

How matching works in practice: before every create, Entra first sent `GET /Users?filter=userName eq "<UPN>"`. Only when that came back empty did it send a `POST`. After that it remembered the app's `id` and used `GET /Users/<id>` and `PATCH /Users/<id>` directly.

**Something I didn't expect:** none of my test users have a `mail` value, so Entra simply **left `emails` out** of the POST. A mapping only sends data when the source attribute has a value. The same thing happened with name: a blank `surname` meant `name.familyName` wasn't sent at all, and that turned out to be the failure below.

## Lifecycle test
I used **Provision on demand** for fiona so I could see each step right away, then started the normal provisioning cycle for the rest.

| Action | What I did in Entra | Request my app received | Result in target app |
|--------|---------------------|-------------------------|----------------------|
| Assign user (1st try) | Provision on demand → fiona | `POST /Users` with no `name` | **Failed: 400** Missing required attribute `name.familyName` (see What broke) |
| Assign user | Gave fiona First name *Fiona*, Last name *Finance* → Provision on demand | `GET ?filter=userName eq …` → `POST /Users` | **201 Created**: userName, displayName, name.givenName/familyName/formatted, externalId, active=true |
| Change an attribute | Set fiona's Job title *Finance Analyst*, Department *Finance* → Provision on demand | `GET /Users/<id>` → `PATCH` with `Add title`, `Add …:department` | **200**, only the two changed attributes sent |
| Unassign user | Removed fiona from lab-scim-app → Users and groups → Provision on demand | `GET /Users/<id>` → `PATCH` `Replace active = "False"` | **Disabled** (`active: false`). The user record is still in the app, not deleted |
| Regular cycle | Overview → **Start provisioning** | `POST` for pat and dana | pat **201 Created** (after I gave pat a last name); dana **400** |

![Create failed: missing familyName](screenshots/00a-create-failed-familyName.png)

![Create succeeded after fixing the surname](screenshots/00b-create-success.png)

![Attribute change sent as PATCH](screenshots/00c-update-patch.png)

![Unassign sent active = False](screenshots/00d-unassign-disable.png)

**Provisioning log** (lab-scim-app → Provisioning logs, times in local EST): fiona's whole lifecycle in one place: **Create → Failure** (10:37 PM), **Create → Success** (10:38), **Update → Success** (10:39), **Disable → Success** (10:40). Source and target object IDs are blurred.

![Provisioning log, identifiers blurred](screenshots/01-provisioning-log.png)

## What broke
- **Problem:** The first time I provisioned fiona, Provision on demand said *"Failed to create User … in customappsso"* with error code **SystemForCrossDomainIdentityManagementServiceIncompatible** and the message *StatusCode: BadRequest … "status": "400", "detail": "Missing required attribute name.familyName"*. Later, the regular cycle hit the same 400 for **dana**. In the provisioning log, the failed entry's *Troubleshooting & Recommendations* tab shows the same error code and message, and *Steps* shows steps 1–3 (import, scope check, match) passed and step 4 (*Provision … in customappsso*) failed.

![Failure details in the provisioning log](screenshots/01b-provisioning-log-failure.png)
- **Cause:** The mapping `surname → name.familyName` was correct, but the **source data was empty**. My test users were created in Lab 01 with only a display name, so `givenName` and `surname` were blank. Entra doesn't send attributes with no value, so the POST had no `name` at all, and the app (like many SaaS apps) requires a last name. The error code is generic. The useful part is the app's own `detail` text, which Entra passes through in the error message.
- **Fix:** I fixed the data at the source rather than in the mapping: Users → fiona → Edit properties → First name *Fiona*, Last name *Finance* → Save, then Provision on demand again → **201 Created**. I did the same for pat before starting the cycle. I left **dana** unfixed on purpose so the regular cycle would show the failure in the provisioning log. Another option would be a mapping default (e.g. *Default value if null* on `surname`), but that would push a made-up last name into the app. A real fix belongs with whoever owns that data, usually HR.

Other things I noticed:
- **Test connection proves very little.** It's a single filtered GET for a random GUID. It confirmed the URL and token, but it couldn't tell me that every user in scope would fail to create.
- **The provisioning log is delayed.** Provision on demand shows results right away, but the **Provisioning logs** page stayed empty for several minutes even though my server had already logged the requests. Entries then showed up out of order: first the Create and Update, later the Disable and the earlier failed Create. When I took the screenshot, the regular cycle's entries (pat created, dana failed) still hadn't appeared, so for those my server's `requests.log` is the evidence.

## Validation
- [x] User appears in the target app with correct attributes (fiona: userName = UPN, displayName, givenName/familyName/formatted, externalId; pat: created by the regular cycle)
- [x] Attribute change syncs (title and department arrived as a PATCH with only those two attributes)
- [x] Unassigned user is disabled or removed (**disabled**: `PATCH active = "False"`, record kept)
- [x] Provisioning log entries captured with identifiers blurred

## Takeaways
- **What SCIM standardizes.** One REST API and schema for users and groups: `/Users` and `/Groups` endpoints, a core User schema (`userName`, `name`, `emails`, `active`…), an enterprise extension (`department`, `manager`), filter queries, PATCH operations, and a standard error format. Because of that, Entra could provision into an app it had never seen before, using a server I wrote in an afternoon. What SCIM doesn't standardize is each app's **business rules**, like "last name required". That's where provisioning actually fails.
- **Why changes aren't instant.** The regular provisioning service runs in cycles (about every 40 minutes after the initial cycle), not on every change. On top of that, the provisioning log itself lagged a few minutes behind the real requests. Provision on demand is for testing one user, not a substitute for the cycle. A leaver unassigned at 5 pm may still be active in the app until the next cycle runs, which matters for access removal timing.
- **Why ownership of the matching attribute matters.** Entra matched users on `userName = userPrincipalName`. If the UPN changes (name change, domain change) or the app team edits `userName` on their side, the match breaks. Entra then either creates a duplicate account or fails with a conflict, and the old account is orphaned and never disabled. The matching attribute needs one owner (Entra, sourced from HR), must be stable and unique, and the app side shouldn't be allowed to change it.
- **Disable, not delete.** Unassigning fiona sent `active = false`, so the account and its history stayed in the app. That's a safer default for leavers (audit, rehire, data ownership), but it means "deprovisioned" in Entra really means "disabled" in the app. A separate process is needed if the app's data must eventually be deleted.
