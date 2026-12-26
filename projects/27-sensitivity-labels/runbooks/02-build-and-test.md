# 2. Build and test in a lab tenant

Goal: show that the standard behaves as signed off before any real user sees a label.

1. Check the model first. It runs the test cases against the standard and needs only Python 3.

   ```bash
   python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json
   ```

2. Add your own cases for the files your people really handle. Change the sample cases, keep the ids and add the sensitive data formats of your business. Synthetic data only. Never put a real card number or customer record in a test file.
3. Create the custom sensitive information types in the lab from the `sensitiveInfoTypes` list in the standard (a pattern and supporting words). The auto-labeling rules need them.
4. Preview, then create the labels in the lab tenant. Labels are not published, so nobody sees them.

   ```powershell
   ./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example
   ./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -Apply
   ```

   Labels that exist are left alone. After a change to the standard, add `-UpdateExisting` and read the preview before `-Apply`: a change to encryption or markings applies to every new use of the label.

5. Publish the labels to a lab group and the auto-labeling policies in simulation.

   ```powershell
   ./scripts/publish-labels.ps1 -Publish Pilot -PolicyGroup labels-lab@contoso-lab.example -Apply
   ./scripts/publish-labels.ps1 -AutoLabel -Apply
   ```

6. Write the lab sheet and run every case by hand with a test user. Write down what happened.

   ```bash
   python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json --sheet templates/lab-test-sheet.md
   ```

7. Collect the tenant and check it.

   ```powershell
   ./scripts/export-label-config.ps1 -TenantName contoso -OutFile labels-export.json
   ```

   ```bash
   python3 scripts/check_labels.py config/label-standard.json labels-export.json --markdown report.md
   ```

8. Every case that fails in the lab is a finding. Either the tenant is not set to the standard, or the standard promised something Purview does not do. Fix one or the other, and add a known gap note to the case when you accept it.

Done when every case passes in the lab, or has a known gap note with an owner, and the checker shows no High or Critical FAIL.
