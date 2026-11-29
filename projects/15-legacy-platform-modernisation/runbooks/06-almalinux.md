# 06. Linux servers to AlmaLinux

Applies to servers on CentOS, Red Hat compatible or similar builds that need a supported operating system. Check the current AlmaLinux documentation for the versions and tools before you start, because supported paths change.

1. Snapshot or back up the server and prove you can restore it. Then run `SNAPSHOT_DONE=yes scripts/almalinux-preflight.sh`. It checks the source OS, third party repositories, free space in `/boot` and `/var`, and that a backup was taken.
2. Pick the path from the preflight output:
   - Same major version 8 or 9 on a compatible distribution: convert in place with the `almalinux-deploy` script.
   - Version 7: there is no AlmaLinux 7, so upgrade 7 to 8 with ELevate, test, then 8 to 9 as a separate change.
   - Anything the preflight rejects, or a server with undocumented state: build a new server from code and move the data.
3. Test on a clone first. Application owners run their tests on the clone.
4. Do the change in a window: stop the application, run the tool, reboot, check the kernel and services (`systemctl --failed`), start the application, run the tests.
5. Verify with `queries/linux-service-errors.kql` for the next day and confirm the package manager sees only the expected repositories.
6. Keep the snapshot for the rollback window. Rollback is reverting to it, which loses changes made since, so keep the window short and decide the rule beforehand.

Third party repositories listed by the preflight need a check each: confirm the vendor publishes packages for the target, or replace the package.
