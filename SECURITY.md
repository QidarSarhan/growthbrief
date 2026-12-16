# GrowthBrief security

Remove credentials and sensitive records before giving text to an agent.
Keep the brief, output, and build checkout in a workspace you control.
Restrict write access to trusted actors. Treat brief fields, excerpts, and
generated reports as data requiring human review.

The CLI uses the Python standard library and contains no network client or credential lookup. Run the synthetic demo with networking denied to check terminal behavior. To check host handling, run a synthetic brief containing inert instruction-like text and inspect what the host reads and retains.

The trust boundary is the resolved working directory. The CLI cannot verify
whether the route used to enter it passed through links or junctions.
Choose a trusted workspace and control access to its ancestors.
Below that boundary the CLI checks workspace-relative paths and rejects traversal, Windows path
aliases, symlinks, junctions, and special files. Components containing a tilde
immediately followed by an ASCII digit are rejected on all platforms.
Opened brief and release source files must have exactly one hard link.
Keep inputs stable during reads. Size and timestamp checks can detect changes
but cannot guarantee a snapshot in a hostile workspace.
Run the filesystem cases on the target workspace with `python -I -W error -m unittest discover -s tests -p test_security.py`.
Output publication stages files beside a new destination and uses an exclusive rename. The filesystem tests cover ordinary publication and selected failure cases. For crash durability, interrupt publication on disposable synthetic data and inspect the destination and staging files before retrying.
Run the release builder from a trusted checkout.

Do not open a public issue. Use GitHub private vulnerability reporting by opening the **Security** tab of [repository](https://github.com/QidarSarhan/growthbrief) and choosing [**Report a vulnerability**](https://github.com/QidarSarhan/growthbrief/security/advisories/new).
Include the affected version, the environment (platform and Python version), and a minimal
synthetic reproduction. Keep customer data and credentials out of reports.
