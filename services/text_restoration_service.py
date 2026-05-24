from __future__ import annotations
import logging
import re
from typing import Optional

from groq import Groq

logger = logging.getLogger(__name__)

# Model fallback chain: attempts each model in order until one succeeds

FALLBACK_MODELS = ["llama-3.3-70b-versatile", "qwen/qwen3-32b", "meta-llama/llama-4-scout-17b-16e-instruct"]

# System prompt for professional text restoration
SYSTEM_PROMPT = """You are a professional proofreader and an expert in restoring damaged government and electoral documents. Your task is to rephrase and correct the following distorted text to make it readable, eloquent, and formally phrased. Keep all numbers, dates, and legal articles exactly as they are. Remove any broken symbols or random English letters from the Arabic text. Do not add any of your own conclusions or external information. Output only the corrected text."""


class TextRestorationService:
    
    def __init__(self, api_key: str):

        self.client = Groq(api_key=api_key)
        self.models = FALLBACK_MODELS.copy()
        logger.info("TextRestorationService initialized with %d fallback models", len(self.models))
    
    def restore_text(self, distorted_text: str) -> Optional[str]:
        
        # Input validation
        if not distorted_text or not distorted_text.strip():
            raise ValueError("Input text cannot be empty")
        
        if len(distorted_text.strip()) < 5:
            raise ValueError("Input text is too short to restore (minimum 5 characters)")
        
        logger.info("Starting text restoration for %d character input", len(distorted_text))
        
        # Attempt restoration with each fallback model
        for attempt, model_name in enumerate(self.models, 1):
            try:
                logger.debug(
                    "Attempting text restoration (attempt %d/%d) with model: %s",
                    attempt,
                    len(self.models),
                    model_name,
                )
                
                # Call Groq API with strict settings (using chat.completions endpoint)
                message = self.client.chat.completions.create(
                    model=model_name,
                    temperature=0.1,  # Strict: prevents hallucinations and creative changes
                    max_tokens=2048,
                    messages=[
                        {
                            "role": "system",
                            "content": SYSTEM_PROMPT,
                        },
                        {
                            "role": "user",
                            "content": distorted_text,
                        }
                    ],
                )
                
                # Extract text from response and strip any <think>...</think> reasoning blocks
                raw_content = message.choices[0].message.content
                restored_text = re.sub(r'<think>.*?</think>', '', raw_content, flags=re.DOTALL).strip()
                
                logger.info(
                    "Text restoration successful with model %s (attempt %d/%d)",
                    model_name,
                    attempt,
                    len(self.models),
                )
                
                return restored_text, model_name
                
            except Exception as e:
                error_msg = str(e)
                logger.warning(
                    "Model %s failed (attempt %d/%d)\n"
                    "  Error Type: %s\n"
                    "  Error Message: %s",
                    model_name,
                    attempt,
                    len(self.models),
                    type(e).__name__,
                    error_msg,
                )
                
                # Continue to next model in fallback chain
                if attempt < len(self.models):
                    logger.debug("Trying next fallback model: %s", self.models[attempt] if attempt < len(self.models) else "NONE")
                    continue
                else:
                    logger.error(
                        "All %d models exhausted. Text restoration failed completely.",
                        len(self.models),
                    )
                    return None, None
        
        return None, None
