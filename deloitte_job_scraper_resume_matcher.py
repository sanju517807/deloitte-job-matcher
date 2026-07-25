import urllib.request
import urllib.parse
import re
import json
import math
import html
import time
from collections import Counter
import os
import sys

DEFAULT_RESUME_TEXT = """
[YOUR FULL NAME] | Candidate Profile
Email: candidate@example.com | Phone: +00-0000000000 | Location: City, Country
LinkedIn: linkedin.com/in/yourprofile | GitHub: github.com/yourusername

PROFESSIONAL SUMMARY:
Motivated technology graduate with strong foundations in software development, database systems, and SDLC practices. Experienced in building full-stack web applications and implementing backend logic using Python and SQL. Familiar with Agile methodology, version control using Git, automation tools, and RESTful API development.

TECHNICAL SKILLS:
- Programming: Python, JavaScript, C, Java
- Web Technologies: Full Stack Development (React, Node.js), HTML, CSS, REST APIs, UI/UX Design
- Databases: MySQL, NoSQL, MongoDB
- Tools & Automation: Git, VS Code, Linux, Agile/SDLC, Postman, Automation Workflows

ACADEMIC PROJECTS & EXPERIENCE:
- Web & Database Application: Full-stack web application following structured SDLC approach. Designed REST APIs and implemented CRUD operations using Node.js and SQL/NoSQL databases. Applied role-based authentication and session handling in an Agile setup using Git.
- Record Management System: Digitized records and implemented user access controls and search functionality.
- Automation Pipeline Project: Built data automation workflows and backend integration scripts using Python.
"""

DELOITTE_BASE_URL = "https://southasiacareers.deloitte.com/search/"
TECH_KEYWORDS = ["Analyst", "Associate", "Trainee", "Fresher", "Graduate", "Software", "Full stack", "Python", "Data", "Engineering", "Developer", "Automation"]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5'
}

def tokenize(text):
    """Clean and tokenize text into lowercase word tokens."""
    text = re.sub(r'<[^>]+>', ' ', text)  # Strip HTML tags
    text = re.sub(r'[^a-zA-Z0-9+#.]', ' ', text)  # Keep alphanumeric and common tech terms (C++, .NET)
    words = [w.lower().strip('.') for w in text.split() if len(w) > 1]
    stop_words = {
        'and', 'the', 'to', 'of', 'a', 'in', 'for', 'is', 'on', 'that', 'by', 'this', 'with', 'i', 'you',
        'it', 'not', 'or', 'be', 'are', 'from', 'at', 'as', 'your', 'all', 'have', 'new', 'more', 'an',
        'was', 'we', 'will', 'home', 'can', 'about', 'page', 'if', 'has', 'search', 'free', 'but', 'our',
        'one', 'other', 'do', 'no', 'time', 'they', 'site', 'he', 'up', 'may', 'what', 'which', 'their'
    }
    return [w for w in words if w not in stop_words]

class ResumeMatcher:
    """Computes TF-IDF similarity, key skill coverage, and experience level matching between resume and job descriptions."""
    
    def __init__(self, resume_text, max_exp_years=3):
        self.resume_text = resume_text
        self.resume_tokens = tokenize(resume_text)
        self.resume_tf = Counter(self.resume_tokens)
        self.max_exp_years = max_exp_years  # Focus on freshers & early career (0-3 Yrs)
        self.tech_skills = {
            'python', 'javascript', 'react', 'node', 'express', 'sql', 'mysql', 'mongodb', 'nosql',
            'rest', 'api', 'git', 'github', 'linux', 'n8n', 'make', 'ui', 'ux', 'php', 'mern',
            'sdlc', 'agile', 'automation', 'data', 'analytics', 'pipeline', 'engineering', 'developer'
        }
        self.resume_skills = set(self.resume_tokens).intersection(self.tech_skills)

    def extract_experience_level(self, text):
        """Parses job details to classify experience required and calculate score modifiers."""
        text_lower = text.lower()
        
        # 1. Strict Seniority Check (Director, Manager, Lead, Architect, Senior, Executive, VP)
        senior_terms = ['director', 'manager', 'lead', 'senior', 'principal', 'architect', 'head', 'vp', 'executive', 'vice president', 'partner', 'team lead']
        has_senior_title = any(term in text_lower for term in senior_terms)

        # Regex search for year requirements (e.g. "3+ years", "5 to 8 years")
        years_found = re.findall(r'(\d+)\s*(?:\+|\-|to)\s*\d*\s*(?:years?|yrs?)', text_lower)
        min_years = int(years_found[0]) if years_found else None

        # If it's a senior title or requires > max_exp_years, heavily penalize and mark NOT fresher-friendly
        if has_senior_title or (min_years is not None and min_years > self.max_exp_years):
            exp_label = f"Experienced ({min_years if min_years else '3+'}+ Yrs)"
            return exp_label, -0.50, False

        # 2. Entry Level / Fresher Indicators
        is_entry_keywords = any(term in text_lower for term in [
            'fresher', 'entry level', 'analyst', 'associate', 'trainee', 'graduate', 'junior', '0-1 year', '0-2 year', '0-3 year', '1-2 year', '1-3 year'
        ])

        if is_entry_keywords or (min_years is not None and min_years <= self.max_exp_years):
            exp_label = f"Fresher / Early Career ({min_years if min_years is not None else '0-2'} Yrs)"
            return exp_label, 0.25, True

        return "Entry / Mid Level (Unspecified)", 0.0, True

    def calculate_match_score(self, job_title, job_desc):
        """Returns match percentage, matching skills, experience classification, and fresher-friendly flag."""
        job_text = f"{job_title} {job_desc}"
        job_tokens = tokenize(job_text)
        if not job_tokens:
            return 0.0, [], "Unspecified", True

        job_tf = Counter(job_tokens)
        
        # 1. Cosine Similarity on Words
        all_words = set(self.resume_tf.keys()).union(set(job_tf.keys()))
        dot_product = sum(self.resume_tf[w] * job_tf[w] for w in all_words)
        mag1 = math.sqrt(sum(v ** 2 for v in self.resume_tf.values()))
        mag2 = math.sqrt(sum(v ** 2 for v in job_tf.values()))
        cosine_sim = (dot_product / (mag1 * mag2)) if (mag1 and mag2) else 0

        # 2. Key Tech Skill Coverage
        job_skills = set(job_tokens).intersection(self.tech_skills)
        matched_skills = self.resume_skills.intersection(job_skills)
        skill_coverage = (len(matched_skills) / len(job_skills)) if job_skills else 0

        # 3. Experience Level Modifier
        exp_label, exp_modifier, is_fresher_friendly = self.extract_experience_level(job_text)

        # 4. Title Bonus
        title_lower = job_title.lower()
        title_bonus = 0.0
        if any(term in title_lower for term in ['software', 'developer', 'full stack', 'fullstack', 'python', 'data', 'analyst', 'associate']):
            title_bonus += 0.10

        # Final Weighted Score (0 to 100%)
        final_score = (cosine_sim * 0.25 + skill_coverage * 0.35 + title_bonus + exp_modifier) * 100
        final_score = max(0.0, min(100.0, final_score))

        return round(final_score, 1), sorted(list(matched_skills)), exp_label, is_fresher_friendly

class DeloitteScraper:
    """Scrapes Deloitte South Asia careers search portal for technology roles."""

    def __init__(self):
        self.base_url = DELOITTE_BASE_URL

    def fetch_job_description(self, job_url):
        """Fetches the full HTML of an individual job requisition page and extracts the complete description text."""
        try:
            req = urllib.request.Request(job_url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as response:
                page_html = response.read().decode('utf-8', errors='ignore')
                
                # SuccessFactors job description containers
                desc_match = re.search(r'<(?:div|span)[^>]*class="[^"]*jobdescription[^"]*"[^>]*>(.*?)</(?:div|span)>', page_html, re.DOTALL | re.IGNORECASE)
                if desc_match:
                    raw_desc = desc_match.group(1)
                    clean_desc = re.sub(r'<[^>]+>', ' ', raw_desc)
                    clean_desc = html.unescape(clean_desc)
                    clean_desc = re.sub(r'\s+', ' ', clean_desc).strip()
                    return clean_desc if len(clean_desc) > 50 else None

                # Fallback: Extract inner body text
                body_match = re.search(r'<body[^>]*>(.*?)</body>', page_html, re.DOTALL | re.IGNORECASE)
                if body_match:
                    clean_desc = re.sub(r'<[^>]+>', ' ', body_match.group(1))
                    clean_desc = html.unescape(clean_desc)
                    clean_desc = re.sub(r'\s+', ' ', clean_desc).strip()
                    return clean_desc[:2500]
        except Exception as e:
            print(f"[-] Could not fetch full description for {job_url}: {e}")
        return None

    def fetch_jobs_for_keyword(self, keyword):
        """Fetches raw search HTML from Deloitte job portal."""
        params = {
            'q': keyword,
            'locationsearch': '',
            'optionsFacetsDD_customfield2': 'Technology & Transformation'
        }
        url = f"{self.base_url}?{urllib.parse.urlencode(params)}"
        print(f"[+] Scraping Deloitte portal for query: '{keyword}'...")

        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as response:
                html_content = response.read().decode('utf-8', errors='ignore')
                return self.parse_search_results(html_content)
        except Exception as e:
            print(f"[-] Error fetching jobs for '{keyword}': {e}")
            return []

    def parse_search_results(self, html_content):
        """Extracts job entries from Deloitte HTML page."""
        jobs = []
        # Find job table rows or title blocks
        # Deloitte SuccessFactors search table structure
        row_pattern = re.compile(r'<tr[^>]*class="[^"]*data-row[^"]*"[^>]*>(.*?)</tr>', re.DOTALL)
        rows = row_pattern.findall(html_content)

        if not rows:
            # Fallback regex for link/title extraction
            link_pattern = re.compile(r'<a[^>]*href="(/job/[^"]+)"[^>]*>(.*?)</a>', re.DOTALL)
            matches = link_pattern.findall(html_content)
            for href, title in matches:
                clean_title = html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
                req_match = re.search(r'(\d{5,8})', href)
                req_id = req_match.group(1) if req_match else "N/A"
                if clean_title and len(clean_title) > 3:
                    jobs.append({
                        'title': clean_title,
                        'req_id': req_id,
                        'location': 'India (See Portal)',
                        'url': f"https://southasiacareers.deloitte.com{href}",
                        'description': clean_title
                    })
            return jobs

        for row in rows:
            title_match = re.search(r'<a[^>]*href="(/job/[^"]+)"[^>]*>(.*?)</a>', row, re.DOTALL)
            location_match = re.search(r'<span[^>]*class="jobLocation"[^>]*>(.*?)</span>', row, re.DOTALL)
            date_match = re.search(r'<span[^>]*class="jobDate"[^>]*>(.*?)</span>', row, re.DOTALL)

            if title_match:
                href = title_match.group(1)
                title = html.unescape(re.sub(r'<[^>]+>', '', title_match.group(2))).strip()
                location = html.unescape(re.sub(r'<[^>]+>', '', location_match.group(1))).strip() if location_match else "India"
                req_match = re.search(r'(\d{5,8})', href)
                req_id = req_match.group(1) if req_match else "N/A"

                jobs.append({
                    'title': title,
                    'req_id': req_id,
                    'location': location,
                    'url': f"https://southasiacareers.deloitte.com{href}",
                    'description': f"{title} located in {location}"
                })

        return jobs

def generate_html_report(matched_jobs, output_file="deloitte_matched_jobs.html"):
    """Creates a sleek HTML dashboard with experience level filters and score badges."""
    fresher_count = sum(1 for j in matched_jobs if j.get('is_fresher_friendly', False))

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Deloitte Matched Jobs Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f6f8; color: #111; padding: 20px; }}
        .container {{ max-width: 1000px; margin: 0 auto; background: #fff; padding: 25px; border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
        h1 {{ color: #111; border-bottom: 3px solid #86BC25; padding-bottom: 8px; margin-bottom: 5px; }}
        .filter-tabs {{ margin: 20px 0; display: flex; gap: 10px; }}
        .tab-btn {{ padding: 10px 18px; border: none; background: #e0e0e0; font-weight: bold; border-radius: 20px; cursor: pointer; transition: background 0.2s; }}
        .tab-btn.active {{ background: #86BC25; color: #fff; }}
        .job-card {{ border: 1px solid #e0e0e0; border-radius: 6px; padding: 16px; margin-bottom: 15px; background: #fafafa; transition: transform 0.1s ease; position: relative; }}
        .job-card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 10px rgba(0,0,0,0.05); }}
        .score-badge {{ float: right; background: #86BC25; color: #fff; padding: 6px 12px; font-weight: bold; border-radius: 20px; font-size: 0.95rem; }}
        .score-low {{ background: #888; }}
        .exp-badge {{ display: inline-block; background: #1f3760; color: #fff; font-size: 0.75rem; padding: 3px 10px; border-radius: 12px; margin-left: 10px; font-weight: 600; }}
        .exp-badge.fresher {{ background: #146c2e; }}
        .title {{ font-size: 1.15rem; font-weight: bold; color: #000; text-decoration: none; }}
        .title:hover {{ color: #86BC25; }}
        .meta {{ font-size: 0.85rem; color: #555; margin: 8px 0; }}
        .skills {{ margin-top: 8px; }}
        .skill-tag {{ display: inline-block; background: #eef1f5; color: #333; font-size: 0.75rem; padding: 3px 8px; border-radius: 4px; margin-right: 5px; font-weight: 500; }}
        .req-id {{ background: #111; color: #fff; padding: 2px 6px; border-radius: 3px; font-family: monospace; font-size: 0.8rem; }}
        #no-fresher-results {{ display: none; padding: 20px; text-align: center; color: #666; font-weight: 500; }}
    </style>
    <script>
        function filterJobs(btnElement, type) {{
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            if (btnElement) btnElement.classList.add('active');
            
            let visibleCount = 0;
            document.querySelectorAll('.job-card').forEach(card => {{
                const isFresher = card.getAttribute('data-fresher') === 'true';
                if (type === 'all') {{
                    card.style.display = 'block';
                    visibleCount++;
                }} else if (type === 'fresher') {{
                    if (isFresher) {{
                        card.style.display = 'block';
                        visibleCount++;
                    }} else {{
                        card.style.display = 'none';
                    }}
                }}
            }});
            
            const noResults = document.getElementById('no-fresher-results');
            if (noResults) {{
                noResults.style.display = (visibleCount === 0) ? 'block' : 'none';
            }}
        }}
    </script>
</head>
<body>
<div class="container">
    <h1>Deloitte Matched Requisitions ({len(matched_jobs)} Total Found)</h1>
    <p>Ranked for your stack (MERN, Python, SQL, REST APIs, Automation) with emphasis on early career/fresher roles.</p>
    
    <div class="filter-tabs">
        <button class="tab-btn active" onclick="filterJobs(this, 'all')">All Roles ({len(matched_jobs)})</button>
        <button class="tab-btn" onclick="filterJobs(this, 'fresher')">Fresher / 0-3 Yrs Only ({fresher_count})</button>
    </div>
    <hr>
    <div id="no-fresher-results">No entry-level or fresher roles found in this scrape batch. Switch to 'All Roles' to see broader requisitions.</div>
    """

    for job in matched_jobs:
        score_class = "" if job['score'] >= 50 else "score-low"
        skills_html = "".join([f'<span class="skill-tag">{s}</span>' for s in job['matched_skills']])
        is_fresher = "true" if job.get('is_fresher_friendly', True) else "false"
        exp_class = "fresher" if job.get('is_fresher_friendly', True) else ""

        html_content += f"""
        <div class="job-card" data-fresher="{is_fresher}">
            <span class="score-badge {score_class}">{job['score']}% Match</span>
            <a href="{job['url']}" target="_blank" class="title">{job['title']}</a>
            <span class="exp-badge {exp_class}">{job['exp_label']}</span>
            <div class="meta">
                Requisition ID: <span class="req-id">{job['req_id']}</span> | Location: <strong>{job['location']}</strong>
            </div>
            <div class="skills">Matching Keywords: {skills_html if skills_html else '<span>General Tech Match</span>'}</div>
        </div>
        """

    html_content += """
</div>
</body>
</html>
"""
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"\n[+] Interactive HTML report generated: '{output_file}'")

def main():
    print("=" * 65)
    print("   DELOITTE JOB SCRAPER & RESUME MATCHING ENGINE (DEEP INSPECT)")
    print("=" * 65)

    # Load Resume Text
    resume_text = DEFAULT_RESUME_TEXT
    if os.path.exists("resume.txt"):
        with open("resume.txt", "r", encoding="utf-8") as f:
            resume_text = f.read()
            print("[+] Loaded custom resume from 'resume.txt'.")
    else:
        print("[+] Using default profile (MERN, Python, SQL, REST APIs, Automation).")

    matcher = ResumeMatcher(resume_text, max_exp_years=3)
    scraper = DeloitteScraper()

    all_jobs_dict = {}

    # Scrape jobs across target tech categories
    for kw in TECH_KEYWORDS:
        jobs = scraper.fetch_jobs_for_keyword(kw)
        for j in jobs:
            if j['title'] not in all_jobs_dict:
                all_jobs_dict[j['title']] = j

    raw_jobs = list(all_jobs_dict.values())
    print(f"\n[+] Total Unique Job Requisitions Scraped: {len(raw_jobs)}")

    # Deep Fetching Full Job Descriptions
    print(f"\n[+] Fetching full job descriptions for {len(raw_jobs)} positions (with rate-limiting)...")
    for idx, job in enumerate(raw_jobs, 1):
        print(f"    [{idx}/{len(raw_jobs)}] Deep scraping details for Requisition ID: {job['req_id']} ({job['title'][:40]}...)")
        full_desc = scraper.fetch_job_description(job['url'])
        if full_desc:
            job['description'] = full_desc
        time.sleep(0.4)  # Polite delay to avoid rate-limiting

    # Score and Rank Jobs
    matched_jobs = []
    for job in raw_jobs:
        score, matched_skills, exp_label, is_fresher_friendly = matcher.calculate_match_score(job['title'], job['description'])
        job['score'] = score
        job['matched_skills'] = matched_skills
        job['exp_label'] = exp_label
        job['is_fresher_friendly'] = is_fresher_friendly
        matched_jobs.append(job)

    # Sort by Highest Match Score
    matched_jobs.sort(key=lambda x: x['score'], reverse=True)

    # Display Top Results in Terminal
    print("\n" + "=" * 65)
    print(f"{'MATCH %':<8} | {'EXP LEVEL':<28} | {'REQ ID':<8} | {'JOB TITLE'}")
    print("=" * 65)

    for job in matched_jobs[:15]:  # Top 15 roles
        print(f"{job['score']:<7}% | {job['exp_label']:<28} | {job['req_id']:<8} | {job['title']}")

    # Generate HTML Dashboard
    generate_html_report(matched_jobs)
    print("=" * 65)
    print("Done! Open 'deloitte_matched_jobs.html' in your web browser to view your ranked recommendations.")

if __name__ == "__main__":
    main()