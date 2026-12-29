# gladius.systems

Official sources for [gladius.systems](https://gladius.systems/).
Submit changes through [pull requests](https://github.com/GladiusSystems/website/pulls).

## License and contributions

[MIT](LICENSE) covers code and technical documentation. All rights to site copy,
translations, articles, graphics, icons, logos and branding are reserved.
See [contribution guidelines](CONTRIBUTING.md) for translations and design.

The complete static origin lives in public/. The release ZIP contains exactly 14 files,
including /blog/idea/, robots, sitemap, older styles and artwork. Redirects and 410
responses remain in the existing web server configuration, outside this repository.

## Validation
Use Python 3.12 and Node on Linux. Run `python -m pip install -r requirements.txt`,
`python check.py`, then `python ops/test_release.py website-local.zip`.
The staging test serves all files on loopback, injects a failure after a content change
and verifies automatic and manual rollback. New assets require both allowlists to change.
For a new installation, supply root-owned site-root and releases-root links next to the script.
The server command is separately installed and owned by root. Changes to it require
a new staging run and a controlled operator update.

## Release
Use a PR to protected main and wait for validate. The release job is restricted to GladiusSystems/website. Only a merged PR whose merge SHA matches the
current main commit can publish. PR jobs have read-only checkout and no production secrets.
The website-production environment allows branch main only. WEBSITE_KEY, WEBSITE_KNOWN_HOSTS and WEBSITE_HOST are environment secrets.
The repository switch WEBSITE_PRODUCTION must equal enabled. Re-run all jobs
together to regenerate the artifact for the new attempt.

The restricted website-deploy SSH key only accepts publish and rollback. No sudo,
Docker access, forwarding or interactive login. Version directories are under
the private release directory/releases. The static container has a read-only bind mount.
Assets are replaced individually by atomic rename on the same filesystem, HTML last.
Identical bytes are skipped. The entire directory is not swapped in one operation.
Drift from the previous release blocks deployment. HTTPS probes compare all paths
with CDN email markup normalized. Failed probes restore the previous files.
An interrupted process or host failure may require manual rollback.

## Operator rollback
Disable WEBSITE_PRODUCTION and stop pending releases. Find the previous successful 40-character SHA in the deployment history. On the VPS using the authorized operator account, run

    runuser -u website-deploy -- env SSH_ORIGINAL_COMMAND="rollback PREVIOUS_SHA" /usr/bin/python3 -I "$OPERATOR_SCRIPT"

Use the actual SHA in place of PREVIOUS_SHA. The command checks public HTTPS.
Also verify /, /project/ru/, /blog/idea/, /ru/ redirect and /manifesto/ gone.
The initial baseline is 14448cc2e273e08b9a598068131b6c3a42f04adf (ZIP digest prefix).
A separate operator backup with SHA256SUMS is stored outside the web root.
Do not restore CDN-modified HTML or replace the mounted directory.
