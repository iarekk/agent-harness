# 0001: Share the workflow, pin the runner

**Decision:** Load one Copilot CLI plugin across projects.
Vendor the single-file Python runner into each project and commit the generated config and project docs there.

Copying the full harness as a template makes every prompt improvement a separate sync.
A shared-only runner would make a project's checks depend on whoever last updated a global installation, and private CI would need credentials to fetch it.
Vendoring the small execution contract while sharing the human-facing roles makes upgrades explicit without copying all workflow text.

Python 3.10 and its standard library avoid a Node, .NET, or other application runtime dependency.
Stack-specific checks remain argument arrays in project config.
The plugin is deliberately Copilot-specific; the engine is not.
The floor is the oldest Python that GitHub's latest Ubuntu runner can install, so CI tests it; it was 3.9 until that runner dropped 3.9.
Reconsider packaging if the engine stops being a small, reviewable file or projects need independently evolving extensions.
