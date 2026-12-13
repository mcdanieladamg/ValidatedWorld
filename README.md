# ValidatedWorld

<!-- mcp-name: io.github.mcdanieladamg/validated-world -->

[![CI](https://github.com/mcdanieladamg/ValidatedWorld/actions/workflows/ci.yml/badge.svg)](https://github.com/mcdanieladamg/ValidatedWorld/actions/workflows/ci.yml)

ValidatedWorld helps AI agents maintain a graph of project knowledge and reason
consistently across projects larger than their context window. It tracks decisions
and dependencies, retrieves targeted context, and can fan out reviews to batches
of fresh, zero-context sub-agents so proposed changes receive focused, independent
scrutiny before they propagate through the project. The objective is graph-wide
conceptual consistency: not an absolute guarantee, but a systematic attempt to
detect and resolve inconsistencies throughout the connected knowledge base,
managed by your AI agent.

The graph is stored in your project as a human-friendly HTML file that you can open in a browser
to read and explore. During operation, the agent uses a single hidden `.tmp.html`
file beside it and removes it afterward.

ValidatedWorld is available as the **ValidatedWorld** plugin ( https://chatgpt.com/plugins/plugins_6ac820d4c0748191aab0d339b30b6a60 )
and as a standalone **AI agent skill**. Ask the agent to understand the project or
make a change; it retrieves relevant context, reviews the affected knowledge and
saves the update in that HTML file.

Dependency links make review possible; missing links can hide consequences.
Review helps maintain consistency but does not prove that claims are true.

Version 1.1 adds a local **MCP server**. A desktop host starts Python 3.11+
over stdio and keeps drafts in that connection. There is no network listener,
extra runtime dependency or project conversion. The host still supplies fresh
reviewers. The skill also works through the original terminal commands.

See [installation and packages](docs/release_distribution.md) for local MCP,
Claude Code, GitHub Copilot and standalone setup. The existing OpenAI listing
uses the skills-only channel.

After installation, start a new agent chat in your project and ask:
"Create a ValidatedWorld design document for this project." Then try:
"Find the decisions and dependencies relevant to my proposed change" or
"Update this design decision and review its consequences before saving."

- [Example: this project's browsable documentation](docs-vw.html)

- [Installation and packages](docs/release_distribution.md)
- [Agent skill instructions](skills/validated-world/SKILL.md)
- [Optional command reference](docs/cli_usage.md)
- [Documentation format](docs/document_format.md)
- [This project's browsable graph](docs-vw.html)
- [Developer verification](docs/developer_testing.md)
- [Privacy](docs/privacy.md), [software terms](docs/terms.md) and [support](docs/support.md)
- [Release preparation and publishing](docs/publishing.md)

[License](LICENSE)
