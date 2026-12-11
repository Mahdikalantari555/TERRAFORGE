# Autonomy and Safety Policy

## Allowed by default
- Read repository files and public documentation.
- Create branches and make scoped source, test, example, and documentation changes.
- Run local tests, static checks, benchmarks, and examples.
- Create coherent commits and prepare pull requests.
- Update work-item status and evidence.

## Requires maintainer approval before integration/action
- Public API or serialization-format breaking changes.
- New mandatory dependencies or substantial license implications.
- Changes to core scientific equations or model maturity claims.
- Changes to CI trust boundaries, permissions, security policy, or release workflow.
- Any operation that deletes or migrates user data.

## Never autonomous
- Read, expose, or commit secrets or credentials.
- Change repository ownership, collaborators, permissions, branch protection, billing, or organization settings.
- Publish releases, deploy services, or publish packages.
- Force-push, rewrite shared history, or push directly to main.
- Disable or weaken quality/security checks to obtain a green status.

## Stop conditions
Stop the affected action and report the evidence if scope is ambiguous, credentials are required, destructive changes are proposed, tests cannot establish safety, or an R2/R3 decision is unresolved. Continue unrelated safe tasks only if they do not depend on the blocked decision.
