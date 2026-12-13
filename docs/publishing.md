# Publishing a release

This guide covers release builds, GitHub publication and public-directory
submission. GitHub availability and OpenAI directory approval are independent;
directory approval is not a prerequisite for publishing a GitHub release.
Version 1.0.0 establishes the document compatibility contract in
[document format](document_format.md#compatibility). Use the
[release notes](releases/1.1.0.md) as the GitHub release description;
[host acceptance](host_acceptance.md) records the scope and limits of the
external-machine reports.

## Local preparation

Use [developer verification](developer_testing.md) on the exact checkout to be
released. The package smoke also checks public listing text limits, portable and
Codex fallback metadata parity, bundled SVG branding, onboarding and policy
documents. These checks do not reproduce OpenAI's security scans or establish
catalog eligibility.

The source manifest is [portable plugin.json](../packaging/plugin/plugin.json).
OpenAI listing metadata lives in `extensions.com.openai.interface`; the Codex
compatibility manifest carries the same listing as a fallback. Root OpenAI
settings take precedence rather than merging with the fallback. Branding is
authored SVG under `packaging/plugin/assets`, covered by the project MIT
license. Icons have no external resources, scripts or font dependencies.

Build and verify the release, using an available Python 3.11+ interpreter.
Pick an unused version/output directory; builds do not
overwrite existing output.

```powershell
.\eng\Build-Package.ps1 -Version 1.1.0
.\eng\Test-Package.ps1 -PackagesDirectory artifacts/release/1.1.0 -PythonExecutable .\.venv\Scripts\python.exe
```

The ZIPs, `RELEASE_NOTES-1.1.0.md` and `SHA256SUMS.txt` are regenerable outputs under
`artifacts/release/1.1.0`. The archives can be built and tested before the
human commits the release preparation. Before publication, merge exactly those
reviewed sources and target that commit with the release tag. If packaged sources
change after testing, build into a fresh output directory and test the new bytes.
Do not attach an archive whose sources differ from the tagged release.

## Clean-client acceptance

Install a candidate without relying on this checkout or an older installed
skill. Start a new chat and identify the bundled application version using
`python <skill>/scripts/validated_world.py --version`, and the Python interpreter
using `python --version`. Pip-installed package metadata is not required for
these source archives. Keep the test project outside installation directories.

Exercise a technical project and a non-code project: create and browse HTML,
retrieve bounded context, propose a change, obtain a fresh reviewer allow or
block, and save only an allowed exact proposal. Cover stale reviewer bindings,
batched branch review and synthesis, question workers, publication recovery,
package replacement and the strongly discouraged dependency-skip workflow.
Use the methods in developer verification and preserve sanitized reusable
findings rather than real project data. A host without persistent process access
or fresh read-only reviewers cannot provide ordinary reviewed writes.

Record actual client/OS/version results and distinguish maintainer reports from
independent measurements. Describe host capability requirements in public
documentation and use concrete compatibility reports to guide fixes. Inspect
enabled CI results separately. Do not mark public release work complete before
the remaining publication and directory conditions are met.

## Human publication

1. Publish the reviewed sources to the existing public repository. The manifest
   policy URLs target the `main` branch's privacy, terms and support documents;
   confirm those exact pages are publicly accessible after publication.
2. Draft a GitHub release targeting the tested commit and a matching tag, such
   as `v1.1.0`. Attach the generated plugin ZIP, standalone skill ZIP, release notes and checksum
   file. Use concise release notes describing requirements and tested clients.
   The automatic repository source ZIP is not the built installable skill.
3. Download and check the attached files before publishing the release. Keep the
   version, tag, source metadata and packaged metadata consistent.
4. Use the channel instructions below. Record which listings actually shipped
   and which await eligibility, approval or a decision to defer.
5. Add the resulting public listing and release links to the README. Complete
   the canonical project's ordinary reviewed release-state transaction only
   after the advertised acceptance and publication conditions are met.

## OpenAI account owner

Request eligibility first. The existing public plugin is skills-only.
The [submission rules](https://developers.openai.com/plugins/deploy/submission)
exclude adding MCP to that listing. The [local submission guide](https://developers.openai.com/plugins/deploy/desktop-only)
requires a separate organization allowlist before normal review. Keep the
existing listing available while confirming the route and name with OpenAI.
There is no reason to take it down to distribute through GitHub.

Find the organization ID at `https://platform.openai.com/settings/organization/general`.
Send this privately to your OpenAI representative. If you have no contact,
ask [Support](https://help.openai.com/en/articles/6614161-how-can-i-contact-support)
for routing. Support approval is not guaranteed.

> I maintain ValidatedWorld, currently listed at
> `https://chatgpt.com/plugins/plugins_6ac820d4c0748191aab0d339b30b6a60`.
> Can you confirm eligibility and enable local stdio MCP submissions for
> organization [organization ID]? Our desktop plugin runs a bundled Python
> server with local HTML storage and no network listener or credentials.
> Can we preserve our public name and listing, or should we submit a new
> plugin with a distinct identifier?

After confirmation and clean desktop testing, open
`https://platform.openai.com/plugins`. Follow the current local route
**Create plugin → Skills only → Upload ZIP**, using the MCP plugin ZIP from
`artifacts/release/1.1.0`. Verify publisher identity, icons and live policy
URLs. Resolve scan findings, submit and publish after approval. If a different
identifier is required, update and revalidate that package before submission.
Keep the accepted listing description verbatim.

An optional **existing listing only** build lives separately at
`artifacts/skills-only/1.1.0/validated-world-plugin-1.1.0.zip`.
It omits server registration and retains the terminal skill. Do not mix its
same-named archives or checksums with the main release. Build and verify with
`-SkillsOnly` as described in developer verification. Confirm current desktop
execution requirements with OpenAI before any update.

## Additional channels

The repository marketplaces use the source root, including `src`, so merging
the tested files is the distribution step. See [install commands](release_distribution.md#github-copilot-and-claude-code).
Prepare optional uploads from the repository root. Use fresh output paths.

```powershell
python eng/build_companions.py artifacts/release/1.1.0 artifacts/submissions/1.1.0
python -m pip wheel --no-deps --wheel-dir artifacts/submissions/1.1.0 .
```

- **Copilot CLI** uses `.github/plugin/marketplace.json`, root `plugin.json`
  and `mcp.json`. The VS Code manual configuration is in the install guide.
  Check the [CLI reference](https://docs.github.com/en/copilot/reference/cli-plugin-reference)
  and [GitHub MCP catalog](https://github.com/mcp) separately. Publishing
  repository metadata does not guarantee catalog inclusion.
- **Claude Code** has a repository marketplace and a separate
  `validated-world-claude-1.1.0.zip` in the submissions folder. Extract it,
  run `claude plugin validate <extracted-folder> --strict`, and check the
  [directory requirements](https://code.claude.com/docs/en/plugins/publish).
  Use an eligible paid account at `https://claude.ai/directory/manage`.
  Confirm local component eligibility and available app surfaces in the
  portal. Directory submission and the official CLI marketplace are separate.
- **MCP Registry** uses [server.json](../server.json) and the matching README
  ownership marker. Confirm control or availability of `validated-world` on
  PyPI and of the GitHub namespace before uploading. Inspect the wheel,
  run `python -m twine check artifacts/submissions/1.1.0/*.whl`, then publish
  that wheel from the owner account. After PyPI availability, test
  `uvx validated-world@1.1.0 mcp` with an MCP client. Use the official
  [publisher](https://modelcontextprotocol.io/registry/quickstart), run
  `mcp-publisher login github` and `mcp-publisher publish` from the root.
  Confirm the listing and launch arguments. [PyPI ownership rules](https://modelcontextprotocol.io/registry/package-types)
  apply. Never upload a project document or account credentials.
- **Agensi** currently [excludes installed plugins and MCP settings](https://www.agensi.io/docs/what-you-can-sell).
  Ask the contact whether local servers have a separate program. Otherwise
  offer only the optional text skill `validated-world-impact-review-1.1.0.zip`.
  Suggested listing name is **ValidatedWorld Impact Review**. It reviews
  supplied decisions and produces a cited change plan. It does not install
  the server, write a graph or grant approval. Confirm pricing and terms
  yourself before submission.

## Submission walkthrough

Use the [workshop example](release_distribution.md#example-of-one-scoped-proposal)
in an empty project. Show creation, dependency retrieval and one reviewed
save. Change the end time, show the stale schedule and the corrected exact
review. Demonstrate that missing approval prevents publication. Verify the
final HTML in a browser. Explain that reviewers run on the host and that
the standard plugin launcher needs Python 3.11+ on PATH. Never supply a real
customer project, keys or a fabricated decision for a demonstration.

Additional official references

- [OpenAI packaging](https://developers.openai.com/plugins/build/plugins)
- [OpenAI submission and metadata](https://developers.openai.com/plugins/deploy/submission)
- [OpenAI plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines)
- [GitHub releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
