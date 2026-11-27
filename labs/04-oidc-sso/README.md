# Lab 04: OIDC Sign-In and Token Analysis

## Goal

Register an app in Entra ID, run an OpenID Connect sign-in, read the ID token claims, and break the setup on purpose to study the errors.

## Environment

Same Entra ID test tenant as Labs 01–03 (P2 trial, so Conditional Access from Lab 03 is On), a browser, and https://jwt.ms. jwt.ms is Microsoft's own decoder and decodes in the browser ("it never leaves your browser"). No token was pasted into any third-party site, and every identifier in the screenshots is redacted. Completed: 2026-11-26

## Setup

* App registration `lab-oidc-test`, **single tenant** (Supported account types: *My organization only*)
* Redirect URI (Web): `https://jwt.ms`
* ID tokens enabled under Authentication → Settings → *Implicit grant and hybrid flows* → **ID tokens**
* Client ID and tenant ID kept locally, not in the repo

**How I did it**

1. Entra admin center → App registrations → **New registration**. Name `lab-oidc-test`, Supported account types *Single tenant only*, Redirect URI platform **Web** = `https://jwt.ms` → Register.
2. I left ID tokens **off** at first so I could capture the "ID tokens disabled" failure before turning them on (see Failure analysis).
3. Authentication (Preview) → **Settings** tab → ticked **ID tokens (used for implicit and hybrid flows)** → Save. I left *Access tokens* unticked because this lab only needs sign-in, not API access.
4. Built the authorize request by hand and opened it in the browser:

```
https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/authorize
  ?client_id=<client-id>
  &response_type=id_token
  &redirect_uri=https%3A%2F%2Fjwt.ms
  &response_mode=fragment
  &scope=openid%20profile%20email
  &nonce=lab04-nonce-4
  &state=lab04-success
```

5. The first sign-in after ID tokens were turned on showed a **"Permissions requested"** consent screen (*View your basic profile*, *Maintain access to data you have given it access to*). I accepted for **my account only** and left **"Consent on behalf of your organization" unticked**, the smallest grant that makes the lab work.
6. Entra redirected to `https://jwt.ms/#id_token=...`, and jwt.ms decoded the token.

## Token claims

Header: `"typ": "JWT"`, `"alg": "RS256"`, plus a `kid` naming the Microsoft signing key used. Token version `ver` = `2.0` (v2.0 endpoint).

|Claim|Meaning in my token|
|-|-|
|iss|`https://login.microsoftonline.com/<tenant-id>/v2.0`. The issuer is my tenant on the v2.0 endpoint. An app must check this so it only accepts tokens from the tenant it trusts.|
|aud|Exactly my app's **client ID** (I checked it matched). The token was minted *for lab-oidc-test*, and any other app must reject it.|
|sub|The subject: a stable ID for me, **pairwise per app**. It did **not** match `oid`, because Entra gives each app a different `sub` for the same user so apps can't correlate users with each other.|
|oid|My user's object ID in the directory. It's the same in every app in the tenant, so it's the right key for looking the user up in Microsoft Graph.|
|tid|My tenant ID (matched the Directory (tenant) ID on the app's Overview page). A multi-tenant app would use this to tell which organization the user came from.|
|iat / exp|Issued-at and expiry as Unix timestamps. `iat` = 02:33:25 UTC and `exp` = 03:38:25 UTC, a **65-minute** window. `iat`/`nbf` are set **5 minutes in the past** to allow for clock skew, so the token is really valid for about 60 minutes from when it was issued.|
|nonce|`lab04-nonce-4`, exactly the value I sent in the request. The app compares it with what it sent to stop **replay**: a stolen token from an old sign-in won't carry the current nonce.|
|preferred\_username|`<admin>@<tenant>.onmicrosoft.com`, the UPN of the account I signed in with. It's for **display only**, not identity. It can change (renames) and isn't guaranteed unique, so the app should key on `oid` (or `sub`), not this.|

Other claims present: `name` (display name), `nbf` (not before, same as `iat`), `sid` (session ID, used for sign-out), and `aio` / `rh` / `uti` (internal Entra values that apps should ignore). No `email` claim came back even though I requested the `email` scope, because that claim is only included when the account has an email address set.

![Decoded token, identifiers blurred](screenshots/01-token.png)

## Failure analysis

|Test|Error code|Cause|Fix|
|-|-|-|-|
|Unregistered redirect URI (`https://jwt.ms/wrong`)|**AADSTS50011**: "The redirect URI 'https://jwt.ms/wrong' specified in the request does not match the redirect URIs configured for the application"|Entra only sends tokens to redirect URIs registered on the app. Matching is exact (path included), so `/wrong` ≠ the registered `https://jwt.ms`.|Send exactly the registered URI, or add the new URI under Authentication → Redirect URI configuration.|
|ID tokens disabled|**AADSTS700054**: "response_type 'id_token' is not enabled for the application" (error `unsupported_response_type`)|The request asked for `response_type=id_token` (implicit flow), but implicit ID token issuance was off on the app registration.|Authentication → Settings → tick **ID tokens** → Save. (Better long-term fix: use auth code + PKCE so implicit isn't needed at all.)|
|User outside the tenant (my personal Microsoft account)|No AADSTS code shown. Inline error on the account picker: "Selected user account does not exist in tenant 'Startup' and cannot access the application … The account needs to be added as an external user in the tenant first."|The app is **single tenant**. Only accounts in the Startup directory can sign in, and a personal MSA isn't one.|Invite the person as a **B2B guest** in the tenant, or change Supported account types to multi-tenant / personal accounts if the app is meant to be public.|

![Redirect URI mismatch](screenshots/02-redirect-mismatch.png)
![ID tokens disabled](screenshots/03-id-tokens-disabled.jpg)
![User outside the tenant](screenshots/04-external-user.png)

## What broke

* **Problem:** My first redirect-URI test (`https://jwt.ms/wrong`) didn't return AADSTS50011. It returned **AADSTS700054** again, on Microsoft's own error page.
* **Cause:** Entra checks the request in order, and the `response_type` check fails before the redirect URI is compared. ID tokens were still off at that point, so I was hitting the earlier error.
* **Fix:** I turned ID tokens on and re-ran the same request, which then produced AADSTS50011. Lesson: when stacking failure tests, change **one** thing at a time.

Two more things I noticed:

* **Errors for a bad redirect URI stay on Microsoft's page.** The AADSTS700054 for the *good* URI was delivered to `https://jwt.ms/#error=...`. For the *bad* URI, both errors were shown on login.microsoftonline.com and **never sent to `https://jwt.ms/wrong`**. Entra won't send anything, not even an error, to a URI the app hasn't registered. That's the protection against an attacker swapping in their own redirect URI.
* **Consent came before the redirect URI check.** With the bad URI, I was shown the "Permissions requested" consent screen first and only got AADSTS50011 *after* clicking Accept. Consent is recorded per user per app, so this didn't send anything to the bad URI, but it means a consent prompt doesn't prove a request is valid.

## Validation

* \[x] Token received and each claim explained (`aud` checked against the client ID, `tid` against the tenant ID, `nonce` against the value I sent)
* \[x] Three failure cases documented with error code and fix

## Takeaways

* **Authentication vs authorization.** The ID token *authenticates*: it tells my app who signed in (`oid`, `sub`, `preferred_username`) and that Entra vouches for them (`iss`, signature). It doesn't *authorize* anything. It grants no access to an API. That's an **access token**'s job, scoped to a different `aud` (the API). An app shouldn't send an ID token to an API as a bearer token, and an API shouldn't accept one.
* **Why `aud` and `iss` must be validated.** A signature only proves *Microsoft* issued the token. It doesn't prove the token was meant for *my* app. Without checking `aud`, a token issued to any other app could be replayed against mine. Without checking `iss` (and `tid`), a token from *any* Entra tenant would pass, which in a multi-tenant setup lets an attacker sign in with an account from their own tenant. Also check `exp`/`nbf` for freshness and `nonce` for replay.
* **Why auth code + PKCE beats implicit flow.** In this lab the token came back in the **URL fragment** (`#id_token=...`). It sits in browser history, can leak through extensions and Referer headers, and the client can't prove the response was meant for it. With **authorization code + PKCE**, the browser only gets a short-lived one-time **code**. The app redeems it over a back channel together with a `code_verifier` that only it knows, so an intercepted code is useless. That's why Microsoft recommends auth code + PKCE even for SPAs, and why I'd leave the *ID tokens (implicit)* checkbox **off** in a real app.
