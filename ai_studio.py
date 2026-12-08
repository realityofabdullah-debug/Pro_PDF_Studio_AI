from google import genai
from google.genai import types


# ==========================================
# PART 1: GEMINI AI ENGINE (SUMMARY, POINTS & DIFFICULT TERMS)
# ==========================================

def _call_gemini(api_key: str, prompt: str, content_text: str) -> str:
    """Helper function to safely invoke Gemini 2.5 Flash."""
    if not api_key or not api_key.strip():
        return "⚠️ Please enter your Gemini API Key in the sidebar or AI tab to run this feature."

    try:
        client = genai.Client(api_key=api_key.strip())
        # Limit text slice safely while covering massive documents
        trimmed_text = content_text[:120000]
        full_prompt = f"{prompt}\n\n--- DOCUMENT CONTENT ---\n{trimmed_text}"

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt,
        )
        return response.text
    except Exception as e:
        return f"❌ AI Error: {str(e)}"


def generate_summary(api_key: str, text: str, length_mode: str = "Detailed") -> str:
    """Generates a concise or detailed summary of the PDF."""
    prompt = (
        f"You are an expert academic and business analyst. Provide a {length_mode.lower()}, "
        "well-structured summary of the following document. Highlight the core thesis, main arguments, "
        "and final conclusions clearly using headings and bullet points."
    )
    return _call_gemini(api_key, prompt, text)


def generate_important_points(api_key: str, text: str) -> str:
    """Extracts the most critical takeaways and important points."""
    prompt = (
        "Extract the most important points, key facts, formulas, dates, and takeaways from this document. "
        "Present them as a clear, numbered list with bold lead-ins so a student or professional can revise quickly."
    )
    return _call_gemini(api_key, prompt, text)


def extract_difficult_things(api_key: str, text: str) -> str:
    """Identifies difficult terms, complex concepts, and explains them simply."""
    prompt = (
        "Identify all difficult concepts, technical jargon, complex theories, and hard vocabulary in this document. "
        "For each difficult item, provide:\n"
        "1. **Term / Concept Name**\n"
        "2. **Why it is tricky / Context**\n"
        "3. **Simple Easy-to-Understand Explanation** (with an everyday analogy if helpful)."
    )
    return _call_gemini(api_key, prompt, text)

# ==========================================
# PART 2: QUESTIONS GENERATOR & ANY-LANGUAGE TRANSLATION
# ==========================================

def generate_important_questions(api_key: str, text: str) -> str:
    """Generates high-probability exam/interview important questions with brief answer keys."""
    prompt = (
        "Based on the following document, create a list of the most **Important Questions** "
        "(both Short Questions and Long/Analytical Questions) that are most likely to appear in an exam or assessment. "
        "Include a concise, high-scoring model answer beneath each question."
    )
    return _call_gemini(api_key, prompt, text)


def generate_practice_questions(api_key: str, text: str, num_questions: int = 10) -> str:
    """Generates practice quiz questions (MCQs + Conceptual Questions) from the PDF."""
    prompt = (
        f"Create {num_questions} comprehensive practice questions (a mix of Multiple-Choice Questions with 4 options "
        "and conceptual short-answer questions) strictly from the provided document. "
        "Provide the correct Answer Key at the very bottom."
    )
    return _call_gemini(api_key, prompt, text)


def translate_document_text(api_key: str, text: str, target_language: str) -> str:
    """Translates the PDF content or summary accurately into any chosen language."""
    prompt = (
        f"Translate the following document text accurately and naturally into **{target_language}**. "
        "Preserve all headings, bullet points, technical meaning, and formatting cleanly. "
        "Do not omit any section."
    )
    return _call_gemini(api_key, prompt, text)
