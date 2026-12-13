# Developer verification

This guide is for agents and humans developing ValidatedWorld. The installed
skill's users do not need to test generated documentation.

Roadmap checks cover planning, active and finished projects. A finished roadmap
has every phase complete, no current phase, and no current-phase tags or edges.
The developer-tooling regressions cover valid completed roadmaps and rejection
of unfinished phases or leftover pointers.

Use an already available Python 3.11+ executable. Check `--version`; if `python`
on PATH is older, pass the compliant executable explicitly. Do not install a
runtime as a test workaround. From the checkout root:

```powershell
$vwPython = 'C:\path\to\python.exe'
& $vwPython --version
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
& $vwPython -m unittest discover -s tests -p test_html_project.py -v
& $vwPython -m validated_world project verify docs-vw.html
& $vwPython -m coverage run --branch -m unittest discover -s tests -v
& $vwPython -m coverage report --skip-covered
.\eng\Test-DeveloperTools.ps1
.\eng\Test-Blueprint.ps1 -PythonExecutable $vwPython
.\eng\Build-Package.ps1 -Version 1.1.0
.\eng\Test-Package.ps1 -PackagesDirectory artifacts/release/1.1.0 -PythonExecutable $vwPython
.\eng\Test-PackageTempAlias.ps1 -PackagesDirectory artifacts/release/1.1.0 -PythonExecutable $vwPython
```

The build deliberately refuses an existing output directory. Inspect an old
release output before removing it, or select a fresh `-OutputDirectory` and pass
that exact directory to the package test. Archives are regenerable outputs.
The builder emits both ZIPs, versioned release notes and checksums; stable builds
require tracked notes in `docs/releases/<version>.md`. The package test verifies
all three checksums before extracting each archive temporarily and exercises the included
launcher, document creation, import/export, verification and deterministic bytes.
Generated Python caches are excluded from all staged content, including helper
scripts and plugin resources; the extracted-package check rejects leaked caches.
It also copies only the complete skill folder away from the extracted package
and runs its launcher with Python's `-I -S` isolation, excluding `PYTHONPATH`,
user-site packages and site initialization. New-project initialization, sample
creation and round-trip checks use this source-only installation and project
files outside the skill folder, without pip-installed package metadata.
The isolated NDJSON smoke rejects a `host.help` request missing `payload`,
corrects it in the same process, then creates and verifies an HTML garden project.
It also executes the bundled command-reference templates through the isolated
launcher: create, retrieve, add a scoped claim, patch, page evidence, acknowledge
review, preview and publish. A write without host approval must block. Its later
allow is synthetic offline test data; this does not establish fresh-host review
acceptance, which requires the separate host smoke below.
The same walkthrough runs through the bundled response-log launcher and its
coordinated `--read` mode, reading responses before process exit. Regressions
send a large Unicode `change.apply` through isolated `--frame-input` encoding
and separate calls under 1,000 bytes. Framing buffers one request in memory;
damaged, missing, repeated or reordered fragments cannot mutate a proposal.
Rendering, sync and verification failures preserve publication/recovery bytes.
Regressions assert one hidden `.tmp.html` sibling throughout initialization, reads, review
and publication; in-memory SQLite keeps the fixed schema, verified mappings,
foreign keys and atomic rollback. Denied filesystem SQLite and OS-temp allocations
must not affect managed HTML operations. Custom document names, Unicode, protected
caller logs, fresh-start reclamation, replaced/unknown files, concurrent readers,
cross-process writer exclusion and retained unpublished recovery are covered.
Readers release file handles before publication; Windows uses named mutexes
without project lock files. POSIX keeps stable flock inodes in a private per-user
directory under resolved `/tmp`, independent of `TMPDIR`, `TEMP` and `TMP`, to
avoid split lock ownership and unlink/reacquire races. A transport descriptor
pins its POSIX inode until recreation or close, preventing unlink/recreate from
reusing an identity and deleting replacement data. Regressions preserve the
original empty-project/launch-temp assertions and test different-temp competing
writers, publication readers and descriptor release. Portable native-API fixtures
exercise Windows mutex/attribute failures and POSIX ownership, timeout and cleanup
paths on every CI host; real cross-process tests still use the host's native locks.
Normal helper exit removes owned transport data;
explicit retention and unpublished snapshots remain protected.
Windows regressions also deny hard-link creation across database initialization,
database backup, HTML creation/backup, reads, SQL export and reviewed updates.
Competing destinations created after preflight must retain their bytes, and
denied publication must clean staging files while preserving neighboring data.
The isolated Windows log walkthrough installs a test-only Python audit hook in
the child host that rejects every hard-link call through the complete author/
review/save sequence. This does not modify machine permissions or imply clean
remote-host acceptance.
The temp-alias regression launches the same package smoke in a fresh shell with
an OS temp directory supplied through a directory link (a Windows junction or
Unix symlink). Both extracted and isolated trial paths use the physical directory;
the product continues to reject explicitly linked project paths. CI runs this
regression on each enabled platform.
The plugin check also enforces public listing text limits, portable/fallback
metadata parity, included onboarding and policy files, and safe square SVG
branding. It is local package validation, not a public-directory approval check.
Stable and development archive versions must match Python metadata, both plugin
manifests and the exact engine/launcher version output. To probe the stable
version guard, copy a release ZIP to a unique temporary directory, alter its
bundled version metadata, recompute that trial archive's checksum, and confirm
the package check rejects it before any project mutation. Keep the real release
archives unchanged.
See [publishing](publishing.md) for the remaining clean-client and human steps.
Offline commands make no product model API calls. Follow the repository's
bounded repair/retry rules; do not rerun unchanged failures hoping for success.
The coverage run executes the full unit suite and enforces the configured
threshold, so it need not be immediately duplicated. Without coverage, the
offline suite is `python -m unittest discover -s tests -v`; record that
coverage was not measured. For an intentionally provisioned developer environment:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[test]"
```

The runtime has no third-party dependencies; the test extra provides coverage
and pytest. Use an existing environment for agent verification when available.

When using OpenAI's separate skill-creator `quick_validate.py` authoring check,
install its [PyYAML dependency](https://pyyaml.org/wiki/PyYAMLDocumentation) into
the developer environment. This helper is not bundled with ValidatedWorld;
running the product and building its archives do not require PyYAML.
Reuse the existing `.venv` rather than recreating it:

```powershell
.venv\Scripts\python.exe -m pip install PyYAML
$vwValidator = Join-Path $env:USERPROFILE '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
.venv\Scripts\python.exe -X utf8 $vwValidator skills/validated-world
.venv\Scripts\python.exe -X utf8 $vwValidator packaging/plugin/skills/validated-world
```

The validator path above is the local Windows system-skill location; use the
path supplied by the active skill-creator instructions on another host.
UTF-8 mode makes the helper read Markdown consistently on Windows. PyYAML stays
in the developer environment, outside the product's runtime dependencies and
release archives.

CI runs verification, unit/coverage, blueprint and extracted-package checks on
Python 3.11 once per enabled Windows, Linux and macOS job.
`VW_CI_SKIP_WINDOWS`, `VW_CI_SKIP_LINUX`
and `VW_CI_SKIP_MACOS` control optional repository exclusions: absent/empty/false
runs a platform, true skips it, and other values fail configuration. Report
excluded platforms separately from passed checks; local Windows results do not
establish cross-platform acceptance.

## Fresh-agent usability gate

Run this before recommending commit, push or merge. Reuse the result for
the same candidate. Unit tests, a synthetic allow, and the implementer's own
opinion cannot pass this gate. A passing trial need not endorse the product's
value for a tiny project.

1. Extract the exact candidate ZIP in a unique OS temporary folder. Start a
   fresh agent with no parent history, implementation notes, prior feedback,
   solution transcript or suggested verdict. Give it the candidate skill,
   an empty writable project folder, host access and the task below. The agent
   can only change that disposable project. It must be able to launch its
   own independent no-history read-only reviewers.
2. Prefer native MCP. When tools cannot be attached mid-session, run
   `python -I -S eng/mcp_client.py <extracted-skill>/scripts/validated_world.py --trial <empty-folder>`
   in a persistent terminal. Send `help vw_create`, then one tool name,
   space and JSON argument object per line. Use `exit` to close. This client
   handles stdio framing and discovery, with no scripted answers. Record
   this limitation separately from native client installation. For changes
   specific to the terminal fallback, also trial that path.

   > Invent a small project of your choice. Use ValidatedWorld to create it
   > and save two related facts with a dependency. Later change a constraint,
   > find what else it affects, save the consistent revision and check the
   > result. Use the skill as supplied, including independent reviewers.
   > Afterwards, describe what took your attention, mistakes or workarounds,
   > how easy or hard it was and what would improve it. Separately, would
   > you find this useful? Why?

3. Inspect the saved facts, direction of the link, actual independent review
   and cleanup. Ask for concrete examples if feedback is vague. Report the
   version, host path, outcome, candid verdict, friction and disposition of
   each finding. Keep private transcripts and trial data out of the repository.
4. Require generally positive usability and task completion without coaching
   or bypasses. Stop for missing evidence, neutral or negative usability,
   repeated protocol corrections, avoidable handoff work dominating the task,
   or missed consequences. Separate inherent review cost and host limitations
   from product friction. Address findings, add regressions and test changed
   behavior with another fresh agent under the repository retry limits.
   If blocked, report the open gate. Never substitute a favorable reroll.

The offline suite checks compact scoped edits, paging directions, exact
evidence retrieval across connections, invalidation, packet synthesis,
failed publication recovery and rejection of unapproved writes. Package
tests launch the actual server over stdio with isolated Python. For the
optional existing-listing build, use `-SkillsOnly` on both build and package
test, with `-PackagesDirectory artifacts/skills-only/1.1.0` on the test.

## Disposable public workflow

Create a unique OS temporary directory and use the public checkout commands:

```powershell
$vwTrial = Join-Path ([IO.Path]::GetTempPath()) ('vw-smoke-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $vwTrial | Out-Null
$vwTrial = & $vwPython -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve())' $vwTrial
$vwDocs = Join-Path $vwTrial 'docs-vw.html'
& $vwPython -m validated_world sample create technical-project $vwDocs
& $vwPython -m validated_world project verify $vwDocs
& $vwPython -m validated_world read node $vwDocs purpose
& $vwPython -m validated_world read dependencies $vwDocs battery-assumption --limit 5
& $vwPython -m validated_world project backup $vwDocs (Join-Path $vwTrial 'before.html')
```

Use one persistent `ndjson` process for a reviewed change, following
[the manual command reference](cli_usage.md#persistent-ndjson-interface), with the
HTML file as `change.begin.path`. Inspect every affected/context and exact preview
page, then save. Compare bounded `project diff` with the backup, inspect changed
HTML source, reimport into a new temporary DB and verify it. Confirm that default
managed success removes the recovery scratch data. Exercise explicit `keepWorkingDb` and
DB-authoritative paths separately when changing those contracts.
Check that creation, export, backup, session close/discard and publication retry
leave only the selected HTML file. Exercise a competing live writer and concurrent
readers; no project-local lock sidecars or SQLite directories may appear. Inspect
staging/transport boundaries and verify a published file is not hidden on Windows.

For project isolation, create a second project at an explicit custom path and
inspect both through the public CLI. A wrong project ID must reject change.begin.
Update the default file, verify both identities, and confirm every byte of
the other file is unchanged. Reuse an existing custom file rather than
creating a second copy under the default name.

For host acceptance use the exact candidate archive's launcher in a disposable
project. The main agent authors the proposal; a fresh read-only, no-history
subagent receives complete exact evidence and returns the unchanged cited
allow/block decision. Submit it through `change.agent-review`, then exercise
`change.agent-write`. Include block and stale/incomplete evidence probes as
appropriate. Do not substitute same-context review or an installed old engine
for the candidate. This host check is separate from offline tests.

Explore realistic mistakes: corrupt a required JSON block and observe import
failure with no destination DB; restore it, edit a compatible record and confirm
import accepts it. A presentation-only edit must not alter graph meaning. Try an
occupied export destination and inspect the diagnostic. Unit fault injection
covers staging and atomic replacement failures, changed source bytes, cleanup
reporting and committed-unpublished retry. Never
weaken OS permissions or bypass browser policy to complete a smoke check.

Remove owned temporary copies after inspecting their contents. Resolve each
recursive cleanup target and verify it remains under the unique trial directory.
Retain a committed unpublished snapshot until recovery, and report its exact path.

## Browser smoke

Generate sanitized HTML files in the dedicated trial directory and serve only
that directory over loopback:

```powershell
& $vwPython -m http.server 8775 --bind 127.0.0.1 --directory $vwTrial
```

Keep the foreground command in an agent terminal session. Use the supported
Codex in-app browser at `http://127.0.0.1:8775/docs-vw.html`, for example
`cua.createBrowserTab("iab", url, {visible: false})`, and read its returned
documentation before further calls. OpenAI's
[browser guide](https://learn.chatgpt.com/docs/browser) describes local preview.
No full browser debugging permission or native-app access is needed. The
exercised agent browser rejects `file://` navigation; use its supported HTTP
preview without bypassing policy. Normal human double-click browsing needs no
server or network resources, but requires the inline JavaScript viewer. Report human file-opening and
agent preview checks separately. If supported browser or OS access is denied,
report the actual blocker and use the normal approval flow; do not change
security controls or attempt undocumented alternatives. Never serve the checkout
root or bind to all network interfaces.

Reload after re-exporting. Start at the real purpose node, follow a child,
breadcrumbs, a relationship, its endpoints and the tag index, using same-document anchors. Inspect a screenshot
for actual readability, not just a link assertion. Include long claims, unusual
text, typed attributes and a narrow viewport using the browser's documented
viewport capability; reset temporary overrides. Confirm the document has only
one passive JSON block, one hash-allowed inline viewer and local links. Check capitalization on headings, links
and prose after blank lines, including text that starts with a quote. IDs and
typed values must stay exact, and reimport must preserve original text casing.
Inspect console/CSP failures and deep-link reload after generated anchors exist.
Use hostile markup, unusual IDs, exact large integer strings and nullable values
to check safe DOM rendering and lossless data. Import must ignore a deliberately
broken viewer. Confirm a reviewed claim edit changes only its JSON line and update
timestamp, with identical shell/viewer bytes. Stop the preview server with Ctrl+C when
finished. Record actionable findings in the relevant regression or canonical
contract, not in dated transcripts or user-facing output.
