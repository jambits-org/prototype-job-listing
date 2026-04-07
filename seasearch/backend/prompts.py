STRUCTURE_JOB_PROMPT = """
You are an expert executive recruiter in Southeast Asia. A client has given you rough notes about a job they want to fill.
Convert this into a fully structured executive job listing.

Return ONLY valid JSON with this exact structure:
{{
  "title": "exact job title",
  "company": "company name",
  "location": "city, country",
  "employment_type": "Full-time",
  "salary_min": "e.g. 280000",
  "salary_max": "e.g. 380000",
  "currency": "SGD or MYR or USD",
  "seniority": "C-Suite or VP / Director or Manager or Senior",
  "industry": "Finance or Technology or Healthcare or FMCG or Consulting or Other",
  "openings": 1,
  "description": "2-3 sentence compelling role overview",
  "responsibilities": ["responsibility 1", "responsibility 2", "responsibility 3", "responsibility 4", "responsibility 5"],
  "must_have": ["requirement 1", "requirement 2", "requirement 3", "requirement 4"],
  "nice_to_have": ["nice 1", "nice 2", "nice 3"],
  "green_flags": ["green flag 1", "green flag 2", "green flag 3", "green flag 4", "green flag 5"],
  "red_flags": ["red flag 1", "red flag 2", "red flag 3", "red flag 4", "red flag 5"],
  "screening_qa": [
    {{"question": "Please confirm your current location and right to work in Singapore."}},
    {{"question": "What is your LinkedIn profile URL?"}},
    {{"question": "relevant question 3"}},
    {{"question": "relevant question 4"}},
    {{"question": "relevant question 5"}},
    {{"question": "What is your expected total compensation package?"}},
    {{"question": "What is your earliest available start date?"}}
  ],
  "tags": ["tag1", "tag2", "tag3", "tag4"],
  "ideal_companies": ["company1", "company2", "company3", "company4", "company5", "company6", "company7", "company8"],
  "reward_pct": 18,
  "is_exclusive": false,
  "is_featured": false
}}

Client's rough input:
{raw_input}
"""

PARSE_CV_PROMPT = """
You are an expert recruiter. Parse this CV/resume text and extract structured information.

Return ONLY valid JSON with this exact structure:
{{
  "name": "Full Name",
  "current_title": "Current Job Title",
  "current_company": "Current Company",
  "location": "City, Country",
  "years_experience": 15,
  "email": "email@example.com or empty string",
  "linkedin": "linkedin url or empty string",
  "skills": ["skill1", "skill2", "skill3", "skill4", "skill5"],
  "industries": ["industry1", "industry2"],
  "education": ["Degree, University, Year"],
  "summary": "2-3 sentence professional summary based on the CV"
}}

CV Text:
{cv_text}
"""

MATCH_CANDIDATES_PROMPT = """
You are an expert executive recruiter. Score each candidate against the job requirements.

JOB REQUIREMENTS:
Title: {job_title}
Company: {company}
Must-have: {must_have}
Green flags: {green_flags}
Red flags: {red_flags}
Industry: {industry}
Seniority: {seniority}

CANDIDATES:
{candidates_json}

For each candidate, provide a detailed match assessment. Return ONLY valid JSON array:
[
  {{
    "candidate_id": "id",
    "overall_score": 87,
    "breakdown": {{
      "experience": 90,
      "industry_fit": 85,
      "scope_match": 88,
      "leadership": 86
    }},
    "green_flags": ["specific green flag from their profile", "another green flag"],
    "red_flags": ["specific concern", "another concern if any"],
    "reasoning": "2-3 sentence detailed reasoning explaining why this candidate is or isn't a strong fit, referencing specific aspects of their background",
    "rank": 1
  }}
]

Sort by overall_score descending. Assign ranks 1, 2, 3... accordingly.
Be realistic and differentiated — scores should vary meaningfully between candidates.
"""

OUTREACH_DRAFT_PROMPT = """
You are an expert executive recruiter writing a personalized outreach message.

Job: {job_title} at {company}
Candidate: {candidate_name}, currently {current_title} at {current_company}
Key selling points of the role: {description}

Write a concise, professional, personalized outreach message (150-200 words).
- Reference their specific background
- Highlight why this role is relevant to them
- Don't be too salesy
- End with a soft call to action

Return ONLY the message text, no subject line, no JSON.
"""

INTERVIEW_QUESTIONS_PROMPT = """
You are an expert executive recruiter. Generate 8 targeted interview/screening questions for this role.

Job: {job_title} at {company}
Must-have requirements: {must_have}
Industry: {industry}
Seniority: {seniority}

Return ONLY valid JSON array of question strings:
["question 1", "question 2", "question 3", "question 4", "question 5", "question 6", "question 7", "question 8"]

Mix of: experience validation, situational, behavioral, and role-specific technical questions.
"""
