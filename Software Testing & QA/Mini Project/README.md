# STQA Mini Project — Employee Search (Team 1)

the mini project for Software Testing & Quality Assurance, sem 5. one place for the whole thing: the
brief and the class sheets on one side, the actual test suite (Shlok's repo, pulled in as a
submodule) on the other.

> this is the **mini project** (30 marks, Ms. Muskaan / Harshita). the **capstone** (POM + 6 Selenium,
> 1 Cypress, 3 JMeter, Jenkins, due 10 Dec) is a separate thing; its brief is
> `capstone-guidelines-mail.md` in this folder.

## the brief

Harshita's 23 Nov mail: Team 1 = **Shlok Kadam, Rajneesh Kumar, Anshuman Atrey**, topic **Employee
Search**, deadline 26 Nov. every team tests one module of the **OrangeHRM** demo
(https://opensource-demo.orangehrmlive.com, `Admin` / `admin123`). ours is PIM → Employee List.

the presentation happened without us (the 27 Nov sheet says "Absent for presentation", so 0/30
right now). the make-up is the **STQA internal viva, 3 Dec 2026, 1:45–3:15 pm** on Meet.

## the code — `SFTQA_MiniProject/` (submodule)

repo: https://github.com/Shlokmonster/SFTQA_MiniProject (Shlok; converted to Java/Selenium/TestNG 3 Dec ~11:00, submodule bumped to 27b2ce7)

- **stack:** Java + Selenium WebDriver + TestNG + ExtentReports, Page Object Model (Shlok swapped it from Playwright → Selenium on 3 Dec, to match the course)
- **page objects:** `EmployeeSearchPage` (open PIM, verify page), `SearchFilterPage` (the filter
  panel: name, id, status, job title, sub unit, search, reset), `SearchResultPage` (reads the table
  into objects, "No Records Found" banner)
- **data-driven:** TestNG `@DataProvider` (`EmployeeDataProvider`), so 10 `@Test` cases → many runs
- **waits:** explicit `WebDriverWait` (no fixed sleeps); `DriverFactory` = ThreadLocal ChromeDriver (headless/headed); `WaitHelper` also grabs screenshots

| TC | what it checks |
|----|----------------|
| 01 | PIM → Employee List loads (url, heading, filters, table) |
| 02 | search by name (Peter, Russel, Rebecca) |
| 03 | search by employee id (0007, 0034, 0042) → exactly 1 row |
| 04 | invalid name / id → "No Records Found", 0 rows |
| 05 | filter by job title, every row matches |
| 06 | filter by employment status |
| 07 | filter by sub unit (department) |
| 08 | multiple filters combined |
| 09 | reset clears every field back to default |
| 10 | one employee's row shows the right id, name, title, status, unit |

evidence: one screenshot per test in `SFTQA_MiniProject/screenshots/`, full table in
`SFTQA_MiniProject/TEST_CASES.md`, viva Q&A in `SFTQA_MiniProject/VIVA_GUIDE.md`.

**re-run live on 3 Dec 2026, 1 pm IST: 21 / 21 passed** (Chromium headless, 1 worker, 9.1 min against the
public demo; Shlok's own run says 3.5 min, the demo is just slow at midday).

## run it

```bash
cd SFTQA_MiniProject
mvn clean test                 # runs testng.xml, writes reports/ExtentReport.html
mvn test -Dheadless=false      # watch it drive a real Chrome
```
needs JDK 17+ and Maven (not installed on this laptop yet). the GitHub Actions workflow
(`.github/workflows/maven-ci.yml`) runs the suite on every push.

## other files here

- `capstone-guidelines-mail.md` — the capstone brief (due 10 Dec)
- snapshots of the class git-url / capstone sheet (27 Nov, 3 Dec, 9 Dec) are kept local, not in this repo: they quote classmates' rows. On 3 Dec the Team 1 repo link went in and Anshuman's capstone became **EliteXP** (6 test cases entered).
