# B2B AI Agent Strategy Generator - Project Report

## Project Overview
This tool is a multi-agent AI system designed to automate sales intelligence and strategy generation for B2B industrial manufacturers. It leverages Large Language Models (LLMs) and web-search capabilities to research companies, evaluate sales opportunities, and formulate tailored AI transformation strategies with personalized outreach emails.

## Multi-Agent Architecture
The system employs a collaborative pipeline of four specialized agents:

1.  **Contact Discovery Agent** (Step 1): Uses advanced LinkedIn search dorks built on a hybrid search engine (Direct DDG HTML Scraper + Bing Fallback) to identify key decision-makers (CEO, CTO, CIO, R&D Lead) at the beginning of the pipeline. It features **Automatic URL Decoding** to ensure that all discovered LinkedIn profiles are provided as direct, valid links, avoiding 404/redirect errors. It updates the `Target_Contact` field in the local `companies.db` for permanent retention.
2.  **Researcher Agent (PLM Intelligence Mode)**: Performs deep, technical intelligence gathering for PLM (Teamcenter/Windchill/Aras), CAD (NX/CATIA), and ERP/MES footprints. It follows **Hard Evidence-Only** principles, extracting signals from LinkedIn profiles, technical job descriptions, and vendor case studies. It avoids generic "innovation" narratives to provide expert-level manufacturing architecture insights.
3.  **Scorer Agent**: Evaluates the company's "Buy Readiness" based on technical signals (e.g., legacy CAD footprint vs. modern SaaS potential) rather than marketing stories.
4.  **Strategist Agent**: Formulates a **PLM-First** 3-point action plan, prioritizing EBOM-MBOM alignment, variant management, and system integration.
5.  **Email Generator Agent**: Drafts highly personalized outreach emails from Capgemini experts. It automatically uses names and technical findings discovered during Step 1 and 2 to maximize conversion.

## Key Features
- **PLM/CAD Fingerprinting**: Intelligent identification of technical software stacks (CAD -> PLM -> ERP workflows).
- **Evidence-Based Intelligence**: Mandatory "Evidence Table" in reports linking findings to verified URLs.
- **BOM Governance Analysis**: Deep dives into EBOM/MBOM maturity and configuration management.
- **DuckDB Integration**: Uses a local `companies.db` for fast target retrieval and persistent contact storage.
- **Hybrid Search Engine**: Custom-built scrapers for **html.duckduckgo.com** and **Bing**, optimized for reliability within restricted corporate networks.
- **Smart URL Recovery**: Automated decoding and cleaning of search engine redirect links to provide direct, 100% valid URLs for profiles and news.
- **Expert Priority Mapping**: Intelligent routing of sales emails to the correct Capgemini subject matter expert based on the identified top opportunity.
- **Consolidated Reporting**: Automatically generates individual `dashboard.md` files and technical research summaries for every analyzed company.
- **Global Dashboard**: Leaderboard view of all analyzed leads sorted by opportunity score.

---

## Command Reference (Usage)

All commands should be run using the project's Python environment.

### 1. List Available Targets
See all Swiss industrial companies currently stored in the database.
```bash
.\venv\Scripts\python.exe main.py --list
```

### 2. Analyze a Single Company
Run the full multi-agent pipeline for a specific company name. This generates a report in `outputs/Company_Name/dashboard.md`.
```bash
.\venv\Scripts\python.exe main.py --company "Rockwell Automation"
```

### 3. Topic-Specific Email Generation
After a single analysis run, the tool will offer an interactive menu to generate additional emails focused specifically on:
*   **PLM** (Product Lifecycle Management)
*   **MES** (Manufacturing Execution Systems)
*   **IOT** (Internet of Things)
*   **Digital Twin**

### 4. Batch Process All Companies
Iterate through the entire database and analyze every target. This command is "smart" and will skip companies that have already been processed to save time and API costs.
```bash
.\venv\Scripts\python.exe main.py --all
```

### 5. View Global Summary (Leaderboard)
Display a summary table of all analyzed companies, ranked by their "Overall Opportunity Score".
The summary identifies the **Best Field** for investment (PLM, MES, IOT, or Digital Twin) and the **Responsible Person** for that specific domain.
```bash
.\venv\Scripts\python.exe main.py --summary
```

---

## Output Architecture
Reports are organized in the `outputs/` directory:
- `outputs/[Company_Name]/dashboard.md`: Complete consolidated report.
- `outputs/[Company_Name]/research_highlights.md`: Detailed research summary.
- `outputs/[Company_Name]/opportunity_scorecard.md`: Scoring and justifications.
- `outputs/[Company_Name]/winning_strategy.md`: The 3-point AI action plan.
- `outputs/[Company_Name]/outreach_email.md`: Personalized sales draft.
