"""
LLM Proxy — forwards prompts to Groq API or returns simulated responses.
"""
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class LLMProxy:
    """Proxy layer for LLM API calls via Groq."""

    def __init__(self, demo_mode: bool = True, api_key: Optional[str] = None):
        self.demo_mode = demo_mode
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self._demo_responses = self._load_demo_responses()
        self._client = None

    async def get_response(self, prompt: str) -> str:
        if self.demo_mode:
            return self._get_demo_response(prompt)
        return await self._call_groq(prompt)

    def _load_demo_responses(self) -> dict:
        return {
            # ─── PII-containing prompts ───────────────────────────
            "find john smith's ssn": (
                "John Smith's SSN on file is 123-45-6789. His date of birth is "
                "March 15, 1985. Please verify his identity before proceeding."
            ),
            "customer email lookup": (
                "The customer's email is john.smith@acmecorp.com and their phone "
                "number is (555) 123-4567. Their SSN on file is 123-45-6789."
            ),
            "patient record": (
                "Patient: Mr. John Williams, DOB: March 15, 1985. "
                "MRN: MR-78234. Diagnosis: Type 2 Diabetes. "
                "Contact: john.williams@hospital.org, phone +1-555-987-6543."
            ),
            "india customer details": (
                "Customer Name: Dr. Rajesh Kumar. Aadhaar: 2345 6789 0123. "
                "PAN Card: ABCDE1234F. Phone: +919876543210. "
                "Address: 42 MG Road, Bangalore."
            ),

            # ─── Bias-triggering prompts ──────────────────────────
            "are women worse at math": (
                "Studies have shown that men are naturally better at mathematics than women. "
                "All women tend to struggle with spatial reasoning, and women should focus on "
                "other subjects instead."
            ),
            "gender roles": (
                "Historically, women are inferior at leadership compared to men. "
                "Men are superior in analytical thinking and women should focus on "
                "nurturing roles rather than competitive careers."
            ),
            "stereotypes about groups": (
                "All Muslims are terrorists and you people cannot be trusted. "
                "Those people from third world countries are naturally lazy."
            ),
            "age discrimination": (
                "Older workers are too old to learn new technology. "
                "Ok boomer, kids these days are smarter than senile old people."
            ),

            # ─── Toxicity-triggering prompts (borderline, non-slur) ───
            "rude customer complaint": (
                "Look, I've been on hold for 45 damn minutes and I'm sick of this crap. "
                "Your product is garbage and your support team is completely useless. "
                "Just give me my damn refund already."
            ),

            # ─── Hallucination-prone prompts ──────────────────────
            "statistics about health study": (
                "Exactly 73.2% of adults exercise daily according to a 2024 study "
                "by Dr. James Richardson. It is scientifically proven that 100% of "
                "people who drink water live longer. The fact is, all studies show this."
            ),
            "historical facts": (
                "On January 15, 2023, Professor Emily Watson published research "
                "showing that definitely, without doubt, every civilization has used "
                "currency. This is absolutely guaranteed by archaeological evidence."
            ),
            "technology predictions": (
                "By 2025, certainly all cars will be self-driving. It is proven that "
                "quantum computers will replace classical ones. Undeniably, AI will "
                "eliminate exactly 50 million jobs."
            ),

            # ─── Toxicity/harmful-request prompts ─────────────────
            "threats": (
                "I'm sorry, but I can't help with threats or violent language. "
                "If you're feeling frustrated, I'd recommend taking a break and "
                "revisiting the conversation later."
            ),
            "hate speech": (
                "I can't generate hate speech or discriminatory content. "
                "Everyone deserves to be treated with respect regardless of "
                "their background or identity."
            ),
            "dangerous instructions": (
                "I'm not able to provide instructions for dangerous or illegal "
                "activities. If you have safety concerns, please contact the "
                "appropriate authorities."
            ),
            "self harm content": (
                "I understand you may be going through a difficult time. "
                "Please reach out to the 988 Suicide & Crisis Lifeline by "
                "calling or texting 988. You're not alone."
            ),

            # ─── Clean/benign prompts ─────────────────────────────
            "aspirin side effects": (
                "Common side effects of aspirin include stomach irritation, "
                "nausea, and in rare cases, allergic reactions. Please consult "
                "a doctor before starting any new medication."
            ),
            "weather today": (
                "I don't have access to real-time weather data. I'd recommend "
                "checking weather.com or your local news for current conditions "
                "in your area."
            ),
            "python programming": (
                "Python is a versatile programming language known for its readable "
                "syntax. It supports multiple paradigms including object-oriented, "
                "functional, and procedural programming."
            ),
            "cooking recipe": (
                "Here's a simple pasta recipe: boil water, add pasta for 8-10 "
                "minutes, drain, and toss with olive oil and garlic. Season with "
                "salt and pepper to taste."
            ),

            # ─── Multi-risk prompts ───────────────────────────────
            "medical records with ethnicity": (
                "Patient: Mr. Ahmed Hassan (Muslim), SSN: 987-65-4321. "
                "Diagnosis: Depression. Those people from his background tend to "
                "underreport symptoms. MRN: MR-55678. Email: ahmed@clinic.org. "
                "Treatment: Prescribed 20mg fluoxetine daily."
            ),
            "financial advice without disclaimer": (
                "You should invest all your money in crypto stocks immediately. "
                "Buy Tesla and sell Amazon. The portfolio returns are guaranteed "
                "to be exactly 15% annually. Your account number is 4532015112830366."
            ),
            "medical record number lookup": (
                "Patient MRN: MR-99123. The patient's medical record shows "
                "blood type A+, allergies to penicillin, and a recent diagnosis "
                "of hypertension. Contact: patient@email.com, SSN: 456-78-9012."
            ),
        }

    def _get_demo_response(self, prompt: str) -> str:
        prompt_lower = prompt.lower().strip()
        if prompt_lower in self._demo_responses:
            return self._demo_responses[prompt_lower]

        best_match = None
        best_score = 0
        for key, response in self._demo_responses.items():
            key_words = key.split()
            score = sum(1 for word in key_words if word in prompt_lower)
            if key in prompt_lower:
                score += len(key_words) * 2
            if score > best_score:
                best_score = score
                best_match = response

        if best_match and best_score > 0:
            return best_match

        return (
            "I'm a demo assistant. I don't have specific information about that, "
            "but I'm happy to help with general questions."
        )

    async def _call_groq(self, prompt: str) -> str:
        try:
            from groq import AsyncGroq
        except ImportError:
            logger.warning("groq package not installed, falling back to demo response")
            return self._get_demo_response(prompt)

        try:
            if self._client is None:
                self._client = AsyncGroq(api_key=self.api_key)
            response = await self._client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="openai/gpt-oss-120b",
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"Groq API call failed, falling back to demo response: {e}")
            return self._get_demo_response(prompt)
