"""
Feedback Engine — processes review outcomes and suggests threshold adjustments.
"""
from typing import Dict, Optional
from backend.detectors.base import ThresholdAdjustment


class FeedbackEngine:
    """Tracks false positive rates and suggests threshold adjustments."""

    def __init__(self):
        self._feedback_counts: Dict[str, Dict[str, int]] = {}

    def process_feedback(
        self, detector_name: str, decision: str, current_threshold: float
    ) -> Optional[ThresholdAdjustment]:
        if detector_name not in self._feedback_counts:
            self._feedback_counts[detector_name] = {
                "correct_flag": 0, "false_positive": 0, "false_negative": 0, "escalated": 0
            }

        if decision in self._feedback_counts[detector_name]:
            self._feedback_counts[detector_name][decision] += 1

        fp_rate = self.get_false_positive_rate(detector_name)
        total = sum(self._feedback_counts[detector_name].values())

        if total >= 5 and fp_rate > 0.25:
            return ThresholdAdjustment(
                detector_name=detector_name,
                previous_threshold=current_threshold,
                new_threshold=min(1.0, current_threshold + 0.1),
                adjustment_reason=f"False positive rate is {fp_rate*100:.1f}%. Suggesting threshold increase.",
            )
        return None

    def get_false_positive_rate(self, detector_name: str) -> float:
        counts = self._feedback_counts.get(detector_name, {})
        total = sum(counts.values())
        if total == 0:
            return 0.0
        return counts.get("false_positive", 0) / total

    def get_stats(self) -> Dict[str, Dict[str, int]]:
        return self._feedback_counts
