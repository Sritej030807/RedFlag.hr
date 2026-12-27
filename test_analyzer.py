import unittest

import analyzer
from reporter import build_evidence_report


class TestRedFlagAnalyzer(unittest.TestCase):
    def test_catches_fake_internship_offer(self):
        fake = (
            "Congratulations! NO INTERVIEW for Remote Intern. "
            "Earn Rs 15,000 per week. Pay Rs 999 registration fee within 2 hours "
            "at https://infosys-careers-portal.xyz/join Contact HR on WhatsApp."
        )
        result = analyzer.analyze_offer(fake, "hr.infosys@gmail.com")
        self.assertEqual(result["verdict"], "High Risk")
        self.assertGreaterEqual(result["score"], 60)
        self.assertTrue(len(result["red_flags"]) >= 5)

    def test_real_offer_stays_low_risk(self):
        real = (
            "Hi, thanks for applying to our internship. "
            "We would like to schedule a 45-minute technical interview next Tuesday "
            "via Google Meet."
        )
        result = analyzer.analyze_offer(real, "recruiting@acme-software.com")
        self.assertEqual(result["verdict"], "Low Risk")
        self.assertLess(result["score"], 25)

    def test_lookalike_domain_detector(self):
        self.assertEqual(analyzer.find_impersonated_brand("inf0sys-careers.com"), "infosys")
        self.assertEqual(analyzer.find_impersonated_brand("amazn-jobs.com"), "amazon")
        self.assertEqual(analyzer.find_impersonated_brand("google.com.evil.net"), "google")
        self.assertIsNone(analyzer.find_impersonated_brand("careers.google.com"))
        self.assertIsNone(analyzer.find_impersonated_brand("careers.acme-software.com"))

    def test_base_domain_extraction(self):
        self.assertEqual(analyzer.get_base_domain("careers.google.com"), "google.com")
        self.assertEqual(analyzer.get_base_domain("jobs.example.co.in"), "example.co.in")

    def test_reporting_agent_builds_dossier(self):
        msg = "Pay Rs 999 registration fee at https://infosys-jobs.xyz"
        analysis = analyzer.analyze_offer(msg, "hr@gmail.com")
        report = build_evidence_report(msg, "hr@gmail.com", analysis)
        self.assertTrue(report["report_id"].startswith("RF-"))
        self.assertTrue(report["mailto_url"].startswith("mailto:"))
        self.assertIn("cybercrime.gov.in", report["cybercrime_summary"])
        self.assertIsNotNone(report["abuse_report"])


if __name__ == "__main__":
    unittest.main()