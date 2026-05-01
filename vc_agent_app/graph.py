import os
import re
import json
from datetime import datetime
from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from tools import mock_github_analyzer, mock_linkedin_scraper

HISTORY_FILE = "fmf_history.json"
FEEDBACK_FILE = "feedback.json"

def load_fmf_history(limit=5):
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r") as f:
            history = json.load(f)
            return history[-limit:]
    except json.JSONDecodeError:
        return []

def save_fmf_history(company_name, score, reasoning):
    history = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                history = json.load(f)
        except json.JSONDecodeError:
            history = []
    history.append({
        "company_name": company_name,
        "score": score,
        "reasoning": reasoning[:200] + "..." if len(reasoning) > 200 else reasoning
    })
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=4)


# ============================================================
#  FEEDBACK / LEARNING SYSTEM
# ============================================================

def load_feedback():
    """Load all past user feedback entries."""
    if not os.path.exists(FEEDBACK_FILE):
        return []
    try:
        with open(FEEDBACK_FILE, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_feedback(company_name: str, system_score: int, user_score: int, breakdown: dict):
    """Save a single user feedback correction."""
    feedback_list = load_feedback()
    feedback_list.append({
        "company_name": company_name,
        "system_score": system_score,
        "user_score": user_score,
        "delta": user_score - system_score,
        "breakdown": breakdown,
        "timestamp": datetime.now().isoformat()
    })
    with open(FEEDBACK_FILE, "w") as f:
        json.dump(feedback_list, f, indent=4)

def compute_learned_adjustments() -> dict:
    """Analyze accumulated feedback to compute per-dimension adjustments.
    
    Logic:
    - If users consistently say score should be HIGHER → system is too harsh
      → positive offsets are applied to dimensions that scored low.
    - If users consistently say score should be LOWER → system is too generous
      → negative offsets are applied to dimensions that scored high.
    - Learning rate is 0.3 (we correct 30% of the average error per dimension).
    - Minimum 2 feedback entries required before learning kicks in.
    """
    feedback = load_feedback()
    if len(feedback) < 2:
        return {"Earned Insight": 0, "Technical Depth": 0,
                "Founder Track Record": 0, "Red Flags & Moat": 0}
    
    LEARNING_RATE = 0.3
    dimension_names = ["Earned Insight", "Technical Depth",
                       "Founder Track Record", "Red Flags & Moat"]
    
    adjustments = {}
    for dim in dimension_names:
        # For each feedback entry, figure out how much of the total error
        # can be attributed to this dimension (proportional to its share)
        dim_adjustments = []
        for fb in feedback:
            delta = fb["delta"]  # user_score - system_score
            bd = fb.get("breakdown", {})
            dim_val = bd.get(dim, 12)
            total = sum(bd.get(d, 12) for d in dimension_names)
            
            if total == 0:
                # All dimensions were 0 — distribute delta equally
                dim_share = delta / 4
            else:
                # Attribute more of the correction to dimensions that
                # contributed more to the total (proportional blame)
                dim_share = delta * (dim_val / total) if delta > 0 else \
                            delta * ((25 - dim_val) / (100 - total)) if total < 100 else \
                            delta / 4
            dim_adjustments.append(dim_share)
        
        avg_adjustment = sum(dim_adjustments) / len(dim_adjustments)
        adjustments[dim] = int(avg_adjustment * LEARNING_RATE)
    
    return adjustments

class VCState(TypedDict):
    company_name: str
    demo_video_desc: str
    github_url: str
    linkedin_url: str
    github_analysis: str
    founder_context: str
    fmf_score: int
    fmf_reasoning: str
    moderator_synthesis: str
    final_report: Dict[str, Any]

def get_debate_llm():
    # Fine-tuned VC analyst model (system prompt + few-shots baked in)
    return ChatOllama(model="vc-analyst", temperature=0.7)

def get_logic_llm():
    # Fine-tuned VC analyst model (deterministic mode)
    return ChatOllama(model="vc-analyst", temperature=0.2)


def data_ingestion_node(state: VCState) -> VCState:
    """Fetches data from external sources (mocked dynamically)."""
    company_name = state.get("company_name", "")
    video_desc = state.get("demo_video_desc", "")
    
    github_res = mock_github_analyzer(state.get("github_url", ""), company_name, video_desc)
    linkedin_res = mock_linkedin_scraper(state.get("linkedin_url", ""), company_name, video_desc)
    return {"github_analysis": github_res, "founder_context": linkedin_res}

def _compute_fmf_score(founder_text: str, github_text: str) -> tuple[int, dict, dict]:
    """Compute FMF score using deterministic keyword analysis + learned adjustments.
    Returns (score, breakdown_dict, learned_adjustments_dict)."""
    
    combined = (founder_text + " " + github_text).lower()
    
    # --- Dimension 1: Earned Insight (0-25 points) ---
    earned = 12  # neutral baseline
    earned_signals = {
        # strong positives
        "personally experienced": 8, "8 years": 6, "12 years": 8,
        "practitioner": 5, "direct experience": 5, "exact pain point": 6,
        "signed lois": 5, "deep relationships": 4,
        # negatives
        "never worked in the target": -10, "lacks direct": -8,
        "surface-level": -5, "blog posts and podcasts": -8,
        "tangentially": -4, "no first-hand": -8, "hype": -6,
        "chasing": -6, "trend-chaser": -8,
    }
    for kw, pts in earned_signals.items():
        if kw in combined:
            earned += pts
    earned = max(0, min(25, earned))
    
    # --- Dimension 2: Technical Depth (0-25 points) ---
    tech = 12
    tech_signals = {
        # positives
        "custom inference": 8, "proprietary algorithms": 7,
        "proprietary data pipeline": 6, "rust": 4, "cuda": 5,
        "83% coverage": 5, "custom low-level": 6,
        "genuinely novel": 4, "core ip": 5,
        # negatives
        "wrapper": -7, "thin api wrapper": -9, "hackathon": -8,
        "prompt-engineering layer": -8, "off-the-shelf": -5,
        "scikit-learn tutorial": -9, "no proprietary": -7,
        "boilerplate": -5, "copy-paste": -6, "jupyter notebook": -6,
        "unmodified streamlit template": -5,
    }
    for kw, pts in tech_signals.items():
        if kw in combined:
            tech += pts
    tech = max(0, min(25, tech))
    
    # --- Dimension 3: Founder Track Record (0-25 points) ---
    track = 12
    track_signals = {
        # positives
        "vp of engineering": 6, "staff engineer": 4, "led a team": 4,
        "series c": 5, "acquired for": 6, "$2b valuation": 5,
        "senior sde": 3, "competitor": 3,
        # negatives
        "management consulting": -5, "strategy consultant": -6,
        "zero engineering": -7, "generalist pm": -5,
        "no peer-reviewed": -4, "credential inflation": -9,
        "unfunded startup": -6, "data analyst": -4,
        "post-mba": -3, "mckinsey": -3,
        "4 different \"founder\"": -7, "job-hopping": -3,
        "shut down": -4, "failed after": -4,
    }
    for kw, pts in track_signals.items():
        if kw in combined:
            track += pts
    track = max(0, min(25, track))
    
    # --- Dimension 4: Red Flags & Moat (0-25 points) ---
    flags = 15
    flag_signals = {
        # clean signals
        "none significant": 4, "clean track record": 5,
        "no pattern of job-hopping": 3,
        "consistent daily activity": 3, "active ci/cd": 3,
        # red flag signals
        "red flag": -5, "multiple": -4, "serious": -5,
        "credential inflation detected": -8, "no digital footprint": -5,
        "no customers": -5, "no press coverage": -3,
        "memory leaks": -4, "hardcoded api keys": -5,
        "no test suite": -4, "zero test coverage": -5,
        "no ci/cd": -4, "dependency conflicts": -3,
        "sporadic": -3, "11 weeks ago": -5,
        "auto-generated": -3, "switching cost": -4,
        "very high": -3, "weak": -3,
    }
    for kw, pts in flag_signals.items():
        if kw in combined:
            flags += pts
    flags = max(0, min(25, flags))
    
    # --- Apply learned adjustments from user feedback ---
    learned = compute_learned_adjustments()
    earned = max(0, min(25, earned + learned.get("Earned Insight", 0)))
    tech   = max(0, min(25, tech   + learned.get("Technical Depth", 0)))
    track  = max(0, min(25, track  + learned.get("Founder Track Record", 0)))
    flags  = max(0, min(25, flags  + learned.get("Red Flags & Moat", 0)))
    
    total = earned + tech + track + flags  # out of 100
    
    breakdown = {
        "Earned Insight": earned,
        "Technical Depth": tech,
        "Founder Track Record": track,
        "Red Flags & Moat": flags,
    }
    return total, breakdown, learned


def fmf_scorer_node(state: VCState) -> VCState:
    """Task 1: Founder-Market Fit Scorer — fully deterministic scoring,
    LLM used ONLY for the qualitative narrative."""
    
    founder_text = state.get('founder_context', '')
    github_text = state.get('github_analysis', '')
    
    # --- STEP 1: Compute score deterministically (NO LLM) ---
    score, breakdown, learned = _compute_fmf_score(founder_text, github_text)
    
    # --- STEP 2: Use LLM only for qualitative narrative ---
    llm = get_logic_llm()
    prompt = f"""You are a VC analyst. The FMF score has already been computed as {score}/100.
Write a 3-4 sentence qualitative summary explaining why this startup received this score.

Company: {state.get('company_name')}
Founder Context: {founder_text[:500]}
Technical Context: {github_text[:500]}

Score Breakdown:
{chr(10).join(f'- {k}: {v}/25' for k, v in breakdown.items())}

Write your analysis. Do NOT change the score. Just explain it."""

    try:
        llm_narrative = llm.invoke(prompt).content
    except Exception:
        llm_narrative = "(LLM narrative generation failed)"
    
    # --- STEP 3: Build full reasoning ---
    reasoning_parts = [
        "**Deterministic FMF Breakdown (each out of 25):**",
    ]
    for dim_name, dim_score in breakdown.items():
        adj = learned.get(dim_name, 0)
        adj_str = f" (learned: {adj:+d})" if adj != 0 else ""
        bar = "#" * dim_score + "." * (25 - dim_score)
        reasoning_parts.append(f"- {dim_name}: **{dim_score}/25**{adj_str} |{bar}|")
    
    # Show learning status
    feedback_count = len(load_feedback())
    if feedback_count > 0:
        reasoning_parts.append(f"")
        reasoning_parts.append(f"*Learning from {feedback_count} past feedback entries.*")
    
    reasoning_parts += [
        "",
        f"**Final FMF Score: {score}/100**",
        "",
        "**Analyst Narrative:**",
        llm_narrative,
    ]
    full_reasoning = "\n".join(reasoning_parts)
    
    save_fmf_history(state.get('company_name'), score, full_reasoning)
    
    return {"fmf_score": score, "fmf_reasoning": full_reasoning}

def moderator_agent_node(state: VCState) -> VCState:
    """Task 2: The Moderator Agent"""
    llm = get_logic_llm()
    prompt = f"""
    You are 'Agent 3 (The Moderator)'. Your job is to review the startup's context and identify "Information Gaps" that need to be cleared before investment.
    
    Technical Context (GitHub):
    {state.get('github_analysis')}
    
    Professional Context (LinkedIn):
    {state.get('founder_context')}
    
    Provide an objective synthesis and explicitly list the "Information Gaps" as bullet points.
    Ensure your tone is senior, objective, and definitive.
    """
    response = llm.invoke(prompt).content
    return {"moderator_synthesis": response}

def report_generator_node(state: VCState) -> VCState:
    """Task 3: Final Unicorn Potential Report"""
    llm = get_logic_llm()
    prompt = f"""
    You are the Lead Investment Principal. Generate the Final Unicorn Potential Report.
    
    Use all context to generate the report:
    Github: {state.get('github_analysis')}
    FMF Score: {state.get('fmf_score')}
    Moderator Synthesis: {state.get('moderator_synthesis')}
    
    Provide a structured output with EXACTLY these headers (use Markdown `###`):
    
    ### Technical Moat
    (Is the code proprietary/complex or a simple wrapper? Evaluate based on Github analysis)
    
    ### The "Hidden Gem" Alpha
    (What did the human analysts miss? E.g., unique founder earned insight, low barrier to entry that can be scaled fast)
    
    ### Risk/Reward Ratio
    (Quantify the probability of a 100x return versus total capital loss based on the Technical Context and Information Gaps)
    
    ### Final Investment Recommendation
    (Must be exactly one of: [PASS / WATCH / INVEST] followed by a 1-sentence justification)
    """
    response = llm.invoke(prompt).content
    return {"final_report": {"full_text": response}}

def build_vc_graph():
    workflow = StateGraph(VCState)
    
    workflow.add_node("Data Ingestion", data_ingestion_node)
    workflow.add_node("FMF Scorer", fmf_scorer_node)
    workflow.add_node("Moderator", moderator_agent_node)
    workflow.add_node("Report Generator", report_generator_node)
    
    workflow.set_entry_point("Data Ingestion")
    
    # Linear flow to ensure Streamlit can stream them gracefully
    workflow.add_edge("Data Ingestion", "FMF Scorer")
    workflow.add_edge("FMF Scorer", "Moderator")
    workflow.add_edge("Moderator", "Report Generator")
    workflow.add_edge("Report Generator", END)
    
    return workflow.compile()
