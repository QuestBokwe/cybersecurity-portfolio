# Lab 04 Evidence

All times are UTC on 2026-11-27 (evening of 2026-11-26 local, EST). Times come from the Entra error pages' *Timestamp* field or the token's own claims. A `~` means the time is approximate. Client ID, tenant ID, object IDs and trace/correlation IDs are omitted.

## App registration

|Time (UTC)|Action|Result|Detail|
|-|-|-|-|
|before 02:35|Register app `lab-oidc-test`|Success|Single tenant ("My organization only"), Web redirect URI `https://jwt.ms`, no credentials|
|~02:37|Enable ID tokens (implicit and hybrid flows)|Success|"Successfully updated lab-oidc-test". Access tokens left off|

## Sign-in attempts

All requests used `response_type=id_token`, `response_mode=fragment`, `scope=openid profile email`, and a unique `nonce`/`state` per attempt.

|Time (UTC)|Test|Redirect URI|ID tokens|Account|Result|Where the error appeared|
|-|-|-|-|-|-|-|
|02:35:41|ID tokens disabled|`https://jwt.ms`|Off|Tenant admin|**AADSTS700054** `unsupported_response_type`|Sent to `https://jwt.ms/#error=...`|
|02:36:23|Bad redirect (1st try)|`https://jwt.ms/wrong`|Off|Tenant admin|**AADSTS700054** (not 50011)|Microsoft error page, not sent to `/wrong`|
|~02:37|Bad redirect (2nd try)|`https://jwt.ms/wrong`|On|Tenant admin|Consent prompt shown, accepted for my account only (org checkbox unticked)|n/a|
|02:37:56|Bad redirect (2nd try, after consent)|`https://jwt.ms/wrong`|On|Tenant admin|**AADSTS50011** redirect URI mismatch|Microsoft error page, not sent to `/wrong`|
|~02:38:25|Successful sign-in|`https://jwt.ms`|On|Tenant admin|**ID token issued**|`https://jwt.ms/#id_token=...&state=lab04-success`|
|~02:39|User outside the tenant|`https://jwt.ms`|On|Personal Microsoft account|Inline error on the account picker: account "does not exist in tenant 'Startup'… needs to be added as an external user". No AADSTS code shown|Microsoft account picker|

## ID token checks

|Check|Expected|Observed|Pass|
|-|-|-|-|
|`aud`|App client ID|Matched the client ID on the Overview page|Yes|
|`iss`|`https://login.microsoftonline.com/<tenant-id>/v2.0`|Same pattern, with my tenant ID|Yes|
|`tid`|Directory (tenant) ID|Matched|Yes|
|`nonce`|`lab04-nonce-4` (sent in request)|`lab04-nonce-4`|Yes|
|`ver`|`2.0`|`2.0`|Yes|
|Header `alg`|`RS256`|`RS256`, `kid` present|Yes|
|`sub` vs `oid`|Different (sub is pairwise per app)|Different|Yes|
|`iat` / `nbf`|About 5 min before issue (skew allowance)|02:33:25|n/a|
|`exp`|About 60 min after issue|03:38:25 (65 min after `iat`)|n/a|
|`email`|Present only if the account has an email set|Absent|n/a|
