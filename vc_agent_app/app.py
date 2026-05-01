import streamlit as st
import os
import json
import subprocess
from graph import build_vc_graph, save_feedback, load_feedback
from create_modelfile import generate_modelfile
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="VC Due Diligence Agent", page_icon="🦄", layout="wide")

# Inject Custom Glassmorphism/Modern Dark Mode CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

    /* Main Container with Animated Radial Gradient */
    .stApp {
        background: radial-gradient(circle at center, #1A1D24 0%, #0A192F 100%);
        background-size: 200% 200%;
        animation: gradientMove 15s ease infinite;
        color: #E0E6ED;
        font-family: 'Inter', sans-serif;
    }
    
    @keyframes gradientMove {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    /* Typography Gradient Headers */
    h1, h2, h3, h4, h5, h6 {
        background: linear-gradient(90deg, #00FFFF, #B200FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        text-shadow: none;
    }
    
    /* Sleek Sidebar */
    [data-testid="stSidebar"] {
        background: rgba(10, 25, 47, 0.4) !important;
        backdrop-filter: blur(15px);
        -webkit-backdrop-filter: blur(15px);
        border-right: 1px solid rgba(0, 255, 255, 0.2);
    }
    
    /* Sidebar Navigation Hover Effects */
    [data-testid="stSidebar"] div[role="button"]:hover, .stMarkdown:hover {
        background-color: rgba(0, 255, 255, 0.1);
        border-radius: 8px;
        transition: background-color 0.3s ease;
    }
    
    /* Glassmorphism Cards & Containers (st.container with border, expanders, status) */
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"] details,
    [data-testid="stStatusWidget"] {
        background: rgba(14, 17, 23, 0.5) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        border-radius: 15px !important;
        border: 1px solid rgba(0, 255, 255, 0.3) !important;
        box-shadow: 0 4px 15px 0 rgba(0, 0, 0, 0.5) !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover,
    [data-testid="stExpander"] details:hover {
        border-color: rgba(178, 0, 255, 0.6) !important;
        box-shadow: 0 6px 20px 0 rgba(178, 0, 255, 0.2) !important;
        transition: all 0.3s ease;
    }
    
    /* Pill-shaped Buttons with Glow */
    .stButton > button {
        background: rgba(26, 29, 36, 0.6);
        backdrop-filter: blur(10px);
        color: #E0E6ED;
        border: 1px solid #00FFFF;
        border-radius: 50px; /* Pill shape */
        transition: all 0.3s ease;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .stButton > button:hover {
        transform: scale(1.03);
        box-shadow: 0 0 15px rgba(0, 255, 255, 0.6);
        background: rgba(0, 255, 255, 0.1);
        color: #00FFFF;
        border-color: #00FFFF;
    }
    
    .stButton > button[data-testid="baseButton-primary"] {
        background: linear-gradient(90deg, #00FFFF, #B200FF);
        color: #0A192F;
        border: none;
        font-weight: 600;
    }
    
    .stButton > button[data-testid="baseButton-primary"]:hover {
        transform: scale(1.03);
        box-shadow: 0 0 20px rgba(178, 0, 255, 0.6);
        color: #FFFFFF;
        background: linear-gradient(90deg, #00FFFF, #B200FF);
    }
    
    /* Input Fields (Translucent with Neon Cyan focus) */
    .stTextInput > div > div > input, .stTextArea > div > div > textarea {
        background-color: rgba(10, 25, 47, 0.5);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        color: #00FFFF;
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus, .stTextArea > div > div > textarea:focus {
        border-color: #00FFFF;
        box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
    }
    
    /* Metrics Gradient Styling */
    [data-testid="stMetricValue"] {
        background: linear-gradient(90deg, #00FFFF, #B200FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: bold;
    }
    
    /* Alerts and Status Infos */
    .stAlert {
        background-color: rgba(14, 17, 23, 0.6);
        backdrop-filter: blur(10px);
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }

    .stSuccess { border-left: 4px solid #00FFFF; }
    .stError { border-left: 4px solid #FF0055; }
    .stWarning { border-left: 4px solid #FFAA00; }
    .stInfo { border-left: 4px solid #B200FF; }
    
    hr {
        border-color: rgba(255, 255, 255, 0.1);
    }
</style>
""", unsafe_allow_html=True)

st.title("📟 VC Due Diligence Terminal")
st.markdown("_SYSTEM ON... Initializing multi-agent early-signal detection protocols._")

MOCK_DATASETS = {
    "Acme AI (Legal Tech)": {
        "company_name": "Acme AI",
        "demo_video_desc": "A new AI tool for automating legal research through agentic workflows, built by a team of lawyers and NLP scientists.",
        "github_url": "https://github.com/acme/legal-ai",
        "linkedin_url": "https://linkedin.com/in/founder"
    },
    "HealthSync (MedTech)": {
        "company_name": "HealthSync",
        "demo_video_desc": "A platform that securely unifies patient electronic health records (EHR) using blockchain, aiming to reduce administrative overhead for doctors by 40%.",
        "github_url": "https://github.com/healthsync/core",
        "linkedin_url": "https://linkedin.com/in/dr-smith"
    },
    "EcoRobotics (AgriTech)": {
        "company_name": "EcoRobotics",
        "demo_video_desc": "Autonomous swarm robots for precision agriculture, using computer vision to apply micro-doses of fertilizer only where needed.",
        "github_url": "https://github.com/ecorobo/swarm-control",
        "linkedin_url": "https://linkedin.com/in/jane-doe-agritech"
    },
    "FinFlow (DeFi)": {
        "company_name": "FinFlow",
        "demo_video_desc": "A decentralized protocol for cross-border B2B payments that settles in USDC, reducing forex fees to near zero.",
        "github_url": "https://github.com/finflow-labs/protocol",
        "linkedin_url": "https://linkedin.com/in/crypto-founder"
    },
    "CipherShield (Cybersecurity)": {
        "company_name": "CipherShield",
        "demo_video_desc": "An AI-powered threat detection engine that monitors network traffic in real-time using custom-trained transformers to detect zero-day exploits before they propagate.",
        "github_url": "https://github.com/ciphershield/sentinel",
        "linkedin_url": "https://linkedin.com/in/sec-engineer"
    },
    "LearnLoop (EdTech)": {
        "company_name": "LearnLoop",
        "demo_video_desc": "An adaptive learning platform that personalizes K-12 math curricula using reinforcement learning, tracking student attention via webcam heatmaps.",
        "github_url": "https://github.com/learnloop/adaptive-engine",
        "linkedin_url": "https://linkedin.com/in/edu-founder"
    },
    "CarbonLens (Climate Tech)": {
        "company_name": "CarbonLens",
        "demo_video_desc": "Satellite imagery analysis platform that quantifies corporate carbon emissions using hyperspectral imaging and ML, providing verifiable ESG reporting for Fortune 500 companies.",
        "github_url": "https://github.com/carbonlens/emissions-api",
        "linkedin_url": "https://linkedin.com/in/climate-scientist"
    },
    "DockOps (DevOps SaaS)": {
        "company_name": "DockOps",
        "demo_video_desc": "A no-code Kubernetes management dashboard that auto-optimizes cloud spend by right-sizing containers and predicting traffic spikes with time-series forecasting.",
        "github_url": "https://github.com/dockops/k8s-autopilot",
        "linkedin_url": "https://linkedin.com/in/devops-guru"
    },
    "NeuralDrive (Autonomous Vehicles)": {
        "company_name": "NeuralDrive",
        "demo_video_desc": "A lidar-free autonomous driving stack using multi-camera vision transformers, targeting Level 4 autonomy for last-mile delivery vehicles in urban environments.",
        "github_url": "https://github.com/neuraldrive/vision-stack",
        "linkedin_url": "https://linkedin.com/in/self-driving-founder"
    },
    "Custom (Manual Input)": {
        "company_name": "",
        "demo_video_desc": "",
        "github_url": "",
        "linkedin_url": ""
    }
}

with st.sidebar:
    st.header("Startup Inputs")
    
    dataset_choice = st.selectbox(
        "Select a Mock Dataset",
        list(MOCK_DATASETS.keys())
    )
    
    mock_data = MOCK_DATASETS[dataset_choice]
    
    company_name = st.text_input("Startup Name", mock_data["company_name"])
    demo_video_desc = st.text_area("Demo Video / Vision Description", mock_data["demo_video_desc"])
    github_url = st.text_input("GitHub Repo URL", mock_data["github_url"])
    linkedin_url = st.text_input("Founder LinkedIn URL", mock_data["linkedin_url"])
    
    st.markdown("---")
    st.info("🔌 **Architecture:**\n- FMF Scoring: Deterministic + Learned adjustments\n- Narratives & Reports: **vc-analyst** (fine-tuned)\n- Mock Data: Hardcoded tiered profiles\n- Learning: Human-in-the-loop feedback")
    
    # --- Show Learning Stats ---
    feedback_data = load_feedback()
    if feedback_data:
        st.markdown("---")
        st.subheader("📊 Learning Stats")
        st.metric("Feedback Entries", len(feedback_data))
        avg_delta = sum(f['delta'] for f in feedback_data) / len(feedback_data)
        if avg_delta > 0:
            st.metric("Avg Correction", f"{avg_delta:+.1f}", "System too harsh")
        elif avg_delta < 0:
            st.metric("Avg Correction", f"{avg_delta:+.1f}", "System too generous", delta_color="inverse")
        else:
            st.metric("Avg Correction", "0", "Well calibrated", delta_color="off")
        
        with st.expander("View Feedback History"):
            for i, fb in enumerate(reversed(feedback_data[-10:])):
                delta_color = "🟢" if abs(fb['delta']) <= 10 else "🟡" if abs(fb['delta']) <= 20 else "🔴"
                st.markdown(f"{delta_color} **{fb['company_name']}**: System={fb['system_score']}, You={fb['user_score']} ({fb['delta']:+d})")
    
    st.markdown("---")
    
    # --- Retrain Model Button ---
    st.subheader("🔧 Model Fine-Tuning")
    st.caption("Regenerate the vc-analyst model with latest feedback baked in.")
    if st.button("Retrain vc-analyst", key="retrain_btn", use_container_width=True):
        with st.spinner("Regenerating Modelfile & rebuilding model..."):
            try:
                generate_modelfile()
                result = subprocess.run(
                    ["ollama", "create", "vc-analyst", "-f", "Modelfile"],
                    capture_output=True, text=True, cwd=os.path.dirname(__file__) or "."
                )
                if result.returncode == 0:
                    st.success("✅ vc-analyst model retrained with latest feedback!")
                else:
                    st.error(f"Ollama error: {result.stderr}")
            except Exception as e:
                st.error(f"Failed: {str(e)}")
    
    st.markdown("---")
    run_button = st.button("Run Due Diligence", type="primary", use_container_width=True)

if run_button:
    st.markdown("### 🧠 Multi-Agent Analysis Execution")
    
    graph = build_vc_graph()
    initial_state = {
        "company_name": company_name,
        "demo_video_desc": demo_video_desc,
        "github_url": github_url,
        "linkedin_url": linkedin_url
    }
    
    # Store results in session_state as they come in
    st.session_state['results'] = {}
    st.session_state['results_company'] = company_name
    
    with st.status("Running Due Diligence...", expanded=True) as status:
        config = {"recursion_limit": 50}
        
        for event in graph.stream(initial_state, config=config):
            for node_name, node_state in event.items():
                st.write(f"✅ Completed Agent Step: **{node_name}**")
                st.session_state['results'][node_name] = dict(node_state)
        
        status.update(label="Due Diligence Complete!", state="complete", expanded=False)
    
    st.balloons()
    st.rerun()

# ============================================================
#  RENDER RESULTS FROM SESSION STATE (persists across reruns)
# ============================================================

if 'results' in st.session_state and st.session_state['results']:
    results = st.session_state['results']
    result_company = st.session_state.get('results_company', 'Unknown')
    
    st.markdown(f"### 📋 Results for **{result_company}**")
    
    # --- Data Ingestion ---
    if "Data Ingestion" in results:
        node_state = results["Data Ingestion"]
        with st.expander("Data Ingestion Results (Mocked)", expanded=False):
            st.markdown("**GitHub Analysis:**")
            st.text(node_state.get('github_analysis', 'No data'))
            st.markdown("**LinkedIn Analysis:**")
            st.text(node_state.get('founder_context', 'No data'))
    
    # --- FMF Scorer ---
    if "FMF Scorer" in results:
        node_state = results["FMF Scorer"]
        with st.container(border=True):
            st.subheader("🎯 Founder-Market Fit (FMF)")
            score = node_state.get('fmf_score', 0)
            if score >= 75:
                st.metric("FMF Score", f"{score}/100", "Strong Match")
            elif score >= 50:
                st.metric("FMF Score", f"{score}/100", "Moderate", delta_color="off")
            else:
                st.metric("FMF Score", f"{score}/100", "Mismatch", delta_color="inverse")
            
            st.info(node_state.get('fmf_reasoning', ''))
        
        # --- FEEDBACK / LEARNING UI (outside run block — survives reruns) ---
        with st.container(border=True):
            st.subheader("🧠 Teach the System")
            st.caption("Adjust the score to what you think it should be. The system will learn from your corrections over time.")
            
            # Extract breakdown from reasoning
            import re
            reasoning_text = node_state.get('fmf_reasoning', '')
            breakdown = {}
            for dim in ["Earned Insight", "Technical Depth", "Founder Track Record", "Red Flags & Moat"]:
                match = re.search(rf"{re.escape(dim)}: \*\*(\d+)/25\*\*", reasoning_text)
                if match:
                    breakdown[dim] = int(match.group(1))
                else:
                    breakdown[dim] = 12
            
            col1, col2 = st.columns([3, 1])
            with col1:
                user_score = st.slider(
                    "Your corrected FMF score",
                    min_value=0, max_value=100,
                    value=score,
                    key="feedback_slider",
                    help="Slide to what you believe the real score should be"
                )
            with col2:
                delta = user_score - score
                if delta > 0:
                    st.metric("Delta", f"{delta:+d}", "Higher")
                elif delta < 0:
                    st.metric("Delta", f"{delta:+d}", "Lower", delta_color="inverse")
                else:
                    st.metric("Delta", "0", "Agree", delta_color="off")
            
            if st.button("Submit Feedback", key="submit_feedback", type="primary", use_container_width=True):
                save_feedback(
                    company_name=result_company,
                    system_score=score,
                    user_score=user_score,
                    breakdown=breakdown
                )
                st.success(f"✅ Feedback saved! System will learn from this correction ({delta:+d}) on the next run.")
    
    # --- Moderator ---
    if "Moderator" in results:
        st.markdown("---")
        with st.container(border=True):
            st.subheader("⚖️ The Moderator Synthesis")
            st.warning(results["Moderator"].get('moderator_synthesis', ''))
    
    # --- Report ---
    if "Report Generator" in results:
        with st.container(border=True):
            st.header("📑 Final Unicorn Potential Report")
            st.markdown(results["Report Generator"].get('final_report', {}).get('full_text', ''))

