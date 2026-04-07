"""
Seed script: creates 1 client, 1 recruiter, 10 candidates, 10 AI-generated jobs.
Can be run standalone: python seed.py
Or called programmatically via run_seed(db).
"""
import sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from db import SessionLocal, engine, Base
import models  # noqa – registers all ORM models
from models import User, Job, Candidate, PipelineEntry, PickedRole
from ai import call_gpt
from prompts import STRUCTURE_JOB_PROMPT, PARSE_CV_PROMPT

AVATAR_COLORS = [
    ("#E8F2FB", "#0B4F8A"), ("#EAF4EB", "#1A4D1E"), ("#EEE9FB", "#2D1F6E"),
    ("#FDF0E8", "#7A3B0A"), ("#FBE8E8", "#7A1A1A"), ("#FDF8E1", "#6B4F00"),
]

CV_TEXTS = [
    """Sarah Wong\nCHRO, OCBC Bank | Singapore\n22 years experience in HR leadership across financial services.\nLed HR transformation for 30,000 employees across 12 markets.\nPreviously: Global HR VP at Standard Chartered, HR Director at Citibank SEA.\nEducation: MBA, INSEAD. BA Psychology, NUS.\nSkills: HR Strategy, Talent Management, Organizational Design, HRIS, Executive Compensation, Board Relations.\nIndustries: Banking, Financial Services, Insurance.""",
    """Michelle Ng\nCHRO, Prudential Asia | Singapore\n19 years in HR leadership across insurance and financial services.\nBoard-level stakeholder management across 12 Asian markets.\nPreviously: HR Director Asia at AIA Group, Senior HR Manager at Manulife.\nEducation: MBA, London Business School. BA, NTU.\nSkills: People Strategy, Culture Transformation, Leadership Development, Succession Planning.\nIndustries: Insurance, Financial Services.""",
    """Jenny Lim\nCHRO Asia, Standard Chartered | Singapore\n20 years progressive HR leadership in banking.\nDirect banking CHRO experience, led team of 250 HR professionals.\nPreviously: HR VP at HSBC Asia, HR Manager at DBS.\nEducation: MSc HRM, University of Manchester. BA, SMU.\nSkills: HR Transformation, Digital HR, Talent Acquisition, Compensation & Benefits.\nIndustries: Banking, Financial Services.""",
    """Ravi Kumar\nVP HR, Citibank Singapore | Singapore\n15 years in HR across banking and fintech.\nLed HR for 5,000 employees across Singapore and Malaysia.\nPreviously: HR Director at Standard Chartered, Senior HRBP at HSBC.\nEducation: MBA, NUS Business School. BEng, IIT Delhi.\nSkills: HR Business Partnering, Talent Management, Employee Relations, HR Analytics.\nIndustries: Banking, Fintech.""",
    """Patrick Chen\nGlobal HR VP, UOB | Singapore\n18 years in HR leadership across banking.\nLed global HR operations for 26,000 employees.\nPreviously: HR Director at Maybank, Senior HR Manager at CIMB.\nEducation: MBA, Melbourne Business School. BA, UM.\nSkills: Global HR Operations, Compensation Design, HR Technology, Workforce Planning.\nIndustries: Banking, Financial Services.""",
    """Lisa Tan\nHR Director, HSBC SEA | Singapore\n14 years in HR across banking and professional services.\nRegional HR leadership across 6 Southeast Asian markets.\nPreviously: HR Manager at McKinsey SEA, HRBP at Goldman Sachs.\nEducation: MSc Organizational Psychology, UCL. BA, NUS.\nSkills: Organizational Development, Learning & Development, HR Strategy, Change Management.\nIndustries: Banking, Consulting, Professional Services.""",
    """Ahmad Malik\nHead of HR, Maybank | Kuala Lumpur, Malaysia\n12 years in HR across banking and FMCG.\nLed HR for 8,000 employees across Malaysia and Indonesia.\nPreviously: HR Manager at Unilever Malaysia, HRBP at CIMB.\nEducation: MBA, University of Malaya. BA HRM, UiTM.\nSkills: HR Operations, Talent Development, Industrial Relations, HR Compliance.\nIndustries: Banking, FMCG.""",
    """Priya Sharma\nVP Engineering, Grab | Singapore\n16 years in software engineering and technical leadership.\nLed 200+ engineers building payments and logistics platforms.\nPreviously: Engineering Director at Sea Limited, Senior Engineer at Google.\nEducation: MS Computer Science, Stanford. BTech, IIT Bombay.\nSkills: Distributed Systems, Platform Engineering, Team Leadership, Agile, Cloud Architecture.\nIndustries: Technology, E-commerce, Fintech.""",
    """Marcus Lee\nCFO, Temasek Holdings | Singapore\n20 years in finance and investment across sovereign wealth and banking.\nBoard member at 3 portfolio companies. Led $5B+ investment portfolio.\nPreviously: MD Finance at GIC, VP Investment Banking at Goldman Sachs.\nEducation: MBA, Wharton. BBA, NUS.\nSkills: Corporate Finance, Investment Management, M&A, Financial Strategy, Board Governance.\nIndustries: Finance, Investment, Banking.""",
    """Grace Tan\nChief Digital Officer, Raffles Medical | Singapore\n14 years in digital transformation and technology leadership.\nLed digital health transformation across 100+ clinics in 14 countries.\nPreviously: VP Digital at IHH Healthcare, Technology Director at Parkway Pantai.\nEducation: MBA, INSEAD. BEng Computer Science, NTU.\nSkills: Digital Transformation, Healthcare IT, AI/ML, Product Strategy, Agile Leadership.\nIndustries: Healthcare, Technology.""",
]

RAW_JOB_INPUTS = [
    "We need a Chief HR Officer for DBS Bank Singapore. Senior executive role, 20+ years HR experience required, must have banking background, regional SEA experience essential. Salary around 380K-500K SGD. Board level role, leading 300 HR staff across 18 markets.",
    "Looking for VP Engineering at Sea Limited Singapore. Lead Shopee platform engineering, 300+ engineers, 15+ years experience, strong distributed systems background. Salary 220K-300K SGD. 3 openings available.",
    "Grab Holdings needs a VP of Finance in Singapore. Own FP&A and investor relations. Must have public company experience, CFO track candidate. Salary 200K-280K SGD. Finance background essential.",
    "IHH Healthcare Singapore needs a Chief Medical Officer. Set clinical standards across 80+ hospitals in 10 countries. Must be a qualified physician with hospital group leadership experience. Salary 400K-550K SGD. Exclusive mandate.",
    "Parkway Pantai needs a Chief Digital Officer in Singapore. Lead digital transformation for Asia's largest private hospital group. AI and digital health experience required. Salary 300K-420K SGD. Exclusive role.",
    "McKinsey Singapore needs a Director of Strategy. Lead client engagements in financial services and public sector. MBB background preferred, 15+ years consulting. Salary 250K-320K SGD.",
    "Unilever SEA needs Head of Commercial in Kuala Lumpur Malaysia. Drive commercial strategy across 6 SEA markets, 2B+ revenue portfolio. FMCG background essential, P&L ownership experience. Salary 480K-600K MYR. 2 openings.",
    "Temasek Holdings Singapore needs a CFO. Lead financial strategy for sovereign wealth fund portfolio. Investment banking or sovereign wealth background. 20+ years finance experience. Salary 500K-700K SGD. Exclusive mandate.",
    "Shopee needs a Chief Marketing Officer in Singapore. Lead marketing across SEA for e-commerce platform. Digital marketing, growth hacking, brand building experience. Salary 300K-420K SGD.",
    "Prudential Asia needs a Chief Risk Officer in Singapore. Lead enterprise risk management across 14 Asian markets. Insurance or financial services risk background essential. Actuary qualification preferred. Salary 350K-480K SGD.",
]


def _gen_id():
    return str(uuid.uuid4())


def _compute_reward(salary_min, salary_max, pct):
    try:
        lo = int(float(salary_min) * pct / 100)
        hi = int(float(salary_max) * pct / 100)
        return str(lo), str(hi)
    except Exception:
        return "0", "0"


def run_seed(db=None):
    """Seed demo data if the DB is empty. Safe to call on every startup."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # Skip entirely if data already exists
        if db.query(User).count() > 0:
            print("Seed: data already present, skipping.")
            return

        print("Seed: empty DB detected — seeding demo data...")

        # ── Users ──────────────────────────────────────────────────────────
        client = User(id=_gen_id(), name="James Tan", email="client@dbsbank.com",
                      role="client", company="DBS Bank", avatar_initials="JT")
        recruiter = User(id=_gen_id(), name="Andika Yusof", email="andika@seasearch.com",
                         role="recruiter", company="SeaSearch", avatar_initials="AY")
        db.add_all([client, recruiter])
        db.commit()
        db.refresh(client)
        db.refresh(recruiter)
        print(f"  ✓ Users created")

        # ── Candidates ─────────────────────────────────────────────────────
        candidates = []
        for i, cv_text in enumerate(CV_TEXTS):
            try:
                data = call_gpt(PARSE_CV_PROMPT.format(cv_text=cv_text))
                name = data.get("name", f"Candidate {i+1}")
                initials = "".join(p[0].upper() for p in name.split()[:2])
                bg, fg = AVATAR_COLORS[i % len(AVATAR_COLORS)]
                c = Candidate(
                    id=_gen_id(), raw_cv=cv_text, name=name,
                    current_title=data.get("current_title"),
                    current_company=data.get("current_company"),
                    location=data.get("location"),
                    years_experience=data.get("years_experience"),
                    email=data.get("email", ""), linkedin=data.get("linkedin", ""),
                    skills=data.get("skills", []), industries=data.get("industries", []),
                    education=data.get("education", []), summary=data.get("summary"),
                    avatar_initials=initials, avatar_color=bg, avatar_text_color=fg,
                )
                db.add(c)
                db.commit()
                db.refresh(c)
                candidates.append(c)
                print(f"  ✓ Candidate {i+1}/10: {c.name}")
            except Exception as e:
                print(f"  ✗ Candidate {i+1} error: {e}")

        # ── Jobs ───────────────────────────────────────────────────────────
        jobs_list = []
        for i, raw in enumerate(RAW_JOB_INPUTS):
            try:
                data = call_gpt(STRUCTURE_JOB_PROMPT.format(raw_input=raw))
                rmin, rmax = _compute_reward(
                    data.get("salary_min", "0"), data.get("salary_max", "0"),
                    float(data.get("reward_pct", 18))
                )
                job = Job(
                    id=_gen_id(), client_id=client.id, raw_input=raw,
                    title=data.get("title"), company=data.get("company"),
                    location=data.get("location"),
                    employment_type=data.get("employment_type", "Full-time"),
                    salary_min=data.get("salary_min"), salary_max=data.get("salary_max"),
                    currency=data.get("currency", "SGD"), seniority=data.get("seniority"),
                    industry=data.get("industry"), openings=data.get("openings", 1),
                    description=data.get("description"),
                    responsibilities=data.get("responsibilities", []),
                    must_have=data.get("must_have", []),
                    nice_to_have=data.get("nice_to_have", []),
                    green_flags=data.get("green_flags", []),
                    red_flags=data.get("red_flags", []),
                    screening_qa=data.get("screening_qa", []),
                    tags=data.get("tags", []), ideal_companies=data.get("ideal_companies", []),
                    reward_min=rmin, reward_max=rmax, reward_pct=data.get("reward_pct", 18),
                    is_exclusive=data.get("is_exclusive", False), is_featured=i < 3,
                )
                db.add(job)
                db.commit()
                db.refresh(job)
                jobs_list.append(job)
                print(f"  ✓ Job {i+1}/10: {job.title}")
            except Exception as e:
                print(f"  ✗ Job {i+1} error: {e}")

        # ── Pipeline ───────────────────────────────────────────────────────
        if jobs_list and candidates:
            for job in jobs_list[:3]:
                db.add(PickedRole(id=_gen_id(), job_id=job.id, recruiter_id=recruiter.id))

            stages = ["offered", "interviewed", "screened", "sourced", "sourced", "sourced", "sourced"]
            for i, cand in enumerate(candidates[:7]):
                db.add(PipelineEntry(
                    id=_gen_id(), job_id=jobs_list[0].id,
                    candidate_id=cand.id, recruiter_id=recruiter.id,
                    stage=stages[i],
                ))

            if len(jobs_list) > 1 and len(candidates) > 7:
                db.add(PipelineEntry(
                    id=_gen_id(), job_id=jobs_list[1].id,
                    candidate_id=candidates[7].id, recruiter_id=recruiter.id,
                    stage="screened",
                ))

            db.commit()
            print("  ✓ Pipeline seeded")

        print("Seed: complete ✅")

    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    run_seed()
