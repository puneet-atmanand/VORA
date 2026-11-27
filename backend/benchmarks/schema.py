"""
Benchmark Data Models and Validation Schemas for VORA (Phase 4)
==============================================================
Defines strict Pydantic v2 schemas for reproducible, offline benchmark fixtures.

Explicitly separates three independent evaluation dimensions:
1. Passage Alignment: Does the text snippet support, contradict, or fail to support the claim?
2. Source Credibility: Is the publisher authoritative and reputable?
3. Empirical Truth: Is the underlying claim actually true in reality?
"""
import os
import json
import hashlib
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator, model_validator


# ──────────────────────────────────────────────────────────────────────────────
# EVALUATION DIMENSIONS & TYPES
# ──────────────────────────────────────────────────────────────────────────────

# Dimension 1: Source Credibility Tier
SourceCredibilityTier = Literal[
    "tier1_official",     # Official institutions: World Bank, IMF, UN, National Census, SEC filings
    "tier2_industry",     # Reputable analyst firms (Gartner, IDC), peer-reviewed academic studies
    "tier3_unverified",   # General web, corporate PR, discussion forums (Hacker News, Reddit)
    "tier4_discredited",  # Content mills, known unreliable blogs, hallucinated/fabricated domains
]

# Dimension 2: Passage Alignment (Algorithmic / Evidentiary Support)
PassageSupportStatus = Literal[
    "supported",          # Cited passage directly matches metric, numeric figure, scale, and currency
    "contradicted",       # Cited passage explicitly contradicts the numeric figure, scale, or trend
    "unsupported",        # Cited passage discusses topic but omits required numbers or context
    "unrelated",          # Cited passage is off-topic or irrelevant
]

# Dimension 3: Real-World Empirical Truth
EmpiricalTruthStatus = Literal[
    "true",               # Verified as factually accurate by authoritative real-world consensus
    "false",              # Known to be factually incorrect or discredited in reality
    "unknown",            # Empirical ground truth has not been independently verified; default
]

# Verification Status Expected from Engine
ExpectedVerificationStatus = Literal[
    "verified",
    "partially_verified",
    "contradicted",
    "unverified",
    "assumption",
    "aborted",            # Used for orchestrator-level boundary rejections (e.g., invalid country)
    "unresolved",         # Policy decision or implementation gap pending resolution
]


# ──────────────────────────────────────────────────────────────────────────────
# COMPONENT SCHEMAS
# ──────────────────────────────────────────────────────────────────────────────

class GroundTruthAnnotation(BaseModel):
    """
    Explicit ground-truth annotations isolating passage alignment, source credibility,
    and empirical factual truth as distinct evaluation dimensions.
    """
    passage_alignment: PassageSupportStatus
    source_credibility_tier: SourceCredibilityTier
    empirical_truth: EmpiricalTruthStatus = "unknown"
    empirical_notes: Optional[str] = None


class BenchmarkEvidenceFixture(BaseModel):
    """
    Structured evidence record representing collector outputs.
    Synthetic fixtures must have is_synthetic=True.
    Real-world fixtures must have is_synthetic=False with verified provenance metadata.
    """
    evidence_id: str = Field(min_length=1, description="Unique identifier within test case")
    url: str = Field(min_length=1, description="Source URL (public domain or authoritative archive)")
    publisher: str = Field(min_length=1, description="Domain or publishing entity")
    publication_date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD or YYYY")
    passage: str = Field(min_length=1, description="Verbatim quotation text (excerpt or snippet)")
    passage_field: Literal["excerpt", "snippet", "both"] = "snippet"
    target_country: Optional[str] = "Global"
    source_credibility_tier: SourceCredibilityTier = "tier3_unverified"
    source_type: str = "search_result"
    is_synthetic: bool = Field(default=True, description="True for synthetic fixtures, False for real-world evidence")
    synthetic_notes: Optional[str] = None

    # Real-World Provenance & Audit Extensions (Phase 5)
    document_title: Optional[str] = Field(default=None, description="Formal title of cited report, document, or publication")
    retrieval_timestamp: Optional[str] = Field(default=None, description="ISO-8601 timestamp when evidence was retrieved or verified")
    passage_hash_sha256: Optional[str] = Field(default=None, description="SHA-256 hex digest of the verbatim passage text")
    archive_url: Optional[str] = Field(default=None, description="Permanent web archive URL if available (Wayback Machine, Perma.cc)")
    document_locator: Optional[str] = Field(default=None, description="Page number, table number, or section heading")
    reporting_period: Optional[str] = Field(default=None, description="Fiscal year or observation period, e.g., 2022")
    reported_currency: Optional[str] = Field(default=None, description="Currency denomination, e.g., USD, EUR")
    reported_unit: Optional[str] = Field(default=None, description="Scale or unit in source text, e.g., Trillion, Billion, %")
    provenance_notes: Optional[str] = Field(default=None, description="Provenance audit notes or source verification details")

    @field_validator("passage_hash_sha256")
    @classmethod
    def validate_passage_hash_format(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v_clean = v.strip().lower()
            if len(v_clean) != 64 or not all(c in "0123456789abcdef" for c in v_clean):
                raise ValueError(f"passage_hash_sha256 must be a 64-character hex string, got '{v}'")
            return v_clean
        return v

    @model_validator(mode="after")
    def validate_real_world_provenance_and_hash(self) -> "BenchmarkEvidenceFixture":
        # 1. If passage hash is provided, verify against computed SHA-256 of passage
        if self.passage_hash_sha256 is not None:
            computed_hash = hashlib.sha256(self.passage.encode("utf-8")).hexdigest()
            if self.passage_hash_sha256.lower() != computed_hash:
                raise ValueError(
                    f"Stored passage_hash_sha256 '{self.passage_hash_sha256}' does not match "
                    f"actual SHA-256 of stored passage '{computed_hash}'"
                )

        # 2. If fixture is marked as real-world (non-synthetic), require provenance metadata
        if not self.is_synthetic:
            missing_fields = []
            if not self.document_title:
                missing_fields.append("document_title")
            if not self.retrieval_timestamp:
                missing_fields.append("retrieval_timestamp")
            if not self.passage_hash_sha256:
                missing_fields.append("passage_hash_sha256")
            if missing_fields:
                raise ValueError(
                    f"Real-world evidence fixture '{self.evidence_id}' (is_synthetic=False) "
                    f"requires provenance fields: {', '.join(missing_fields)}"
                )
        return self


class BenchmarkExpectedClaim(BaseModel):
    """
    Expected claim extracted or evaluated from agent workflow data.
    """
    claim_id: str = Field(min_length=1)
    claim_text: str = Field(min_length=1)
    category: Literal[
        "market_size", "growth_rate", "macroeconomic", "competitor", "pricing", "funding", "regulatory"
    ] = "market_size"
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    currency: Optional[str] = None
    geography: Optional[str] = None
    relevant_date: Optional[str] = None
    reporting_period: Optional[str] = Field(default=None, description="Observation or reporting period, e.g. 2022")
    is_assumption: bool = False
    associated_evidence_ids: List[str] = Field(default_factory=list)
    expected_status: ExpectedVerificationStatus
    expected_policy_status: Optional[ExpectedVerificationStatus] = Field(
        default=None,
        description="Policy-specific expected verification status when strict credibility policy is enforced",
    )
    expected_rejection_reason_substring: Optional[str] = None
    ground_truth: GroundTruthAnnotation
    explanation: str = Field(min_length=1, description="Rationale for expected evaluation status")


class BenchmarkTestCase(BaseModel):
    """
    Self-contained benchmark scenario representing a startup validation input,
    mocked collector evidence, expected claims, and expected validation behavior.
    """
    case_id: str = Field(min_length=1, description="Stable scenario ID, e.g., TC-01 or RW-01")
    case_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    description: str = Field(min_length=1)
    startup_input: Dict[str, Any]
    mock_collector_evidence: List[BenchmarkEvidenceFixture] = Field(default_factory=list)
    expected_claims: List[BenchmarkExpectedClaim] = Field(default_factory=list)
    expected_financial_validity: Optional[bool] = True
    expected_workflow_outcome: Literal["completed", "aborted", "unresolved"] = "completed"
    evaluation_rule: str = Field(min_length=1, description="Evaluation rule applied to this scenario")
    notes: Optional[str] = None

    @field_validator("expected_claims")
    @classmethod
    def validate_claim_ids_and_evidence_refs(
        cls, claims: List[BenchmarkExpectedClaim], info
    ) -> List[BenchmarkExpectedClaim]:
        """Validate claim ID uniqueness and that all referenced evidence IDs exist."""
        claim_ids = [c.claim_id for c in claims]
        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError(f"Duplicate claim_ids found within case: {claim_ids}")
        return claims

    @model_validator(mode="after")
    def validate_evidence_references_exist(self) -> "BenchmarkTestCase":
        """Verify that every evidence_id cited in claims exists in mock_collector_evidence."""
        existing_eids = {ev.evidence_id for ev in self.mock_collector_evidence}
        for claim in self.expected_claims:
            for eid in claim.associated_evidence_ids:
                if eid not in existing_eids:
                    raise ValueError(
                        f"Claim '{claim.claim_id}' references evidence_id '{eid}' "
                        f"which does not exist in mock_collector_evidence: {list(existing_eids)}"
                    )
        return self


class BenchmarkDataset(BaseModel):
    """
    Root container for the VORA Benchmark Dataset.
    Enforces dataset-level uniqueness and data integrity constraints.
    """
    dataset_name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    created_at: str = Field(min_length=1)
    cases: List[BenchmarkTestCase] = Field(default_factory=list)

    @field_validator("cases")
    @classmethod
    def validate_unique_case_ids(cls, cases: List[BenchmarkTestCase]) -> List[BenchmarkTestCase]:
        case_ids = [c.case_id for c in cases]
        if len(case_ids) != len(set(case_ids)):
            duplicates = [cid for cid in case_ids if case_ids.count(cid) > 1]
            raise ValueError(f"Duplicate case_ids detected in benchmark dataset: {set(duplicates)}")
        return cases


# ──────────────────────────────────────────────────────────────────────────────
# FIXTURE LOADER UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def get_default_fixtures_path() -> str:
    """Return the absolute path to canonical_cases.json."""
    return os.path.join(os.path.dirname(__file__), "fixtures", "canonical_cases.json")


def load_canonical_benchmark_dataset(file_path: Optional[str] = None) -> BenchmarkDataset:
    """
    Load and validate the canonical synthetic benchmark fixtures from JSON.
    """
    target = file_path or get_default_fixtures_path()
    if not os.path.exists(target):
        raise FileNotFoundError(f"Canonical benchmark fixture file not found at: {target}")

    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)

    return BenchmarkDataset.model_validate(data)


def get_real_world_fixtures_path() -> str:
    """Return the absolute path to real_world_cases.json."""
    return os.path.join(os.path.dirname(__file__), "fixtures", "real_world_cases.json")


def load_real_world_benchmark_dataset(file_path: Optional[str] = None) -> BenchmarkDataset:
    """
    Load and validate the real-world benchmark fixtures from JSON.
    """
    target = file_path or get_real_world_fixtures_path()
    if not os.path.exists(target):
        raise FileNotFoundError(f"Real-world benchmark fixture file not found at: {target}")

    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)

    return BenchmarkDataset.model_validate(data)

