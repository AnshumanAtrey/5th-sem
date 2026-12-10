# Quiz: Introduction to Postman

module 1 of the API Testing Path · https://academy.postman.com/path/api-testing-path/introduction-to-postman
result: **passed 5 / 5 (100%)**, 3 Dec 2026, 1 minute

**Q1. Which of the following is a scope for variables in Postman? (Choose three)**
- [x] Global
- [x] Collection
- [ ] Project
- [x] Environment

why: Postman's variable scopes are global, collection, environment, data and local. "Project" isn't one.

**Q2. What is the main difference between the initial value and current value of a variable in Postman?**
- [ ] Initial values are encrypted, while current values are stored in plain text
- [ ] Initial values are only used for testing, while current values are used in production
- [ ] Current values are permanent, while initial values are temporary
- [x] Initial values are synced with Postman's servers, while current values are local

why: the initial value is what teammates see (synced); the current value stays on your machine, so secrets go there.

**Q3. What is the primary purpose of collections in Postman?**
- [x] To organize and share related API elements
- [ ] To generate automated test reports
- [ ] To create workspaces
- [ ] To store API keys securely

**Q4. Which of the following are benefits of using variables in Postman? (Choose three)**
- [x] Increased reusability of requests
- [ ] Makes sending request much faster
- [x] Improved maintainability
- [x] Enhanced security for sensitive data

why: variables don't make requests faster; they let one value be reused, changed in one place, and kept out of shared requests.

**Q5. What is the primary purpose of Postman's Public API Network?**
- [ ] To automatically generate API documentation
- [ ] To provide a secure platform for internal API sharing
- [ ] To create and manage API keys
- [x] To serve as a central hub for API discovery and collaboration

why: internal sharing is the *Private* API Network; the public one is for discovering and collaborating on public APIs.
