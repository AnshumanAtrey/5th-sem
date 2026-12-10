# where to practice DSA (and where it pays)

researched 21–22 Oct 2026. the idea: practise for DSA III, and get good enough that the same skill starts paying,
the way WorldQuant Brain pays for alphas. so the platforms are sorted by **how the money works**, not by fame.

honest headline first: almost nothing pays you for *practising* DSA. money shows up in two places:
**(a) contest prizes** (top ranks only, fixed dates) and **(b) paid work that needs a strong rating** (AI labs paying
competitive programmers to write and grade hard problems). so the rating *is* the credential. practice platforms build
it, and the paid platforms check it.

## 1. practice (free, no deadline, beginner friendly)

| platform | why | beginner entry |
|---|---|---|
| **CSES Problem Set** (cses.fi/problemset) | ~400 classic problems sorted by topic, and it covers almost the whole DSA III syllabus (map below) | Introductory Problems → Sorting and Searching |
| **USACO Guide** (usaco.guide) | free roadmap Bronze → Silver → Gold → Platinum, with explained solutions | Bronze |
| **AtCoder Beginner Contest (ABC)** | weekly (Saturdays), clean problems, the most beginner-friendly live contest | problems A–D |
| **Codeforces** | the main rating in competitive programming, so it's what paid roles look at. 2–3 rounds a week, and the full problemset can be filtered by rating and tag | Div. 4 / Div. 3 rounds, problemset at 800–1200 |
| **CodeChef Starters** | weekly, Indian, has a Div 4 | Div 4 |
| **cp-algorithms.com** | reference for every technique (it's in our syllabus) | read the article, then solve its CSES problem |
| LeetCode | still the format most company online tests use (quant firms' screening tests too) | keep it for interview prep, not for this subject |

### DSA III syllabus → CSES

| module | technique | CSES problem |
|---|---|---|
| I graphs | SCC (Kosaraju / Tarjan) | Planets and Kingdoms |
| I graphs | max flow / min cut | Download Speed · Police Chase |
| II DP | bitmask DP | Elevator Rides · Counting Tilings |
| II DP | digit DP | Counting Numbers |
| III strings | pattern matching / suffix array | Finding Patterns · Distinct Substrings |
| III strings | Manacher | Longest Palindrome |
| IV data structures | segment tree / Fenwick | Dynamic Range Sum Queries (and the rest of Range Queries) |
| V advanced | HLD | Path Queries II |
| V advanced | centroid decomposition | Fixed-Length Paths I |
| V advanced | Mo's algorithm (offline queries) | Distinct Values Queries |

## 2. WorldQuant-style: submit any time, paid by performance

no deadline and you keep improving, like Brain. caveat: these are **ML / forecasting**, not DSA.

| platform | how it pays | catch |
|---|---|---|
| **WorldQuant Brain** | already running (`~/Desktop/code/side-claude-income/worldquantbrain`) | — |
| **Numerai** | weekly stock-prediction models. you earn NMR if you *stake* it and score well | staking is optional, but staked NMR is **burned** on bad scores, so it's real capital risk. submit unstaked until the model has a track record |
| **CrunchDAO** | forecasting competitions paid in $CRUNCH. some pay USD (the docs cite an ADIA Lab market-prediction prize of $100K) | competitions rotate, so check the Crunch Hub for live ones |
| QuantConnect Quant League | quarterly algorithmic-trading league for teams (organisations) | small prizes ($500 / $300 / $200 for the top 3 orgs per the docs) plus an internship interview |

## 3. DSA skill paid directly (anytime, but gated by rating)

this is the closest thing to "WorldQuant, but for DSA".

| platform | what | gate |
|---|---|---|
| **Alignerr: "Elite Coder, AI Challenge Design"** | design expert-level coding problems that frontier models can't solve. 2026 listings (Apr–Jun) asked for 30 people | listing says *elite competitive programmers* (IOI / ICPC / Codeforces) |
| **Outlier: "Competition Coders"** | same kind of work (we already have `side-claude-income/outlier`) | competitive-programming background. projects come and go |
| Handshake AI | coding / eval projects (`side-claude-income/handshake-ai`) | look for the coding queues |
| **Algora** | cash bounties on real GitHub issues in open-source repos. the contributor gets the full bounty | not pure DSA. it's real engineering, but open any day with no rating needed |

**the plan this gives:** CSES + Codeforces now → build a Codeforces rating → that rating is what the competitive-coder
AI-training roles screen for → paid, any time, no deadlines. pay rates are on aggregator sites only, so confirm on the
platform before counting on them.

## 4. prize contests (fixed dates, top ranks get paid)

closest to "companies push their real problems": **heuristic / optimization** contests. no single right answer, you
push a score up with search, annealing, graphs and DP. very close to quant work.

| contest | what | next |
|---|---|---|
| **AtCoder Heuristic Contest (AHC)** | optimization problems sponsored by companies. 2026 World Tour Finals: ¥1M for 1st, plus a ¥600K award sponsored by OpenAI for beating its AI agent | 4-hour and ~10-day contests run regularly |
| **Topcoder Marathon Match** | long optimization problems. 2026–27 tournament, top 12 go to a 24-hour final | **MM 168: 4–11 Nov 2026** (Diwali break) |
| **Kaggle Santa** | yearly optimization contest. Santa 2025 was polygon packing, and 3rd place got $10K | usually opens in December. clashes with end-sem exams (10–22 Dec) |
| **IMC Prosperity** | algorithmic-trading game for teams of up to 5. 2025: $25K for 1st | 2026 ran 14–30 Apr. register for 2027 when it opens |
| Meta Hacker Cup | classic CP, cash for finalists | 2026 edition not confirmed as of Oct 2026 |

## 5. small daily money from DSA ($2–10 a day, checked 22 Oct 2026)

nobody pays for solving problems that already have answers. money only flows when the DSA work makes something new:
a **new problem**, an **explanation for someone stuck**, or a **translation / check of a problem**.

| way | pay | gate | status |
|---|---|---|---|
| **tutor juniors**: sem 3 has DSA-II this sprint (Sprint 2 academic plan) | you set it | none | start any day |
| **Coding Ninjas TA**: clear DSA doubts, ≥2 hrs/day, paid per doubt + rating | not public | DSA + communication interview | reviews from 2021–23. current openings unconfirmed, so check their careers page / LinkedIn |
| **HackerEarth question setting** | ₹800 very easy · ₹1,200 easy · ₹1,500 easy-medium · ₹2,300 medium · ₹3,000 medium-hard · ₹4,000 hard (DSA, Indian setters) | proposal reviewed by their contest coordinator | rate card is on HackerEarth's help centre (undated). current contact unconfirmed |
| **CodeChef translator / statement verifier** | $7 per problem | none listed | the page mentions Cook-Off/LunchTime, which CodeChef has dropped, so it may be stale. confirm with CodeChef |
| CodeChef problem setter | per problem (rate not published) | CodeChef 4★ or Codeforces Div 1 | later |
| Mindrift algorithm problem setter | per accepted task, up to ~$90/hr equivalent | Codeforces 1700+ (Associate tier) | later |
| ~~Chegg India expert~~ | — | — | **closed 18 Mar 2026** |

our Codeforces (`anshumanatrey`) on 22 Oct 2026: unrated, 0 submissions. every rating-gated row unlocks as that climbs.

## sources

- Alignerr Elite Coder listings: [Apr 2026](https://jobs.aapc.com/job/939261/elite-coder-ai-challenge-design-ioi-icpc-codeforces/) · [Jun 2026](https://jobs.aapc.com/job/999272/elite-coder-ai-challenge-design-ioi-icpc-codeforces/)
- [Outlier: Competition Coders listing](https://builtin.com/job/competition-coders-remote-coding-expertise-ai-training/3825163)
- [Numerai staking docs](https://docs.numer.ai/numerai-tournament/staking)
- CrunchDAO: [rewards](https://docs.crunchdao.com/competitions/teams/rewards) · [get started](https://docs.crunchdao.com/crunchdao/get-started)
- [QuantConnect Quant League docs](https://www.quantconnect.com/docs/v2/cloud-platform/community/quant-league)
- Algora: [pricing](https://app.algora.io/pricing) · [community](https://algora.io/community)
- [AtCoder World Tour Finals 2026 Heuristic](https://atcoder.jp/contests/awtf2026heuristic)
- [Topcoder MM tournament 2026 (Internshala listing)](https://internshala.com/competitions/topcoder-marathon-match-tournament-2026-dates-eligibility/)
- IMC Prosperity: [2026 terms](https://prosperity.imc.com/docs/terms-and-conditions.pdf) · [2025 prizes](https://www.imc.com/us/corporate-news/prosperity-3-IMCs-global-trading-challenge-returns)
- [Meta Hacker Cup (Wikipedia)](https://en.wikipedia.org/wiki/Meta_Hacker_Cup) · [Codeforces: "Will Meta Hacker Cup 2026 happen?"](https://codeforces.com/blog/Roshan_08)
- [Kaggle Santa history (clist.by)](https://clist.by/account/maohengliu/resource/kaggle.com)
- [HackerEarth setter rate card](https://help.hackerearth.com/hc/en-us/articles/900002483366-hmcs-rate-card-programming-questions-only-) · [HackerEarth problem-setting process (Codeforces post)](https://codeforces.com/blog/entry/68660)
- [CodeChef problem setting](https://www.codechef.com/problemsetting)
- [Mindrift Algorithm Problem Setter listing](https://jobs.workable.com/jobs/07524459-2d1b-46aa-9d92-e33566b72cfe.md)
- Coding Ninjas TA: [former TA's write-up](https://medium.com/@maityamit/empowering-the-next-generation-of-coders-my-experience-as-a-teaching-assistant-at-coding-ninjas-23acd22d6c49) · [interview reviews (AmbitionBox)](https://www.ambitionbox.com/interviews/coding-ninjas-interview-questions/teaching-assistant)
- [Chegg India expert closure (Jun 2026 guide)](https://gauravtiwari.org/earn-money-with-chegg/)
