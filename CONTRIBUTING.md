# Contributing to SocialPulse

Thank you for contributing to SocialPulse.

## Branch & Pull Request Workflow

1. Create a feature branch from `main` using a descriptive prefix:
   - `feat/<scope>` for new features
   - `fix/<scope>` for bug fixes
   - `test/<scope>` for test suites
   - `docs/<scope>` for documentation
   - `ci/<scope>` for CI/CD workflows
   - `chore/<scope>` for maintenance and scaffolding
2. Keep each pull request focused on a single cohesive objective.
3. Add or update unit/integration tests for every code change.
4. Run quality checks before opening a PR:
   - Backend: `pytest` and `ruff check .`
   - Frontend: `npm test` and `npm run build`
5. Open a PR against `main` with a clear title, summary, and test notes.

## Code & Data Ethics

- Do not commit secrets, API keys, or `.env` files.
- Do not fabricate metrics, benchmarks, or live social media records.
- Clearly label any synthetic datasets used for development or testing.
- Respect external platform terms of service and privacy guidelines.
