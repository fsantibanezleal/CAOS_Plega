# Release verification and cost boundary

Automatic release checks run on main when runtime, committed data, build/test
tooling, dependency manifests, version or asset-license inventories change.
Develop/feature pushes and PR events do not rebuild the application. Prose-only
changes leave the last tested deployment intact. Explicit exact-SHA dispatch is
available when publication is deliberately required for another revision.

Run Python tests locally before promotion. Cloud release checks retain frontend
tests/type/format guards, deterministic committed-data verification inside the
single clean build, staged browser acceptance, artifact immutability and custom
domain enforcement. Publication consumes that exact artifact without rebuilding.
The existing protected-input fingerprint still controls legacy browser evidence
reuse; changed shared inputs require full regression.

Newer checks cancel superseded checks. A separate publication concurrency group
queues deployments rather than interrupting an active publisher. Ubuntu24.04 is
pinned for the locked Playwright version; the moving ubuntu-latest26.04 image
previously failed browser installation. Browser payloads are cached by OS, CPU
architecture and lockfile hash. Fresh-runner OS dependency installation still runs
on cache hits. Pip/npm download caches do not replace clean locked installation.
