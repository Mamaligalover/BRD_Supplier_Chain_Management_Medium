# 01 — Project setup (detailed)

**Project root (`ROOT`)**: `~/BRD_Supplier_Chain_Management_Medium`

## Goal
An empty but runnable project: folders, git, Python environment, Neo4j in Docker, shared Python
constants, and an empty React app. Nothing "business" yet — only the foundation every later step
stands on.

## Foundry equivalent
Creating a Foundry **Project** with its folders, a **Code Repository**, and an empty **Workshop**
app. In Foundry the platform does this for you; here you do it by hand, so you know what each
piece is for.

## Where you are now (checked 2026-12-03)
| Item | State |
|---|---|
| Folders `api/ data/ docs/ generator/ ontology/ web/` | ✅ created |
| Folder `pipelin/` | ⚠️ typo — must be `pipeline/` (fix in 1.1) |
| `data/quarantine/` | ❌ missing (1.1) |
| `__init__.py` files | ❌ missing (1.2) |
| git repo + GitHub remote | ✅ |
| `.gitignore` | ⚠️ has a bug — data folders are **not** ignored (1.3) |
| `.venv` → `.venv.nosync`, Python 3.12, pyspark / neo4j / fastapi / dotenv installed | ✅ |
| `requirements.txt`, `.env`, `.env.example`, `docker-compose.yml`, `pipeline/common.py`, React app | ❌ (1.4 – 1.9) |

Every step below says **what** to type, **what it does**, and **why**. Run all commands from
`ROOT` unless the step says otherwise. Start every terminal session with:

```bash
cd ~/BRD_Supplier_Chain_Management_Medium
```
- `cd` = *change directory*. Every relative path in later commands (`data/raw`, `.venv/bin/python`)
  is resolved from the folder you're in, so being in `ROOT` matters.
- `~` = your home folder (`/Users/victorbanari`).

---

## 1.1 Fix the folder structure

```bash
mv pipelin pipeline
```
- `mv <old> <new>` = *move*; moving to a new name in the same place = **rename**.
- Why: Python imports use folder names (`from pipeline.common import AS_OF`); a typo here breaks
  every import later.

```bash
mkdir -p data/quarantine docs/screenshots tests
```
- `mkdir` = *make directory*. `-p` = create parent folders if needed and **don't fail** if the
  folder already exists (safe to run twice).
- `data/quarantine` — Silver writes rejected rows here (step 03).
- `docs/screenshots` — backup screenshots for the demo (step 16).
- `tests` — unit tests (step 07).

```bash
ls -la
```
- `ls` = *list*. `-l` = long format (permissions, size, date), `-a` = show hidden files
  (names starting with `.`, like `.git`, `.env`). Check that `pipeline/` exists now.

Final tree you're aiming for (`web/` gets its content in 1.9):
```
BRD_Supplier_Chain_Management_Medium/
  .git/  .gitignore  .env  .env.example  requirements.txt  docker-compose.yml
  .venv -> .venv.nosync
  data/raw/  data/bronze/  data/silver/  data/gold/  data/quarantine/
  generator/
  pipeline/    __init__.py  common.py
  ontology/    __init__.py
  api/         __init__.py  routers/__init__.py  services/__init__.py
  tests/
  web/
  docs/
```

## 1.2 Make the Python folders packages

```bash
touch pipeline/__init__.py ontology/__init__.py api/__init__.py api/routers/__init__.py api/services/__init__.py
```
- `touch <file>` creates an **empty** file (or just updates the date if it exists).
- Why: a folder with an `__init__.py` is a Python **package**. Then
  `from pipeline.common import AS_OF` works, and you can run files as modules:
  `python -m pipeline.silver`. C# analogy: the file is like a namespace declaration — it tells
  Python "this folder is importable code".
- Why `-m` later instead of `python pipeline/silver.py`? With `-m`, Python starts from `ROOT`, so
  `import pipeline...` resolves. Running the file directly would start from `pipeline/` and
  `import pipeline` would fail.

## 1.3 Fix `.gitignore`

**The bug:** your file has this line:
```
data/bronze/ data/silver/ data/gold/ data/quarantine/
```
Git reads **one pattern per line**, and spaces are part of the pattern. So it looks for a single
folder literally named `data/bronze/ data/silver/ data/gold/ data/quarantine/` — which doesn't
exist — and ignores nothing. You'd commit thousands of Parquet files.

Open `.gitignore` in your editor and replace **all** its content with:

```gitignore
# ---- Python ----
.venv
.venv.nosync/
__pycache__/
*.pyc
.pytest_cache/

# ---- Node / React ----
node_modules
node_modules.nosync/
web/dist/

# ---- Data produced by the pipeline (rebuilt by running code) ----
data/bronze/
data/silver/
data/gold/
data/quarantine/
# Spark writes these helper files next to Parquet output
*.crc
_SUCCESS

# ---- Secrets: never commit ----
.env

# ---- OS / editors ----
.DS_Store
.idea/
.vscode/
```

What each part means:
- `#` lines are comments.
- `.venv` (no slash) matches the **symlink** named `.venv`; `.venv.nosync/` (with slash) matches
  the real **folder**. Both are needed because `.venv` is a link, not a folder.
- `node_modules` — same idea, for the React packages (link + real folder).
- `data/bronze/` etc. — anything the pipeline can rebuild doesn't belong in git. **`data/raw/` is
  NOT ignored**: the raw CSVs are your "source system" — commit them (or commit only the generator;
  either is fine, but be consistent).
- `.env` — passwords. A committed password stays in git history forever, even if you delete it later.
- `.DS_Store` — a hidden file macOS creates in every folder; it's noise in git.

Check it works:
```bash
git status --ignored
```
- Shows ignored files in a separate section. `.venv`, `.DS_Store` should appear under
  **Ignored files**, not under **Untracked files**.

If `.DS_Store` was already committed earlier:
```bash
git rm --cached .DS_Store
```
- `git rm --cached` removes the file **from git only**, keeping it on disk.

## 1.4 `requirements.txt` — record the exact package versions

```bash
uv pip freeze --python .venv/bin/python > requirements.txt
```
- `uv pip freeze` prints every installed package with its exact version (`pyspark==4.3.0`).
- `--python .venv/bin/python` — which environment to look at (yours, not the system Python).
- `>` = **redirect**: instead of printing to the screen, write the output into `requirements.txt`
  (overwrites the file).
- Why: anyone (or you, on another laptop) can recreate the identical environment with
  `uv pip install --python .venv/bin/python -r requirements.txt`. C#: the `<PackageReference>`
  list in a `.csproj` with pinned versions.

Re-run this command every time you install a new package (e.g. `pytest` in step 07).

## 1.5 `.env` and `.env.example` — configuration and secrets

Create **`.env`** (real values, **ignored** by git):
```bash
nano .env
```
- `nano` is a simple text editor inside the terminal (you can also use VS Code / PyCharm).
  Type the content, then `Ctrl+O`, `Enter` (save), `Ctrl+X` (exit).

Content of `.env`:
```dotenv
# Neo4j connection (local development only)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=choose-a-local-password-min-8-chars

# Front end -> API (used by Vite in step 08)
VITE_API_URL=http://localhost:8000/api
```
Rules of the format: `NAME=value`, **no spaces around `=`**, no quotes needed.
- Choose your own password (≥ 8 characters — Neo4j 5 rejects shorter ones).

Create **`.env.example`** (same names, **fake** values, **committed** to git):
```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=change-me
VITE_API_URL=http://localhost:8000/api
```
Why two files: `.env.example` documents *which* settings exist (anyone cloning the repo copies it
to `.env` and fills in real values); `.env` holds the real ones and never leaves your laptop.
C#: `appsettings.json` (committed) vs **User Secrets** / environment variables (not committed).

Who reads `.env`:
- **Docker Compose** reads `.env` in the same folder automatically (next step uses `${NEO4J_PASSWORD}`).
- **Python** reads it with `python-dotenv` (`load_dotenv()`), in `pipeline/common.py` below.

## 1.6 `docker-compose.yml` — Neo4j for this project

First stop the course's Neo4j (both use ports 7474/7687; only one container can own a port):
```bash
docker ps
```
- Lists **running** containers. If you see `course-neo4j`:
```bash
docker stop course-neo4j
```
- Stops it; its data stays in its volume. (`docker start course-neo4j` brings it back.)

If Docker itself isn't running (`Cannot connect to the Docker daemon`):
```bash
open -a Docker
```
- Starts the Docker Desktop app; wait ~30 s until `docker ps` works.

Create **`docker-compose.yml`** in `ROOT`:
```yaml
# Local Neo4j for the Control Tower project.
#   Start: docker compose up -d        Stop: docker compose stop
#   Browser UI: http://localhost:7474  (user/password from .env)
services:
  neo4j:
    image: neo4j:5-community            # official image, Neo4j 5, free edition
    container_name: control-tower-neo4j # fixed name -> easy to use in commands
    ports:
      - "7474:7474"                     # host:container  -> Neo4j Browser (web UI)
      - "7687:7687"                     # Bolt protocol   -> Python driver / API
    environment:
      NEO4J_AUTH: neo4j/${NEO4J_PASSWORD}   # read from .env, so no password in git
    volumes:
      - control-tower-neo4j-data:/data  # database files live in a named volume
    restart: unless-stopped             # restart with Docker, unless you stopped it yourself

volumes:
  control-tower-neo4j-data:             # declares the named volume used above
```
Line by line, the important ideas:
- **YAML** is indentation-based (like Python). Use **spaces, never tabs**; 2 spaces per level.
- `image` — the program to run, downloaded from Docker Hub the first time.
- `ports: "7474:7474"` — left side = port on your Mac, right side = port inside the container.
- `${NEO4J_PASSWORD}` — Compose replaces it with the value from `.env`.
- **Named volume** — the database is stored outside the container. Deleting/recreating the
  container keeps your data; it's also separate from the course's volume.
  `NEO4J_AUTH` is only applied **the first time** the volume is created — if you change the
  password later, you must delete the volume (`docker compose down -v`, which **erases the data**).

Start it:
```bash
docker compose up -d
```
- `up` = create and start the services in `docker-compose.yml`; `-d` = *detached* (runs in the
  background and gives you the terminal back).

Check it:
```bash
docker ps --format '{{.Names}}  {{.Status}}'
```
- `--format` prints only the columns you ask for. Expect `control-tower-neo4j  Up …`.
```bash
docker logs control-tower-neo4j --tail 5
```
- Last 5 lines of the container's output; look for `Started.` (takes ~10–20 s).

Open http://localhost:7474, log in with `neo4j` + your password. ✅

## 1.7 `pipeline/common.py` — one place for paths and constants

Every pipeline file needs the same paths, the as-of date and a SparkSession. Put them in one
module so a change happens in one place. Create the file with this content and **read every
comment** — you'll explain these choices in the demo:

```python
"""Shared constants and helpers for every pipeline job."""
from pathlib import Path

from dotenv import load_dotenv
from pyspark.sql import SparkSession

# ROOT = the project folder, computed from THIS file's location:
#   common.py -> parents[0] = pipeline/ -> parents[1] = project root.
# So paths work no matter which folder you run the command from.
ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")          # makes NEO4J_* etc. available via os.getenv(...)

DATA = ROOT / "data"
RAW = DATA / "raw"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
QUARANTINE = DATA / "quarantine"

AS_OF = "2026-11-30"                # "today" for every calculation -> reproducible results
MODEL_VERSION = "risk-v1"           # stored on every risk score (model governance)


def get_spark(app_name: str) -> SparkSession:
    """Create (or reuse) a local SparkSession with quiet logs."""
    spark = (SparkSession.builder
             .appName(app_name)
             .master("local[*]")                          # this Mac, all CPU cores
             .config("spark.sql.session.timeZone", "UTC") # same dates on every machine
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark
```
- `Path` (from `pathlib`) is Python's path type; `/` joins paths (C#: `Path.Combine`).
- Spark needs **strings**, not `Path` objects: later you'll write `spark.read.parquet(str(BRONZE / "suppliers"))`.
- Why a fixed `AS_OF` and not today's date: "days late", "trending to high" etc. would change every
  day and your demo numbers would drift. In production you'd use the current date.

## 1.8 Java for Spark — set it once

Typing `JAVA_HOME=/opt/homebrew/opt/openjdk@21` before every command is tiring. Add it to your
shell profile once:
```bash
echo 'export JAVA_HOME=/opt/homebrew/opt/openjdk@21' >> ~/.zshrc
```
- `echo '…'` prints the text; `>>` **appends** it to the end of `~/.zshrc` (with a single `>` you
  would overwrite the whole file — careful!).
- `~/.zshrc` runs every time a new terminal opens. `export` makes the variable visible to programs
  you start (Spark reads `JAVA_HOME` to find Java).
```bash
source ~/.zshrc
```
- Re-reads the file in the **current** terminal (new terminals get it automatically).
```bash
echo $JAVA_HOME
```
- Prints the value → `/opt/homebrew/opt/openjdk@21`.

## 1.9 React app shell

`web/` exists but is empty, and Vite wants to create the folder itself. Remove the empty folder,
then scaffold:
```bash
rmdir web
```
- `rmdir` deletes an **empty** folder only (safe: it refuses if something is inside).
```bash
npm create vite@latest web -- --template react --no-interactive
```
- `npm create vite@latest` downloads and runs Vite's project generator.
- `web` = the folder to create. `--` = "everything after this goes to the generator, not to npm".
- `--template react` = plain JavaScript + React (what you learned; TypeScript is optional later).
- `--no-interactive` = don't ask questions, use these answers.

```bash
cd web
npm install
```
- Reads `package.json` and downloads all dependencies into `node_modules/`.
```bash
npm install react-router-dom recharts cytoscape
```
- Adds the three libraries this project needs (they're added to `package.json` `"dependencies"`
  automatically): routing (pages), charts, network graph.

Your project is **not** inside iCloud-synced Documents, so the `.nosync` trick isn't strictly
needed here. It's still harmless and keeps the setup identical to the course — your choice:
```bash
mv node_modules node_modules.nosync && ln -s node_modules.nosync node_modules
```
- `ln -s <target> <link>` creates a **symbolic link** (a shortcut) named `node_modules` that points
  to `node_modules.nosync`. `&&` = run the second command only if the first succeeded.
- If you do this, also add `resolve: { preserveSymlinks: true }` to `web/vite.config.js` (see the
  course, Lesson 9), and remember: every `npm install` replaces the link with a real folder — redo
  the `mv` + `ln` after it.

Check it runs:
```bash
npm run dev
```
- Runs the `"dev"` script from `package.json` → starts Vite on http://localhost:5173.
  `Ctrl+C` stops it.
```bash
cd ..
```
- Back to `ROOT` (`..` = the parent folder).

## Checkpoint — all must pass

```bash
cd ~/BRD_Supplier_Chain_Management_Medium
ls pipeline/__init__.py api/routers/__init__.py data/quarantine        # no "No such file" errors
git status --ignored | grep -E "venv|DS_Store"                         # listed as ignored
docker ps --format '{{.Names}}'                                        # control-tower-neo4j
.venv/bin/python -c "from pipeline.common import get_spark, AS_OF, ROOT; s = get_spark('check'); print(s.range(3).count(), AS_OF, ROOT.name)"
```
The last line must print: `3 2026-11-30 BRD_Supplier_Chain_Management_Medium`.

Then commit and push:
```bash
git add .
```
- Stages every new/changed file **except** what `.gitignore` excludes.
```bash
git status
```
- **Read this before committing**: `.env` and `data/bronze/` must NOT be in the list.
```bash
git commit -m "Project setup: structure, gitignore, env, docker, common, web shell"
```
- Saves a snapshot with a message describing it.
```bash
git push
```
- Uploads the commit to GitHub. (Your repo said *"the upstream is gone"* — if `push` fails, run
  `git push -u origin main` once; `-u` sets `origin/main` as the default upstream again.)

Tell me "verifică pasul 1" and I'll check everything.
