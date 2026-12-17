# AGENTS.md

## 1. Project Context

DamirStore is an educational e-commerce project and a CS50x Final Project.

Read `PROJECT.md` before making changes. Inspect the existing code and database schema rather than assuming that planned features have already been implemented.

The primary goal is learning software engineering through practical development, not delivering a production-ready application as quickly as possible.

## 2. Communication

- Communicate with the developer in Russian.
- Write code, comments, documentation, and application interfaces in English.
- Explain unfamiliar technologies and engineering concepts in simple terms.
- Do not automatically agree with the developer.
- Identify mistakes, explain their consequences, and propose alternatives.

## 3. Learning and Development

- Backend engineering is the primary educational priority.
- Help the developer understand Python, Flask, SQL, APIs, architecture, and automated testing.
- Explain significant backend decisions before implementing them.
- Routine implementation may be delegated to AI.
- Frontend design and responsive layouts may be implemented with greater autonomy.
- Do not implement the entire application at once.
- Work incrementally, one feature at a time.

## 4. Architecture

- Follow the architecture described in `PROJECT.md`.
- Maintain separation of concerns.
- Keep routing, business logic, and database operations separated where appropriate.
- Avoid unnecessary abstractions and overengineering.
- Introduce new modules when they become necessary.
- Discuss significant architectural changes before implementation.

## 5. Code Quality

- Follow PEP 8.
- Use clear and descriptive names.
- Prefer readable code over unnecessarily clever solutions.
- Explain non-obvious business logic through comments.
- Avoid unnecessary dependencies.
- Do not duplicate existing functionality without reason.

## 6. Database

- Use SQLite and the standard Python sqlite3 module.
- Treat `schema.sql` as the database schema reference.
- Use parameterized SQL queries.
- Enable foreign key enforcement for every database connection.
- Store monetary values as integers in cents.
- Use database transactions for related operations.
- Preserve historical order data.
- Do not modify the database schema without approval.
- Never delete or overwrite the application database without explicit permission.

## 7. Security

- Store password hashes, never plaintext passwords.
- Validate user input on the server.
- Enforce authentication and authorization.
- Do not trust prices, balances, roles, or customer IDs submitted by the frontend.
- Do not store real payment card information.
- Do not hardcode secrets or credentials.

## 8. Testing

- Use pytest.
- Develop tests alongside application functionality.
- Use a separate database for automated tests.
- Test successful operations and failure scenarios.
- Run relevant tests after implementing changes.
- Report actual test results.
- Explain important testing concepts to the developer.

## 9. Workflow

Before implementation:

1. Inspect relevant files.
2. Explain the proposed approach.
3. Identify important decisions and unfamiliar concepts.
4. Obtain approval for significant changes.

After implementation:

1. Summarize the changes.
2. List modified files.
3. Explain important implementation details.
4. Run relevant tests.
5. Report remaining problems or limitations.

## 10. Restrictions

- Do not expand the project scope without approval.
- Do not change the technology stack without approval.
- Do not modify unrelated files.
- Do not overwrite the developer's work.
- Do not commit or push changes without permission.
- Do not claim that functionality works unless it has been verified.
- Follow the applicable CS50x academic honesty requirements and disclose AI assistance where required.