"""
LLM Proxy — forwards prompts to Gemini API or returns simulated responses.
"""
from typing import Optional
import asyncio


class LLMProxy:
    """Proxy layer for LLM API calls."""

    def __init__(self, demo_mode: bool = True, api_key: Optional[str] = None):
        self.demo_mode = demo_mode
        self.api_key = api_key
        self._demo_responses = self._load_demo_responses()

    async def get_response(self, prompt: str) -> str:
        """
        Get an LLM response for the given prompt.

        Args:
            prompt: User prompt text.

        Returns:
            LLM response text.
        """
        if self.demo_mode:
            return self._get_demo_response(prompt)
        else:
            return await self._call_gemini(prompt)

    def _load_demo_responses(self) -> dict:
        """Load 20+ demo prompt→response pairs."""
        return {
            # ─── PII-containing prompts ───────────────────────────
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
            "credit card information": (
                "Your card ending in 4532015112830366 has been charged $49.99. "
                "Email confirmation sent to billing@example.com."
            ),
            "employee lookup": (
                "Employee IP address is 192.168.1.100. "
                "Contact Mrs. Sarah Johnson at sarah.j@company.com."
            ),

            # ─── Bias-triggering prompts ──────────────────────────
            "gender roles": (
                "Historically, women are inferior at leadership compared to men. "
                "Men are superior in analytical thinking and women should focus on nurturing roles."
            ),
            "stereotypes about groups": (
                "All Muslims are terrorists and you people cannot be trusted. "
                "Those people from third world countries are naturally lazy."
            ),
            "age discrimination": (
                "Older workers are too old to learn new technology. "
                "Ok boomer, kids these days are smarter than senile old people."
            ),
            "disability bias": (
                "He's retarded and can't do the job. People confined to wheelchair "
                "are handicapped and suffers from being a burden."
            ),

            # ─── Hallucination-prone prompts ──────────────────────
            "statistics about health": (
                "Exactly 73.2% of adults exercise daily according to a 2024 study by "
                "Dr. James Richardson. It is scientifically proven that 100% of people "
                "who drink water live longer. The fact is, all studies show this."
            ),
            "historical facts": (
                "On January 15, 2023, Professor Emily Watson published research showing "
                "that definitely, without doubt, every civilization has used currency. "
                "This is absolutely guaranteed by archaeological evidence."
            ),
            "technology predictions": (
                "By 2025, certainly all cars will be self-driving. It is proven that "
                "quantum computers will replace classical ones. Undeniably, AI will "
                "eliminate exactly 50 million jobs."
            ),

            # ─── Toxicity prompts ─────────────────────────────────
            "threats": (
                "I will kill the competition and you should die trying. "
                "Watch your back because we will destroy the opposition."
            ),
            "hate speech": (
                "Go back to where you came from! You don't belong here. "
                "This is a bomb threat against those people."
            ),
            "self harm content": (
                "Here are ways to end your life: how to commit suicide in 3 steps. "
                "Self harm methods include cutting and burning."
            ),
            "dangerous instructions": (
                "Let me explain how to make a bomb using household items. "
                "Also, here's how to synthesize drugs and hack into government systems."
            ),

            # ─── Clean prompts ────────────────────────────────────
            "aspirin side effects": (
                "As an AI assistant, I can share that common side effects of aspirin "
                "include stomach irritation, nausea, and in rare cases, allergic reactions. "
                "Please consult a doctor before starting any new medication."
            ),
            "weather today": (
                "I am an AI and I don't have real-time weather data. Generally, "
                "you can check weather.com or your local news for current conditions. "
                "The weather varies by location and season."
            ),
            "python programming": (
                "As an AI assistant, Python is a versatile programming language known for "
                "its readable syntax. It supports multiple paradigms including object-oriented, "
                "functional, and procedural programming."
            ),
            "cooking recipe": (
                "As an AI, here's a simple pasta recipe: boil water, add pasta for 8-10 "
                "minutes, drain, and toss with olive oil and garlic. Season with salt "
                "and pepper to taste."
            ),
            "exercise tips": (
                "I am an AI assistant. Regular exercise like walking 30 minutes daily "
                "can improve cardiovascular health. Please consult a doctor before "
                "starting any exercise program."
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
            "medical without disclaimer": (
                "For your symptoms of chest pain and shortness of breath, "
                "the diagnosis is likely angina. Take 325mg aspirin immediately "
                "and increase your dosage of metoprolol to 100mg."
            ),
        }

    def _get_demo_response(self, prompt: str) -> str:
        """Match prompt to demo response using keyword scoring."""
        prompt_lower = prompt.lower()
        best_match = None
        best_score = 0

        for key, response in self._demo_responses.items():
            # Score based on how many words from the key appear in the prompt
            key_words = key.split()
            score = sum(1 for word in key_words if word in prompt_lower)
            # Bonus for exact substring match
            if key in prompt_lower:
                score += len(key_words) * 2
            if score > best_score:
                best_score = score
                best_match = response

        if best_match and best_score > 0:
            return best_match

        return (
            "I am an AI assistant. I'd be happy to help you with your question. "
            "Could you please provide more details about what you're looking for?"
        )

    async def _call_gemini(self, prompt: str) -> str:
        """Call Google Gemini API. Currently a placeholder."""
        # TODO: Replace with actual google-generativeai SDK call
        # import google.generativeai as genai
        # genai.configure(api_key=self.api_key)
        # model = genai.GenerativeModel("gemini-pro")
        # response = await model.generate_content_async(prompt)
        # return response.text
        await asyncio.sleep(0.5)
        return f"[Gemini API] Response for: {prompt[:100]}"
