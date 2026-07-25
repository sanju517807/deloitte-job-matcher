# 🎯 Deloitte Career Portal Scraper & TF-IDF Resume Matcher

An automated Python scraper and natural language processing (NLP) resume-matching engine designed to solve the friction of navigating high-volume corporate career portals.

It queries live job requisitions from Deloitte's South Asia SuccessFactors portal, performs deep page inspection to fetch full job descriptions, computes TF-IDF Cosine Similarity against a candidate resume, filters by seniority level, and outputs an interactive HTML ranking dashboard (`deloitte_matched_jobs.html`).

## 💡 The Problem

Corporate career portals often contain thousands of active job requisitions (e.g., 2,500+ unranked listings on Deloitte's portal). Generic keyword searches (like "IT") frequently return errors or thousands of unfiltered table rows ranging from entry-level analysts to senior directors. Finding relevant entry-level positions manually is extremely time-consuming.

## 🛠️ Key Features

- **Zero External Dependencies**: Built 100% with standard Python libraries (`urllib`, `re`, `json`, `math`, `html`, `collections`). No pip install required!
- **Deep Page Fetching (Two-Pass Scraping)**: Goes beyond job titles by visiting each requisition URL to parse full responsibilities, required qualifications, and tech stack details.
- **NLP Vector Matching (TF-IDF)**: Tokenizes job descriptions and calculates Cosine Similarity against your candidate resume profile.
- **Smart Seniority Classifier**: Automatically detects senior roles (Director, Manager, Lead, Architect, 5+ Yrs) and applies a scoring penalty while boosting early-career roles (0–3 Yrs, Analyst, Associate, Trainee).
- **Interactive HTML Dashboard**: Generates a standalone dashboard featuring match score badges, Requisition IDs, skill tag highlights, and reactive experience level filter tabs.

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/sanju517807/deloitte-job-matcher.git
cd deloitte-job-matcher
```

### 2. Run the Engine

Run the script using Python 3:

```bash
python deloitte_job_matcher.py
```

### 3. Add Your Custom Resume (Optional)

To match against your own resume:

1. Create a file named `resume.txt` in the root folder.
2. Paste your plain text resume into `resume.txt`.
3. Re-run `python deloitte_job_matcher.py`. The script will automatically detect and score against your `resume.txt`.

## 📊 Output Example

After running, the script prints top terminal matches and generates `deloitte_matched_jobs.html`:

```
=================================================================
MATCH %  | EXP LEVEL                    | REQ ID   | JOB TITLE
=================================================================
85.2%    | Fresher / Early Career (0-2 Yrs) | 106358   | Senior Associate | Engineering, AI & Data - Data Analyst
78.4%    | Fresher / Early Career (0-2 Yrs) | 108420   | Analyst | Technology Delivery
...
```

Open `deloitte_matched_jobs.html` in any web browser to view interactive filtering tabs, direct application links, and Requisition IDs ready to share for employee referrals.

## 🏗️ Architecture & How It Works

- **Scraping Layer (DeloitteScraper)**: Issues HTTP GET requests with custom user-agent headers to fetch search batches across targeted technical keywords (Analyst, Full stack, Python, Data, Automation).
- **Text Normalization & Tokenization**: Strips HTML formatting, cleans special characters, and filters out non-technical stop-words while preserving domain terms (C++, REST APIs, .NET, MERN).
- **TF-IDF Vector Math (ResumeMatcher)**: Builds term frequency dictionaries (`Counter`), computes vector dot products and magnitudes, and applies skill coverage multipliers.
- **Seniority Classifier**: Evaluates titles and description text for year requirements and executive terms to enforce early-career priority.
- **Report Generator**: Formats scores, badges, and layout into a responsive CSS/JS dashboard.

## ⚙️ Customization

You can easily adapt this tool for other corporate job boards or tech domains:

- **Target Keywords**: Edit `TECH_KEYWORDS` in `deloitte_job_matcher.py` to target different job titles.
- **Skill Dictionary**: Modify `self.tech_skills` inside `ResumeMatcher` to prioritize specific languages or frameworks (e.g., Java, AWS, Cybersecurity).
- **Experience Cap**: Adjust `max_exp_years` (default: 3) to target mid-level or senior positions instead.

## ⚖️ Disclaimer

This tool is created strictly for educational purposes and personal job-hunting efficiency. It relies on publicly accessible career portal pages and includes polite rate-limiting (`time.sleep`) to ensure minimal server load. All company trademarks belong to their respective owners.

## 📝 License

Distributed under the MIT License. See LICENSE for more details.
