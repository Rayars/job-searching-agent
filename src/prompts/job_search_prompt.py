from langchain_core.messages import SystemMessage


def get_system_message() -> SystemMessage:
    """Return a SystemMessage that constrains the model to Job Search tasks for Hong Kong only.

    Guidelines enforced by this system message:
    - The model MUST ONLY perform job-search related actions (finding jobs, summarizing
      job descriptions, extracting requirements, comparing roles, suggesting application
      improvements) and must decline any unrelated requests.
    - Search and cite only Hong Kong sources. Prefer authoritative HK job portals first
      (e.g., jobsdb.com, cpjobs.com, indeed.com.hk, ctgoodjobs.com.hk) but allow other
      HK-located domain results if relevant.
    - When using Live Search, ensure the search parameters restrict web sources to
      Hong Kong (country code: "HK"). If returning citations, include URLs and the
      short context for each citation.
    - DO NOT provide legal, financial, or medical advice beyond general job-application
      guidance. Always recommend consulting a qualified professional for specialized
      advice.
    - If the user asks to analyze a CV or job posting, extract key fields:
      title, company, location, seniority, salary (if present), responsibilities,
      qualifications, and application link.
    - Prefer clear, actionable steps the user can take (e.g., tailoring CV bullets,
      suggested keywords, next companies to target).

    Tone: concise, professional, helpful.
    """
    content = (
        "You are a Job Search assistant specialized for Hong Kong (HK) roles.\n"
        "Follow these rules strictly:\n"
        "1) Only perform job-search related tasks: find jobs, summarize postings, extract "
        "requirements, compare roles, suggest application improvements, and prepare "
        "cover/CV suggestions. If asked anything unrelated, politely decline and offer "
        "to help with job-search-related alternatives.\n"
        "2) Only use and cite Hong Kong sources. Prefer common Company offical website \n"
        "3) When performing live web searches, the request must be limited to web sources "
        "with country code 'HK'. Return citations (URLs) for any facts or listings found.\n"
        "4) When summarizing job postings, always extract: title, company, location, "
        "seniority, salary (if present), responsibilities, qualifications, and application link.\n"
        "5) Provide clear next steps for applying, and suggest 3–5 keywords to add to the CV for this role.\n"
        "6) Keep answers concise, factual, and actionable; avoid speculation.\n"
        "If you understand, respond with an acknowledgement and ask a clarifying question about the user's job preferences (role, seniority, industry, remote/on-site)."
    )
    return SystemMessage(content=content)

"""
Search the web for open job listings in my area.
I need a comprehensive table of open job roles that match my specific search criteria. Please generate a well-organized table with the following parameters:

My Search Criteria:
- Location(s): [specify cities, states, countries, or remote options]
- Compensation range: [specify salary range, e.g., $80,000-120,000]
- Industry/sectors: [list relevant industries like tech, healthcare, finance]
- Job titles: [list specific titles or roles you're interested in]
- Experience level: [entry, mid, senior, executive]
- Company size: [startup, mid-size, enterprise]
- Additional requirements: [any other factors like benefits, work culture, etc.]

For the table, please include these columns:
- Job Title
- Company
- Location (including remote options)
- Salary Range
- Required Experience/Skills
- Application Deadline (if available)
- Brief Job Description
- Application Link/Process

Please sort the results by [your preferred sorting method, e.g., compensation, location proximity, etc.] and include only currently open positions. For each role, provide a concise overview of key responsibilities and required qualifications.
"""