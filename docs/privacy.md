# Privacy

ValidatedWorld is open-source local software published by Adam McDaniel. It has
no publisher-operated application server, user account, telemetry, advertising,
or built-in model API client. Its Python application does not upload project
documents or review evidence to the publisher.

## Project data and purpose

The software reads and changes project knowledge selected by you and your agent:
titles, claims, decisions, evidence, relationships, tags and typed attributes.
These records may contain personal information if you put it in your project.
Their purpose is documentation, retrieval and review of proposed changes.

The local MCP server communicates over its host's standard input and output.
It opens no network port. By default it accepts absolute local HTML paths
accessible to its process. Configure `--root` to restrict it to a project
directory. Only connect hosts you trust with that access.

The selected HTML document normally holds durable project data. Managed SQLite
runs in memory. Drafts and approvals belong to the author connection. One
hidden `.tmp.html` sibling can hold exact review pages for independent local
readers and a committed snapshot during publication. Review keys check content
integrity. They are not access controls or encryption. Successful publication
or graceful discard normally removes the sibling. Interrupted sessions can
leave data there. Preserve unpublished recovery until publication succeeds.
Exports, backups, retained databases and command output can create copies.
User-created documents and copies remain until you delete or replace them.

## Agent hosts and recipients

Your agent reads project records and sends selected context to its reviewers.
The host may process this material locally or through its model providers and
connected services, and may retain chats, tool output or logs. Those recipients,
retention periods, usage charges and data controls depend on the host and your
configuration. Installing this skill does not change the host's policies.
Project folders may also be synchronized, backed up or committed through tools
you use separately. The publisher does not receive those copies through the
ValidatedWorld application.

## Your controls

Choose which project the agent can access, use the host's permission and data
controls, inspect proposed changes, and keep backups where appropriate. You can
inspect or delete your project documents, exported evidence and retained local
copies. Uninstalling the skill does not delete project documents. Local deletion
does not delete host chat history, remote backups or version-control history;
manage those through their respective services.

Do not put credentials in the graph or include secrets or personal project data
in public support reports. If you choose to open a GitHub issue, GitHub receives
and handles that report under its own policies, and a public report can be read
by the publisher and other visitors. See [support](support.md) for a minimal,
sanitized reporting method. Privacy questions can use the same support channel.
