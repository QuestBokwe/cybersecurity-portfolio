# Lab 05: Access Review

## Goal
Run an access review on a group, record reviewer decisions, and show the audit trail.

## Environment
Entra ID P2 trial (Identity Governance → Access reviews), same test tenant as Labs 01–04. Admin work was done in the Microsoft Entra admin center, and the reviewer decisions in My Access (myaccess.microsoft.com) signed in as the reviewer. Completed: 2026-11-26

## Setup
| Member of GRP-Finance-Sensitive | Department / type | Why they're in the lab |
|---|---|---|
| fiona | Finance | Legitimate |
| pat | Finance | Legitimate |
| Test User 1 | Finance | Legitimate |
| dana | **Engineering** (Software Developer) | **Mover**: still holds Finance access after changing departments |
| Alex Contractor | Employee type **Contractor**, company *External Audit Co (fictional)* | Contractor whose engagement has ended |

Reviewer: **Morgan Manager** (Finance Manager), who is also the group owner.

**How I did it**

1. **Reviewer.** Users → New user → `morgan.manager@<tenant>`, display name *Morgan Manager*, Job title *Finance Manager*, Department *Finance*.
2. **Mover.** Opened dana → Edit properties → Job Information → Job title *Software Developer*, Department **Engineering** → Save. dana stays in the Finance group, which is exactly the "access creep" a review should catch.
3. **Contractor.** I first tried Users → New user → **Invite external user** (`alex.contractor@example.com`, *Send invite message* unticked). It failed twice (see What broke), so I created **Alex Contractor** as an internal account with Employee type **Contractor** and an external company name.
4. **Group.** Groups → New group → Security, **GRP-Finance-Sensitive**, membership **Assigned**, owner Morgan Manager, members fiona, pat, Test User 1, dana, Alex Contractor (5).

## Review settings
| Setting | Value |
|---------|-------|
| Scope | Members of GRP-Finance-Sensitive (**All users**, not the default "Guest users only") |
| Reviewer | Morgan Manager (Selected user) |
| Duration / recurrence | 3 days, one time |
| Justification | Required (enforced on approval) |
| If no response | Remove access |
| Auto apply results | **On** (default was off) |
| Decision helper | No sign-in within 30 days |

**How I built it** (Identity Governance → Access reviews → New access review → *Review access to a resource type*)
1. Select what to review: **Teams + Groups** → *Select Teams + groups* → GRP-Finance-Sensitive.
2. Scope: changed from **Guest users only** (the default) to **All users**. Left on the default, the review would have covered nobody, because the group has no guests.
3. Reviews: Select reviewers → *Selected user(s) or group(s)* → Morgan Manager. Duration 3, recurrence **One time**.
4. Settings: ticked **Auto apply results to resource** and set **If reviewers don't respond** = **Remove access**. Left *Justification required*, decision helpers, email notifications and reminders on.
5. Name **AR01 GRP-Finance-Sensitive membership** → Create.

![Review settings summary](screenshots/00b-review-settings.jpg)

**The risk of "Remove access if no response."** The portal warned about it as soon as I picked it: with auto-apply on, *"Setting 'If reviewers don't respond' to 'Remove access'… could potentially lead to all access to this resource being revoked if the reviewers fail to respond."* If Morgan is on leave, misses the email, or leaves the company, every member loses access when the review closes. That includes fiona and pat, who need it to do their jobs, so finance work stops. It fails *safe* (least privilege) but not *available*. I'd only use it with a backup reviewer (or multi-stage review), reminders, and a review window long enough to survive a holiday. For a lower-risk resource I'd use *No change* or *Take recommendations* instead.

![Portal warning for remove-if-no-response](screenshots/00a-remove-warning.jpg)

## Decisions
I reset Morgan's password, signed in to **My Access** (myaccess.microsoft.com) as Morgan Manager (*Sign in with a different account*; CA01 from Lab 03 made Morgan register MFA first) → My Access → **Access reviews** → *AR01 GRP-Finance-Sensitive membership*, selected each user, chose Approve or Deny, and typed a reason.

| User | Recommendation | Decision | Justification |
|------|----------------|----------|---------------|
| Alex Contractor | Deny (inactive user) | **Deny** | External audit engagement ended; contractor no longer needs finance data. No sign-in in 30 days. |
| dana | Approve | **Deny** | Moved from Finance to Engineering (Software Developer). Finance data access is no longer part of the role. |
| fiona | Approve | Approve | Finance analyst; prepares month-end close and needs the sensitive finance data. |
| pat | Approve | Approve | Accounts payable clerk on the Finance team; processes vendor payments. |
| Test User 1 | Deny (inactive user) | **Approve** | Active Finance team member (signed in today). Overriding the 'inactive' recommendation after checking sign-in logs. |

![Review decisions](screenshots/01-review-decisions.png)

The **Recommend** column was wrong twice, which is the most useful thing I learned in this lab.
* **dana: recommended Approve.** The recommendation only looks at sign-in activity. dana signs in every day, so it said Approve and completely missed the department change. Only the reviewer knew dana had moved.
* **Test User 1: recommended Deny (inactive user)**, even though testuser1 had signed in about 45 minutes earlier during Lab 03. The inactivity data the recommendation uses clearly lagged behind the real sign-ins.

The page also offers an **Accept recommendations** button. One click would have kept dana's stale access and removed a legitimate user, the exact opposite of the right result.

![Recommendations vs reality](screenshots/00d-recommendations.jpg)

## Results applied
**Ending the review.** Rather than wait 3 days, I stopped it as admin: Identity Governance → Access reviews → AR01 → Overview → **Stop** → Yes. The status went **Complete** and then **Applying**. Two minutes later the audit log showed an **Auto Review** event (03:06 UTC), which is the auto-apply job starting.

**Auto-apply didn't finish in time.** About 17 minutes after the review ended, the review still said *Applying*, the Results page still showed *Applied by: N/A* with an empty *Apply result* column, and the group still had all 5 members.

![Members before apply](screenshots/02a-members-before-apply.jpg)

**What I removed, and how.** I applied the two denials by hand: GRP-Finance-Sensitive → Members → ticked **dana** and **Alex Contractor** → **⋯ → Remove** → Yes. The approved users (fiona, pat, Test User 1) were left alone.

**How I confirmed it.**
* The group's Members page now shows **3 members: fiona, pat, Test User 1**.
* The audit log has two **Remove member from group** events at 03:22:05 UTC. I opened each one: *Target(s)* is `dana.dev@` and `alex.contractor@`, and *Initiated by* is my admin account, not the access-review service. I'm stating that clearly because the removal was done by me acting on the review result, not by the review itself.
* The full trail, oldest to newest: **Create access review** (02:53) → **Deny decision** ×2 and **Approve decision** ×3 by Morgan (03:01–03:03) → **Access review ended** (03:04) → **Decision Item Summary** ×5 → **Auto Review** (03:06) → **Remove member from group** ×2 (03:22).

![Members after removal](screenshots/02b-members-after.jpg)

![Audit log](screenshots/02-audit-log.png)

## What broke
- **Problem:** Inviting the contractor as a B2B guest failed twice with **"User invitation failed: Insufficient privileges to complete the operation."** I was signed in as Global Administrator, and *Send invite message* was off.
- **Cause:** Not a role or policy problem. I checked External Identities → External collaboration settings: guest invites were allowed for *Anyone in the organization… including admins*, and collaboration restrictions were *Allow invitations to be sent to any domain*. With the tenant config ruled out, the block most likely comes from Microsoft limiting B2B invitations on this new trial tenant. The Access reviews page also shows that, from January 2026, Entra ID Governance features for guests require a linked Azure subscription, which this trial doesn't have.
- **Fix:** I created the contractor as an internal account (Employee type *Contractor*, external company name). Many organizations onboard contractors this way anyway. The review treats them the same, and the lesson (deny when the engagement ends) is unchanged.

Other things I ran into:
- **Two risky defaults in the review wizard.** Scope defaulted to **Guest users only**, which for this group means *zero* users reviewed. **Auto apply results** defaulted to **off**, so Morgan's denials would have been recorded but nobody would have been removed until an admin clicked Apply. Both would have produced a review that looks complete and changes nothing.

![Scope default: Guest users only](screenshots/00c-scope-default-guests.jpg)

- **Justification is only enforced on approvals.** The Approve dialog marked *Reason* as required (`*`) and kept Submit disabled until I typed one. The Deny dialog accepted an empty reason. I typed a reason for both anyway, so every decision has one.
- **Auto-apply was slow and I didn't wait for it.** After I stopped the review, the status sat at *Applying* for 17+ minutes, and nobody was removed even though the Auto Review job had started. I removed the two denied users manually, so this lab proves the *decision → removal* outcome but **not** that auto-apply removes users on its own. In production I'd let auto-apply finish, check the Results page's *Apply result* column, and treat "still Applying after the expected window" as something to investigate, not something to work around.

## Validation
- [x] Stale-access user removed after denial. dana (and Alex) are no longer members of GRP-Finance-Sensitive. *(I removed them manually after auto-apply stalled; see Results applied.)*
- [x] Each decision has a justification (all five, including both denials)
- [x] Audit log shows review created (02:53), decisions (03:01–03:03), review ended (03:04), and removal (03:22)

## Takeaways
- **Recertification fixes access creep that provisioning can't.** dana's Finance access wasn't wrong when it was granted; it became wrong when dana moved teams and nobody removed it. Joiner/leaver automation (Lab 01) doesn't catch a *mover* who keeps old groups. A periodic review by someone who knows the business is what catches it.
- **Recommendations aren't decisions.** Entra's helper only knows about sign-in activity. It recommended keeping the mover (active, but in the wrong job) and removing a legitimate user (wrongly flagged as inactive). "Accept recommendations" or an auto-approve default turns a review into a rubber stamp. That's the main risk of auto-approve: access gets re-certified without anyone actually looking, and the audit trail then *claims* it was reviewed.
- **Remove-if-no-response is a double-edged default.** It enforces least privilege when reviewers ignore the review, but one absent reviewer can cut off a whole team. Pair it with backup reviewers, reminders, and a sensible duration, or use it only where losing access is cheap to undo.
- **Check the defaults before you trust the result.** The wizard's defaults (guest-only scope, auto-apply off) would have produced a review that looked finished and changed nothing.
