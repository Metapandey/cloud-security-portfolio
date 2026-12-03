# 02. Design personas and the policy set

Goal: one identity model, written down before any policy is created. Conditional Access, privileged access, workload identity and segmentation are one design, not four projects.

## Steps

1. **Name the personas.** The default set is employees on managed devices, contractors and BYOD users, guests and external partners, administrators, workloads (apps and pipelines) and break-glass accounts. Add one only when its controls really differ.

2. **Fill the matrix** in `docs/zero-trust-model.md`: for each persona, what proves who they are, what proves the device, where they can go and what happens when risk rises.

3. **Create the groups.** Each persona is a group with an owner. Membership comes from a source of truth (HR feed, dynamic rule or access package), never from someone adding names by hand.

4. **Decide the exception route.** An exception is a member of the exception group with an entry in the register, an owner and an expiry. A named user excluded inside a policy is not an exception route.

5. **Decide the unmanaged device answer.** Block, or allow with a limited session. The default here is a limited browser session for web apps and a compliant device for native apps.

## Done when

The matrix is signed off by the identity owner and the security owner, and each persona has a group, an owner and a policy.

## Watch for

- Admin accounts that are also day to day accounts. Plan separate cloud-only admin accounts first, because phishing-resistant MFA is much easier to roll out to people who only use the account to administer.
- Guests and contractors in the same bucket. Their risk and the business reason differ.
