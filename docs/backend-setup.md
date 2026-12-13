# Supported backend setup

Use the locked uv workspace and Python from .python-version (currently 3.13). A system
Python such as macOS /usr/bin/python3 may be older and cannot parse this code. Run project
commands with uv run. Python, OR-Tools and their native wheels must have matching architecture.

## Linux, macOS and Windows through WSL2

These are the supported environments for the complete backend and operator catalogue refresh.
On Windows, use a Linux checkout inside the WSL2 filesystem, with uv, Node and Git installed
there. Docker Desktop needs WSL integration enabled if using the local PostgreSQL service.
Do not share a .venv between Windows and WSL2 or between processor architectures.

From the repository root:

    uv sync --locked
    npm ci
    docker compose up -d db
    cd api
    uv run alembic upgrade head
    cd ..
    uv run uvicorn roomcraft_api.main:app --host 127.0.0.1 --port 8000

In a second terminal, run npm run dev. /api is proxied to port 8000. The application route
availability depends on the feature stack checked out; catalogue libraries are not a live
Picks/Furnish UI integration. A Gemini key is required only for actual model calls; the
synthetic library tests and solver require no credentials.

## Native Windows

The portable schema/runtime import and an actual CP-SAT solve have a Windows CI smoke job.
That is narrower than full backend support. Catalogue acquisition needs fcntl advisory locks
and O_NOFOLLOW; on unsupported systems it returns UNSUPPORTED_PLATFORM before writes/network.
Use WSL2 for that command. POSIX-only acquisition tests are run on Linux/macOS.

OR-Tools includes native libraries. A DLL-load error is an installation/runtime error, not a
solver timeout. Recreate the environment with uv sync --locked using the intended 64-bit
Python architecture. If Windows reports a missing Microsoft runtime, install the matching
[Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
Do not fix it by changing constraints or substituting a fake solver. Preserve the complete
traceback and Python/platform/OR-Tools versions when reporting a remaining load failure.
The specific DLL that failed on Dennis’s machine is unknown; local Windows support is not
claimed from a macOS run.

## Checkout integrity and test database

.gitattributes keeps catalogue JSON and code included in acquisition receipts at LF even
with core.autocrlf=true. Source/vector hashes are based on exact bytes. Do not edit a hashed
artifact to make an integrity test pass; preserve its source and regenerate bound evidence
through the review workflow. New raw binary/source bodies need attributes that preserve their
original bytes, rather than text normalization. Catalogue JSON is parsed from raw UTF-8
bytes; source HTML/prompt text is read explicitly as UTF-8, avoiding the native Windows
CP1252 default that changes content and approval hashes. After updating attributes, use a fresh checkout
to avoid retained older CRLF copies. Windows without symlink support can read .agents/skills.

The full suite uses ROOMCRAFT_TEST_DATABASE_URL only when explicitly configured. Point it at
a disposable database whose name ends in _test; these tests apply migrations and delete data.
CI provides its own PostgreSQL service. Without that explicit database, database tests skip;
passing library tests alone does not establish storage integration.
