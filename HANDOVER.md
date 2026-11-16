# Handover: the UMT agent for Prof. Basaran

This file is for whoever takes over this project from me (Aryan). After reading it you should know what the agent does, how it is built, how a change goes from code to GitHub to the live agent on Google's Agent Platform, what it costs, what went wrong along the way, and what is still open. It describes the state on 16 November 2026.

Two other files stay the source of truth as the work goes on: [CLAUDE.md](CLAUDE.md) holds the working agreements (and is what Claude Code reads at the start of every session), and the code itself. [README.md](README.md) is out of date: it still describes the older bridge-beam pipeline.

## 1. Read this first

- **What it is:** a chat agent that Prof. Cemal Basaran (University at Buffalo) uses for his research on unified mechanics theory (UMT). He types into a chat page in the Google Cloud console. The agent answers from his four documents, solves problems with the UMT finite element equations, hands back checked reports, gives the solver's own code, draws graphs into his Google Drive, and reads pictures and documents from a Drive folder he shares with it.
- **Where it runs:** Google Agent Platform (formerly Vertex AI), in the professor's Google Cloud project `gen-lang-client-0841593868`, as agent id `3441449679584231424` in `us-central1`. The model is Gemini 3.8 Flash.
- **Three rules that everything else follows:**
  1. **UMT only.** Nothing on the agent may use or offer Newtonian mechanics or classical beam theory. A beam is a body meshed as a continuum. The professor asked for this on 30 October 2026 and treats any slip as a defect.
  2. **The model never computes a number.** It reads documents, writes the description of a problem, and explains. Plain Python solves, checks and writes the report, and the report reaches the professor word for word without passing through the model.
  3. **Real money.** The project's billing is the professor's. Ask before any deploy or any change in the cloud, and keep the cost settings as they are.

## 2. What the project is, and why

Prof. Basaran's unified mechanics theory adds a thermodynamic state index (TSI, written Φ) to mechanics: it runs from 0 for undamaged material to 1 at failure, and it grows with the entropy a material generates. His group wanted an assistant that (a) answers questions from his own writing rather than from a model's memory, and (b) solves UMT problems with results he can trust.

The agent reads four documents, typed into Markdown in `agent/reference/`:

| Document | File | Section ids |
|---|---|---|
| His book chapter (Chapter 4, 3rd edition) | `basaran_chapter4.md` | `4.x.y` |
| Lee & Basaran (2022), high cycle fatigue of DP600 steel (his Paper 161) | `lee_basaran_2022.md` | `paper-x.y` |
| His note deriving the finite element weak form | `fea_note.md` | `note-N` |
| The Galilean-invariant UMT finite element formulation | `fem_formulation.md` | `fem-N` |

The solver implements the formulation's Eq. (14), M d'' + f_elastic(d, Φk) + f_diss(d', Φc, state) = f_ext, with continuum elements. His standing choices: no dissipation (Φc = 0, σv0 = 0) and a simply supported beam unless he says otherwise.

## 3. How the professor uses it

He opens the agent's Playground page in the Cloud console, signed in with his own Google account (`cemalbasaran1@gmail.com`):

https://console.cloud.google.com/agent-platform/runtimes/locations/us-central1/agent-engines/3441449679584231424/playground?project=gen-lang-client-0841593868

Things he asks, and what he gets:

- **A question about UMT** ("What does Eq. (4.35) say?"): the agent opens the right sections, then answers with the document, equation number, section and page.
- **A problem** ("A 7 m DP600 beam, 300 mm square, simply supported, 75 kN at midspan, find the stress"): solved as a 3d body unless he asks for 2d, and answered with the solver's report, with a results table, an "Along the span" table, the values used and where each came from, and the checks it passed.
- **Fatigue**: cycles to crack initiation under two readings, A and B (section 15 explains why both are shown).
- **"Plot the TSI" or "plot the stress"**: the pictures are drawn on the server and saved in his Google Drive, in My Drive > `UMT agent graphs`, one folder per request. The reply links to the folder and to each picture.
- **"Give me the code"**: the solver's own files, character for character, or a part of them (an equation, a function, a file).
- **A Drive folder link**: the agent lists it, and opens a picture, PDF, Google Doc or Word file before answering about it.

The Playground shows text only. It cannot show pictures and has no button to attach a file, which is why plots go to Drive and figures come in through a shared Drive folder.

He is a civil engineering professor: engineering terms are welcome in anything he reads (elements, degrees of freedom, supports, convergence). Software terms are not (JSON, tool calls, functions, pipelines).

## 4. How the agent works

### 4.1 The pieces

```
Professor, in the Playground (Cloud console)
        |
Agent Platform: agent 3441449679584231424, us-central1
        |   container: beam_agent/ plus the files in SHIPPED (deploy/agent_platform.py)
        |
Google ADK agent "umt_beam_engineer" (beam_agent/agent.py)
        |   model: Gemini 3.8 Flash, "global" endpoint, fallback roster in agent/config.py
        |   instruction: the rules, the problem format, the four documents' contents
        |
Tools the model can call (section 4.2)
        |
Plain Python:
        tools/umt/ (solver), agent/umt_reference.py (documents), agent/calculator.py,
        agent/source_code.py (code hand-over),
        agent/plot_links.py + scripts/plot_umt.py (pictures),
        agent/drive_files.py (reading Drive), agent/drive_graphs.py (saving to Drive)
        |
Google services: Cloud Storage bucket, Secret Manager, Google Drive
```

Two callbacks sit around the model:

- `hand_over_report` (before each model call): when the last thing that happened was a solved problem, a code request, or pictures, it answers with fixed text built by Python and skips the model. This is how a report, code or a list of links reaches the professor without being retyped.
- `repair_reply` (after each model call): Gemini sometimes writes a LaTeX command as an escape character (`\frac` arriving as a form feed and "rac"). This puts the backslash commands back. All math the professor reads also passes through `agent/plain_math.py`, which turns LaTeX into Unicode text, since the Playground does not typeset math.

### 4.2 The tools the model can call

| Tool | What it does |
|---|---|
| `solve_umt` | Solves a problem from its description (JSON) with `tools/umt/problem.py`; the report is handed over word for word |
| `show_code` | Hands over the solver's own code, whole (`"all"`, 10 files) or a part |
| `plot_code` | Hands over `scripts/plot_umt.py` with the problem written out, for him to draw on his own computer |
| `plot_pictures` | Solves again, draws the pictures, saves them to his Drive (or to the bucket as a fallback), hands over the links |
| `open_drive_folder` | Lists a Drive folder shared with the agent |
| `open_drive_file` | Opens a picture or document from Drive so the model sees it |
| `read_umt_reference` | Opens sections of the four documents by id |
| `search_umt_reference` | Finds the sections that discuss a topic |
| `calculate` | Evaluates an arithmetic expression; the model must use it for every number it works out |

### 4.3 Rules built into the code, and why each exists

- **Every result is checked** in plain Python (`tools/umt/problem.py`): internal forces resist no rigid translation, the mass matrix is the physical mass, equilibrium (or the energy balance of Eq. 18 in time), and a finer mesh. A second-model review is not built yet; every report shows it as SKIPPED, and a skipped check never counts as a pass.
- **A value cited to a document must be printed in it** (`umt_reference.cited_value_is_printed`), or the solver refuses the description and the model has to correct it. A live answer once cited a molar mass to the chapter without having opened it.
- **Code is never written by the model.** Asked to write code, the agent shows the tested part of the solver with a fixed sentence saying why. A note the model once wrote above the code got the physics wrong, so no model text goes above code.
- **A distribution comes only from the report's "Along the span" table.** On 6 November 2026, before that table existed, the model invented a TSI and stress profile along a beam from a straight-line rule.
- **Plots are drawn by tested code** from the solver's own numbers, never by the model and never with text characters.
- **Fatigue shows both readings A and B** until the professor chooses one.

The full instruction the model gets is the `INSTRUCTION` string in `beam_agent/agent.py`. Read it once: it is the agent's behaviour in plain English.

## 5. Repository map

GitHub: https://github.com/aryanmudgal-tech/umt-research (private, branch `main`, over 130 commits).

What the deployed agent is made of:

| Path | What it is |
|---|---|
| `beam_agent/agent.py` | The agent: tools, callbacks, the instruction |
| `beam_agent/requirements.txt` | Libraries the server installs, pinned to the versions the tests run on |
| `beam_agent/.agent_engine_config.json` | Cost settings: 0 instances kept running, at most 1, 2 CPUs, 8 GiB |
| `tools/umt/` | The UMT solver: `elements.py`, `mesh.py` (bars, rectangles, boxes, round bars and pipes), `fem.py` (Eqs. 9 to 21), `entropy.py`, `fatigue_beam.py`, `fatigue.py`, `problem.py` (description to checked report) |
| `agent/reference/` | The four documents in Markdown |
| `agent/umt_reference.py` | Reading, searching and citation checking for those documents |
| `agent/calculator.py`, `agent/plain_math.py`, `agent/config.py` | Calculator, LaTeX to text, model and connection settings |
| `agent/source_code.py` | Cutting code out of the files for the professor |
| `agent/plot_links.py`, `scripts/plot_umt.py` | Drawing pictures and handing over their links |
| `agent/drive_files.py`, `agent/drive_graphs.py` | Reading from and saving to Google Drive |
| `scripts/solve_umt.py` | Solves one description file offline, no model |

Tools for us, not shipped:

| Path | What it is |
|---|---|
| `deploy/agent_platform.py` | Deploys the agent (section 9) |
| `deploy/drive_permission.py` | The weekly Google Drive permission step (section 11) |
| `scripts/ask_agent.py` | Runs the agent on your machine against a question file, with the real model |
| `scripts/build_umt_reference.py` | Rebuilt the document Markdown from the sources |
| `scripts/probe_models.py` | Lists which Gemini models answer |
| `reference_sources/` | The original documents (PDF, DOCX) and the 50-question chapter quiz |
| `evals/` | 1,422 offline tests |

Older work, kept in the repository but not on the agent: the bridge-beam pipeline (`agent/orchestrator.py`, `agent/verifier.py`, `agent/gates.py`, `agent/run_phase1.py`, `tools/fem/`, `tools/rc_design/` and the other `tools/` folders), `equations/`, `spike/`, and the old website (`web/`, `Dockerfile`, `deploy/cloudrun.sh`). The deploy never ships these, and a test fails if it ever does.

## 6. Setting up your machine

1. **Access.** You need to be a collaborator on the GitHub repository, and you need access to the Google Cloud project (section 16).
2. **Python 3.12.** The virtual environments use `/usr/local/bin/python3.12` (python.org installer). Python 3.14 fails to build some libraries.
3. **Two virtual environments:**

   ```bash
   git clone https://github.com/aryanmudgal-tech/umt-research.git Agentic-AI
   cd Agentic-AI
   /usr/local/bin/python3.12 -m venv .venv
   .venv/bin/pip install "google-adk[a2a]==2.8.0" -r requirements.txt -r beam_agent/requirements.txt matplotlib==3.11.1
   /usr/local/bin/python3.12 -m venv .venv-deploy
   .venv-deploy/bin/pip install "google-adk[a2a]==2.8.0" "google-cloud-aiplatform[agent_engines]==2.6.0"
   ```

   `.venv` is for working and testing; `.venv-deploy` only deploys. The root `requirements.txt` is loose and does not list matplotlib, so the command above adds the pinned server libraries too. I have not tried this on a fresh machine: if a test complains that a version differs, install the version `beam_agent/requirements.txt` names. My working versions: google-adk 2.8.0, google-genai 2.22.0, numpy 2.5.2, scipy 1.18.1, matplotlib 3.11.1, google-cloud-storage 3.16.0, pytest 9.1.1.
4. **gcloud.** Install the Google Cloud CLI and make a configuration named `umt` for the project, signed in with an account that has access. Scripts use that name (`deploy/drive_permission.py` calls `gcloud --configuration umt`). Never deploy from another configuration.

   ```bash
   gcloud config configurations create umt
   gcloud auth login
   gcloud config set project gen-lang-client-0841593868
   ```

5. **`.env`** (optional): copy `.env.example` to `.env` and add a Gemini API key. Only the old pipeline and website use it. The deployed agent reaches Gemini through the project itself and needs no key. Never commit `.env`.
6. **Check:** `.venv/bin/python -m pytest evals/ -q` should report 1,422 passed in about six minutes.

## 7. Making a change: code, tests, commit, push

1. **Change the code.** Match the style around it: plain names, short docstrings that say why, comments where something is not obvious.
2. **Add or change tests** in `evals/`. Tests must never call a model or the network: every outside service is replaced by a small fake (see `evals/test_drive_graphs.py` for the pattern).
3. **Run the whole suite:** `.venv/bin/python -m pytest evals/ -q`.
4. **Commit small and often.** One logical change per commit: a module and its tests together, a fix and its test together, docs on their own, never a refactor mixed with a behaviour change. Write the message as a plain sentence about what changed for the user, for example "Open picture links with the professor's account, since a browser with several accounts used the first and was refused".
5. **Push right away:** `git push`. Work that sits on one laptop does not exist for anyone else.
6. **Never commit** `.env`, anything in `results/` or `sandbox/` (`.gitignore` covers these), or the Google client file from section 11.

A note on authorship: `CLAUDE.md` tells Claude Code to commit as Aryan, with no Claude lines in messages. If you use Claude Code yourself, change that section of `CLAUDE.md` to your own name first.

## 8. Trying a change with the real model before shipping

Offline tests prove the plain Python. They cannot prove how Gemini behaves with a new rule or tool, so a change to the instruction or the tools gets a short live run on your machine first:

- `scripts/ask_agent.py` runs `beam_agent/` locally with Gemini reached through the professor's project, signed in as your active gcloud account. It costs a few cents a question. The chapter quiz is a good regression check:

  ```bash
  .venv/bin/python scripts/ask_agent.py reference_sources/chapter4_quiz.md --mode by-part
  ```

- For a specific conversation, write a short script with ADK's `InMemoryRunner` and one session, as `scripts/ask_agent.py` does. Replace outside services you do not want touched (the bucket, Drive) with fakes, as the tests do.

## 9. Deploying to Agent Platform

**Ask first.** Every deploy needs a clear yes from Aryan (or the professor). Deploy only after the full suite passes and the change is pushed.

From the repository root:

```bash
CLOUDSDK_ACTIVE_CONFIG_NAME=umt .venv-deploy/bin/python deploy/agent_platform.py --project gen-lang-client-0841593868 --update 3441449679584231424
```

What the script does, in order:

1. **Checks the cost settings** in `beam_agent/.agent_engine_config.json` and refuses anything costlier: an instance kept running, more than 2 instances, more than 2 CPUs, more than 8 GiB of memory. Agent Platform's own defaults would keep a 4 CPU instance running at about $275 a month.
2. **Signs in** as the active gcloud account with a short-lived token, without touching the machine's default login.
3. **Swaps Python 3.11 for 3.12** in ADK's container template, because the pinned numpy and scipy need 3.12.
4. **Copies only the files in `SHIPPED`** into a temporary folder and sends them with `beam_agent/`. The old pipeline never ships.
5. **Updates the same agent** (`--update` with its id), so the Playground link and the professor's chat history stay. It takes about 3 to 4 minutes and ends with `Deployed to Agent Platform: projects/gen-lang-client-0841593868/locations/us-central1/reasoningEngines/3441449679584231424`.

When you add things:

- **A new file the agent imports:** add it to `SHIPPED` in `deploy/agent_platform.py`. The test `test_the_agent_runs_from_what_ships_alone` imports the agent from the shipped files alone and fails if one is missing.
- **A new library:** pin it in `beam_agent/requirements.txt` at the version you test with. `test_the_deployed_solver_is_the_tested_solver` holds the main pins to the installed versions.
- **Removing or renaming a tool:** an old Playground chat that once called it can crash. Tell the professor to start a new chat.

## 10. Checking the live agent after a deploy

1. **The server started.** Each start logs `Using memory service URI`, then `Uvicorn running`. Warnings and errors from the last hour:

   ```bash
   gcloud --configuration umt logging read 'resource.type="aiplatform.googleapis.com/ReasoningEngine" AND severity>=WARNING' --project gen-lang-client-0841593868 --freshness=1h --limit 30 --format="value(timestamp,severity,textPayload)"
   ```

2. **It answers.** Either use the Playground, or send a message from the terminal:

   ```bash
   P=gen-lang-client-0841593868; E=3441449679584231424; T=$(gcloud --configuration umt auth print-access-token)
   curl -s -H "Authorization: Bearer $T" -H "x-goog-user-project: $P" -H "Content-Type: application/json" -d '{"class_method":"async_stream_query","input":{"user_id":"probe","message":"Reply with the single word ready."}}' "https://us-central1-aiplatform.googleapis.com/v1beta1/projects/$P/locations/us-central1/reasoningEngines/$E:streamQuery?alt=sse"
   ```

   For a conversation of several messages, first create a session (`class_method` `async_create_session` on the `:query` endpoint) and pass its id as `session_id`.

3. **The feature you changed works**, for example: solve a small beam, then ask for a plot and look in `UMT agent graphs` in the professor's Drive.

A cold start (the first message after the agent has been idle) takes longer, since no instance is kept running.

## 11. Google Drive: reading his folder and saving graphs

### Reading

The agent reads any Drive folder or file shared with its own Google identity as **Viewer**:

```
service-83244058244@gcp-sa-aiplatform-re.iam.gserviceaccount.com
```

He pastes the folder link into the chat. Pictures (PNG, JPEG, WebP, HEIC) and PDFs reach the model as they are; Google Docs, Slides and Sheets come as PDFs with their pictures; Word files come as their text and the pictures inside them (drawings made with Word's own shapes are lost). One file may be up to 7 MB; larger pictures are scaled down. Only Google Drive and Docs links are followed. The current test folder is `Agent-Folder` (it holds `Beam problem.pdf`). It was also given Editor access, which nothing uses: it can go back to Viewer.

### Saving graphs

A service account has no Drive storage of its own, and personal Google accounts cannot have Shared drives, so the agent saves graphs **as the professor**, with Google's narrowest Drive permission (`drive.file`): it may create files, and see only the files it created. It cannot see or change anything else in his Drive.

How it is set up:

- **Google Auth Platform** in the project holds an app named `UMT Agent` (External, left in **Testing** status by Aryan's choice, with the professor as its test user) and a Desktop client named `UMT agent drive`.
- **The permission** was given by `cemalbasaran1@gmail.com` with `deploy/drive_permission.py`, and is kept in Secret Manager as the secret `umt-drive-graphs` (client id, client secret, refresh token, account). Only the agent's identity may read it.
- **Where graphs go:** My Drive > `UMT agent graphs` > a folder per request named by date, time (UTC) and problem, with files like `01 TSI, reading A, over the body.png`. The agent finds `UMT agent graphs` by a hidden mark, so it can be moved or renamed.

**Weekly renewal.** In Testing status Google ends the permission after 7 days. Each week (next due about 16 November 2026), run:

```bash
.venv/bin/python deploy/drive_permission.py ~/Downloads/client_secret_83244058244-m6adk6knhe47qv50s57qu5brtumis7rj.apps.googleusercontent.com.json
```

A Google page opens in the browser. Choose the professor's account, click Continue on the "Google hasn't verified this app" screen (expected in Testing), allow the permission, and wait for the page that says "Done". No redeploy is needed: the server reads the new permission the next time the old one fails.

If the renewal is missed, plots still work: they go to the bucket `umt-plots-gen-lang-client-0841593868` as links, and the reply says the weekly permission has run out. Those links end in `?authuser=cemalbasaran1@gmail.com` because a browser signed in to several accounts otherwise opens them with the first one and is refused.

The client file lives on Aryan's laptop and holds a secret, so never commit or paste it. If it is lost, I believe Google no longer shows a client secret again after creation, so create a new secret (or a new Desktop client) in the console under Google Auth Platform > Clients, download it, and run the script with it.

Publishing the app ("In production") would stop the weekly expiry. We chose not to.

## 12. Cloud resources and what they cost

Everything is in the professor's project `gen-lang-client-0841593868` ("Default Gemini Project"). All cloud work so far has been done signed in as his account through the `umt` gcloud configuration.

| What | Name | Notes |
|---|---|---|
| The agent | reasoning engine `3441449679584231424`, us-central1, display name "UMT Beam Agent" | 0 instances kept running, at most 1, 2 CPUs, 8 GiB (since 11 November 2026) |
| Its identity | `service-83244058244@gcp-sa-aiplatform-re.iam.gserviceaccount.com` | may add files to the plots bucket and read the Drive secret, nothing more |
| Model | Gemini 3.8 Flash, `global` endpoint | none of the models answered in us-central1 |
| Plots bucket | `umt-plots-gen-lang-client-0841593868` | fallback for graphs; public access blocked |
| Drive permission | Secret Manager secret `umt-drive-graphs` | renewed weekly |
| APIs turned on | Agent Platform, Cloud Storage, Secret Manager, Google Drive, Logging | |
| OAuth app | `UMT Agent` in Google Auth Platform | Testing status |
| Old website | Cloud Run service `beam-agent`, bucket `gen-lang-client-0841593868-beam-agent-runs`, secret `gemini-api-key`, service accounts `beam-agent-run` and `beam-agent-build` | still running with no login; waiting on Aryan's decision to remove it |
| Budget alert | $20, with emails at $10 and $20 | set on 23 October 2026; I could not re-check it from the command line on 9 November |

**What costs money:**

- **Gemini calls:** a few cents per question. A problem with several tool calls costs a little more; a picture or PDF adds a fraction of a cent.
- **The agent's runtime:** billed only while an instance runs, at about $0.085 per CPU-hour and $0.009 per GB-hour (Google's list price as best I could find it in November 2026). With 2 CPUs and 8 GiB that is about $0.24 an hour of use, and an idle week costs close to nothing.
- **Storage and secrets:** cents per month.

The thing to avoid is a setting that keeps an instance running around the clock. The deploy script refuses those.

## 13. How we got here

| Date (2026) | What happened |
|---|---|
| 31 Aug to 30 Sep | Proposal and first build: an agent for a bridge-beam pipeline (Galerkin FEM, ACI 318 concrete design, cost analysis, DXF drawings) with an adversarial verifier and deterministic gates, on Google ADK and Gemini |
| 2 Oct | A website on Cloud Run so the professor never touches a terminal, with no login by Aryan's decision |
| 9 Oct | The professor set the UMT target: the momentum equation with TSI-degraded stiffness from his FEA note, with Φk from the entropy of Lee & Basaran (2022) |
| 23 Oct | He moved to the Agent Platform Playground. The agent was deployed with the cheap settings and a budget alert |
| 26 Oct | His 50-question chapter quiz: 45.5/50. Tighter rules brought a blind regrade to about 47/50 |
| 29 Oct | Calculator tool, the fatigue model (entropy at a material point, then a fibre section), LaTeX turned into plain text |
| 30 Oct | "UMT only": the general continuum solver of Formulation Eq. (14) in `tools/umt/`, the beam pipeline taken off the agent, the fourth document, the citation check. Deployed |
| 5 Nov | Code hand-over: the full program (10 files, 2,488 lines) or any part, character for character. Deployed |
| 6 Nov | He asked for plots four times and the agent once invented a distribution: the "Along the span" table, the plot code hand-over, then pictures drawn on the server as Cloud Storage links. Deployed |
| 9 Nov | Reading pictures and documents from a shared Drive folder, and saving graphs to his Drive. Deployed |
| 16 Nov | An S-N curve like Figs. 16 and 17 of Lee & Basaran (2022): a sweep of stress amplitudes on a uniform specimen (the paper's printed lives within 3 %), drawn with the tests of Torabian et al. (2017) read off Fig. 17 (approximate); supports for an axial specimen; a crash of 1d fatigue fixed; the agent no longer states which reading the paper uses. Also the entropy of vacancies against temperature (Figs. 2 and 3), from the paper's printed equations, which give some sixty times the sizes of its Table 3 |
| 12 Nov | A pipe (circular hollow section) on hex20 bricks, which the professor asked for in the chat; the 3d Timoshenko beam element built the day before was taken out, since he does not want one; the agent no longer quotes its own instructions as his Formulation |
| 11 Nov | 3d by default: a larger server (2 CPUs, 8 GiB), 3d meshes sized to fit with their finer-mesh check, fatigue that reuses its factorization (a 3d run from 266 s without an answer to 38 s), plots drawn from the solution just made |

## 14. Things that went wrong, and what we learned

- **The model invents numbers when it has none.** Asked for a stress profile with no table to read, it made one up (6 Nov). The fix was to give it the real table and a rule against filling in, never just a rule.
- **The model's own explanations of code can be wrong.** A note it wrote called a matrix by the wrong name (5 Nov). Code now arrives with fixed words only.
- **Citations without reading.** It once cited a value to the chapter without opening it (30 Oct). The citation check now refuses such a description before the professor sees it.
- **A server that would not start.** On 30 October two starts stalled right after `Using memory service URI`, and every request failed after several minutes with `400 FAILED_PRECONDITION`. Billing and the API were fine. Redeploying the same code cleared it. If it happens again, check the logs for `Uvicorn running` after each start.
- **Old chats and removed tools.** A chat that once called a tool that no longer exists crashes (29 Oct). Start new chats after removing a tool.
- **Browsers with several Google accounts** open storage links with the first account and get "Forbidden" (6 Nov), hence `?authuser=` in those links.
- **The python.org Python on a Mac has no certificates of its own**, so the first Drive permission run failed when collecting the permission from Google (9 Nov). The script now uses certifi's certificates.
- **Every live test costs money.** Keep them short and few, prefer offline tests, and say what a live run will cost before running it.

## 15. Open items

**Waiting on the professor:**

- **Reading A or reading B in fatigue.** Which stress drives the TSI: the stress a point carries, (1 − Φk)σ0 (reading A), or the undamaged stress σ0 (reading B)? On his DP600 bar (25 mm long, 6.4 mm diameter, simply supported, 98.8 kN/m fully reversed at 30 Hz), reading A never cracks (the TSI stops at 0.168, the outer fibre sheds load down to 260 MPa) and reading B cracks at 179,434 cycles. His answer of 23 October chose A, but the same answer expects bending cracks, which only B gives. This needs to go back to him. Both readings stay in every fatigue report until he decides.
- **A typo in his chapter**, Eq. (4.220c): it prints 1/24, 1/34, 1/44 where 1/2⁴, 1/3⁴, 1/4⁴ are meant. The agent's copy is left as printed. Tell him.

**Waiting on Aryan:**

- **Remove the old website** (Cloud Run `beam-agent` and its bucket, secret and service accounts) or keep it. It is open to anyone with its link and can spend the professor's money.
- **The weekly Drive renewal**, next about 16 November.

**Offered, not built:**

- Make the report's "Along the span" table match the plotted curve. The table gives the largest value within half a station spacing either side, the curve within 10 mm, so the same x shows two numbers (on a 2 m test bar at 200 mm: 10.99 MPa in the table, 7.72 MPa on the curve).
- Put the solver's "Values used" table above the picture links, so the professor always sees what was drawn.
- Let him plot only the TSI or only the stress (today every picture of the problem is drawn).
- When asked whether it has a beam solver, the agent names Euler-Bernoulli and Timoshenko while saying it does not use them, and overstates "mode shapes". A rule could stop that.

**Known limits:**

- In 3d, the time to solve grows fast with the elements across a section: 8 across a 7 m beam take seconds, 12 take about two minutes on a laptop. Readings A and B run one after the other; running them side by side would save about a fifth of a fatigue run and needs separate processes, so it was left out.
- The solver covers small-strain elastic bodies, and fatigue under a fully reversed load of constant amplitude. A pipe can be solved since 12 November, but not yet a pressure inside it: a traction here is one fixed vector, and a pressure acts square to the curved wall everywhere (a boiler problem was refused for this). There is no plasticity beyond the fatigue model.
- Near end moments the TSI in fatigue depends on the mesh, because a fixed stress pattern cannot shed load there.
- The second-model review of results is not built; every report says SKIPPED.

**Housekeeping:**

- `README.md` still describes the bridge-beam pipeline and should be rewritten around the UMT agent.
- The root `requirements.txt` is loose and misses matplotlib (see section 6).
- `evals/brief_25m.md` has an uncommitted edit of Aryan's on his laptop. Leave it to him.

## 16. Takeover checklist

1. **GitHub:** ask Aryan to add you as a collaborator on `aryanmudgal-tech/umt-research`.
2. **Google Cloud:** agree with Aryan and the professor how you get in. The cleaner way is for the professor to add your own Google account to the project, with roles for Agent Platform, Cloud Storage, Secret Manager and Logging, rather than sharing his login. Then make the `umt` gcloud configuration with your account.
3. **Your machine:** clone, make both virtual environments, run the tests (section 6).
4. **Read:** this file, `CLAUDE.md`, the `INSTRUCTION` in `beam_agent/agent.py`, and `tools/umt/problem.py` (the description format and the report).
5. **Try it:** solve a description offline. Save this as `problem.json` and run `.venv/bin/python scripts/solve_umt.py problem.json`, then `scripts/plot_umt.py problem.json` for its pictures:

   ```json
   {"title": "Simply supported DP600 bar in fatigue", "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064}, "material": {"name": "DP600"}, "supports": "simply supported", "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}], "analysis": {"type": "fatigue", "frequency": 30}}
   ```

6. **Use the live agent** in the Playground, with a small problem and a plot, and look at the result in `UMT agent graphs`.
7. **First deploy:** only with Aryan's yes, and with him watching the first time.
