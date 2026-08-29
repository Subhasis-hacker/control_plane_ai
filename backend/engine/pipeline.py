"""
Detection Pipeline — runs all detectors in parallel.
"""
import asyncio
import time
import logging
from typing import List

from backend.detectors.base import DetectionResult, DetectionContext, BaseDetector
from backend.detectors import (
    PIIDetector, BiasDetector, HallucinationDetector,
    ToxicityDetector, PolicyComplianceDetector,
)
from backend.llm.judge import AIJudge

logger = logging.getLogger(__name__)


class DetectionPipeline:
    """Orchestrates all detectors in parallel."""

    def __init__(self, demo_mode: bool = True):
        self.judge = AIJudge(demo_mode=demo_mode)
        self.detectors: List[BaseDetector] = [
            PIIDetector(),
            BiasDetector(judge=self.judge),
            HallucinationDetector(judge=self.judge),
            ToxicityDetector(),
            PolicyComplianceDetector(),
        ]

    async def run(
        self,
        text: str,
        context: DetectionContext,
        timeout_ms: int = 500,
    ) -> List[DetectionResult]:
        """
        Run ALL detectors in parallel on the given text.

        Args:
            text: Text to analyze (usually the LLM response).
            context: Detection context.
            timeout_ms: Maximum time to wait for all detectors.

        Returns:
            List of DetectionResult, one per detector.
            Failed/timed-out detectors return empty results (not exceptions).
        """
        tasks = [
            self._run_detector(detector, text, context)
            for detector in self.detectors
        ]

        timeout_s = timeout_ms / 1000.0
        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=timeout_s,
            )
        except asyncio.TimeoutError:
            logger.warning(f"Detection pipeline timed out after {timeout_ms}ms")
            # Return empty results for all detectors on global timeout
            return [d._empty_result() for d in self.detectors]

        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Detector {self.detectors[i].name} failed: {result}")
                final_results.append(self.detectors[i]._empty_result())
            else:
                final_results.append(result)

        return final_results

    async def _run_detector(
        self, detector: BaseDetector, text: str, context: DetectionContext
    ) -> DetectionResult:
        """Run a single detector with timing."""
        start = time.perf_counter()
        result = await detector.detect(text, context)
        elapsed = (time.perf_counter() - start) * 1000
        result.processing_time_ms = elapsed
        return result
