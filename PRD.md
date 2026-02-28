# TaxSathi - Personal Indian Tax Planning Chatbot

## Product Requirements Document (PRD)

| Field | Value |
|---|---|
| Project Name | TaxSathi |
| Version | 1.0 |
| Date | 2026-02-28 |
| Status | Draft |
| Target User | Single user + immediate family |

---

## 1. Problem Statement

Indian income tax optimization involves 60+ deduction sections, two parallel tax regimes (Old and New), annual budget changes, and complex interactions between salary structure, investments, capital gains, and family finances. Current options fall short:

- **Chartered Accountants**: Expensive (INR 5,000-25,000/yr), unavailable for on-demand "what-if" analysis
- **Tax portals (ClearTax, Tax2Win)**: Good for filing, poor for conversational planning, no personalized proactive advice
- **Manual spreadsheets**: Error-prone, no awareness of rule changes, no natural-language interface
- **Generic AI chatbots**: Hallucinate tax numbers, lack Indian-specific knowledge, no persistent user profile

**The gap**: No tool combines conversational AI + deterministic tax computation + personalized persistent profile + up-to-date tax knowledge for a single user.

---

## 2. Goals

| ID | Goal | Success Metric |
|---|---|---|
| G1 | Accurate, section-referenced Indian tax advice via natural-language chat | Zero incorrect tax rate or section number in responses |
| G2 | Persistent financial profile for user and family members | Profile covers salary, investments, assets, expenses with yearly snapshots |
| G3 | Old vs New regime comparison with rupee-level precision | Computation matches CA-verified calculation within INR 100 |
| G4 | Stay current with tax law changes via RAG pipeline | New budget/circular changes reflected within 48 hours |
| G5 | Financial data privacy and security | All data local, encrypted at rest, PII scrubbed before LLM API calls |
| G6 | Proactive deadline reminders and investment suggestions | User never misses advance tax or ITR filing deadlines |

---

## 3. Non-Goals

| ID | Non-Goal | Rationale |
|---|---|---|
| NG1 | Automated ITR filing or income tax portal integration | Legal/compliance risk; filing requires DSC/Aadhaar OTP |
| NG2 | GST return filing or GST compliance | Scope limited to personal income tax |
| NG3 | Multi-tenant SaaS deployment | Personal-use software, not a commercial product |
| NG4 | Real-time stock portfolio tracking or trading advice | Tax implications of trades are in scope; trade recommendations are not |
| NG5 | Legal representation or dispute resolution | Chatbot provides informational guidance, not legal counsel |
| NG6 | NRI taxation as a primary flow | Acknowledged as edge case, not core flow (Phase 3) |

---

## 4. User Personas

### 4.1 Primary: The Salaried Professional

- Age 25-45, salaried employee at a private company
- Receives Form 16 with structured salary (Basic, HRA, DA, Special Allowance, LTA)
- Has investments in PPF, ELSS, health insurance, NPS
- Owns/rents residential property
- Trades occasionally in equities and mutual funds
- Wants to minimize tax liability legally
- Needs to decide Old vs New regime each year
- Files ITR-1 or ITR-2

### 4.2 Secondary: Family Members (Managed by User)

- **Spouse**: May have independent income (clubbing provisions apply for gifts)
- **Parents**: Senior/super-senior citizen slab benefits, 80D premiums, 80TTB interest
- **Children**: Tuition fees under 80C, Sukanya Samriddhi for girl child, minor income clubbing

### 4.3 Tertiary: The User as Investor

- Holds equity shares, equity MFs, debt MFs, gold, FDs, crypto
- Needs capital gains computation with correct holding period classification
- Needs to understand grandfathering provisions, indexation removal, and new rates

---

## 5. System Architecture

```
+--------------------------------------------------+
|                  FRONTEND                         |
|  Streamlit Chat UI (Phase 1-2)                    |
|  - st.chat_message / st.chat_input                |
|  - Profile management sidebar                     |
|  - Regime comparison dashboard                    |
+--------------------------------------------------+
            |  HTTP/REST (JSON)
            v
+--------------------------------------------------+
|               FLASK REST API                      |
|                                                   |
|  /api/chat         - Main chat endpoint           |
|  /api/profile      - CRUD user financial profile  |
|  /api/compute/tax  - Deterministic tax calc       |
|  /api/compute/cg   - Capital gains calc           |
|  /api/compare      - Old vs New regime            |
|  /api/rag/ingest   - Trigger RAG ingestion        |
|  /api/deadlines    - Upcoming tax deadlines       |
+--------------------------------------------------+
            |               |              |
            v               v              v
  +-------------+  +--------------+  +------------+
  | LLM Service |  | Tax Engine   |  | RAG        |
  | (Abstracted |  | (Pure Python |  | Pipeline   |
  |  OpenAI +   |  |  rule-based) |  |            |
  |  Claude)    |  |              |  |            |
  +-------------+  +--------------+  +------------+
        |                |                |
        v                v                v
  +-------------+  +--------------+  +------------+
  | System      |  | SQLite DB    |  | ChromaDB   |
  | Prompt with |  | (User data,  |  | (Vector    |
  | Tax Rules   |  |  profiles,   |  |  Store)    |
  |             |  |  chat hist)  |  |            |
  +-------------+  +--------------+  +------------+
```

### Key Architectural Decisions

**Decision 1: Deterministic Tax Engine Separate from LLM**

Tax computations (slab calculations, HRA exemption, regime comparison) are handled by a pure-Python rule-based engine, NOT by the LLM. The LLM is used for:
- Understanding natural-language queries
- Extracting structured data from user messages
- Generating conversational explanations
- Answering qualitative tax questions using RAG context

The LLM NEVER performs arithmetic on tax amounts. It calls the tax engine via function calling / tool use and presents the results conversationally.

*Rationale*: LLMs hallucinate numbers. Tax computation requires deterministic accuracy. Separating concerns ensures correctness for numbers and fluency for explanations.

**Decision 2: Hybrid Prompt + RAG**

The system prompt contains hardcoded baseline tax rules (slabs, section limits, rates) that are unlikely to change mid-year. The RAG pipeline supplements this with detailed interpretations, latest circulars, worked examples, and Budget-specific changes.

*Rationale*: System prompt ensures correct fundamentals even if RAG retrieval fails. RAG adds depth and recency.

**Decision 3: Abstracted LLM Provider**

Support both OpenAI (GPT-4o) and Claude (Sonnet/Haiku) via an abstract base class. User switches providers via config.

**Decision 4: Streamlit First**

Streamlit for Phase 1-2 (fast iteration, built-in chat components, Python-only). Migrate to custom HTML/JS if more control is needed later.

**Decision 5: Local-First with API Calls Only for LLM**

All financial data stays on the user's machine. Only the query (with PII scrubbed) is sent to the LLM API.

---

## 6. Core Features by Phase

### Phase 1: Tax Computation Engine + Basic Chat

| ID | Feature | Description | Priority |
|---|---|---|---|
| F1.1 | Salary Breakdown Parser | Accept salary components (Basic, HRA, DA, Special Allowance, LTA, perquisites) and compute taxable salary | P0 |
| F1.2 | Deduction Calculator | Compute deductions under 80C (max 1.5L), 80CCD(1B) (max 50K), 80D (25K/50K/1L), 80E, 80G, 80TTA (10K) / 80TTB (50K), Standard Deduction (75K new / 50K old) | P0 |
| F1.3 | HRA Exemption Calculator | Min of: (a) Actual HRA received, (b) Rent paid - 10% of salary, (c) 50%/40% of salary for metro/non-metro | P0 |
| F1.4 | Old vs New Regime Comparator | Compute tax under both regimes with all applicable deductions and recommend the better one | P0 |
| F1.5 | Tax Slab Engine | FY 2024-25 slabs for both regimes with surcharge and cess | P0 |
| F1.6 | Streamlit Chat Interface | Chat UI with message history, profile sidebar | P0 |
| F1.7 | LLM Integration | Abstracted provider (OpenAI + Claude) with function calling to tax engine | P0 |
| F1.8 | System Prompt | Hardcoded Indian tax rules as ground truth for LLM | P0 |

### Phase 2: RAG Pipeline + Capital Gains + Profile Persistence

| ID | Feature | Description | Priority |
|---|---|---|---|
| F2.1 | RAG Ingestion Pipeline | Scrape and chunk documents from incometax.gov.in, ClearTax, Zerodha Varsity, Budget documents | P0 |
| F2.2 | Vector Store Integration | ChromaDB for semantic search over tax knowledge base | P0 |
| F2.3 | Capital Gains Engine | STCG/LTCG computation for equity, debt MFs, real estate, gold, crypto with Budget 2024 rates | P0 |
| F2.4 | User Profile Storage | SQLite database with yearly assessment year snapshots | P0 |
| F2.5 | Family Member Profiles | Spouse, parents, children with clubbing provision warnings | P1 |
| F2.6 | Conversation Memory | Store and retrieve past chat sessions for context continuity | P1 |

### Phase 3: Advanced Features + Proactive Intelligence

| ID | Feature | Description | Priority |
|---|---|---|---|
| F3.1 | Deadline Reminder System | Advance tax (Jun 15, Sep 15, Dec 15, Mar 15), ITR filing (Jul 31), TDS dates | P1 |
| F3.2 | Tax-Saving Recommendations | Suggest optimal investments based on deduction utilization gaps | P1 |
| F3.3 | Budget/Circular Auto-Update | Scheduled scraping with content hash change detection | P1 |
| F3.4 | What-If Scenario Analysis | "What if I sell shares in March vs April?", "HRA vs home loan?" | P1 |
| F3.5 | NRI, HUF, Presumptive | Basic handling of 44AD/44ADA, NRI DTAA, HUF deductions | P2 |
| F3.6 | Form 16 / AIS PDF Parser | Upload PDF and auto-populate profile | P2 |
| F3.7 | Export Tax Summary | Downloadable PDF/Excel tax computation sheet for CA review | P2 |

---

## 7. Tax Engine Constants (FY 2024-25)

### 7.1 Tax Slabs

**Old Regime (General)**:
| Income Range | Rate |
|---|---|
| 0 - 2,50,000 | Nil |
| 2,50,001 - 5,00,000 | 5% |
| 5,00,001 - 10,00,000 | 20% |
| Above 10,00,000 | 30% |

*Senior (60-80): Nil slab up to 3L. Super Senior (80+): Nil slab up to 5L.*

**New Regime (Budget 2024-25 revised)**:
| Income Range | Rate |
|---|---|
| 0 - 3,00,000 | Nil |
| 3,00,001 - 7,00,000 | 5% |
| 7,00,001 - 10,00,000 | 10% |
| 10,00,001 - 12,00,000 | 15% |
| 12,00,001 - 15,00,000 | 20% |
| Above 15,00,000 | 30% |

### 7.2 Key Rates and Limits

| Item | Value | Section |
|---|---|---|
| Standard Deduction (New Regime) | 75,000 | Budget 2024 |
| Standard Deduction (Old Regime) | 50,000 | 16(ia) |
| 87A Rebate (New Regime) | Up to 7L income, max 25K | 87A |
| 87A Rebate (Old Regime) | Up to 5L income, max 12.5K | 87A |
| 80C Limit | 1,50,000 | 80C |
| 80CCD(1B) - NPS Self | 50,000 (both regimes) | 80CCD(1B) |
| 80CCD(2) - Employer NPS | Up to 14% of salary (both regimes) | 80CCD(2) |
| 80D - Self/Family (General) | 25,000 | 80D |
| 80D - Self/Family (Senior) | 50,000 | 80D |
| 80D - Parents (General) | 25,000 | 80D |
| 80D - Parents (Senior) | 50,000 | 80D |
| 80D - Maximum | 1,00,000 | 80D |
| 80TTA - Savings Interest | 10,000 (non-seniors) | 80TTA |
| 80TTB - All Interest (Seniors) | 50,000 | 80TTB |
| 80E - Education Loan | No limit (interest only, 8 yr max) | 80E |
| Health & Education Cess | 4% on tax + surcharge | - |

### 7.3 Capital Gains Rates (Post-Budget 2024)

| Asset Type | STCG Rate | LTCG Rate | Holding for LTCG | Exemption |
|---|---|---|---|---|
| Listed Equity | 20% (was 15%) | 12.5% (was 10%) | > 12 months | 1.25L/yr (was 1L) |
| Equity MF | 20% | 12.5% | > 12 months | 1.25L/yr |
| Debt MF (post Apr 2023) | Slab rate | Slab rate (no LTCG benefit) | N/A | None |
| Real Estate | Slab rate | 12.5% (no indexation) | > 24 months | 54/54EC reinvestment |
| Gold (Physical) | Slab rate | 12.5% (no indexation) | > 24 months | None |
| Gold ETF | Slab rate | 12.5% | > 12 months | None |
| SGB | N/A | Exempt on maturity | N/A | Full exemption at maturity |
| Crypto/VDA | 30% flat | 30% flat | N/A | None, 1% TDS |
| Unlisted Shares | Slab rate | 12.5% (no indexation) | > 24 months | None |

### 7.4 Deductions Available in New Regime (Limited)

- Standard Deduction: 75,000
- 80CCD(2): Employer NPS contribution (up to 14% of salary)
- 80CCD(1B): Self NPS contribution (50,000)
- 80JJAA: Employment generation deduction
- Family pension deduction: 15,000

**NOT available in New Regime**: 80C, 80D, HRA exemption, LTA, home loan interest (Sec 24b), 80E, 80G, 80TTA

---

## 8. Data Model (SQLite)

### 8.1 Schema

```sql
-- Core user table
CREATE TABLE user (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    pan_hash TEXT,                    -- SHA-256 hash, never store raw PAN
    date_of_birth DATE,
    age_category TEXT CHECK(age_category IN ('general', 'senior', 'super_senior')),
    residential_status TEXT DEFAULT 'resident'
        CHECK(residential_status IN ('resident', 'rnor', 'non_resident')),
    city_type TEXT CHECK(city_type IN ('metro', 'non_metro')),
    preferred_regime TEXT DEFAULT 'auto'
        CHECK(preferred_regime IN ('old', 'new', 'auto')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Family members
CREATE TABLE family_member (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id),
    name TEXT NOT NULL,
    relationship TEXT CHECK(relationship IN
        ('spouse', 'father', 'mother', 'son', 'daughter', 'huf')),
    date_of_birth DATE,
    age_category TEXT,
    has_independent_income BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Yearly financial profile snapshot
CREATE TABLE financial_year (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id),
    assessment_year TEXT NOT NULL,       -- e.g., 'AY2025-26'
    financial_year TEXT NOT NULL,        -- e.g., 'FY2024-25'
    -- Salary components (annual amounts in INR)
    basic_salary REAL DEFAULT 0,
    hra_received REAL DEFAULT 0,
    dearness_allowance REAL DEFAULT 0,
    special_allowance REAL DEFAULT 0,
    lta REAL DEFAULT 0,
    bonus REAL DEFAULT 0,
    perquisites_value REAL DEFAULT 0,
    employer_pf_contribution REAL DEFAULT 0,
    employer_nps_contribution REAL DEFAULT 0,
    professional_tax REAL DEFAULT 0,
    standard_deduction REAL DEFAULT 75000,
    -- Other income
    savings_interest REAL DEFAULT 0,
    fd_interest REAL DEFAULT 0,
    rental_income REAL DEFAULT 0,
    other_income REAL DEFAULT 0,
    -- Rent details
    annual_rent_paid REAL DEFAULT 0,
    -- Computed fields
    gross_total_income REAL,
    taxable_income_old REAL,
    taxable_income_new REAL,
    tax_old_regime REAL,
    tax_new_regime REAL,
    recommended_regime TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, assessment_year)
);

-- Deduction investments (Section-wise, normalized)
CREATE TABLE deduction (
    id INTEGER PRIMARY KEY,
    financial_year_id INTEGER REFERENCES financial_year(id),
    family_member_id INTEGER REFERENCES family_member(id),  -- NULL = self
    section TEXT NOT NULL,               -- '80C', '80CCD1B', '80D', etc.
    sub_category TEXT,                   -- 'PPF', 'ELSS', 'LIC', etc.
    amount REAL NOT NULL,
    description TEXT,
    proof_available BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Section limits reference table
CREATE TABLE section_limit (
    section TEXT PRIMARY KEY,
    max_limit_old REAL,
    max_limit_new REAL,
    description TEXT,
    conditions TEXT                       -- JSON with conditions
);

-- Capital assets
CREATE TABLE capital_asset (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id),
    family_member_id INTEGER REFERENCES family_member(id),
    asset_type TEXT CHECK(asset_type IN (
        'listed_equity', 'equity_mf', 'debt_mf', 'hybrid_mf',
        'real_estate', 'gold_physical', 'gold_etf', 'sgb',
        'unlisted_shares', 'fd', 'crypto', 'other'
    )),
    name TEXT,
    acquisition_date DATE,
    acquisition_cost REAL,
    quantity REAL,
    current_value REAL,
    sale_date DATE,
    sale_value REAL,
    improvement_cost REAL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Computed capital gains
CREATE TABLE capital_gain (
    id INTEGER PRIMARY KEY,
    asset_id INTEGER REFERENCES capital_asset(id),
    financial_year_id INTEGER REFERENCES financial_year(id),
    gain_type TEXT CHECK(gain_type IN ('STCG', 'LTCG')),
    holding_months INTEGER,
    indexed_cost REAL,
    gain_amount REAL,
    tax_rate REAL,
    tax_amount REAL,
    section_applicable TEXT,
    notes TEXT
);

-- Chat history
CREATE TABLE chat_session (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    topic TEXT
);

CREATE TABLE chat_message (
    id INTEGER PRIMARY KEY,
    session_id INTEGER REFERENCES chat_session(id),
    role TEXT CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    tool_calls TEXT,                      -- JSON of tax engine calls made
    rag_sources TEXT,                     -- JSON of RAG chunks retrieved
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- RAG document metadata
CREATE TABLE rag_document (
    id INTEGER PRIMARY KEY,
    source_url TEXT,
    source_name TEXT,
    title TEXT,
    content_hash TEXT,
    chunk_count INTEGER,
    last_scraped TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 8.2 Design Rationale

- **Yearly snapshots**: `financial_year` uses assessment year as natural key (tax planning is inherently annual)
- **Normalized deductions**: Flexible `section` + `sub_category` columns instead of 20+ fixed columns
- **Family linkage**: Every deduction and asset can link to a `family_member` for clubbing analysis
- **PAN never in plaintext**: Only SHA-256 hash stored
- **Assets vs gains**: Assets are holdings; gains are computed events linked to a financial year (enables "what-if" before sale)

---

## 9. RAG Pipeline Design

### 9.1 Source Registry

| Source | Content Type | Update Frequency | Priority |
|---|---|---|---|
| incometax.gov.in (IT Act sections) | Statutory text | Annual (Budget) | P0 |
| CBDT Circulars | Regulatory updates | Monthly | P0 |
| Budget Finance Act | Legislative text | Annual | P0 |
| ClearTax Guides | Explanatory articles | Monthly | P0 |
| Zerodha Varsity (Personal Finance module) | Capital gains guides | Quarterly | P1 |
| RBI Circulars (interest rates, SGBs) | Rate changes | Monthly | P1 |
| TaxGuru Articles | Practitioner analysis | Weekly | P2 |
| ITAT Orders (landmark) | Case law | Quarterly | P2 |

### 9.2 Ingestion Architecture

```
[Scheduler (APScheduler)]
        |
        v
[Scraper Module]
  - requests + BeautifulSoup for static pages
  - Playwright for JS-rendered content
  - pdfplumber for Budget documents and circulars
        |
        v
[Content Processor]
  - HTML to clean text extraction
  - PDF to text extraction
  - Metadata extraction (date, source, section numbers)
  - Content hashing (SHA-256) for change detection
        |
        v
[Chunking Engine]
  - Domain-aware semantic chunking by section/topic
  - Chunk size: 500-800 tokens
  - Overlap: 100 tokens
  - Tax tables kept as single chunks (never split mid-row)
  - Temporal tagging: valid_from / valid_until metadata
  - Cross-reference preservation
        |
        v
[Embedding Generator]
  - OpenAI text-embedding-3-small or sentence-transformers (local)
        |
        v
[ChromaDB Vector Store]
  - Collection: "tax_knowledge"
  - Metadata filtering by: source, category, date, section
  - Persistent local storage
```

### 9.3 Retrieval Strategy

- **Hybrid retrieval**: Semantic search + metadata filter by FY + keyword boost for section numbers
- **Entity extraction**: Parse query for tax-specific entities (section numbers, concepts like "NPS", "PPF")
- **Score boosting**: Results matching extracted section numbers get 1.5x relevance boost
- **Top-K**: Return top 5 chunks after re-ranking

### 9.4 Freshness

- Weekly automated scrapes (daily for CBDT during Budget season Feb-Mar)
- Content hash comparison: only re-embed changed content
- Manual trigger via `/api/rag/ingest` for on-demand re-ingestion
- Staleness warning if most recent document is older than 30 days

---

## 10. Verification Layer (Anti-Hallucination)

The verification layer sits between LLM response and user, ensuring tax numbers are correct.

```
User Query --> LLM (understands intent, extracts parameters)
                |
                v
          [Function Calling / Tool Use]
                |
                v
          Tax Engine (computes exact numbers)
                |
                v
          [Verification Module]
            - Do amounts in LLM text match tax engine output?
            - Are section numbers valid? (regex against master list)
            - Are percentages consistent with constants.py?
            - If mismatch: override with engine values + correction notice
                |
                v
          Final Response to User
```

**Specific checks**:
1. **Section number validation**: Regex extraction of "Section XXX" / "u/s XXX", validated against ~200 IT Act sections
2. **Rate validation**: Any percentage cross-checked against `constants.py`
3. **Limit validation**: Any rupee limit verified against `SECTION_LIMITS`
4. **Computation validation**: Referenced amounts must match tax engine output within INR 1

---

## 11. Security

| Threat | Mitigation |
|---|---|
| Financial data exposure via LLM API | PII scrubbing: replace names, PAN, Aadhaar, bank account numbers with tokens before API call |
| SQLite database theft | SQLCipher encryption (AES-256-CBC); key derived from user password via PBKDF2 |
| Man-in-the-middle on API calls | Enforce TLS 1.3 |
| Unauthorized local access | Application password on startup; session timeout after 30 min |
| RAG poisoning | Whitelist-only source domains; content sanitization |
| Network exposure | Flask bound to `127.0.0.1:5000` only, never `0.0.0.0` |

### PII Scrubbing

```python
def scrub_pii(text: str, profile: dict) -> str:
    scrubbed = text
    if profile.get('name'):
        scrubbed = scrubbed.replace(profile['name'], '[USER]')
    scrubbed = re.sub(r'[A-Z]{5}[0-9]{4}[A-Z]', '[PAN_REDACTED]', scrubbed)
    scrubbed = re.sub(r'\b\d{9,18}\b', '[ACCOUNT_REDACTED]', scrubbed)
    scrubbed = re.sub(r'\b\d{4}\s?\d{4}\s?\d{4}\b', '[AADHAAR_REDACTED]', scrubbed)
    return scrubbed
```

---

## 12. User Flows

### 12.1 First-Time Setup

```
User opens application
  --> "Welcome to TaxSathi! Let's set up your profile."
  --> Step 1: Basic info (name, DOB, city type, residential status)
  --> Step 2: "Enter salary details now or chat first?"
       |
       +--> [Enter salary] --> Guided form: Basic, HRA, DA, SA, LTA, employer PF/NPS
       |    --> "Your gross salary is X. Under new regime, estimated tax is Y.
       |        Shall we explore deductions to reduce this?"
       |
       +--> [Chat first] --> Free-form chat begins
```

### 12.2 Regime Comparison

```
User: "Should I choose old or new regime this year?"

System:
  1. Check profile for salary data
  2. If missing: ask for salary breakdown
  3. Check deductions: "Any investments under 80C, 80D, NPS?"
  4. Call tax_engine.regime_comparator.compare_regimes(profile)
  5. Format:

"Based on salary of INR 15,00,000 and deductions of INR 2,75,000:

Old Regime:
- Taxable Income: INR 11,75,000
- Tax: INR 1,75,760 (incl. cess)

New Regime:
- Taxable Income: INR 14,25,000
- Tax: INR 1,56,000 (incl. cess)

Recommendation: New Regime saves you INR 19,760.

You have 47,000 of 80C limit remaining. If you can increase deductions to
3,75,000, old regime becomes better. Want to explore?"
```

### 12.3 Capital Gains Query

```
User: "I sold 100 shares of Infosys bought in March 2023 at 1400, sold at 1900"

System:
  - Holding: ~35 months > 12 months = LTCG (Section 112A)
  - Purchase: 1,40,000 | Sale: 1,90,000 | LTCG: 50,000
  - Exemption: 1,25,000/yr (Budget 2024)
  - Since 50,000 < 1,25,000: Tax = NIL

"LTCG of INR 50,000 under Section 112A. Since it's within the INR 1,25,000
annual exemption (Budget 2024), your tax liability is NIL -- assuming no
other equity LTCG this year. Combined LTCG beyond 1,25,000 is taxed at 12.5%."
```

### 12.4 Proactive Tax-Saving Suggestions

```
User: "How much more can I save?"

System analyzes deduction utilization:
  - 80C: 1,03,000 / 1,50,000 (remaining: 47,000)
  - 80CCD(1B): 0 / 50,000 (remaining: 50,000)
  - 80D: 25,000 / 25,000 (full)

"Section 80C: INR 47,000 remaining. Options: PPF top-up, ELSS (3yr lock-in),
5yr FD. Tax saving at 30%: INR 14,664.

Section 80CCD(1B) - NPS: INR 50,000 unused. Available in BOTH regimes.
Tax saving at 30%: INR 15,600.

Total potential savings: INR 30,264.
Priority: NPS first (works in both regimes), then ELSS if choosing old regime."
```

### 12.5 Deadline Awareness

```
User: "When's my next tax deadline?"

"URGENT - March 15, 2026 (15 days away):
4th installment of Advance Tax for FY 2025-26 (100% cumulative).
Shortfall attracts interest u/s 234C at 1% per month.

March 31, 2026: Last date for tax-saving investments (80C, 80D, NPS).
July 31, 2026: ITR filing for AY 2026-27.

Want me to calculate your advance tax liability?"
```

---

## 13. Edge Cases

### 13.1 Budget 2024 Real Estate Transition

- **Acquired before July 23, 2024**: Taxpayer chooses lower of (a) 20% LTCG with indexation or (b) 12.5% without indexation
- **Acquired on/after July 23, 2024**: Only 12.5% without indexation
- Tax engine implements both calculations and compares

### 13.2 Clubbing Provisions (Section 64)

- **Section 64(1)(iv)**: Income from assets transferred to spouse without adequate consideration is clubbed
- **Section 64(1A)**: Minor child's income above INR 1,500/child (max 2 children) clubbed with higher-income parent
- **Exception**: Spouse's own earned income is NOT clubbed
- Chatbot proactively warns when family member investments are discussed

### 13.3 NRI Taxation (Phase 3)

- Residential status determination (182-day / 60-day / 120-day rules)
- DTAA treaty benefits
- Different TDS rates for NRIs

### 13.4 Presumptive Taxation (Phase 3)

- **Section 44AD**: Businesses with turnover up to INR 3 crore, profit deemed at 8% (6% digital)
- **Section 44ADA**: Professionals with receipts up to INR 75 lakh, profit deemed at 50%

### 13.5 House Property

- **Self-occupied**: Section 24(b) interest deduction up to 2,00,000 (old regime), principal under 80C
- **Let-out**: 30% standard deduction on Net Annual Value, full interest deduction
- **Deemed let-out**: If more than 2 self-occupied properties

---

## 14. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend | Flask 3.x | REST API server |
| Language | Python 3.11+ | Core application |
| LLM (Primary) | OpenAI GPT-4o | Conversational intelligence |
| LLM (Secondary) | Claude Sonnet/Haiku | Alternative provider |
| LLM Client | openai + anthropic SDK | API communication |
| Vector Store | ChromaDB 0.4+ | RAG persistent storage |
| Embeddings | text-embedding-3-small / sentence-transformers | Document embedding |
| Database | SQLite + SQLCipher | Encrypted user data |
| Validation | Pydantic 2.x | Input/output models |
| Scraping | requests + BeautifulSoup4 | Static page ingestion |
| PDF Parsing | pdfplumber | Budget docs, circulars |
| Scheduler | APScheduler 3.x | Periodic RAG ingestion |
| Frontend | Streamlit | Chat interface (Phase 1-2) |
| Testing | pytest 8.x | Unit and integration tests |

---

## 15. File Structure

```
tax-helper/
  app/
    __init__.py
    main.py                    # Flask app factory
    config.py                  # Configuration (API keys, DB path, etc.)
    api/
      __init__.py
      chat.py                  # /api/chat endpoint
      profile.py               # /api/profile CRUD
      compute.py               # /api/compute/* endpoints
      deadlines.py             # /api/deadlines endpoint
      rag_admin.py             # /api/rag/ingest endpoint
    tax_engine/
      __init__.py
      constants.py             # All tax rates, slabs, limits
      models.py                # Pydantic input/output models
      slabs.py                 # Tax slab computation
      salary.py                # Salary breakdown computation
      hra.py                   # HRA exemption (Section 10(13A))
      deductions.py            # Section 80C/D/E/G/TTA/TTB
      capital_gains.py         # STCG/LTCG engine
      regime_comparator.py     # Old vs New regime
      surcharge.py             # Surcharge and cess
      house_property.py        # Section 24, rental income
      utils.py                 # Helpers
    llm/
      __init__.py
      client.py                # Abstract base LLM client
      openai_client.py         # OpenAI implementation
      claude_client.py         # Claude implementation
      system_prompt.py         # System prompt construction
      tools.py                 # Function/tool definitions for LLM
      pii_scrubber.py          # PII scrubbing before API calls
      verifier.py              # Response verification layer
    rag/
      __init__.py
      scraper.py               # Web scraper for tax sources
      pdf_parser.py            # PDF content extraction
      chunker.py               # Domain-aware text chunking
      embedder.py              # Embedding generation
      vector_store.py          # ChromaDB interface
      retriever.py             # Hybrid retrieval logic
      scheduler.py             # APScheduler for periodic ingestion
    db/
      __init__.py
      connection.py            # SQLite/SQLCipher connection management
      schema.py                # Schema creation and migration
      repositories.py          # Data access layer
    auth/
      __init__.py
      password.py              # Application password handling
      session.py               # Session management
  frontend/
    streamlit_app.py           # Streamlit chat UI (Phase 1-2)
    templates/                 # Future custom HTML/JS UI
  tests/
    __init__.py
    test_slabs.py
    test_hra.py
    test_deductions.py
    test_capital_gains.py
    test_regime_comparator.py
    test_api.py
    test_rag.py
    test_verifier.py
    fixtures/
      salary_scenarios.json
      capital_gains_scenarios.json
  data/
    chroma_db/                 # ChromaDB persistence
    tax_helper.db              # SQLite database (encrypted)
  requirements.txt
  .env.example
  .gitignore
```

---

## 16. Testing Strategy

### Unit Tests (Tax Engine)

Every computation tested against known-correct values from IT dept examples and CA-verified calculations.

| Scenario | Gross Income | Deductions | Expected Old Tax | Expected New Tax | Recommended |
|---|---|---|---|---|---|
| Low income, no deductions | 5,00,000 | 0 | 0 (rebate) | 0 (rebate) | Either |
| Below new regime rebate | 7,00,000 | 0 | 12,500 | 0 (rebate) | New |
| Medium, heavy deductions | 12,00,000 | 3,50,000 | 54,600 | 93,600 | Old |
| Medium, no deductions | 12,00,000 | 0 | 1,17,000 | 93,600 | New |
| High income | 25,00,000 | 4,00,000 | 4,52,400 | 3,90,000 | New |
| Senior citizen | 8,00,000 | 2,00,000 | 0 (rebate) | 15,600 | Old |

### RAG Quality Tests

- 50 curated tax questions: top-3 retrieved chunks must contain the answer
- Budget 2024 changes appear in retrieval for FY 2024-25 queries
- Outdated rate/slab chunks excluded for current FY queries

### Integration Tests

- Chat flow: salary question -> engine call -> formatted response
- Profile persistence across sessions
- Capital gains full lifecycle (asset creation, sale, tax computation)
- Regime comparison matches manual calculation

---

## 17. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| LLM hallucinating tax rates | High | Verification layer; all numbers from tax engine |
| Budget changes requiring engine update | High | Modular constants.py; RAG for interpretive guidance |
| Source websites changing structure | Medium | Abstract scraper per source; failure alerting |
| LLM API downtime | Medium | Tax engine works independently; graceful degradation |
| User enters incorrect data | Medium | Pydantic validation; sanity checks (HRA < 50% CTC) |

---

## 18. Open Questions

| Question | Impact | Decision By |
|---|---|---|
| Support multi-year comparison (regime choice evolution over 3 years)? | Feature scope | Phase 2 |
| Parse broker contract notes (Zerodha, Groww) for auto capital gains import? | Feature scope | Phase 3 |
| Support offline mode with local LLM (Llama) for complete privacy? | Architecture | Post-Phase 3 |
