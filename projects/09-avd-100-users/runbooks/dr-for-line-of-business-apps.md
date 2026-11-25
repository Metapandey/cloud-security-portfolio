# Disaster recovery for desktops and line of business apps

Pattern for running AVD as the access layer to a recovery site, for example for an ERP or accounting system that users cannot easily reach any other way. Adapt the backend steps to your own product.

## Design

- A second host pool in the DR region, built from the same image, kept at zero or one host when idle
- Profile share in the DR region, with data replicated or a separate DR share used for the recovery desktop only
- The application server and its database replicated by Site Recovery or restored from backup (see project 08)
- A recovery plan with the order: network, domain services, database, application server, then the DR host pool
- Users in an Entra ID group that is assigned to the DR application group only during a declared disaster

## Test (twice a year)

1. Start the DR host pool and the replicated servers in a test network using a test failover.
2. Assign a small test group to the DR desktop.
3. Test group signs in and runs an agreed set of business tasks.
4. Record times for each step. Compare with the tier RTO.
5. Clean up the test failover and set the DR pool back to idle.

## Real failover

1. Declare the disaster and notify the owners.
2. Run the recovery plan in order. Confirm backend health before opening the desktop.
3. Assign the user group to the DR application group and tell users how to connect.
4. Update the CA policy exclusions only if required for the recovery location, and record each change.
5. On recovery, reverse the steps and remove the temporary assignments.
