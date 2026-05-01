import hashlib

# ---------- HARDCODED MOCK GITHUB PROFILES (varying quality) ----------
GITHUB_PROFILES = [
    # TIER: STRONG (genuine technical moat)
    """GitHub Repository Analysis:
- Languages: 72% Rust, 18% Python, 10% CUDA C++. Custom low-level kernels indicate serious systems engineering.
- Commit Frequency: 847 commits over 14 months. Consistent daily activity from 4 contributors. Active CI/CD pipeline with 92% green builds.
- Code Quality: Comprehensive test suite (83% coverage). Well-structured modules with clear separation of concerns. Minimal TODO/FIXME markers.
- Boilerplate Ratio: LOW (~8%). Most code is proprietary algorithms and domain-specific logic. No major framework dependency.
- Moat Quality: STRONG. Contains custom inference engine and proprietary data pipeline. Not a wrapper — core IP is in the codebase.""",

    # TIER: MEDIOCRE (some substance, lots of gaps)
    """GitHub Repository Analysis:
- Languages: 85% Python, 10% JavaScript, 5% Shell scripts. Standard web-app stack with no low-level optimization.
- Commit Frequency: 203 commits over 9 months. Activity is sporadic — large gaps of 3-4 weeks between bursts. Only 1 active contributor.
- Code Quality: No test suite found. Several hardcoded API keys in early commits (later removed). Functions average 80+ lines with poor modularity.
- Boilerplate Ratio: HIGH (~55%). Heavy reliance on create-react-app template and Flask boilerplate. Most "AI" logic is thin wrappers around OpenAI API calls.
- Moat Quality: WEAK. The core product is essentially a prompt-engineering layer on top of GPT-4. Could be replicated in a weekend hackathon.""",

    # TIER: WEAK (red flags everywhere)
    """GitHub Repository Analysis:
- Languages: 95% Jupyter Notebooks, 5% Python scripts. No production-grade code structure.
- Commit Frequency: 47 commits over 6 months. Last commit was 11 weeks ago. Single contributor with commit messages like "fix", "update", "test".
- Code Quality: Zero test coverage. No CI/CD. Multiple dependency conflicts in requirements.txt. Code contains copy-pasted Stack Overflow snippets with original comments still intact.
- Boilerplate Ratio: VERY HIGH (~80%). Entire ML pipeline is a scikit-learn tutorial slightly modified. Web frontend is an unmodified Streamlit template.
- Moat Quality: NONE. No proprietary algorithms, no unique data assets, no custom models. A CS undergraduate could reproduce this in 2 days.""",

    # TIER: MODERATE (decent but not exceptional)
    """GitHub Repository Analysis:
- Languages: 60% TypeScript, 25% Go, 15% SQL. Modern microservices architecture.
- Commit Frequency: 312 commits over 7 months. Mostly consistent but with a 6-week gap during Q3. Two active contributors.
- Code Quality: Basic test coverage (~35%). Some well-documented modules, others completely undocumented. Uses linting but inconsistently.
- Boilerplate Ratio: MODERATE (~35%). Backend uses standard Go patterns. Frontend has custom components but relies heavily on Material UI.
- Moat Quality: MODERATE. Custom real-time data pipeline is genuinely novel. However, the ML component is off-the-shelf HuggingFace models with no fine-tuning.""",

    # TIER: CONCERNING (looks active but hollow)
    """GitHub Repository Analysis:
- Languages: 70% Python, 20% HTML/CSS, 10% YAML (mostly Docker/CI configs).
- Commit Frequency: 520 commits but investigation shows 60% are auto-generated (dependency bumps, formatting). Actual feature commits: ~200 over 12 months.
- Code Quality: 15% test coverage. Heavy use of global variables. No error handling in API routes. Memory leaks reported in open issues (unresolved for 4+ months).
- Boilerplate Ratio: HIGH (~60%). Core "AI" is a LangChain RAG tutorial with minor prompt modifications. Most commits are UI tweaks.
- Moat Quality: VERY WEAK. Product is a ChatGPT wrapper with a branded UI. Switching cost for users is near zero.""",
]

# ---------- HARDCODED MOCK LINKEDIN PROFILES (varying quality) ----------
LINKEDIN_PROFILES = [
    # TIER: STRONG founder-market fit
    """Founder Background Analysis:
- Experience: 12 years in the specific industry. Previously VP of Engineering at a direct competitor (acquired for $340M).
- Previous Roles: Built and scaled the core ML platform at DomainCorp (Series C, $2B valuation). Led a team of 40 engineers.
- Earned Insight: STRONG. Founder personally experienced the exact pain point as a practitioner for 8 years before deciding to build the solution.
- Domain Network: Deep relationships with 15+ enterprise buyers. 3 signed LOIs before writing a single line of code.
- Red Flag Check: None significant. Clean track record, no pattern of job-hopping.""",

    # TIER: MEDIOCRE (some relevant experience, gaps)
    """Founder Background Analysis:
- Experience: 5 years total. 3 years as a Product Manager at Google Cloud (unrelated division), 2 years at an early-stage startup that shut down.
- Previous Roles: Generalist PM focusing on internal tooling. No direct engineering or domain-specific experience.
- Earned Insight: MODERATE. Founder encountered the problem tangentially while at Google but has no hands-on practitioner experience. Understanding seems surface-level.
- Domain Network: Limited. Mostly connections from tech conferences, no deep enterprise relationships.
- Red Flag Check: Previous startup failed after 18 months. Pivot history suggests pattern of chasing trends rather than deep conviction.""",

    # TIER: WEAK (serious mismatch)
    """Founder Background Analysis:
- Experience: 2 years post-MBA. Previously in management consulting at McKinsey (healthcare practice) for 3 years.
- Previous Roles: Strategy consultant — zero engineering background. MBA from Wharton with concentration in Finance, not Technology.
- Earned Insight: WEAK. Founder has never worked in the target industry. Interest appears driven by market hype and VC funding trends. No technical co-founder identified.
- Domain Network: Social connections only. No enterprise buyers, no industry advisors, no technical mentors.
- Red Flag Check: MULTIPLE. LinkedIn shows 4 different "Founder" titles in 3 years across crypto, NFTs, and now AI. Classic trend-chaser profile.""",

    # TIER: MODERATE (technical but wrong domain)
    """Founder Background Analysis:
- Experience: 8 years as a Software Engineer. Strong technical background in distributed systems at Amazon AWS.
- Previous Roles: Senior SDE at AWS (DynamoDB team), then Staff Engineer at Stripe (payments infrastructure). Deep systems expertise.
- Earned Insight: MIXED. Founder is technically excellent but has ZERO domain expertise in the target vertical. Building a healthcare/legal/agri product with no industry knowledge.
- Domain Network: Strong tech network but no connections in the target industry. No domain advisors on the team.
- Red Flag Check: First-time founder. Technical skills are strong but business acumen and domain knowledge are unproven.""",

    # TIER: CONCERNING (inflated credentials)
    """Founder Background Analysis:
- Experience: 4 years. Claims "10+ years of AI experience" on LinkedIn but profile shows 2 years as Data Analyst at Accenture and 2 years as "AI Researcher" at own unfunded startup.
- Previous Roles: No peer-reviewed publications despite "researcher" title. Previous startup has no digital footprint, no customers, no press coverage.
- Earned Insight: VERY WEAK. Founder's understanding of the problem appears to come entirely from blog posts and podcasts. No first-hand practitioner experience.
- Domain Network: 2,000+ LinkedIn connections but engagement analysis shows mostly recruiter and influencer connections, not industry practitioners.
- Red Flag Check: SERIOUS. Credential inflation detected. "Advisory Board" listed includes people who show no such affiliation on their own profiles.""",
]


def _pick_profile(profiles: list, *keys: str) -> str:
    """Deterministically pick a profile based on a hash of the input keys.
    This ensures the same inputs always produce the same profile,
    but different inputs produce different profiles."""
    combined = "|".join(str(k).lower().strip() for k in keys)
    digest = hashlib.md5(combined.encode()).hexdigest()
    index = int(digest, 16) % len(profiles)
    return profiles[index]


def mock_github_analyzer(github_url: str, company_name: str, video_desc: str) -> str:
    """Mocks fetching GitHub Repo data — uses deterministic hardcoded profiles."""
    return _pick_profile(GITHUB_PROFILES, github_url, company_name)


def mock_linkedin_scraper(linkedin_url: str, company_name: str, video_desc: str) -> str:
    """Mocks scraping LinkedIn — uses deterministic hardcoded profiles."""
    return _pick_profile(LINKEDIN_PROFILES, linkedin_url, company_name)
