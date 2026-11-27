# Lab 05 Evidence

All times are UTC on 2026-11-27 (evening of 2026-11-26 local, EST). Times come from the Entra audit log unless marked `~`, which means approximate (portal toast or local clock). Object IDs are omitted.

## Setup

|Time (UTC)|Action|Target|Result|Detail|
|-|-|-|-|-|
|02:46:19|Add user|Morgan Manager (`morgan.manager@`)|Success|Job title Finance Manager, Department Finance. Reviewer and group owner|
|02:47:11|Update user|dana|Success|Job title Software Developer, Department **Engineering** (mover)|
|~02:48|Invite external user|`alex.contractor@example.com`|**Failed** ×2|Portal toast: "Insufficient privileges to complete the operation." Send invite message = No. I found no invite entry in the audit log for either attempt|
|~02:49|Check External collaboration settings|Tenant|n/a|Guest invites: anyone incl. admins. Collaboration restrictions: allow any domain|
|02:50:42|Add user|Alex Contractor (`alex.contractor@`)|Success|Member account, Employee type Contractor, Company *External Audit Co (fictional)*, Department Finance|
|02:51:59|Add group|GRP-Finance-Sensitive|Success|Security, Assigned|
|02:52:01|Add member to group ×5, Add owner to group|GRP-Finance-Sensitive|Success|5 members, owner Morgan Manager|
|02:53:15|Create access review|AR01 GRP-Finance-Sensitive membership|Success|Settings below. Status *Not started* → *Active* within a few minutes|
|02:56:55|Reset user password (by admin)|Morgan Manager|Success|So the reviewer could sign in. Morgan then changed password and registered MFA (02:58, required by CA01 from Lab 03)|

## Review configuration

|Setting|Default|Set to|
|-|-|-|
|Scope|Guest users only|**All users**|
|Reviewers|n/a|Selected user: Morgan Manager|
|Duration / recurrence|3 days / none|3 days / One time (11/26/2026 – 11/29/2026)|
|Auto apply results to resource|Off|**On**|
|If reviewers don't respond|No change|**Remove access** (portal showed a warning)|
|Decision helpers|No sign-in within 30 days: on|unchanged|
|Justification required|On|unchanged|
|Email notifications / reminders|On|unchanged|

## Reviewer decisions (audit log, service *Access Reviews*)

|Time (UTC)|Activity|User|Recommendation|Reason recorded|
|-|-|-|-|-|
|03:01:35|Deny decision|Alex Contractor|Deny (inactive user)|Engagement ended; no sign-in in 30 days|
|03:01:59|Deny decision|dana|Approve|Moved from Finance to Engineering|
|03:02:24|Approve decision|fiona|Approve|Finance analyst, month-end close|
|03:02:50|Approve decision|pat|Approve|Accounts payable, vendor payments|
|03:03:22|Approve decision|Test User 1|Deny (inactive user)|Active Finance member; overrode recommendation|

All decisions were made by Morgan Manager in My Access. The Approve dialog required a reason. The Deny dialog didn't, but a reason was entered for every decision.

## Completion and apply

|Time (UTC)|Activity|Result|Detail|
|-|-|-|-|
|03:04:24|Access review ended|Success|Admin stopped the review early (Overview → Stop → Yes)|
|03:04:25|Decision Item Summary ×5|Success|One per reviewed user|
|03:06:09|Auto Review|Success|Auto-apply job started. Review status *Applying*|
|~03:21|Check Results page|**Not applied**|Status still *Applying*. Applied by: N/A, Apply result empty for all 5 users. Group still had 5 members|
|03:22:05|Remove member from group|Success|Target `dana.dev@`. Initiated by: admin account (**manual**)|
|03:22:05|Remove member from group|Success|Target `alex.contractor@`. Initiated by: admin account (**manual**)|

The removals were done by hand after auto-apply stalled. They are not evidence that auto-apply removes users on its own.

## Group membership

|When|Members|
|-|-|
|Before apply (03:06)|Alex Contractor, dana, fiona, pat, Test User 1 (5)|
|After manual removal (03:24)|fiona, pat, Test User 1 (3)|
