# Cybersecurity Portfolio

Hands-on security labs by Quest Bokwe, grouped by area and starting with identity and access management (IAM). I'm a B.S. Cybersecurity student at West Virginia University and hold CompTIA Security+. Each lab includes the setup, the evidence, what broke, and what I learned.

All labs use personal test environments and fake users. No employer or client data is included.

## Start here (2 minutes)

- **[SCIM provisioning](labs/06-scim-provisioning/):** wrote a SCIM 2.0 server in Python and traced a 400 provisioning failure to empty source data.
- **[Access review](labs/05-access-review/):** denied access for a mover and an ended contractor, and overrode 2 inaccurate recommendations after checking sign-in logs.
- **[Conditional Access and MFA](labs/03-conditional-access-mfa/):** enforced MFA for all users and blocked legacy authentication after testing in report-only mode.
- **[Secure API case study](https://github.com/QuestBokwe/secure-api-vulnerability-writeup)** (separate repo): an injection/XSS fix in a FastAPI service, with before and after code and a pytest regression suite.

## Identity and access management

|#|Lab|What it shows|Status|
|-|-|-|-|
|01|[Joiner/Mover/Leaver lifecycle](labs/01-jml-lifecycle/)|Provisioning, group-based access, deprovisioning, audit trail|Complete|
|02|[RBAC design](labs/02-rbac-design/)|Least-privilege roles for 3 job functions, with allowed and denied actions tested|Complete|
|03|[Conditional Access and MFA](labs/03-conditional-access-mfa/)|MFA enforcement, legacy auth block, report-only testing|Complete|
|04|[OIDC SSO](labs/04-oidc-sso/)|App registration, ID token claims, 3 failure cases reproduced (including AADSTS50011)|Complete|
|05|[Access review](labs/05-access-review/)|Recertification decisions and audit evidence|Complete|
|06|[SCIM provisioning](labs/06-scim-provisioning/)|Attribute mapping, automated provisioning, failure analysis|Complete|
|08|Active Directory and Group Policy|OUs, role groups, password and lockout policy|Planned|

## Cloud security

|#|Lab|What it shows|Status|
|-|-|-|-|
|07|AWS IAM least privilege|Scoped policies, Policy Simulator validation|Planned|

## Detection and response

|#|Lab|What it shows|Status|
|-|-|-|-|
|09|SIEM detections|Brute-force and privilege-change detections, alert tuning|Planned|
|10|Attack, detect, respond|Password spray and Kerberoasting from Kali, SOC-style tickets, Nessus scan, fix, rescan|Planned|

## Application security

|Project|What it shows|Status|
|-|-|-|
|[Secure API case study](https://github.com/QuestBokwe/secure-api-vulnerability-writeup) (separate repo)|Injection/XSS fix in a FastAPI service, before and after code, pytest regression suite|Complete|

## Tools used in these labs

Microsoft Entra ID, Azure CLI (PowerShell), Python, Git/GitHub.

## Certifications

- CompTIA Security+ (Dec 2025)

## Contact

[LinkedIn](https://www.linkedin.com/in/quest-bokwe-591b1632a/) | Bokwe.quest2006@gmail.com
