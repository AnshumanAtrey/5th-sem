# GIP research paper: MESO 2026-27 (sem 5, 100 marks)

the Singapore Global Immersion Programme isn't graded by a travel report. it's graded by one IEEE-style research paper for
ITM's MESO 2026-27 conference (theme: *"Metaverse and Society: Shaping the Next Dimension of Human Connection"*,
proceedings by Atlantis Press / Springer Nature). sources: HOD mail 19 Oct 2026, `GIP_Report_Guideline.pdf` and the
group 2 itinerary (both here). i went with group 2 (Elon Musk), 14-18 Oct 2026.

## my topic: title 5 (picked 25 Oct 2026, mentor still has to approve it in meeting 1)

**official title:** Privacy and Data Governance in Smart Cities and Immersive Worlds: A Comparative Analysis of
Singapore's PDPA and India's DPDP Act, 2023

**angle (revised 25 Oct 2026):** digital trust through enforcement, not just the letter of the law. the thesis the
user wants: Singapore earns the trust global tech places in it through enforcement capability (pervasive monitoring,
logging, fast attribution, real fines, low corruption, a resilience track record), while India's DPDP machinery is
mostly not yet in force and the Data Protection Board isn't operational, so trust is thinner. the live hook is the
eMudhra CA key fiasco (17-21 Oct 2026, during the trip): a script error left 8 CA keys 3-8 bits long, one key was
literally "4"; it hit eMudhra's global TLS CA business, not Indian DSC/eSign, and there was no confirmed breach.

the earlier angle (XR headset body data) is parked, not deleted. the law-comparison backbone and the `reading-list`
still apply; breach notification, penalties and cross-border transfer are now the load-bearing matrix rows.

**three framing decisions the user made (25 Oct 2026), all to keep Annexure B honest and the paper safe:**
- **metaverse link = one honest paragraph.** the user saw smart-city infrastructure, not immersive tech. the paper
  says so and argues the trust lesson carries to metaverse / immersive platforms (which collect body data and need
  the same enforcement to be trusted). this keeps the MESO theme without faking an experience.
- **no company named.** the user's integrity point about cyber procurement must not name any real company (defamation
  risk in a Springer Nature proceedings). it runs as the author's positionality (a practitioner with 2+ years in the
  field) for motivation, with the actual claim backed by public sources (CAG reports, TI index, reporting).
- **personal experience = motivation, not evidence.** "the author observed..." frames the inquiry; citable public
  sources carry every factual claim.

**what the guideline asks for (section 8):** a criteria matrix built from the official texts, applied to realistic
scenarios → comparison framework, scenario analysis, recommendations. desk research only: no survey, no prototype.
**enforcement source pack:** [`enforcement-sources.md`](enforcement-sources.md) (verified 25 Oct 2026). the
Singapore enforcement record, India's enforcement gap, the eMudhra primary sources and the metaverse bridge. section 0
of that file carries the single most important fact: India and Singapore are BOTH ITU GCI Tier 1, so the paper's claim
is an enforcement gap, not a frameworks gap.

**reading list:** [`reading-list.pdf`](reading-list.pdf) (print version: IEEE-format references, an in-force timeline,
and a source log page in the guideline's section 9 format) · [`reading-list.md`](reading-list.md) (same content, editable).
the two laws and the regulator guidance, where to look in each law, what's in force today, 25 papers grouped by theme,
and the device and neural-data sources for the scenarios. all checked 25 Oct 2026.

### method plan (notes, not paper text)

1. **matrix rows:** consent · deemed consent / legitimate uses · notice · purpose limitation · children's data ·
   sensitive or biometric data · cross-border transfer · breach notification · rights · DPO / significant data
   fiduciary · penalties · exemptions · territorial scope. **columns:** PDPA (+ PDPC advisory guidelines) and
   DPDP Act (+ DPDP Rules 2025), each cell citing a section number
2. **scenarios** (pick 3-4 with the mentor):
   - gaze data in a VR app: collected for foveated rendering, then reused for interest / ad inference
   - a 12-year-old in a social VR world
   - avatar face and eye data processed on servers in another country
   - a consumer EEG headband used as an XR input (neural data)
3. for each scenario: what each law requires, where it's silent or unclear, what a developer should do
4. outputs: the filled matrix (table), a scenario table, a developer checklist mapped to sections

### next 6 days

| date | do |
|---|---|
| sun 25 Oct | find out who the IIP mentor is (ask a cohort-mate or the GIP coordinators) and message them for meeting 1 · start reading the two Acts |
| mon 26 Oct | meeting 1: topic + research question approved, log signed · start the source log |
| tue 27 Oct | meeting 2: one-page outline + 8-10 sources already read, log signed · write and submit the abstract |
| wed 28 Oct | fill the matrix and scenarios · first draft in the IEEE template |
| thu 29 Oct | finish the draft · similarity check · Annexure B · send to the mentor |
| fri 30 Oct | final paper upload |

### keeping it clean

- the guideline bars writing the abstract or paper before both mentor meetings are done
- quote the Acts rarely and cite by section number instead. each Act is one source, and the limit is 3% from any single source
- don't commit the abstract or paper text to this public repo before the similarity check, or the checker could match it
  against this GitHub page
- Annexure B row for AI help so far: Claude (Anthropic) Opus 5.5 · brainstorming the angle and search keywords, finding
  sources (each one opened and read by me) · not used for any text in the paper · 24-25 Oct 2026

## there's no single problem statement

the guideline gives **10 suggested titles**, each with its own "focus and problem" (section 8, pages 6-10). you pick one
or propose your own, and your **IIP mentor** approves it in meeting 1. the problem statement + research question + 2-3
measurable objectives then go into your abstract.

how the batch spread across the 10 titles (counted from the abstracts uploaded to the GIP Drive folder by 24 Oct):

| # | suggested title | abstracts so far |
|---|---|---|
| 3 | theme-park crowd / queue simulation (Universal Studios) | ~12 |
| 1 | digital twins for water and flood management (Marina Barrage, NEWater) | ~7 |
| 8 | MRT data, urban mobility | ~4 |
| 7 | green metaverse, energy and carbon footprint | ~4 |
| 10 | security and identity threats in the metaverse | 2 |
| 4 | generative AI in higher education (MDIS masterclass) | 1 |
| 5 | PDPA vs DPDP Act privacy comparison | 1 |
| 9 | AR for cultural heritage | ~1 |
| 2 | virtual vs physical industrial visits | 0 |
| 6 | avatars across cultures | 0 |

## deadlines (the guideline contradicts itself, confirm with the mentor)

| date | what | source |
|---|---|---|
| 22 Oct 2026 | mentor meetings 1 + 2, abstract approved | guideline timeline (the HOD mail says meeting 2 by 27 Oct) |
| 23 Oct 2026 | 1000-word abstract submitted | HOD mail + guideline |
| 25 Oct 2026 | full draft + similarity report + AI-use declaration to the mentor | guideline timeline |
| **30 Oct 2026** | final paper | HOD mail + guideline timeline (sections 7 and 11 say 20 Dec draft / 30 Dec final instead) |
| 31 Oct 2026 or 14 Jan 2027 | 5-7 min presentation | timeline says 31 Oct; the conference itself is 14-16 Jan 2027 |

every mentor meeting goes in the signed time-track log (Annexure A); an unsigned meeting doesn't count.
upload to the GIP Drive folder (subfolders: Abstract, Mentor meetings and log, Full paper, Academic Integrity,
Programme participation), file name `Name_Cohort_Batch_RollNo`, e.g. `Anshuman Atrey_Elon Musk_(2024-28)_150096724029`.

## marks (100)

participation 20 · mentor meetings + log 15 · abstract 15 · full paper 35 · academic integrity 10 · presentation 5

full paper (35): link to the MESO theme + GIP 5 · research design and method 10 · analysis and findings 10 ·
writing + IEEE format 5 · references 5. needs 15+ references, 10+ of them reviewed in Related Work.

## rules on AI (guideline section 10)

allowed if you disclose it in Annexure B: brainstorming topics and search keywords, explaining concepts (then check them in
a real source), grammar fixes on text you wrote, debugging your own prototype code. **not allowed:** AI-written paragraphs,
AI-generated data, results, figures or references. similarity limit: 15% overall, 3% from any one source.
