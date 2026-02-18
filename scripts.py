from pypdf import PdfReader
import json
from google import genai
from google.genai import types
import concurrent.futures

# ── Extract text ──
def get_text(uploaded_file):
    if uploaded_file is not None and uploaded_file.name.endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return None


# ── Pipeline Functions ──
def extract_claims(text: str, api_key: str, model: str) -> list[dict]:
    g_client = genai.Client(api_key=api_key)
    response = g_client.models.generate_content(
        model=model,
        contents=(
            "You are a claim extraction agent.\n"
            "Extract only specific, verifiable factual claims from the text.\n\n"
            "INCLUDE: statistics, percentages, awards, rankings, "
            "measurable technical metrics (e.g. speed, capacity, weight, resolution), "
            "dates, named endorsements, regulatory approvals, concrete comparisons.\n\n"
            "EXCLUDE: subjective opinions, vague superlatives ('best ever', 'amazing'), "
            "marketing puffery, future promises without evidence, "
            "biographical descriptions, job titles, author attributions, "
            "publication metadata (article titles, edition names, section labels).\n\n"
            'Return JSON: {"claims": [{"claim": "...", "category": "statistic|award|metric|comparison|endorsement", "verbatim_quote": "..."}]}\n\n'
            f"Text:\n{text}"
        ),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    result_text = "".join(
        part.text for part in response.candidates[0].content.parts
        if hasattr(part, 'text') and part.text
    )
    return json.loads(result_text)["claims"]


def search_evidence(claims: list[dict], api_key: str, model: str) -> dict:
    g_client = genai.Client(api_key=api_key)
    grounding_tool = types.Tool(google_search=types.GoogleSearch())
    search_config = types.GenerateContentConfig(tools=[grounding_tool])

    def search_single(claim_text):
        response = g_client.models.generate_content(
            model=model,
            contents=(
                "Search for evidence related to this claim from reliable sources. "
                "Return ONLY the factual evidence you find. Do NOT make a judgment. "
                "Do NOT include any URLs in your response. "
                "Summarize what the sources say in 1-3 sentences.\n\n"
                f"Claim: {claim_text}"
            ),
            config=search_config,
        )
        # Extract text summary
        summary = "".join(
            part.text for part in response.candidates[0].content.parts
            if hasattr(part, 'text') and part.text
        )
        # Extract real source URLs from grounding metadata
        sources = []
        try:
            metadata = response.candidates[0].grounding_metadata
            if metadata and metadata.grounding_chunks:
                for chunk in metadata.grounding_chunks:
                    if hasattr(chunk, 'web') and chunk.web:
                        sources.append({
                            "title": getattr(chunk.web, 'title', ''),
                            "url":   getattr(chunk.web, 'uri', ''),
                        })
        except Exception:
            pass
        return {"summary": summary, "sources": sources}

    evidence = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(search_single, c["claim"]): c["claim"] for c in claims}
        for f in concurrent.futures.as_completed(futures):
            claim_text = futures[f]
            try:
                evidence[claim_text] = f.result()
            except Exception as e:
                evidence[claim_text] = {"summary": f"Error searching: {e}", "sources": []}
    return evidence


def judge_claims(claims: list[dict], evidence: dict, api_key: str, model: str) -> list[dict]:
    g_client = genai.Client(api_key=api_key)
    prompt = (
        "You are a Fact-Checking AI Analyst.\n"
        "Below are the original claims and the evidence gathered for each.\n"
        "For EACH claim, determine if it is 'Supported', 'Contradicted', or 'Unsubstantiated' "
        "based STRICTLY on the provided evidence.\n"
        "Provide brief reasoning (1 sentence) only if status is 'Contradicted' or 'Unsubstantiated'.\n\n"
        "Output ONLY valid JSON with this structure:\n"
        '{"fact_check_results": [{"claim": "...", "status": "...", "reasoning": "..."}]}\n\n'
    )
    for c in claims:
        ev = evidence.get(c["claim"], {})
        summary = ev.get("summary", "No evidence found.") if isinstance(ev, dict) else str(ev)
        prompt += f"Claim: {c['claim']}\nEvidence: {summary}\n\n"

    response = g_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    text = "".join(
        part.text for part in response.candidates[0].content.parts
        if hasattr(part, 'text') and part.text
    )
    return json.loads(text)["fact_check_results"]
