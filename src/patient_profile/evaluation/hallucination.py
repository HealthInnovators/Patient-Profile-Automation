"""Evaluation harness for hallucination tracking."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Iterable, Sequence

from patient_profile.services.pipeline import PatientProfilePipeline


@dataclass
class SampleResult:
    sample_id: str
    hallucinations: dict[str, list[str]]
    misses: dict[str, list[str]]
    hallucination_rate: float
    recall: float


@dataclass
class EvaluationReport:
    results: list[SampleResult]

    @property
    def macro_hallucination_rate(self) -> float:
        return mean(result.hallucination_rate for result in self.results) if self.results else 0.0

    @property
    def macro_recall(self) -> float:
        return mean(result.recall for result in self.results) if self.results else 0.0


class HallucinationEvaluator:
    """Runs the extraction agent on curated samples and flags hallucinations/misses."""

    SIGNAL_SECTIONS = ("medical_history", "medications", "lab_results")

    def __init__(self, dataset_path: Path, *, use_full_pipeline: bool = False) -> None:
        self.dataset_path = Path(dataset_path)
        self.use_full_pipeline = use_full_pipeline
        self.pipeline = PatientProfilePipeline()
        self.samples = self._load_dataset()

    def _load_dataset(self) -> Sequence[dict]:
        data = json.loads(self.dataset_path.read_text())
        if not isinstance(data, list):
            raise ValueError("Dataset must be a list of samples")
        return data

    def run(self) -> EvaluationReport:
        results: list[SampleResult] = []
        for sample in self.samples:
            profile = self._generate_profile(sample)
            ground_truth = sample.get("ground_truth", {})
            hallucinations: dict[str, list[str]] = {}
            misses: dict[str, list[str]] = {}
            hallucination_rates = []
            recalls = []
            for section in self.SIGNAL_SECTIONS:
                predicted = self._extract_section(profile, section)
                truth = self._normalize_strings(ground_truth.get(section, []))
                predicted_set = self._normalize_strings(predicted)
                hallucinated = sorted(predicted_set.difference(truth))
                missed = sorted(truth.difference(predicted_set))
                if predicted_set:
                    hallucination_rates.append(len(hallucinated) / len(predicted_set))
                if truth:
                    recalls.append(1 - (len(missed) / len(truth)))
                hallucinations[section] = hallucinated
                misses[section] = missed
            result = SampleResult(
                sample_id=sample.get("sample_id", "unknown"),
                hallucinations=hallucinations,
                misses=misses,
                hallucination_rate=sum(hallucination_rates) / len(hallucination_rates)
                if hallucination_rates
                else 0.0,
                recall=sum(recalls) / len(recalls) if recalls else 0.0,
            )
            results.append(result)
        return EvaluationReport(results=results)

    def _generate_profile(self, sample: dict):
        if self.use_full_pipeline and sample.get("document_path"):
            return self.pipeline.run(
                patient_id=sample.get("patient_id", 0),
                document_path=Path(sample["document_path"]),
                document_id=sample.get("document_id"),
            ).profile_summary
        raw_text = sample.get("raw_text")
        if not raw_text:
            raise ValueError("Dataset entry missing raw_text")
        extraction = self.pipeline.extraction_agent.run(raw_text)
        fields = self.pipeline._convert_to_fields(extraction)
        profile = self.pipeline._build_profile(
            patient_id=sample.get("patient_id", 0),
            data=extraction,
            fields=fields,
        )
        return profile

    def _extract_section(self, profile, section: str) -> Iterable[str]:
        if section == "medical_history":
            return [field.value or "" for field in profile.medical_history]
        if section == "medications":
            return [med.drug_name for med in profile.medications]
        if section == "lab_results":
            return [lab.parameter for lab in profile.lab_results]
        return []

    def _normalize_strings(self, values: Iterable[str]) -> set[str]:
        return {value.strip().lower() for value in values if value}


def main() -> None:
    parser = argparse.ArgumentParser(description="Patient Profile hallucination evaluation")
    parser.add_argument(
        "dataset",
        type=Path,
        help="Path to hallucination sample dataset (JSON).",
    )
    parser.add_argument(
        "--full-pipeline",
        action="store_true",
        help="Run the end-to-end pipeline instead of just the MedGemma extraction agent.",
    )
    args = parser.parse_args()
    evaluator = HallucinationEvaluator(args.dataset, use_full_pipeline=args.full_pipeline)
    report = evaluator.run()
    print(f"Macro hallucination rate: {report.macro_hallucination_rate:.2%}")
    print(f"Macro recall: {report.macro_recall:.2%}")
    for sample_result in report.results:
        print(f"\nSample {sample_result.sample_id}")
        print(f"  Hallucination rate: {sample_result.hallucination_rate:.2%}")
        print(f"  Recall: {sample_result.recall:.2%}")
        for section in HallucinationEvaluator.SIGNAL_SECTIONS:
            hallucinated = sample_result.hallucinations.get(section) or []
            missed = sample_result.misses.get(section) or []
            if hallucinated:
                print(f"    Hallucinated {section}: {', '.join(hallucinated)}")
            if missed:
                print(f"    Missed {section}: {', '.join(missed)}")


if __name__ == "__main__":
    main()
