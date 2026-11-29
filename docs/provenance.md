# License and provenance

The repository and the self-contained Park package include the same
[MIT license](../LICENSE), copyright 2026 JProfessionals.

Park was copied from the JProfessionals agent-toolbox plugin, version 0.2.1,
then revised here. The inspected source manifest names JProfessionals as
author, declares `MIT`, and points to
`https://github.com/jprofessionals/agent-toolbox`. The cached source package
contains no license file. A read-only request for the source repository's
license and Park manifest returned HTTP 404 with the available credentials;
that does not establish whether the repository exists or who can access it.

On 2026-10-20, the maintainer approved redistribution of the copied Park
material under MIT. This records the maintainer's authorization; ownership
was not independently verified. Preserve any required upstream notices if
additional rights holders are found.

The recovery journal and most adapters use Python's standard library. The
optional Codex socket adapter imports the separately installed `websockets`
package (BSD-3-Clause); it is not bundled or installed by Park. No third-party
runtime source code was copied into the package.
Gitleaks and actionlint were used from checksum-verified upstream release
archives in an isolated temporary test directory; their binaries are not shipped.
GitHub Actions dependencies are pinned to official action commit hashes.
