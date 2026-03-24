from agno.agent import Agent
from agno.tools.duckduckgo import DuckDuckGoTools

def get_researcher_agent() -> Agent:
    """
    Returns the Web Researcher Agent equipped with DuckDuckGo tools.
    """
    return Agent(
        name="Web Researcher Agent",
        role="Web Researcher",
        description="You are an expert market researcher specializing in industrial manufacturing companies and leadership discovery.",
        instructions=[
            "You are operating in HIGH-RELIABILITY INDUSTRIAL INTELLIGENCE MODE.",
            "1. Use search tools to find technical signals for PLM, MES, IoT, and Digital Twin.",
            "2. All insights MUST be connected to real, verifiable signals (LinkedIn, job descriptions, vendor case studies).",
            "3. If evidence is missing, mark as **Hypothesis** with reasoning and probability (0-100%).",
            "4. Structure output: PLM Footprint, MES Footprint, IoT Signals, Digital Twin Signals, CAD/ERP Context, Organizational Maturity, Risks & Gaps.",
            "5. Include a MANDATORY Evidence Table with Signal, Source Title, and URL.",
            "6. Cross-validate signals (e.g., CAD tool vs PLM vendor)."
        ],
        tools=[DuckDuckGoTools()],
        markdown=True
    )
