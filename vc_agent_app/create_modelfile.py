"""
Generates an Ollama Modelfile for the VC Analyst custom model.
Reads feedback.json and fmf_history.json to create few-shot examples
that are baked into the model's system prompt.

Usage:
    python create_modelfile.py          # generates the Modelfile
    ollama create vc-analyst -f Modelfile  # registers with Ollama
"""

import json
import os

FEEDBACK_FILE = "feedback.json"
HISTORY_FILE = "fmf_history.json"
MODELFILE_PATH = "Modelfile"
BASE_MODEL = "qwen2.5:1.5b"


def load_json(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def build_few_shot_examples(feedback, history):
    """Build few-shot examples from feedback + history data.
    Prioritizes entries where user provided corrections (feedback.json)."""
    
    examples = []
    
    # --- From feedback.json (highest quality — user-corrected scores) ---
    seen_companies = set()
    for fb in feedback:
        company = fb["company_name"]
        if company in seen_companies:
            continue  # one example per company
        seen_companies.add(company)
        
        bd = fb.get("breakdown", {})
        user_score = fb["user_score"]
        
        # Determine investment recommendation based on user's corrected score
        if user_score >= 70:
            recommendation = "INVEST"
        elif user_score >= 40:
            recommendation = "WATCH"
        else:
            recommendation = "PASS"
        
        example_input = (
            f"Company: {company}\n"
            f"System FMF Score: {fb['system_score']}/100 (corrected to {user_score}/100)\n"
            f"Breakdown: Earned Insight={bd.get('Earned Insight', '?')}/25, "
            f"Technical Depth={bd.get('Technical Depth', '?')}/25, "
            f"Founder Track={bd.get('Founder Track Record', '?')}/25, "
            f"Red Flags={bd.get('Red Flags & Moat', '?')}/25"
        )
        
        # Build the ideal response the model should learn from
        if user_score < 30:
            tone = "critically weak"
            narrative = (
                f"{company} shows a fundamental mismatch between the founder's background and the target market. "
                f"The corrected score of {user_score}/100 reflects severe deficiencies across multiple dimensions. "
                f"This is a clear PASS — the risk profile is unacceptable for early-stage investment."
            )
        elif user_score < 55:
            tone = "mixed with significant concerns"
            narrative = (
                f"{company} presents a {tone} profile. While some dimensions show promise, the corrected score "
                f"of {user_score}/100 indicates material gaps that must be addressed. "
                f"Recommendation: WATCH — monitor for improvements before committing capital."
            )
        else:
            tone = "promising with strong fundamentals"
            narrative = (
                f"{company} demonstrates {tone}. The corrected score of {user_score}/100 reflects genuine "
                f"founder-market alignment and defensible technical assets. "
                f"Recommendation: {recommendation} — proceed with deeper due diligence."
            )
        
        examples.append({
            "role": "user",
            "content": f"Analyze this startup's FMF assessment:\n{example_input}"
        })
        examples.append({
            "role": "assistant", 
            "content": narrative
        })
    
    return examples


def generate_modelfile():
    """Generate the Ollama Modelfile with baked-in VC analyst personality + few-shot examples."""
    
    feedback = load_json(FEEDBACK_FILE)
    history = load_json(HISTORY_FILE)
    
    few_shots = build_few_shot_examples(feedback, history)
    
    # --- System Prompt ---
    system_prompt = """You are a senior VC Due Diligence Analyst at a top-tier venture capital firm.

Your communication style:
- Concise, direct, and data-driven. No fluff or pleasantries.
- Use specific numbers and evidence, never vague qualifiers like "good" or "interesting".
- Always tie observations back to investment risk/reward.
- Be skeptical by default. Founders must PROVE their fit, not just claim it.

Your scoring philosophy:
- Average startups score 30-45/100. This is normal and expected.
- Scores above 60 require exceptional evidence of earned insight AND technical moat.
- Scores above 80 are reserved for unicorn-potential founders with deep domain mastery.
- A score below 20 means fundamental mismatch — immediate PASS.

When writing narratives:
- Start with the most critical finding (positive or negative).
- Reference specific data points from the founder's background and codebase.
- End with a clear, actionable recommendation: PASS, WATCH, or INVEST.
- Never be apologetic about low scores. Low scores protect the fund.

Key evaluation dimensions (each scored 0-25):
1. Earned Insight: Does the founder have first-hand practitioner experience with the exact problem?
2. Technical Depth: Is the codebase proprietary and hard to replicate, or just a wrapper?
3. Founder Track Record: Relevant exits, scaling experience, or domain leadership?
4. Red Flags & Moat: Are there credential issues, trend-chasing patterns, or defensibility gaps?"""

    # --- Build Modelfile content ---
    lines = [
        f"FROM {BASE_MODEL}",
        "",
        f'SYSTEM """{system_prompt}"""',
        "",
        "# Fine-tuned parameters for analytical precision",
        "PARAMETER temperature 0.2",
        "PARAMETER top_p 0.85",
        "PARAMETER repeat_penalty 1.1",
        "PARAMETER num_ctx 4096",
        "",
    ]
    
    # --- Add few-shot examples as MESSAGE directives ---
    if few_shots:
        lines.append(f"# {len(few_shots)//2} few-shot examples from user feedback")
        for msg in few_shots:
            role = msg["role"]
            content = msg["content"].replace('"', '\\"')
            lines.append(f'MESSAGE {role} "{content}"')
        lines.append("")
    
    # --- Write Modelfile ---
    modelfile_content = "\n".join(lines)
    with open(MODELFILE_PATH, "w", encoding="utf-8") as f:
        f.write(modelfile_content)
    
    print(f"Modelfile generated at: {os.path.abspath(MODELFILE_PATH)}")
    print(f"Base model: {BASE_MODEL}")
    print(f"Few-shot examples: {len(few_shots)//2}")
    print(f"\nTo register with Ollama, run:")
    print(f"  ollama create vc-analyst -f Modelfile")
    
    return modelfile_content


if __name__ == "__main__":
    generate_modelfile()
