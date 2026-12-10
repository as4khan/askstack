# GitHub shipping and CI

Use [astack-ship](../skills/astack-ship/SKILL.md) to prepare GitHub issues, milestone branches, conventional commits, and pull requests. The [runbook](../skills/astack-ship/references/runbook.md) covers approval, protected merging, and manual fallbacks.

## Setup and permissions

Use Python 3.11 or later, Git, and a current authenticated GitHub CLI for the helper's GitHub.com commands. Check the intended account with `gh auth status --active --hostname github.com` and run `ship.py preflight OWNER/REPO`. Follow your organization's SSO and token policies. For GitHub Enterprise Server or a connector-only setup, verify the equivalent evidence through the matching host's supported tools or UI.

| Operation | Access to confirm |
| --- | --- |
| Inspect issues and PRs | Repository visibility and read access to issues, PRs, and their review threads. |
| Inspect CI | Access to required check runs and commit statuses. Token permissions depend on the endpoint and credential type. |
| Write issues and dependencies | Issues write access. Adding a dependency requires at least triage access to the repository. |
| Push a milestone branch | Git transport credentials with Contents write and permission to update the exact ref. Changes under `.github/workflows/` can additionally need Workflows write or the corresponding token scope. |
| Open a PR | Pull requests write access to the target repository and access to the published head. |
| Merge | Contents write and repository permission to merge through the configured rules. The helper requires a reported Write or higher role on an active repository. |

Preflight confirms the identity and reported role of the credential making the reads. It cannot certify every token scope or future write. Check endpoint-specific access and protected branch rules, and handle permission errors without retrying under a stronger account. [GitHub REST authentication](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api) [GitHub branch protections](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## GitHub Actions

[Validation](../.github/workflows/validation.yml) runs on pushes, PRs, merge groups, and manual dispatch. It validates the skill catalog and runs installation, regression, and mocked GitHub tests on Ubuntu and Windows with Python 3.11. The workflow uses a read-only token and disables persisted checkout credentials. It has no deployment step or external review credentials. Codex profile discovery is an opt-in local test and is skipped on hosted runners without that setup.

Have a repository administrator configure the applicable ruleset to require `Validate (ubuntu-latest)` and `Validate (windows-latest)`, along with the project's required reviews and conversation resolution. Verify the exact displayed names on the first run. Requiring checks and review conversations must happen in repository settings. The workflow supplies their results. Requiring a merge queue also needs the `merge_group` trigger for its required workflows. [Required check troubleshooting](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) [GitHub Actions events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#merge_group)

An existing, approved external review app can publish a check run and review threads. Obtain the trusted app's numeric ID from its GitHub configuration or a known check run's `app.id`. Pass `--external-check APP_ID:CHECK_NAME` to require success from that app on the PR head, and inspect its findings. If it should gate every merge, require the check from that app in the ruleset. No provider is required by default. [GitHub check runs](https://docs.github.com/en/rest/checks/runs#list-check-runs-for-a-git-reference)
