# Graph Report - stellenpilot  (2026-12-26)

## Corpus Check
- 120 files · ~127,119 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 6, .woff2 4, .toml 3)

## Summary
- 1834 nodes · 4247 edges · 123 communities (91 shown, 32 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 189 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0422f17e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- builtin.py
- score.py
- mail_imap.py
- tailor.py
- pay.py
- test_core.py
- steps
- importer.py
- steps
- update.py
- evaluate.py
- steps
- steps
- cv_parse.py
- server.py
- with
- unsupported_claims
- required_german_level
- cli.py
- schedule.py
- .insert_job
- http.py
- Stellenpilot multi platform architecture
- Settings
- LLM
- app.py
- remotive.py
- gmail_sync.py
- sort_cv
- shortcut.py
- progress.py
- manual.py
- fetch
- RebindingTests
- make_handler
- steps
- test_ssrf.py
- _run
- theirstack.py
- config.py
- watchlist.py
- stellenpilot/__init__.py
- HttpError
- import_text
- clean_settings
- adzuna.py
- .test_eval_reports_and_saves
- RepostTests
- launch.py
- AddError
- Server
- DB
- local_day
- metrics
- friendly_error
- Job sources and their terms
- profile_text
- text.py
- Install guide
- worker.js
- to_toml
- test_dashboard_settings.py
- INSTALL.md
- Results: how well does the match score rank real jobs?
- pipeline.py
- re
- Path
- today
- parse_json
- SafeFetchTests
- LiveEventsTest
- diagnosis
- ._openai_compatible
- by_line_numbers
- grade_answer
- FlakyDownloadTest
- request_json
- Use a local AI model
- check.mjs
- _local_at
- contact_facts
- stellenpilot
- package.json
- Stellenpilot
- .jobs
- install_packages
- test_prep.py
- missed_today
- find_doc
- ImporterHonestyTests
- FakeIMAP
- The AI
- By hand
- german-level.js
- A. Install with Python
- dump_toml
- profile_gaps
- test_mail_imap.py
- Run with Docker
- Email status sync (optional)
- Live traffic for stellenpilot.dev
- record_demo.py
- rule_skills
- Fake
- Stellenpilot on a Mac
- Credits
- save_secrets
- _Fake
- Features
- _level_for
- Commands
- Releasing a new version
- InitAndHomeTest
- CLAUDE.md
- privacy.md
- stellenpilot

## God Nodes (most connected - your core abstractions)
1. `DB` - 94 edges
2. `make_handler()` - 67 edges
3. `Settings` - 66 edges
4. `_post()` - 46 edges
5. `friendly_error()` - 43 edges
6. `main()` - 40 edges
7. `request_json()` - 39 edges
8. `LLM` - 39 edges
9. `HttpError` - 35 edges
10. `_run()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `A standard library HTTP server, one SQLite connection and a lock` --references--> `DB`  [INFERRED]
  docs/architecture.md → stellenpilot/db.py
- `Why `think` is off for Qwen by default` --references--> `strip_thinking()`  [INFERRED]
  docs/architecture.md → stellenpilot/llm.py
- ``manual.py`: resolve the host once and pin the connection to that address` --references--> `resolve_public()`  [INFERRED]
  docs/architecture.md → stellenpilot/manual.py
- ``tailor.py`: why the truth guard is a vocabulary check and not another model call` --references--> `unsupported_claims()`  [INFERRED]
  docs/architecture.md → stellenpilot/tailor.py
- ``tailor.py`: why the truth guard is a vocabulary check and not another model call` --references--> `_valid_plan()`  [INFERRED]
  docs/architecture.md → stellenpilot/tailor.py

## Import Cycles
- None detected.

## Communities (123 total, 32 thin omitted)

### Community 0 - "builtin.py"
Cohesion: 0.06
Nodes (34): ai_dir(), auth_headers(), _diagnose(), download(), engine_asset(), engine_path(), ensure_running(), _fetch() (+26 more)

### Community 1 - "score.py"
Cohesion: 0.06
Nodes (22): english_summary(), is_must_have(), keyword_score(), _keyword_scored(), lifts(), llm_score(), score_job(), skill_overlap() (+14 more)

### Community 2 - "mail_imap.py"
Cohesion: 0.07
Nodes (13): _body_text(), check(), _connect(), fetch(), _header(), host_for(), MailError, build_digest() (+5 more)

### Community 3 - "tailor.py"
Cohesion: 0.09
Nodes (20): _base_doc(), build_cv(), build_letter(), _contact(), _entry(), _gap_sentence(), _gap_sentence_de(), _grey() (+12 more)

### Community 4 - "pay.py"
Cohesion: 0.10
Nodes (12): blue_card(), blue_card_info(), blue_card_lines(), _city(), deadline(), fill_pay(), _num(), salary() (+4 more)

### Community 6 - "test_core.py"
Cohesion: 0.12
Nodes (11): fetch(), fetch_json(), http_error(), running(), ServerTests, SourceTests, EndpointTests, RouteTests (+3 more)

### Community 7 - "steps"
Cohesion: 0.09
Nodes (31): runs-on, steps, PYTHONUTF8, jobs, audit, online, test, website (+23 more)

### Community 8 - "importer.py"
Cohesion: 0.12
Nodes (17): _arr(), _as_text(), _fact_ok(), _full_ai(), in_source(), _languages(), _list(), missing_lines() (+9 more)

### Community 9 - "steps"
Cohesion: 0.07
Nodes (30): outputs, runs-on, steps, jobs, build, publish, name, on (+22 more)

### Community 10 - "update.py"
Cohesion: 0.12
Nodes (9): _downloads(), _fetch(), homebrew(), latest(), parse(), platform(), status(), release() (+1 more)

### Community 11 - "evaluate.py"
Cohesion: 0.11
Nodes (13): bootstrap_ci(), default_out_dir(), evaluate(), _fmt(), format_report(), labels_from_csv(), labels_from_db(), make_sheet() (+5 more)

### Community 12 - "steps"
Cohesion: 0.07
Nodes (28): runs-on, steps, concurrency, cancel-in-progress, group, GH_TOKEN, jobs, build (+20 more)

### Community 13 - "steps"
Cohesion: 0.07
Nodes (26): runs-on, steps, concurrency, cancel-in-progress, group, GH_TOKEN, jobs, build (+18 more)

### Community 14 - "cv_parse.py"
Cohesion: 0.12
Nodes (13): build(), by_rules(), _clean(), entry(), good_enough(), heading_of(), join_lines(), _parts() (+5 more)

### Community 15 - "server.py"
Cohesion: 0.13
Nodes (18): install_command(), install_command_full(), packages_installed(), add_job(), make_docs(), make_prep(), my_german_level(), stronger_answer() (+10 more)

### Community 16 - "with"
Cohesion: 0.08
Nodes (25): runs-on, steps, jobs, build, name, on, push, workflow_dispatch (+17 more)

### Community 17 - "unsupported_claims"
Cohesion: 0.12
Nodes (9): _default_summary(), _honest_kind(), _indexed_profile(), keyword_plan(), make_plan(), _relevance(), unsupported_claims(), _valid_plan() (+1 more)

### Community 18 - "required_german_level"
Cohesion: 0.11
Nodes (9): letter_language(), german_too_high(), normalize_level(), profile_language_level(), required_german_level(), GermanLevelTests, LetterLanguageTests, RealAdPhrasesTests (+1 more)

### Community 19 - "cli.py"
Cohesion: 0.14
Nodes (11): _check_llm(), cmd_doctor(), cmd_init(), _examples_dir(), llm_status(), main(), setup_checks(), telegram_chat_ids() (+3 more)

### Community 20 - "schedule.py"
Cohesion: 0.19
Nodes (13): _cron_escape(), disable(), enable(), in_docker(), is_enabled(), _ours(), parse_time(), _read_crontab() (+5 more)

### Community 21 - ".insert_job"
Cohesion: 0.14
Nodes (4): now(), AppliedAtTest, DbTests, ReachedTests

### Community 22 - "http.py"
Cohesion: 0.16
Nodes (11): fetch(), job_type_from_title(), title_has_keyword(), fetch(), _geos(), fetch(), _job(), job() (+3 more)

### Community 23 - "Stellenpilot multi platform architecture"
Cohesion: 0.09
Nodes (20): A standard library HTTP server, one SQLite connection and a lock, `builtin.py`: why downloads are pinned by SHA256 and by commit, `tailor.py`: why the truth guard is a vocabulary check and not another model call, Why Stellenpilot is built this way, 10. Risks, 1. The one decision that matters, 2. Target picture, 3. Why phones cannot run the engine (+12 more)

### Community 24 - "Settings"
Cohesion: 0.13
Nodes (6): Settings, PipelineCapTest, DashboardCrashTest, ChecksTests, FakeLLM, ImportWithoutAITests

### Community 25 - "LLM"
Cohesion: 0.16
Nodes (4): LLM, LimitTest, LocalLLMTests, settings_for()

### Community 26 - "app.py"
Cohesion: 0.19
Nodes (10): _app_mode(), default_home(), main(), run(), _streams(), _window(), _already_running(), serve() (+2 more)

### Community 27 - "remotive.py"
Cohesion: 0.15
Nodes (9): fetch(), open_to(), title_excluded(), JobicyTest, fake(), fake(), OrderTest, RemotiveTest (+1 more)

### Community 28 - "gmail_sync.py"
Cohesion: 0.17
Nodes (10): write_private(), apply(), classify(), _company_matches(), _gmail_api_messages(), _pick(), _service(), sync() (+2 more)

### Community 29 - "sort_cv"
Cohesion: 0.19
Nodes (7): numbered(), sort_cv(), FakeLLM, LineNumberTests, RulesTests, sample(), summary()

### Community 30 - "shortcut.py"
Cohesion: 0.17
Nodes (11): frozen(), create(), _desk(), desktop_dir(), exists(), _icon(), _ps(), _python() (+3 more)

### Community 31 - "progress.py"
Cohesion: 0.20
Nodes (7): Busy, _now(), snapshot(), stage(), track(), writing(), TableTests

### Community 32 - "manual.py"
Cohesion: 0.19
Nodes (9): build_job(), _guess_with_llm(), job_from_feed(), job_from_jsonld(), _place(), _smartrecruiters_job(), _txt(), JsonLdShapeTests (+1 more)

### Community 33 - "fetch"
Cohesion: 0.14
Nodes (8): entries(), fetch(), read(), _place_ok(), starter_entries(), title_matches(), RemotePlaceTest, StarterListTest

### Community 34 - "RebindingTests"
Cohesion: 0.11
Nodes (5): `manual.py`: resolve the host once and pin the connection to that address, _PinnedHTTP, _PinnedHTTPS, _public(), RebindingTests

### Community 35 - "make_handler"
Cohesion: 0.25
Nodes (17): The Host header and `X-Jobhunt`: DNS rebinding and cross site requests, run(), make_handler(), background_run(), _body(), catch_up(), _cv_import(), _cv_save() (+9 more)

### Community 36 - "steps"
Cohesion: 0.11
Nodes (16): check-commits.sh script, RANGE, runs-on, steps, jobs, identity, name, on (+8 more)

### Community 37 - "test_ssrf.py"
Cohesion: 0.14
Nodes (4): check_url(), resolve_public(), _info(), Server

### Community 38 - "_run"
Cohesion: 0.13
Nodes (6): collect(), _run(), emit(), OfflineMessageTest, ParallelSourcesTest, fetch()

### Community 39 - "theirstack.py"
Cohesion: 0.20
Nodes (4): fetch(), _title_patterns(), FakeSettings, TheirStackTests

### Community 40 - "config.py"
Cohesion: 0.19
Nodes (6): save_user_config(), toml_comment(), toml_key(), toml_str(), toml_value(), EncoderTests

### Community 41 - "watchlist.py"
Cohesion: 0.31
Nodes (11): ashby(), _date(), fetch_company(), greenhouse(), lever(), personio(), smartrecruiters(), _sr_description() (+3 more)

### Community 42 - "stellenpilot/__init__.py"
Cohesion: 0.17
Nodes (3): use_system_store(), _bomb_docx(), TestTls

### Community 43 - "HttpError"
Cohesion: 0.14
Nodes (3): HttpError, stream_lines(), WatchlistTests

### Community 44 - "import_text"
Cohesion: 0.21
Nodes (8): _check_docx(), import_cv(), import_text(), _read_any(), read_cv_text(), _read_limited(), BombTests, _pdf_with_stream()

### Community 45 - "clean_settings"
Cohesion: 0.15
Nodes (4): clean_settings(), SwitchTests, LanguageTest, SettingsTest

### Community 46 - "adzuna.py"
Cohesion: 0.17
Nodes (7): fetch(), _normalize(), AdzunaPaging, fake(), az_page(), BAPaging, S

### Community 47 - ".test_eval_reports_and_saves"
Cohesion: 0.14
Nodes (4): EndToEndTests, FakeLLM, _job(), LabelTests

### Community 48 - "RepostTests"
Cohesion: 0.28
Nodes (4): _job(), RepostTests, _settings(), _Settings

### Community 49 - "launch.py"
Cohesion: 0.17
Nodes (4): cli_command(), open_window(), python(), HomebrewPathTests

### Community 50 - "AddError"
Cohesion: 0.21
Nodes (6): AddError, FetchError, open_public(), check_closed(), ClosedCheckTests, RedirectTests

### Community 53 - "local_day"
Cohesion: 0.18
Nodes (4): local_day(), weekly_summary(), BerlinTime, ClockTests

### Community 54 - "metrics"
Cohesion: 0.23
Nodes (6): auc(), metrics(), precision_at_k(), ranks(), spearman(), StatsTests

### Community 56 - "Job sources and their terms"
Cohesion: 0.15
Nodes (13): Adzuna, Arbeitnow, At a glance, Bundesagentur für Arbeit, Company watchlist feeds, German level phrases, How many jobs to expect, Job sources and their terms (+5 more)

### Community 57 - "profile_text"
Cohesion: 0.18
Nodes (6): is_learning_group(), learning_items(), _mentioned(), profile_text(), coverage(), sentence_checks()

### Community 58 - "text.py"
Cohesion: 0.18
Nodes (5): _coordinated(), _dist(), _lang_matches(), requires_fluent_german(), TextTests

### Community 59 - "Install guide"
Cohesion: 0.17
Nodes (12): 1. My CV (5 minutes), 2. Settings (3 minutes), 3. Run your first search, B. Install with Docker, First day setup, Install guide, Optional extras, Troubleshooting (+4 more)

### Community 60 - "worker.js"
Cohesion: 0.26
Nodes (5): CLICKS, fetch(), Live, platformOf(), totals()

### Community 61 - "to_toml"
Cohesion: 0.26
Nodes (5): saved_cv_text(), to_toml(), _cv_reread(), reread_offer(), ProfileTomlTests

### Community 62 - "test_dashboard_settings.py"
Cohesion: 0.17
Nodes (4): with_language(), CredentialsTest, SettingsTabsTest, TodayPageTest

### Community 63 - "INSTALL.md"
Cohesion: 0.22
Nodes (4): Daily digest by email or Telegram, Email, Telegram (easiest), Uninstall completely

### Community 64 - "Results: how well does the match score rank real jobs?"
Cohesion: 0.18
Nodes (9): 1. Get labels, 2. Run it, 3. Read the table, Is the scoring any good? `stellenpilot eval`, Limits, Results: how well does the match score rank real jobs?, Setup, The numbers (+1 more)

### Community 65 - "pipeline.py"
Cohesion: 0.20
Nodes (4): job_ad(), _mock_user(), repost_since(), PromptTests

### Community 66 - "re"
Cohesion: 0.35
Nodes (6): build(), en_text(), faq_ld(), inner_span(), swap(), with_faq_ld()

### Community 67 - "Path"
Cohesion: 0.24
Nodes (4): load_dotenv(), _merge(), tighten_private_files(), SecretFileTests

### Community 68 - "today"
Cohesion: 0.27
Nodes (5): today(), _iso(), _load(), load_demo(), dedupe_key()

### Community 69 - "parse_json"
Cohesion: 0.20
Nodes (4): parse_json(), ParseJsonTests, ThinkingTest, fake()

### Community 70 - "SafeFetchTests"
Cohesion: 0.20
Nodes (3): fetch_page(), ManualAddTests, SafeFetchTests

### Community 72 - "diagnosis"
Cohesion: 0.33
Nodes (4): diagnosis(), _reached(), app(), DiagnosisTests

### Community 73 - "._openai_compatible"
Cohesion: 0.29
Nodes (4): Why `think` is off for Qwen by default, strip_thinking(), aside(), current()

### Community 74 - "by_line_numbers"
Cohesion: 0.20
Nodes (4): by_line_numbers(), _looks_like_heading(), _nums(), _trim()

### Community 75 - "grade_answer"
Cohesion: 0.27
Nodes (3): grade_answer(), FakeLLM, MockInterviewTests

### Community 77 - "request_json"
Cohesion: 0.39
Nodes (6): request_json(), send_telegram(), _details(), fetch(), _normalize(), _search()

### Community 78 - "Use a local AI model"
Cohesion: 0.22
Nodes (9): Docker, Option 0: Built-in AI (easiest), Option 1: Ollama, Option 2: LM Studio, Option 3: llama.cpp, vLLM or anything OpenAI compatible, Speed, Troubleshooting, Use a local AI model (+1 more)

### Community 79 - "check.mjs"
Cohesion: 0.22
Nodes (6): d, e, now, s, src, t

### Community 81 - "contact_facts"
Cohesion: 0.25
Nodes (3): contact_facts(), _phone(), ImporterTests

### Community 82 - "stellenpilot"
Cohesion: 0.25
Nodes (7): services, stellenpilot, build, image, ports, restart, volumes

### Community 84 - "package.json"
Cohesion: 0.29
Nodes (7): devDependencies, wrangler@^4.167.0, private, scripts, check, deploy, wrangler

### Community 85 - "Stellenpilot"
Cohesion: 0.25
Nodes (7): Contributing, How it works, Install, License, More, Stellenpilot, Why try it

### Community 88 - "test_prep.py"
Cohesion: 0.36
Nodes (3): basic_prep(), BasicPrepTests, NoAI

### Community 89 - "missed_today"
Cohesion: 0.25
Nodes (3): missed_today(), FakeSettings, ScheduleTest

### Community 90 - "find_doc"
Cohesion: 0.32
Nodes (3): find_doc(), in_output(), FindDocTest

### Community 93 - "The AI"
Cohesion: 0.29
Nodes (5): Choose your AI, Measured, not assumed, The AI, Truthful by design, What the AI does for you

### Community 94 - "By hand"
Cohesion: 0.29
Nodes (7): By hand, Linux (cron), macOS, Run it every day, The dashboard, The easy way: the dashboard, Windows (Task Scheduler)

### Community 95 - "german-level.js"
Cohesion: 0.52
Nodes (5): check(), coordinated(), dist(), langMatches(), spans()

### Community 96 - "A. Install with Python"
Cohesion: 0.29
Nodes (7): A. Install with Python, Get the project, Optional: PDF export, Step 1: Install Python (once), Step 2: Install Stellenpilot, Step 3: Install it, Step 4: Make your workspace

### Community 100 - "Run with Docker"
Cohesion: 0.33
Nodes (6): Daily run, Everyday commands, Good to know, Run with Docker, Smaller image without PDF export, Start

### Community 101 - "Email status sync (optional)"
Cohesion: 0.33
Nodes (5): Email status sync (optional), Good to know, One time setup by hand (about 10 minutes), The easy way: email address and app password (about 2 minutes), The other way: your own Google key file (about 10 minutes)

### Community 102 - "Live traffic for stellenpilot.dev"
Cohesion: 0.33
Nodes (5): Files, First deploy, Limits, Live traffic for stellenpilot.dev, What it shows

### Community 106 - "Stellenpilot on a Mac"
Cohesion: 0.40
Nodes (5): Install the app, Remove it, Stellenpilot on a Mac, The first start (once), Using it

### Community 107 - "Credits"
Cohesion: 0.40
Nodes (4): Credits, Fonts, Ideas and methods, Job data

### Community 110 - "Features"
Cohesion: 0.50
Nodes (3): Automation, Features, The dashboard

## Knowledge Gaps
- **1 isolated node(s):** `stellenpilot`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 635 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DB` connect `DB` to `score.py`, `mail_imap.py`, `pathlib`, `test_core.py`, `evaluate.py`, `server.py`, `cli.py`, `.insert_job`, `Stellenpilot multi platform architecture`, `make_handler`, `_run`, `.test_eval_reports_and_saves`, `RepostTests`, `AddError`, `local_day`, `pipeline.py`, `today`, `LiveEventsTest`, `grade_answer`, `json`, `.jobs`, `test_prep.py`, `test_mail_imap.py`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 24 inferred relationships involving `DB` (e.g. with `A standard library HTTP server, one SQLite connection and a lock` and `_load()`) actually correct?**
  _`DB` has 24 INFERRED edges - model-reasoned connections that need verification._
- **What connects `stellenpilot` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `builtin.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `make_handler()` connect `make_handler` to `score.py`, `pay.py`, `pathlib`, `test_core.py`, `importer.py`, `server.py`, `cli.py`, `schedule.py`, `Settings`, `LLM`, `app.py`, `gmail_sync.py`, `config.py`, `import_text`, `AddError`, `DB`, `friendly_error`, `to_toml`, `grade_answer`, `json`, `test_prep.py`, `test_mail_imap.py`, `save_secrets`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `make_handler()` (e.g. with `AddError` and `ScheduleError`) actually correct?**
  _`make_handler()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `score.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06168831168831169 - nodes in this community are weakly interconnected._