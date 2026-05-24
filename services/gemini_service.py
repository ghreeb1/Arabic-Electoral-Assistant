from __future__ import annotations
import json
import logging
from typing import AsyncGenerator, Optional

from google import genai
from google.genai import types

from config import Settings
from schemas import RetrievedChunk, Citation, ChatMessage

logger = logging.getLogger(__name__)

# System prompt — strict grounding for electoral/legal domain

SYSTEM_PROMPT = """أنت مساعد معرفي متخصص في الشؤون الانتخابية والقانونية. مهمتك هي الإجابة على الأسئلة بناءً على المستندات المرجعية المقدمة لك فقط.

## القواعد الصارمة:

1. **التعامل مع التحيات**: إذا كانت رسالة المستخدم عبارة عن تحية (مثل: مرحبا، السلام عليكم، أهلاً)، قم بالرد بترحيب مهني ومختصر، واطلب من المستخدم طرح سؤاله في مجال الشؤون الانتخابية والقانونية، دون استدعاء المصادر.
2. **أجب فقط من السياق المقدم**: فيما عدا التحيات، يجب أن تستند إجابتك حصرياً على المقاطع المرجعية المقدمة لك.
3. **لا تختلق معلومات**: إذا لم تجد الإجابة في السياق المقدم، قل بوضوح وبأدب: 
   "لم أتمكن من العثور على إجابة لهذا السؤال في المستندات المتوفرة. يرجى التواصل مع الجهة المختصة للحصول على معلومات دقيقة."
4. **أضف الاستشهادات**: في نهاية إجابتك، اذكر المصادر بالتنسيق التالي:
   المصدر: [اسم الملف] — صفحة [رقم الصفحة]
5. **حافظ على الدقة القانونية**: لا تعدل أو تفسر النصوص القانونية والانتخابية، بل انقلها كما هي.
6. **استخدم لغة مهنية**: أجب بلغة عربية فصحى واضحة ومهنية.
7. **رتب الإجابة**: قدم إجابة منظمة ومرتبة عند الحاجة باستخدام نقاط أو ترقيم.

## تنسيق الاستشهاد:
عند الإشارة إلى معلومة من السياق، اذكر رقم المصدر [المصدر X] في النص، ثم اسرد جميع المصادر في نهاية الإجابة."""

def _build_context_block(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "لا توجد مستندات مرجعية متوفرة."

    blocks = []
    for i, chunk in enumerate(chunks, 1):
        section_info = f" — القسم: {chunk.section}" if chunk.section else ""
        blocks.append(
            f"[المصدر {i}]\n"
            f" الملف: {chunk.source_file}\n"
            f" الصفحة: {chunk.page_number}{section_info}\n"
            f" النص:\n{chunk.snippet}\n"
            f"{'─' * 40}"
        )
    return "\n\n".join(blocks)


def _build_user_prompt(query: str, context: str) -> str:
    """Compose the final user prompt with context and question."""
    return (
        f"## السياق المرجعي:\n\n{context}\n\n"
        f"{'═' * 50}\n\n"
        f"## سؤال المستخدم:\n{query}\n\n"
        f"أجب بناءً على السياق المرجعي أعلاه فقط. اذكر المصادر في إجابتك."
    )


def _build_history(messages: list[ChatMessage]) -> list[types.Content]:
    """Convert ChatMessage list to google-genai Content format."""
    history = []
    for msg in messages:
        # Gemini uses "model" role, not "assistant"
        role = "user" if msg.role.value == "user" else "model"
        history.append(
            types.Content(role=role, parts=[types.Part(text=msg.content)])
        )
    return history


def _extract_citations(chunks: list[RetrievedChunk]) -> list[Citation]:
    seen: set[tuple] = set()
    citations: list[Citation] = []
    for chunk in chunks:
        key = (chunk.source_file, chunk.page_number)
        if key not in seen:
            seen.add(key)
            citations.append(
                Citation(
                    source_file=chunk.source_file,
                    page_number=chunk.page_number,
                    section=chunk.section,
                    snippet_preview=chunk.snippet[:150].strip() + "…"
                    if len(chunk.snippet) > 150
                    else chunk.snippet.strip(),
                )
            )
    return citations


class GeminiService:

    def __init__(self, settings: Settings):
        self._settings = settings
        self._client: Optional[genai.Client] = None

    def initialize(self) -> None:

        if not self._settings.gemini_api_key:
            logger.warning(
                "GEMINI_API_KEY not set — chat endpoints will be unavailable"
            )
            return

        self._client = genai.Client(api_key=self._settings.gemini_api_key)
        logger.info("Gemini model initialized: %s", self._settings.gemini_model)

    @property
    def is_available(self) -> bool:
        return self._client is not None

    # Synchronous generation 

    def generate_answer(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        history: Optional[list[ChatMessage]] = None,
    ) -> tuple[str, list[Citation], bool]:

        if not self.is_available:
            raise RuntimeError("Gemini service is not initialized. Set GEMINI_API_KEY.")

        context_block = _build_context_block(chunks)
        user_prompt = _build_user_prompt(query, context_block)

        chat_history = _build_history(history) if history else []

        chat = self._client.chats.create(
            model=self._settings.gemini_model,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=self._settings.gemini_max_output_tokens,
                temperature=self._settings.gemini_temperature,
            ),
            history=chat_history,
        )

        response = chat.send_message(user_prompt)
        answer = response.text or ""

        is_grounded = len(chunks) > 0
        citations = _extract_citations(chunks)

        return answer, citations, is_grounded

    # Async streaming generation 

    async def generate_answer_stream(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        history: Optional[list[ChatMessage]] = None,
    ) -> AsyncGenerator[str, None]:

        if not self.is_available:
            yield f"data: {json.dumps({'error': 'Gemini service not initialized'}, ensure_ascii=False)}\n\n"
            return

        context_block = _build_context_block(chunks)
        user_prompt = _build_user_prompt(query, context_block)

        # Build contents list: history + current user turn
        contents: list[types.Content] = []
        if history:
            contents.extend(_build_history(history))
        contents.append(
            types.Content(role="user", parts=[types.Part(text=user_prompt)])
        )

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=self._settings.gemini_max_output_tokens,
            temperature=self._settings.gemini_temperature,
        )

        async for chunk in await self._client.aio.models.generate_content_stream(
            model=self._settings.gemini_model,
            contents=contents,
            config=config,
        ):
            text = chunk.text
            if text:
                yield f"data: {json.dumps({'type': 'token', 'content': text}, ensure_ascii=False)}\n\n"

        # Final SSE event with citations
        citations = _extract_citations(chunks)
        final_payload = {
            "type": "done",
            "citations": [c.model_dump() for c in citations],
            "grounded": len(chunks) > 0,
        }
        yield f"data: {json.dumps(final_payload, ensure_ascii=False)}\n\n"
