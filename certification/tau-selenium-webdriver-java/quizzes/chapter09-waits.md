# Chapter 9 — Waits

result: **passed, 50 credits** (Q10 wrong on first try → corrected on 2nd)

**Q1. What does implicitlyWait(5, SECONDS) do?** → Waits up to 5s any time an element it needs isn't already present
**Q2. Which class allows explicit waits?** → WebDriverWait
**Q3. Explicit waits always wait the entire timeout.** → False (they return as soon as the condition is met)
**Q4. Which wait strategy lets you specify the condition to wait for?** → Explicit
**Q5. Which class notes the type of condition to wait for?** → ExpectedConditions
**Q6. Method to wait for an element to disappear** → `invisibilityOf()`
**Q7. If the element is still not found after the timeout** → An exception is thrown (TimeoutException)
**Q8. Advantage of fluent waits** → Fluent waits give you more flexibility
**Q9. Fluent waits let you ignore exceptions while polling.** → True
**Q10. Selenium provides a method to wait for the page to completely load.** → **True** (first-try mistake was False; `get()` blocks until load and `pageLoadTimeout` configures it)
**Q11. setScriptTimeout() sets the max time for ________** → asynchronous JavaScript code to execute
