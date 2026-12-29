# gladius.systems

Static EN and RU pages and five assets. Only public/ enters the ZIP.
The existing blog, paper.css, robots, sitemap and other routes remain separately served.
Never replace the shared document root. The baseline is the local cae-158 candidate pair
and preview assets compared against public HTTPS with CDN email markup excluded.

## Checks
Use Python 3.12 and Node on Linux. Run `python -m pip install -r requirements.txt`,
`python check.py`, then `python ops/test_release.py website-local.zip`.
The last command uses temporary symlinks and a simulated failing probe. No production access.
New files require explicit review in both allowlists. PR runs have read-only checkout,
no deployment environment and no uploaded deployment artifact.

## Before enabling CD
Keep WEBSITE_PRODUCTION unset. Require reviewed PRs to main with validate passing,
protect workflow changes, disable fork write tokens and fork secrets.
Only a push matching the merge SHA of a merged PR into main can reach publish.
Use merge commits or squash. Re-run all jobs together to regenerate the artifact.
Use a protected website-production environment limited to main with required reviewers.
If protections are unavailable, leave production disabled.

With separate server authorization, first snapshot the origin files and routing, test
restore and verify a staging host using a separate account, key and test URL.
Install ops/release.py outside the writable directory, owned by root. Restrict a dedicated
website-deploy key via authorized_keys using
`restrict,command="/usr/bin/python3 -I "$OPERATOR_SCRIPT""`.
No sudo, interactive login, forwarding or access to other services.
Give the account write access only to the private release directory. Use umask 022.
Seed releases/<40-hex-baseline> with verified origin copies of the seven files.
Set current to a relative symlink releases/<40-hex-baseline>. Serve only the seven exact
paths through current. Keep other routes intact. Test CDN caching, HTTPS, login restrictions,
failed probes and manual rollback in staging before any production cutover.
Use environment secrets WEBSITE_KEY and WEBSITE_KNOWN_HOSTS (independently verified host key),
environment variable WEBSITE_HOST and finally repository variable WEBSITE_PRODUCTION=enabled
only after explicit authorization. No secret belongs in Git.

## Rollback
Disable WEBSITE_PRODUCTION and stop pending deployments. Failed HTTPS comparison automatically
restores the previous symlink. Read previous from the deployment log. With the dedicated
identity and pinned host key, run `ssh website-deploy@HOST "rollback PREVIOUS_40_HEX_SHA"`.
Check / and /project/ru/ and five assets over public HTTPS, plus the unchanged /blog/idea/.
If the origin has not been onboarded, this command is inapplicable. Restore only through
the existing operator's origin backup. Never deploy a CDN response as origin HTML.
