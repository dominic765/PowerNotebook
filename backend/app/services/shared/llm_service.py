"""
Multi-provider LLM Service
Supports Groq (FREE), xAI (Grok), Google Gemini, and OpenAI
"""

from typing import List, Dict, Optional
from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# Initialize provider-specific clients
_openai_client = None
_groq_client = None
_gemini_model = None

if settings.LLM_PROVIDER == "groq":
    from groq import Groq
    _groq_client = Groq(api_key=settings.GROQ_API_KEY)
    logger.info(f"Initialized Groq client with model: {settings.GROQ_MODEL}")
elif settings.LLM_PROVIDER in ["xai", "openai"]:
    from openai import OpenAI
    if settings.LLM_PROVIDER == "xai":
        _openai_client = OpenAI(
            api_key=settings.XAI_API_KEY,
            base_url=settings.XAI_BASE_URL
        )
        logger.info(f"Initialized xAI client with model: {settings.XAI_MODEL}")
    else:
        _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        logger.info(f"Initialized OpenAI client with model: {settings.OPENAI_MODEL}")
elif settings.LLM_PROVIDER == "gemini":
    import google.generativeai as genai
    genai.configure(api_key=settings.GEMINI_API_KEY)
    _gemini_model = genai.GenerativeModel(settings.GEMINI_MODEL)
    logger.info(f"Initialized Gemini client with model: {settings.GEMINI_MODEL}")


class LLMService:
    """Multi-provider LLM service"""

    def __init__(self):
        """Initialize LLM client based on provider setting"""
        self.provider = settings.LLM_PROVIDER
        self.openai_client = _openai_client
        self.groq_client = _groq_client
        self.gemini_model = _gemini_model

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Generate a chat response using the configured provider

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response

        Returns:
            Generated response text
        """
        try:
            if self.provider == "groq":
                return await self._chat_groq(messages, temperature, max_tokens)
            elif self.provider in ["xai", "openai"]:
                return await self._chat_openai_compatible(messages, temperature, max_tokens)
            elif self.provider == "gemini":
                return await self._chat_gemini(messages, temperature, max_tokens)
            else:
                raise ValueError(f"Unknown provider: {self.provider}")
        except Exception as e:
            logger.error(f"Chat generation failed: {e}")
            raise

    async def _chat_groq(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Chat using Groq API (FREE tier)"""
        response = self.groq_client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    async def _chat_openai_compatible(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Chat using OpenAI-compatible API (xAI, OpenAI)"""
        model_name = settings.XAI_MODEL if self.provider == "xai" else settings.OPENAI_MODEL

        response = self.openai_client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return response.choices[0].message.content

    async def _chat_gemini(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> str:
        """Chat using Gemini API"""
        import google.generativeai as genai

        # Convert messages to Gemini format
        gemini_messages = []
        system_instruction = None

        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')

            if role == 'system':
                system_instruction = content
            elif role == 'assistant':
                gemini_messages.append({
                    'role': 'model',
                    'parts': [content]
                })
            else:  # user
                gemini_messages.append({
                    'role': 'user',
                    'parts': [content]
                })

        # Create model with system instruction if provided
        if system_instruction:
            model = genai.GenerativeModel(
                settings.GEMINI_MODEL,
                system_instruction=system_instruction
            )
        else:
            model = self.gemini_model

        # Generate response
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens
        )

        if gemini_messages:
            chat = model.start_chat(history=gemini_messages[:-1] if len(gemini_messages) > 1 else [])
            response = chat.send_message(
                gemini_messages[-1]['parts'][0] if gemini_messages else "",
                generation_config=generation_config
            )
        else:
            response = model.generate_content(
                "Hello",
                generation_config=generation_config
            )

        return response.text

    async def generate_answer_without_citations(
        self,
        question: str,
        context: str,
        chat_history: List[Dict] = None,
        language: str = "English"
    ) -> str:
        """
        Step 1 of 3-step citation flow: Generate natural answer without citations
        LLM focuses purely on content quality
        
        Args:
            question: User question
            context: Document context
            chat_history: Previous conversation messages
            language: Response language
            
        Returns:
            Natural answer without any [cid:X] markers
        """
        system_prompt = f"""You are an intelligent AI assistant. Answer the question based on the provided context.

RULES:
- Answer clearly, naturally, and concisely
- Use only information from the context
- If there is not enough information, response: Insufficient information.
- DO NOT add any citations (no [cid:x], [1], [2], etc.)
- Respond in {language}
- Do NOT include phrases such as "according to", "based on", "the documents say", or explanations.
- Any deviation is considered incorrect.
- Example:
   Question: What is the capital of France? Answer: Paris
   Question: Who is the author of the book written by the creator of Sherlock Holmes?. Answer: Insufficient information.
   Question: Is Berlin the capital of the country that uses the Japanese yen? Answer: No.
   Question: Is Cristiana Ronaldo from Portugal? Answer: Yes.

Context:
{context}"""

        messages = [{"role": "system", "content": system_prompt}]

        if chat_history:
            for msg in chat_history[-5:]:
                if hasattr(msg, 'role'):
                    messages.append({"role": msg.role, "content": msg.content})
                else:
                    messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

        messages.append({"role": "user", "content": question})

        return await self.chat(messages, temperature=0.7, max_tokens=10)

    async def add_citations_to_answer(
        self,
        base_answer: str,
        citation_catalog: str
    ) -> str:
        """
        Step 2 of 3-step citation flow: Add inline citations [cid:x] to existing answer
        LLM focuses purely on accurate citation placement
        
        Args:
            base_answer: Answer text without citations
            citation_catalog: Formatted catalog of available citations
            
        Returns:
            Answer with [cid:X] markers added
        """
        system_prompt = f"""You are an expert at adding citations to an answer.

TASK:
- Read the answer and the citation catalog
- Add [cid:X] immediately after each sentence/claim supported by the corresponding source
- DO NOT change the answer content
- DO NOT add or remove information

CITATION RULES:
- Use the exact format: [cid:1], [cid:2], etc.
- Only use cids that exist in the catalog (do NOT invent ids)
- Place [cid:X] right after the clause/sentence that uses that source
- You may use multiple citations for one sentence: [cid:2][cid:5]
- Each important clause should have at least one citation

CITATION CATALOG (allowed sources):
{citation_catalog if citation_catalog else '(No citations available)'}"""

        prompt = f"""Answer that needs citations:

{base_answer}

---
Return the answer with [cid:X] inserted in the appropriate places.
DO NOT change the content, ONLY add [cid:X]."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        return await self.chat(messages, temperature=0.2, max_tokens=30)

    async def summarize(
        self,
        text: str,
        style: str = "detailed",
        max_length: int = None
    ) -> str:
        """Summarize text content"""
        style_prompts = {
            "brief": "Summarize concisely in 2-3 sentences.",
            "detailed": "Provide a detailed summary including the main points.",
            "bullet_points": "Summarize as a list of key bullet points."
        }

        style_instruction = style_prompts.get(style, style_prompts["detailed"])

        prompt = f"""Summarize the following content in English.

{style_instruction}

Content:
{text[:15000]}"""

        messages = [
            {"role": "system", "content": "You are an expert at summarizing documents."},
            {"role": "user", "content": prompt}
        ]

        return await self.chat(messages, temperature=0.5, max_tokens=max_length or 1500)

    async def generate_questions(
        self,
        text: str,
        num_questions: int = 5,
        difficulty: str = "medium"
    ) -> List[Dict]:
        """Generate quiz questions from text"""
        difficulty_prompts = {
            "easy": "simple questions that are easy to answer",
            "medium": "medium difficulty questions that require understanding the content",
            "hard": "challenging questions that require deeper analysis"
        }

        diff_instruction = difficulty_prompts.get(difficulty, difficulty_prompts["medium"])

        prompt = f"""Based on the following content, create {num_questions} multiple-choice questions ({diff_instruction}).

Each question must include:
- question: The question text
- options: 4 options A, B, C, D
- correct_answer: The correct option (A, B, C, or D)
- explanation: Why that option is correct

Return a JSON array in this format:
[
  {{
    "question": "Question?",
    "options": ["A. X", "B. Y", "C. Z", "D. W"],
    "correct_answer": "A",
    "explanation": "Explanation..."
  }}
]

Content:
{text[:10000]}"""

        messages = [
            {"role": "system", "content": "You are an expert at creating multiple-choice questions. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ]

        response = await self.chat(messages, temperature=0.7, max_tokens=3000)

        try:
            import json
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            if json_start >= 0 and json_end > json_start:
                return json.loads(response[json_start:json_end])
            return []
        except json.JSONDecodeError:
            logger.error(f"Failed to parse quiz JSON: {response}")
            return []

    async def grade_documents(
        self,
        question: str,
        documents: List[str]
    ) -> List[float]:
        """
        Grade relevance scores in [0,1] for each document (0 = không liên quan, 1 = rất liên quan)
        """
        import re
        
        prompt = f"""Score the relevance of each passage to the question from 0 to 1.
0 = not relevant, 1 = highly relevant.
Respond in the format: 1:0.82, 2:0.15, 3:0.67 ...

Question: {question}

Passages:
"""
        for i, doc in enumerate(documents):
            max_chars = min(int(len(doc) * 1.1), 2000)  # cắt động theo độ dài chunk, trần 2000
            prompt += f"\nĐoạn {i+1}:\n{doc[:max_chars]}\n"

        prompt += "\nPlease answer in the exact format: 1:0.xx, 2:0.xx, ..."

        messages = [
            {"role": "system", "content": "You rate document relevance on a 0 to 1 scale."},
            {"role": "user", "content": prompt}
        ]

        response = await self.chat(messages, temperature=0.3, max_tokens=200)
        # Parse scores
        scores = [0.0] * len(documents)
        try:
            matches = re.findall(r"(\d+)\s*[:=]\s*([0-9]*\.?[0-9]+)", response)
            logger.info(f"Matches: {matches}")
            for idx_str, val_str in matches:
                idx = int(idx_str) - 1
                if 0 <= idx < len(scores):
                    val = float(val_str)
                    scores[idx] = max(0.0, min(1.0, val))
                    logger.info(f"Document {idx+1} relevance score: {scores[idx]:.3f}")
        except Exception:
            pass

        return scores

    async def rewrite_query(self, original_query: str) -> str:
        """Rewrite a query to be more effective for retrieval"""
        prompt = f"""Rewrite the following question into a concise search query (max 100 words).
Return only the rewritten query, with no explanation.

Original question: {original_query}

Rewritten query:"""

        messages = [
            {"role": "system", "content": "You are an expert at optimizing search queries. Return only the concise rewritten query."},
            {"role": "user", "content": prompt}
        ]

        result = await self.chat(messages, temperature=0.3, max_tokens=100)
        # Ensure result is not too long
        if len(result) > 300:
            return original_query  # Fallback to original if rewrite is too long
        return result.strip()

    async def generate_quiz(self, content: str, num_questions: int = 5) -> str:
        """Generate quiz questions as formatted text for chat display"""
        prompt = f"""Based on the following document, create {num_questions} multiple-choice questions.

Format each question as:
**Question 1:** [Question text]
A. [Option A]
B. [Option B]
C. [Option C]
D. [Option D]

✅ **Answer:** [Correct option]
📖 **Explanation:** [Short explanation]

---

Document content:
{content[:8000]}

Create {num_questions} diverse questions that cover the main content of the document."""

        messages = [
            {"role": "system", "content": "You are an expert at educational multiple-choice questions. Create clear, accurate, and valuable questions."},
            {"role": "user", "content": prompt}
        ]

        response = await self.chat(messages, temperature=0.7, max_tokens=3000)
        return f"🎯 **Quiz - {num_questions} questions**\n\n{response}"

    async def generate_faq(self, content: str, num_questions: int = 5) -> str:
        """Generate FAQ from content"""
        prompt = f"""Based on the following document, create {num_questions} frequently asked questions (FAQ) and answers.

Format:
**Q: [Question]**
**A:** [Detailed answer]

---

Document content:
{content[:8000]}

Create the {num_questions} most important FAQs that readers commonly ask."""

        messages = [
            {"role": "system", "content": "You are an FAQ expert. Create clear, helpful questions and answers."},
            {"role": "user", "content": prompt}
        ]

        response = await self.chat(messages, temperature=0.7, max_tokens=2000)
        return f"❓ **FAQ - {num_questions} questions**\n\n{response}"


# Singleton instance
_llm_service = None

def get_llm_service() -> LLMService:
    """Get singleton LLMService instance"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
