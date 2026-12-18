import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.classifier import classify

class TestClassifier(unittest.TestCase):
    def dept(self, msg): return classify(msg)["department"]
    def test_laptop_goes_to_it_with_approval(self):
        r = classify("I need a new laptop for my project")
        self.assertEqual(r["department"], "IT"); self.assertTrue(r["requires_approval"])
    def test_access_request(self): self.assertEqual(self.dept("I need access to GitHub"), "IT")
    def test_payslip_goes_to_payroll(self): self.assertEqual(self.dept("I need my payslip"), "Payroll")
    def test_reimbursement_goes_to_finance(self): self.assertEqual(self.dept("Reimbursement for my travel expense"), "Finance")
    def test_leave_goes_to_hr(self): self.assertEqual(self.dept("I want to apply for leave next week"), "HR")
    def test_maintenance_goes_to_admin(self): self.assertEqual(self.dept("Office maintenance issue with my chair"), "Admin")
    def test_training_goes_to_ld(self): self.assertEqual(self.dept("I want to join a certification training course"), "Learning and Development")
    def test_bank_details_need_human_review(self):
        r = classify("I want to update my bank details"); self.assertTrue(r["human_review"])
    def test_grievance_is_high_priority_human_review(self):
        r = classify("I want to report a workplace issue"); self.assertTrue(r["human_review"]); self.assertEqual(r["priority"], "High")
    def test_dsar_needs_human_review(self): self.assertTrue(classify("I want a copy of my personal data")["human_review"])
    def test_unknown_falls_back_to_human_triage(self):
        r = classify("Hello there"); self.assertTrue(r["human_review"]); self.assertLess(r["confidence"], 0.5)
    def test_urgent_raises_priority(self): self.assertEqual(classify("Urgent: my laptop is broken")["priority"], "High")

if __name__ == "__main__":
    unittest.main()
