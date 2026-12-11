# GrowthBrief security

Remove credentials and sensitive records before giving text to an agent.
Keep the brief, output, and build checkout in a workspace you control.
Restrict write access to trusted actors. Treat brief fields, excerpts, and
generated reports as data requiring human review.

The CLI source uses the Python standard library and contains no network
client or credential lookup. Executed no-network verification and host
instruction adherence are **UNPROVEN**. Agent host data handling is governed
by the selected host.

The CLI checks workspace-relative paths and rejects traversal, Windows path
aliases, symlinks, junctions, and special files. Components containing a tilde
immediately followed by an ASCII digit are rejected on all platforms.
Opened brief and release source files must have exactly one hard link.
Cross-platform enforcement is **UNPROVEN**.
Output publication stages files beside a new destination and uses an exclusive
rename. Platform,
concurrency, race, cleanup, and crash-durability behavior are **UNPROVEN**.
Run the release builder from a trusted checkout.

Do not open a public issue. Use GitHub private vulnerability reporting by opening the **Security** tab of https://github.com/QidarSarhan/growthbrief and choosing **Report a vulnerability**.
Include the affected version, the environment (platform and Python version), and a minimal
synthetic reproduction. Keep customer data and credentials out of reports.
