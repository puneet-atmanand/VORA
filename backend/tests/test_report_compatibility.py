"""
Offline Unit Tests: Report Compatibility & API Contract Safety
==============================================================
Tests requirement:
1. ReportData backwards compatibility with existing database rows and frontend consumers.
2. `sources` list as string URLs is preserved.
3. New fields (`evidence`, `claims`, `financial_validation`) have default values and do not break
   legacy reports lacking these fields.
4. StartupInput accepts valid country strings.
"""
import os
import sys
import unittest

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import (
    ReportData,
    StartupInput,
    EvidenceItem,
    FactualClaim,
    MarketFinancialValidation,
)


class TestReportCompatibility(unittest.TestCase):

    def test_legacy_report_without_new_fields_loads_successfully(self):
        # Emulates an existing MongoDB document created prior to this audit
        legacy_doc = {
            "id": "rep_legacy_123",
            "project_id": "proj_123",
            "startup_name": "MindBridge",
            "industry": "HealthTech",
            "target_country": "United States",
            "overall_score": 82,
            "verdict": "Exceptional",
            "executive_summary": "A strong mental health SaaS idea.",
            "market_data": {
                "tam": "$45B",
                "sam": "$15B",
                "som": "$300M",
                "tam_value": 45000000000,
                "sam_value": 15000000000,
                "som_value": 300000000,
                "growth_rate": 13.1,
            },
            "action_plan": ["Step 1", "Step 2"],
            "sources": [
                "https://alliedmarketresearch.com/healthtech",
                "https://api.worldbank.org/v2/country/US",
            ],
            "created_at": "2026-09-28T04:38:00",
            "is_starred": False,
        }
        report = ReportData(**legacy_doc)
        self.assertEqual(report.id, "rep_legacy_123")
        self.assertEqual(report.startup_name, "MindBridge")
        self.assertEqual(len(report.sources), 2)
        self.assertEqual(report.sources[0], "https://alliedmarketresearch.com/healthtech")

        # New fields default gracefully without errors
        self.assertEqual(report.evidence, [])
        self.assertEqual(report.claims, [])
        self.assertIsNone(report.financial_validation)

    def test_extended_report_with_evidence_and_claims_serializes_cleanly(self):
        evidence_item = EvidenceItem(
            evidence_id="ev_1",
            url="https://source.com/report",
            title="Industry Report",
            excerpt="Market reached $45B.",
            publisher="source.com",
            publication_date="2024-01-01",
            retrieval_timestamp="2026-10-27T10:00:00",
            source_type="search_result",
            target_country="United States",
        )
        claim = FactualClaim(
            claim_id="clm_1",
            claim_text="Market size is $45B",
            category="market_size",
            numeric_value=45.0,
            evidence_ids=["ev_1"],
            verification_status="verified",
            explanation="Matches report verbatim",
        )
        fin_val = MarketFinancialValidation(
            is_valid=True,
            status="valid",
            tam_sam_som_valid=True,
            mathematically_valid=True,
            factually_verified=False,
            flags=[],
            warnings=[],
            original_values={"tam": "$45B"},
            computed_metrics={"tam_sam_ratio": 3.0},
        )
        full_doc = {
            "id": "rep_full_1",
            "project_id": "proj_1",
            "startup_name": "MindBridge",
            "industry": "HealthTech",
            "target_country": "United States",
            "overall_score": 85,
            "verdict": "Exceptional",
            "executive_summary": "Summary",
            "sources": ["https://source.com/report"],
            "evidence": [evidence_item],
            "claims": [claim],
            "financial_validation": fin_val,
            "pitch_deck_data": [
                {"slide_number": 1, "title": "The Problem", "content": "Pain point description."}
            ],
        }
        report = ReportData(**full_doc)
        self.assertEqual(len(report.sources), 1)
        self.assertEqual(len(report.evidence), 1)
        self.assertEqual(report.evidence[0].evidence_id, "ev_1")
        self.assertEqual(len(report.claims), 1)
        self.assertEqual(report.claims[0].verification_status, "verified")
        self.assertTrue(report.financial_validation.mathematically_valid)
        self.assertFalse(report.financial_validation.factually_verified)
        self.assertIsNotNone(report.pitch_deck_data)
        self.assertEqual(len(report.pitch_deck_data), 1)
        self.assertEqual(report.pitch_deck_data[0]["title"], "The Problem")

    def test_startup_input_validation(self):
        valid_input = StartupInput(
            startup_name="ValidStartup",
            idea="This is a sufficiently long startup idea description for validation.",
            industry="Artificial Intelligence",
            target_customers="Enterprise IT Managers",
            target_country="United States",
        )
        self.assertEqual(valid_input.startup_name, "ValidStartup")
        self.assertEqual(valid_input.target_country, "United States")

    # ══════════════════════════════════════════════════════════════════════════
    # TASK 4: PDF Evidence & Verification Presentation Regression Tests
    # ══════════════════════════════════════════════════════════════════════════
    def test_task4_pdf_evidence_and_verification_presentation(self):
        """Task 4 (A-F): PDF presents verified, unverified, contradicted, partially verified claims, warnings, and math/fact distinctions."""
        from services.pdf_generator import generate_pdf_report
        rich_report = {
            "startup_name": "ProvenanceTestTech",
            "industry": "Fintech",
            "target_country": "India",
            "overall_score": 64,
            "verdict": "Potential",
            "executive_summary": "Comprehensive startup validation report.",
            "market_data": {
                "tam": "$50B in 2026",
                "sam": "$10B in 2026",
                "som": "$1B in 2026",
            },
            "financial_validation": {
                "mathematically_valid": True,
                "factually_verified": False,
                "warnings": ["TAM ($50B) based on unverified market projection"],
            },
            "claims": [
                {
                    "claim_id": "c_verified",
                    "claim_text": "Market size is $50B in 2026",
                    "category": "market_size",
                    "verification_status": "verified",
                    "geography": "India",
                    "relevant_date": "2026",
                    "explanation": "Verified by central bank market sizing report",
                },
                {
                    "claim_id": "c_tam_unverified",
                    "claim_text": "TAM is $50B in 2026",
                    "category": "tam",
                    "verification_status": "unverified",
                    "geography": "India",
                    "relevant_date": "2026",
                    "explanation": "No empirical primary source confirms $50B figure",
                },
                {
                    "claim_id": "c_sam_contradicted",
                    "claim_text": "SAM is $10B in 2026",
                    "category": "sam",
                    "verification_status": "contradicted",
                    "geography": "India",
                    "relevant_date": "2026",
                    "explanation": "Empirical survey indicates actual SAM is only $3B",
                },
                {
                    "claim_id": "c_som_partial",
                    "claim_text": "SOM is $1B in 2026",
                    "category": "som",
                    "verification_status": "partially_verified",
                    "geography": "Global",
                    "relevant_date": "2026",
                    "explanation": "Global evidence only; does not establish Indian SOM",
                },
            ],
            "evidence": [
                {
                    "evidence_id": "ev_prov_1",
                    "publisher": "Reserve Bank of India",
                    "target_country": "India",
                    "title": "Fintech Industry Review 2024",
                    "url": "https://rbi.org.in/report.pdf",
                }
            ],
        }

        pdf_bytes = generate_pdf_report(rich_report)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertGreater(len(pdf_bytes), 1000)

        pdf_text = self._extract_pdf_text(pdf_bytes)

        # A. A verified market-size claim
        self.assertIn("[VERIFIED]", pdf_text)
        self.assertIn("central bank market sizing report", pdf_text)

        # B. An unverified TAM figure
        self.assertIn("[UNVERIFIED", pdf_text)

        # C. A contradicted SAM figure
        self.assertIn("[CONTRADICTED]", pdf_text)

        # D. A partially verified SOM estimate
        self.assertTrue("[PARTIALLY VERIFIED]" in pdf_text or ("[PARTIALLY" in pdf_text and "VERIFIED]" in pdf_text))

        # E. A mathematical validation warning
        self.assertIn("unverified market projection", pdf_text)

        # F. Mathematically valid but factually unverified market estimates
        self.assertIn("Mathematically Valid", pdf_text)
        self.assertIn("Factually Unverified", pdf_text)

        # Evidence Registry present
        self.assertIn("ev_prov_1", pdf_text)
        self.assertIn("Reserve Bank of India", pdf_text)

    def test_task4_g_pdf_legacy_report_limitation_notice(self):
        """Task 4 (G): Legacy report lacking claims and evidence displays clear limitation notice."""
        from services.pdf_generator import generate_pdf_report
        legacy_report = {
            "startup_name": "OldLegacyStartup",
            "industry": "Logistics",
            "target_country": "India",
            "overall_score": 72,
            "verdict": "Strong",
            "executive_summary": "Legacy report without structured claims.",
            "market_data": {
                "tam": "$15B in 2026",
                "sam": "$3B in 2026",
                "som": "$300M in 2026",
            },
        }

        pdf_bytes = generate_pdf_report(legacy_report)
        pdf_text = self._extract_pdf_text(pdf_bytes)

        # G. Legacy report displays limitation notice
        self.assertIn("DATA PROVENANCE LIMITATION NOTICE", pdf_text)
        self.assertIn("unverified model estimates", pdf_text)

    def test_finding3_tam_sam_som_diagram_badges_association(self):
        """Finding 3: TAM, SAM, and SOM diagram displays metric-specific verification badges without cross-reuse."""
        from services.pdf_generator import generate_pdf_report
        multi_status_report = {
            "startup_name": "EduVision",
            "industry": "EdTech",
            "target_country": "Global",
            "overall_score": 78,
            "verdict": "Moderate",
            "executive_summary": "Comprehensive market test with varied claim statuses.",
            "market_data": {
                "tam": "$45B in 2026",
                "sam": "$15B in 2026",
                "som": "$300M in 2026",
            },
            "claims": [
                {
                    "claim_id": "clm_tam_001",
                    "claim_text": "Total Addressable Market (TAM): $45B in 2026",
                    "category": "market_size",
                    "verification_status": "verified",
                    "explanation": "Fully verified by global industry census.",
                    "evidence_ids": ["ev_1"],
                },
                {
                    "claim_id": "clm_sam_002",
                    "claim_text": "Serviceable Addressable Market (SAM): $15B in 2026",
                    "category": "market_size",
                    "verification_status": "contradicted",
                    "explanation": "Primary source shows contraction down to $3B.",
                    "evidence_ids": ["ev_2"],
                },
                {
                    "claim_id": "clm_som_003",
                    "claim_text": "Serviceable Obtainable Market (SOM): $300M in 2026",
                    "category": "market_size",
                    "verification_status": "assumption",
                    "explanation": "Internal management capture target.",
                    "evidence_ids": [],
                    "is_assumption": True,
                },
            ],
            "evidence": [
                {"evidence_id": "ev_1", "title": "Census", "url": "https://census.gov", "publisher": "Gov"},
                {"evidence_id": "ev_2", "title": "Report", "url": "https://audit.org", "publisher": "Audit"},
            ],
        }

        pdf_bytes = generate_pdf_report(multi_status_report)
        pdf_text = self._extract_pdf_text(pdf_bytes)

        # Check that TAM has [VERIFIED]
        self.assertIn("[VERIFIED]", pdf_text)
        self.assertIn("TAM: $45.0B (2026)  [VERIFIED]", pdf_text)

        # Check that SAM has [CONTRADICTED]
        self.assertIn("[CONTRADICTED]", pdf_text)
        self.assertIn("SAM: $15.0B (2026)  [CONTRADICTED]", pdf_text)

        # Check that SOM has [ASSUMPTION]
        self.assertIn("[ASSUMPTION]", pdf_text)
        self.assertIn("SOM: $300.0M (2026)  [ASSUMPTION]", pdf_text)

    def test_finding3_legacy_report_diagram_renders_unverified_legacy_badge(self):
        """Finding 3: Legacy report without claims displays [UNVERIFIED LEGACY] in diagram and table."""
        from services.pdf_generator import generate_pdf_report
        legacy_report = {
            "startup_name": "LegacyCo",
            "industry": "Retail",
            "target_country": "India",
            "overall_score": 65,
            "verdict": "Moderate",
            "executive_summary": "Legacy report lacking structured verification metadata.",
            "market_data": {
                "tam": "$20B in 2026",
                "sam": "$5B in 2026",
                "som": "$500M in 2026",
            },
        }

        pdf_bytes = generate_pdf_report(legacy_report)
        pdf_text = self._extract_pdf_text(pdf_bytes)

        # Confirm conservative legacy indicator is rendered
        self.assertIn("[UNVERIFIED LEGACY]", pdf_text)
        self.assertIn("TAM: $20.0B (2026)  [UNVERIFIED LEGACY]", pdf_text)
        self.assertIn("SAM: $5.0B (2026)  [UNVERIFIED LEGACY]", pdf_text)
        self.assertIn("SOM: $500.0M (2026)  [UNVERIFIED LEGACY]", pdf_text)

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        """Decompress and extract text strings from ReportLab PDF byte stream."""
        import base64
        import zlib
        import re
        pos = 0
        found = []
        while True:
            s_idx = pdf_bytes.find(b'stream\n', pos)
            if s_idx == -1:
                break
            data_start = s_idx + len(b'stream\n')
            e_idx = pdf_bytes.find(b'endstream', data_start)
            raw = pdf_bytes[data_start:e_idx].strip()
            if not raw.startswith(b'<~'):
                raw = b'<~' + raw
            if not raw.endswith(b'~>'):
                raw = raw + b'~>'
            try:
                decomp = zlib.decompress(base64.a85decode(raw, adobe=True))
                clean_decomp = decomp.replace(b'\\(', b'(').replace(b'\\)', b')')
                found.append(clean_decomp.decode('latin1', errors='ignore'))
                for m in re.finditer(rb'\((.*?)\)', clean_decomp):
                    found.append(m.group(1).decode('latin1', errors='ignore'))
            except Exception:
                pass
            pos = e_idx + 9
        return ' '.join(found)


if __name__ == "__main__":
    unittest.main()


