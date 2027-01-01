# M1 dependency verification

Checked: 2026-12-31. These are implementation selections; installation and test results are recorded separately in STATUS.md.

## Selection method

Before installation, queried official npm and PyPI package metadata, including engines, peer requirements, Python requirements and Windows wheels. Checked official Node/Python download availability. Queried OSV for Next.js 16.5.3, React 19.3.1, FastAPI 0.170.8, SQLAlchemy 2.1.10 and pwdlib 0.4.2; no advisories were returned for those exact versions. This is not a security guarantee. Full resolved dependency audits are required after lockfile generation.

## Selected versions

| Component | Version | Compatibility decision |
| --- | --- | --- |
| Node.js | 26.15.1 | Official LTS Windows x64 archive; verify SHA-256 before extraction |
| Python | 3.14.11 | Official release/download availability checked; binary dependency wheels checked for Windows CPython 3.14 |
| uv | 0.14.0 | Project tooling selection; installed system uv 0.11.8 cannot locate Python 3.14.11 |
| Next.js / @next/eslint-plugin-next / @next/env | 16.5.3 | Newer stable patch than proposal; Next requires Node >=20.9 |
| React / React DOM | 19.3.1 | Matching renderer version, within Next's React peer range |
| TypeScript | 6.0.3 | typescript-eslint requires TypeScript >=4.8.4 and <6.1; do not use registry latest 7.1.2 |
| ESLint | 10.17.0 | Supported ESLint line; strict peer resolution passed with direct compatible plugins |
| @eslint/js / typescript-eslint | 10.0.1 / 8.79.0 | Both accept ESLint 10; TypeScript parser supports the selected compiler |
| eslint-plugin-react-hooks / globals | 7.1.1 / 17.15.1 | Verified ESLint 10 peer support and current environment definitions |
| @types/node | 26.6.12 | Node 26 types |
| @types/react / @types/react-dom | 19.3.4 / 19.3.0 | Matching React 19.3 line and type peer requirement |
| Playwright | 1.66.1 | Node >=20; within Next's optional Playwright peer range |
| FastAPI | 0.170.8 | Python >=3.11; use core package rather than unrelated optional integrations |
| SQLAlchemy | 2.1.10 | Python >=3.11; supports Psycopg 3 |
| Alembic | 1.20.1 | SQLAlchemy >=2; Python >=3.10 |
| Psycopg / binary | 3.3.11 | CPython 3.14 Windows x64 wheel confirmed |
| Pydantic | 2.14.4 | Requires pydantic-core 2.50.5; Windows 3.14 wheel confirmed |
| pydantic-settings | 2.16.4 | Compatible Pydantic 2 settings |
| pwdlib[argon2] | 0.4.2 | Maintained Argon2 helper; argon2-cffi-bindings Windows ABI wheel confirmed |
| Uvicorn | 0.58.0 | Python >=3.11; core install avoids platform-specific optional event loops |
| HTTPX2 | 2.18.4 | Starlette's maintained test-client transport; replaced deprecated HTTPX fallback after verification |
| Pytest | 9.2.0 | Python >=3.10 |
| Ruff | 0.17.8 | Windows x64 wheel confirmed |
| mypy | 2.5.0 | CPython 3.14 Windows x64 wheel confirmed |
| pip-audit | 2.10.1 | Resolved Python vulnerability audit |
| Hatchling | 1.29.0 | Explicit build-system pin; release existence checked |
| PostgreSQL | 18.7 | Supported stable line; image digest sha256:6ffe8a1f493d046f17c6ba72238347d9b9c63bf90d1dd385ecee394942eaf8bc |

npm **11.21.3** ships with the pinned Node archive and is recorded in packageManager. Direct dependencies use exact pins; npm and uv lockfiles record transitive versions and hashes. All application paths are derived from repository/package locations or environment variables. Ignored .tools/.local folders used by the coding session are optional and are not required for another developer's setup.

The first install reported ESLint 9 as unsupported. A strict-peer dry run of ESLint 10 with eslint-config-next failed because its import plugin did not accept ESLint 10. The final configuration uses the official Next plugin directly, TypeScript ESLint, React Hooks and core ESLint rules; strict peer resolution and actual linting pass. No force/legacy-peer-deps override was used. The HTTPX fallback warning was resolved by installing the verified HTTPX2 package and rerunning the backend suite.

The installed uv 0.11.8 could not locate the chosen Python runtime. Project-local uv 0.14.0 was used without changing system tools. Managed-runtime downloads initially failed with archive/DNS errors; retry succeeded. The Node zip was verified against the official SHA-256 before extraction. Windows runtime/tests and clean-source evidence are recorded in STATUS.md.

Final npm audit and the audit of all exported locked Python dependencies returned no known vulnerabilities on 2026-12-31. Recheck advisories before later dependency updates; do not treat this result as a security certification.

## Sources

- [Node downloads](https://nodejs.org/en/download), [Node checksums](https://nodejs.org/dist/v26.15.1/SHASUMS256.txt)
- [Python release downloads](https://www.python.org/ftp/python/3.14.11/)
- [Next.js metadata](https://registry.npmjs.org/next/latest), [Next.js installation and platforms](https://nextjs.org/docs/app/getting-started/installation)
- [Next lint configuration metadata](https://registry.npmjs.org/eslint-config-next/16.5.3)
- [TypeScript 6.0.3 metadata](https://registry.npmjs.org/typescript/6.0.3)
- [PyPI](https://pypi.org/), [OSV](https://osv.dev/)
- [PostgreSQL support](https://www.postgresql.org/support/versioning/)

Windows support means both metadata/wheel availability and actual local checks. Linux CI is configured separately; do not claim a remote CI pass without running it.
