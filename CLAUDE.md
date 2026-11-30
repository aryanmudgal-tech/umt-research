# The 25-Meter Agent — working agreements

Agentic AI for Prof. Cemal Basaran's unified mechanics theory (UMT) research. The
agent he uses (`beam_agent/`) answers from his documents and solves the UMT finite
element equations (`tools/umt/`). The older bridge-beam pipeline (Galerkin FEM → ACI
318 concrete design → cost analysis → DXF drawings, with an adversarial verifier)
stays in this repository for the website only: since 2026-10-30 the professor wants
UMT and nothing Newtonian on the agent, and the deploy does not ship it. Plan and
evidence for the pipeline: [PROPOSAL.md](PROPOSAL.md).

## Git: commit very frequently, always as Aryan

**Repository:** https://github.com/aryanmudgal-tech/umt-research (remote `origin`,
branch `main`). This directory is the repository root.

- **Commit very frequently.** Commit at every natural checkpoint — a file finished,
  a stage working, tests going green, a doc updated — without waiting to be asked.
  Push immediately after each commit; work that sits uncommitted on the machine
  does not exist as far as this repo is concerned.
- **One logical change per commit.** As a rule of thumb a commit touches a handful
  of files, not a dozen, and hundreds of lines, not thousands. A commit of 20 files
  and 3,000 lines means several commits were missed. Concretely:
  - a new module and its tests go in together, on their own, the moment they pass;
  - a bug fix and its regression test are one commit, separate from any other fix;
  - documentation and comment changes are their own commit;
  - a refactor is never mixed with a behaviour change.
- **Never batch a whole feature or a whole background task into one commit.** When
  work is delegated to subagents, tell them in their prompt to commit and push each
  piece as it goes green rather than once at the end, and commit each phase's output
  as it lands instead of waiting for the run to finish. A long run should show up as
  a steady series of commits, not silence followed by one enormous one.
- **The author is always Aryan Mudgal `<aryanmudgal4493@gmail.com>`.** Never Claude.
- **No Claude attribution of any kind in commits:** no `Co-Authored-By: Claude`
  trailers, no `Claude-Session:` trailers, no "Generated with Claude Code" footers.
  Commits must look exactly like Aryan made them from his own terminal.
- Never change `user.name` / `user.email`, locally or globally.
- Don't commit `.env` (it holds the Gemini API key) or anything under `results/`
  or `sandbox/` — `.gitignore` already covers these.

## Running things

```bash
.venv/bin/python -m pytest evals/ -q                        # full offline suite, no API calls
.venv/bin/python agent/run_phase1.py                        # live run: brief -> verified report
.venv/bin/python scripts/solve_umt.py problem.json          # one UMT problem, offline, no model calls
.venv/bin/python scripts/plot_umt.py problem.json           # the same, with its TSI and stress drawn into plots/
.venv/bin/python -m web.demo --port 8765                    # the website with a replayed run
.venv/bin/uvicorn web.app:create_app --factory --port 8080  # the website, live
```

The venv is Python 3.12 (`/usr/local/bin/python3.12`); a 3.14 venv fails to build.
The browser and PDF tests need Playwright's Chromium (`python -m playwright
install chromium`) and skip without it. Since 2026-10-02 the Gemini key is on
the paid tier; Flash models still return 503 under load, so calls retry with
backoff, each model turn has a time budget, and the roster falls back. Tests
must never call an LLM or the network.

Since 2026-10-23 the professor uses the agent on Google's Agent Platform
(formerly Vertex AI): he chats with `beam_agent/` on its Playground page in the
Cloud console. It reaches Gemini with the project's own account, no API key,
and calls the models on the `global` endpoint (none answer in us-central1).
Deploy changes to the same agent, from the repository root:

```bash
.venv-deploy/bin/python deploy/agent_platform.py --project gen-lang-client-0841593868 --update 3441449679584231424
```

`.venv-deploy` holds the deploy library (setup in the script's docstring). Only the
files in `SHIPPED` in that script go to the server. The
cost settings live in `beam_agent/.agent_engine_config.json` (no instance kept
running, at most one, 2 CPUs and 8Gi since 2026-11-11 for 3d) and the script
refuses anything costlier. The
project's billing is real money: ask Aryan before any deploy or cloud change.

The older website (`web/`, no login by Aryan's decision; `deploy/cloudrun.sh`)
is no longer the professor's interface and is due to be removed.

## How the system is built

- The LLM never does arithmetic. It reads the documents, writes the description of a
  problem, and explains. Deterministic Python computes, and writes the report the
  professor reads; no model retypes a number.
- Nothing on the agent may use or offer Newtonian mechanics or classical beam theory.
  A beam is a body meshed as a continuum (`tools/umt/fem.py`, the formulation's
  Eq. 14). What his documents say about Newton they may still quote, when asked.
- Every UMT result passes plain-Python checks (`tools/umt/problem.py`): rigid
  translation, physical mass, equilibrium or the energy balance of Eq. (18), and a
  finer mesh. It does not yet have a second-model review: that is reported as SKIPPED.
  A skipped check is never counted as a pass.
- A value cited to a document must be printed in that document, or the solver refuses
  it and the model corrects it (`umt_reference.cited_value_is_printed`).
- Asked for code, the agent hands over the solver's own files, whole or a part, cut
  from the files and passed on character for character (`agent/source_code.py`). It
  never writes new code: asked to, it shows the tested part with a fixed sentence
  saying why. The model writes nothing above the code; a note it wrote, tried live,
  got the physics wrong.
- The agent reads pictures and documents from a Google Drive folder shared with its
  identity (`service-83244058244@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) as
  Viewer (`agent/drive_files.py`): pictures and PDFs reach the model as they are,
  Google Docs as PDFs, Word files as text and pictures.
- The Playground's own "Upload local file" (the + beside its chat box) stays greyed
  out for this agent. On 2026-11-30 the agent was given a Cloud Storage file store
  (`gs://umt-chat-files-gen-lang-client-0841593868`, private, files deleted after 30
  days; `FILE_STORE` in the deploy script) to test whether that turns it on: it did
  not, and Google does not say why. Pictures come in through Drive.
- The Playground cannot show pictures. Asked for a plot, the agent solves the problem
  again on the server and draws it with `scripts/plot_umt.py` (`agent/plot_links.py`).
  The PNGs go to the professor's Google Drive, in a folder of their own inside "UMT
  agent graphs" (`agent/drive_graphs.py`): a service account has no Drive storage, so
  the agent saves as the professor with Google's narrowest permission, drive.file,
  given once with `deploy/drive_permission.py` and kept in Secret Manager
  (`umt-drive-graphs`). Everything on the Google side is in his name, not Aryan's.
  The app stays in Google's Testing status by Aryan's choice, so the permission lapses
  after 7 days: Aryan reruns `python3 deploy/drive_permission.py "<client JSON>"` weekly
  and nothing else (no redeploy; the server rereads the newest permission when the old
  one fails). The client JSON is in `~/Documents/05 Personal/Security-Keys-REVIEW/`; a
  launcher in `UMT-Research/deploy/` lets the same command run from the parent folder.
  Asked for graphs in his Drive, in any chat, the agent makes them with plot_pictures:
  on 2026-11-30 it told him its Drive access was read-only, because nothing said so.
  Without it, or if Drive refuses, they go to the bucket
  `umt-plots-gen-lang-client-0841593868` with a link to each. The bucket is not public. Each link names the professor's
  account (`?authuser=`): a browser with several accounts signed in opens a storage
  link with the first, and Aryan's was refused. Asked for the code, it hands over
  `scripts/plot_umt.py` with the problem written out (`source_code.plot`), and the
  professor draws it on his computer. A distribution is read from the report's
  "Along the span" table, never filled in: on 2026-11-06, with no such table, the
  model invented a TSI and stress profile along a beam from a linear moment.
- Since 2026-11-11 the agent models every round or rectangular bar in 3d unless asked
  for 2d. 3d meshes are sized so that a solution and its finer-mesh check fit
  (`problem.MAX_UNKNOWNS`, 8 across a rectangle, 2 more across for the check): time
  to factor, not memory, is what grows. Fatigue reuses the factorization between
  blocks and assembles K_k only to factor it (`fatigue.Nearby`), which took a 3d
  run from 266 s without an answer to 38 s. A plot of the problem just solved is
  drawn from that solution (`agent._SOLVED`), not solved again.
- A pipe (circular hollow section) is a shape of its own since 2026-11-12, at the
  professor's request: `mesh.pipe` makes hex20 bricks over the ring, numbered as the
  other sections are, with midside nodes on the circles; its pins hold the wall where
  the centre lines cross it, since a pipe has no centre. A 3d Timoshenko beam element
  was built on 2026-11-11 and taken out the next day: he does not want one.
- An S-N curve (stress amplitude against cycles to crack initiation, Figs. 16-17 of
  Lee & Basaran (2022)) is the analysis `sn_curve` since 2026-11-16: fatigue at each
  amplitude in turn, pulled along the axis, on a 1d bar of the specimen's area (the
  stress is uniform, as in the paper's tests; twelve amplitudes in about 2 s; it gives
  the paper's printed 85,000 / 140,000 / 360,000 cycles within 3 %). The drawing adds
  the tests of Torabian et al. (2017), read off Fig. 17 by Aryan's choice and marked
  approximate (`tools/umt/fatigue_tests.py`). A specimen pulled along its axis in 2d
  or 3d takes `"supports": "axial"`: held as a cantilever, the paper's specimen showed
  358 MPa under a nominal 300 and failed its finer mesh.
- The entropy of vacancies against temperature (Figs. 2-3 of Lee & Basaran (2022)) is
  the analysis `vacancy_entropy`, with no body (`tools/umt/vacancy_entropy.py`): Eqs.
  (9), (11) and (13) with Table 1 as printed. Eq. (13) gives back the concentrations
  printed in Eq. (14), but the entropies come out some sixty times the paper's Table 3
  (8.0e-6 against about 1e-7 J K^-1 m^-3 at 398 K): the paper does not say what lattice
  sites or units its figures use. The report says so, and the curve is never scaled.
- The agent must not say which reading Lee & Basaran (2022) uses: live it told the
  professor "reading B" as a fact. The paper can be read either way; it is his call.
- The instruction is not one of his documents: a live answer quoted its sentence about
  beams as "Formulation, Section 6, p. 4". The citation check catches numbers only,
  so the instruction forbids quoting itself as his words.
- Reports are preliminary engineering for research and teaching — not a sealed design.
