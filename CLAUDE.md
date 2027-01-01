# CLAUDE.md - AI Assistant Guide for Research Repository

**Repository**: Research
**Last Updated**: 2027-01-01
**Status**: Active — several independent research projects

## Table of Contents
- [Repository Overview](#repository-overview)
- [Codebase Structure](#codebase-structure)
- [Development Workflows](#development-workflows)
- [Key Conventions](#key-conventions)
- [AI Assistant Guidelines](#ai-assistant-guidelines)
- [Technology Stack](#technology-stack)
- [Common Tasks](#common-tasks)

---

## Repository Overview

### Purpose
This is a research repository for experimental projects, proof-of-concepts, and learning exercises. The repository is designed to be flexible and accommodate various types of research work.

### Current State
- **Status**: Holds several self-contained project folders (see Directory Layout)
- **Branch Strategy**: Feature branches prefixed with `claude/`
- **Main Branch**: To be determined (typically `main` or `master`)

---

## Codebase Structure

### Directory Layout
```
Research/
├── CLAUDE.md                 # This file - AI assistant guidelines
├── README.md                 # Repository readme
├── index.html                # Root landing page
├── .gitignore
├── Lego/                     # Lego build for the user's daughter: piece list, 3D step-by-step pages (see below)
├── TB/                       # Intercompany consolidation worked example: web page, CSVs, Python, workbook, independent check (see below)
├── VAR/                      # Brown's three VaR backtests on the NASDAQ: site and independent check (see below)
├── baseball_var/             # Project folder
├── bets/                     # Shared log of the user's actual bets, every sport (see below)
├── card_trick/               # The 21 card trick, a step-by-step page for a child (see below)
├── expense/                  # Personal cash-flow Streamlit app on bank exports (see below)
├── fantasy_premier_league/   # FPL boards, weekly transfer and captain planner (see below)
├── golf/                     # Project folder
├── hurling/                  # GAA hurling Team/Hurler of the Week app (see below)
├── kelly_sim/                # Project folder
├── marbles/                  # "Long way down" marble-run build: design, build page, 3D page, independent check (see below)
├── march_madness/            # Project folder
├── monopoly/                 # Brown's "Monopoly 101": playing guide and maths pages, game engine, independent check (see below)
├── nfl_report/               # NFL five-factor system: site, bet ledger, weekly routine (see below)
├── premier_league_handicap/  # Handicap-adjusted Premier League: site and weekly routine (see below)
└── rugby_urc/                # URC five-factor handicap system: site, app, weekly routine (see below)
```

**Note**: As the repository grows, update this section to reflect the actual structure.

### Key Directories
- **`hurling/`** — static, mobile-first app for the 2026 GAA.ie Hurling Team of the Week and
  Hurler of the Week, plus a comparison with the 2026 All-Stars. Data lives in three files in
  `hurling/data/` (teams, hurlers of the week, All-Stars) that join on exact player + county
  spellings; `index.html` renders it. The final's team is not GAA.ie's: it is built from
  media player ratings, kept with their sources in that week's `selection` (a week with a
  `basis` is drawn outlined and with its ratings table). The live app is GitHub Pages
  (`https://zenoonan.github.io/Research/hurling/`); each view has its own `#link` (`#grid`,
  `#by-week`, `#all-stars`…), so no element id may equal a view name. After any data or
  `index.html` change, run `python3 hurling/build_standalone.py` (works from any folder) to
  regenerate `standalone.html`, the data-inlined copy used to preview a branch before merge.
  The build swaps out everything from `Promise.all([` up to the filter-listener line
  `['weekFilter','countyFilter','search']`: keep that line as it is. See `hurling/README.md`.
- **`expense/`** — Streamlit app (`finance_cash.py`) analysing Visa and current account bank
  exports. The repo is public, so **never commit real bank data**: the user's exports, mapping and
  balances live outside the repo, and only the generated `sample_data/` is tracked (`.gitignore`
  enforces this). Regenerate sample data with `python3 generate_sample_data.py`; run
  `pytest test_finance.py` inside `expense/`. The user runs **Streamlit 1.45** locally, so run the
  tests under `streamlit==1.45.1` (in a venv) as well as the latest before relying on any newer
  Streamlit API: `width='stretch'` passed the latest and crashed theirs. The user also edits
  `finance_cash.py` and `bank_exports.py` locally, against their real exports, so the repo can
  fall behind: before changing either, ask whether their copy has moved on. When they send it,
  take it as the base and bring the tests, sample data and README in line, leaving out any real
  balance or transaction text it quotes. See `expense/README.md`.
- **`rugby_urc/`** — the URC five-factor against-the-spread system, run weekly through the
  2026-27 season. Each week: reconcile and load the scraped round (`import_turnovers.py`), the
  user's entry sheet (`entry_sheet.py import`), then run `season_report.py`, `shadow_factors.py`,
  `spot_check.py draw`, `build_site.py` (the GitHub Pages `index.html`) and
  `entry_sheet.py export`. Then run `python3 test_independent.py`, which must end "all checks
  passed": it recomputes every published figure (report, shadow votes, site, bet tracker)
  **without importing the pipeline**; keep it that way. `python3 test_pipeline.py` checks the
  plumbing on generated data. See `rugby_urc/README.md`, *Each week* and *Tests*.
  Lines arrive as entry sheets or bookmaker screenshots. **After any update, run
  `entry_sheet.py export` and send the user the fresh `rugby_urc/entry/urc_2026_entry.xlsx`**:
  it is the one current copy they type into. Each export is version-stamped, and an older copy
  cannot change a stored line for an unplayed match (listed instead: ask the user, then
  `--accept-older` if theirs is newer). See the README, *Lines from the phone or the laptop*.
  **Before setting up 2027-28**, ask the user whether the power factor keeps its rule or switches
  to the 3-point version (shadow factor `power_3`), then move `POWER_RULE_DECIDED_FOR` in
  `season_report.py` on; `season_report.py`, `import_fixtures.py` and the site raise it once the
  new season's fixtures are loaded. Past picks are not frozen, by the user's choice: the bet log
  is the record of what was bet, and any rule change is written up in the README.
- **`bets/`** — `bet_log.csv`, the user's actual bets in every sport, one row per bet. Public, and
  read by `rugby_urc/my_bets.py`. Ids are never reused; special offers are left out. See
  `bets/README.md`.
- **`nfl_report/`** — Aaron Brown's NFL five-factor against-the-spread system: the 2010-16
  replication plus seasons generated from raw data, run weekly through 2026-27. Each week: load
  the user's pro-football-reference rows into `data/results_2026.csv` **before** refreshing lines
  (a game's line freezes once it is played), save the nflverse export as `data/schedule_lines.csv`,
  then run `enrich_odds.py`, `season_report.py`, `build_site.py` (the GitHub Pages `index.html`)
  and `ledger.py`. The user logs bets in a claude.ai ledger page (`ledger.html`); they are copied
  to `data/my_bets_2026.csv`, public by the user's choice, with bonus bet builders left out.
  `bets/bet_log.csv` is not read. See `nfl_report/README.md`, *Updating the season in progress*.
- **`premier_league_handicap/`** — the Premier League table re-scored with the user's
  pre-season handicaps (earned pro rata: handicap × played / 38), plus Asian handicap covers
  and win-and-draw bets. Published as a GitHub Pages site and updated weekly through 2026-27.
  Each week:
  - write the user's FBref paste to `data/2026_2027/results.csv`;
  - save their football-data export as `data/2026_2027/football_data.csv`;
  - run `python3 build_site.py`;
  - run `python3 test_pipeline.py`, which must end "All checks passed".

  The test recomputes every published figure **without importing the pipeline**. Keep it that
  way: a shared-code check once passed a day/month transposition. See
  `premier_league_handicap/README.md`.
- **`VAR/`** — Aaron Brown's VaR article (*Forced by the Sternest Circumstances*, Wilmott
  2009): three daily 99% VaR methods on the NASDAQ Composite, each scored against his three
  backtests. Published as a GitHub Pages site. After any change to the data,
  `var_backtest.py` or `template.html`:
  - run `python3 build_site.py` (the report, the charts and `index.html`, in one go);
  - run `python3 test_pipeline.py`, which must end "All checks passed";
  - run `python3 test_pipeline.py --self-test`, which must catch every planted fault.

  The test recomputes every published figure from the raw CSV with the standard library
  alone and **never imports the pipeline**. Keep it that way. The historical-simulation
  percentile follows the article's rank rule, `p × (n + 1)`, not numpy's default: the
  default breaks on 1.12% of ideal days and once overstated that method's failure, and a
  check built on the same numpy call would have agreed with it. See `VAR/README.md`.
- **`TB/`** — intercompany consolidation worked example: three companies, invented figures.
  `data/` holds the account map, the company TBs and the markup, cut down to the intercompany
  accounts at the user's request (no share capital, investments, loans or interest); `consolidate.py`
  generates the eliminations (never typed), consolidates in two layers and runs thirteen checks into
  `output/`; `build_workbook.py` builds `ic_consolidation.xlsx` with live formulas;
  `build_site.py` builds the GitHub Pages `index.html` from `template.html`, and the page redoes
  the consolidation in the browser (its `tb-engine` script ports `consolidate.py`). After any
  change to `data/`:
  - run `python3 consolidate.py`, `python3 build_workbook.py` and `python3 build_site.py`;
  - recalculate the workbook (open and save it in Excel, or LibreOffice): openpyxl writes no
    values, and the test checks the values the spreadsheet worked out;
  - run `python3 test_pipeline.py`, which must end "All checks passed", and
    `python3 test_pipeline.py --self-test`, which must catch every planted fault.

  After a change to `template.html`, run `build_site.py` and both tests. The test recomputes
  every published figure, CSVs, workbook and page alike, **without importing the pipeline**;
  keep it that way. It runs the page's engine script under Node (needed) on the example and on
  each problem, so a change to `consolidate.py` needs the same change in the engine. The engine's
  `by_pair` (the Consolidation tab's colours, one per pair of companies) is the page's own and
  has no counterpart in `consolidate.py`; the test recomputes it line by line. It also
  runs the README's three "Try it" problems through `consolidate.py` and expects exactly checks
  4, 5, 6, 9, 10 / 4, 5 / 4, 6, 9, 10 to fail.
  See `TB/README.md`.
- **`marbles/`** — "the long way down", a build for the Smyths Electronic Marble Run (310
  pieces) without its motor lift, on the user's small kids' table: all 41 tracks in the user's
  photos of their set, built in seven stages from the table up, each ending with marble tests.
  Pieces are named and coloured as the photos show them; `NOT_IN_PHOTOS` in `design.py` lists
  the four manual pieces the photos don't show, which the run must not use. Every track has
  both rings at one level except six kinds of piece whose start ring stands a level up
  (`RAISED_START`; the test's `RAISED`): grey arc, blue dish, red wheel track, orange swoop, tan
  double dish, yellow spiral. Their step comes last on the finish ring's level. A blue dish is a
  bowl with a bare hole: nothing may stand on it but the steering wheel, clipped to its rim,
  whose hub fills a level; the set has one, so the other bowl tops its pillar. The grey arc's
  and orange swoop's channels run past their middle ring, on the right of the marble's way, not
  through it (`arc_path`, `swoop_path`). So the arc beside I holds I a little wide of H
  (`STANDS`, in the design and the test): no solid track may join H and I, only the jump. The yellow block
  fills 2 levels, the orange legs 3. The swoop's and spiral's step is read from the manual, not
  yet built; the rest came from the user's half-built run: ask for photos of their build when a step seems not to fit, and re-plan from what is
  built. The brown squiggle is a big S traced off the user's photo (`squiggle_path`; the
  test's `SIZE['squiggle']`): its steps name the curl end (start) and the window end (finish)
  and the side it swings out to first. When words aren't enough, send the user pictures: their
  own photo marked up, and 3D views from their angle. Ticks on the page are keyed by track id and kept only for the layout they were made
  on (a fingerprint in `build_site.py`), so a re-plan clears them, saying so.
  `design.py` holds the layout and
  checks its rules (stacking, neighbouring pillars, clearance from piece sizes estimated off the
  manual's drawings, every route ending in a catch dish, each stage's tests covering what it
  adds); `build_site.py` writes the GitHub Pages `index.html` from `template.html`, then runs
  `build_3d.py`, which writes `3d.html` (each stage in 3D, three.js 0.128.0 from jsDelivr) from
  `template_3d.html`, reusing `build_site.py`'s maps, steps and test cards. After any change to
  `design.py`, `build_site.py`, `build_3d.py`, `template.html` or `template_3d.html`:
  - run `python3 design.py` and `python3 build_site.py` (it writes both pages);
  - run `python3 test_design.py`, which must end "all checks passed", and
    `python3 test_design.py --self-test`, which must catch every planted fault.

  The test reads the steps back off the page, stacks the pillars and rolls its own marbles
  **without importing the pipeline**; keep it that way: the first sketch passed its own checker
  with a track's tail rising into the dish above it. It checks `3d.html` against `index.html`
  the same way (scene, maps, steps, tests, links, and nothing loaded but the pinned three.js);
  render changes to `template_3d.html` still need a look in a browser. The manual is not in the repo; the base
  heights and piece sizes are estimates, which the page's level check and marble tests confirm.
  See `marbles/README.md`.
- **`march_madness/`** — Aaron Brown's "Quants go mad in March" bracket model (his 2019
  workbook, kept in `reference/`), re-implemented and verified, with two Value-pipeline bugs
  fixed. Two GitHub Pages pages: `index.html` (the model) and `value_tutorial.html` (the
  Value factor built step by step as an Excel sheet), plus the workbook
  `value_walkthrough.xlsx`. The tutorial's sheet layouts live once, as data, in
  `value_sheets.py`: the page lays them out in JavaScript and computes every cell with its own
  formula engine, the workbook builder lays them out in Python, so a change to the layout
  logic (`instantiate` and the context builders) must be made in both. After any change:
  - run `python3 build_site.py`, `python3 build_value_tutorial.py` and
    `python3 build_value_workbook.py` (`python3 extract_model.py --report` first if the
    source workbook or the extraction changed; it re-checks the model cell by cell);
  - recalculate `value_walkthrough.xlsx` (open and save it in Excel, or LibreOffice):
    openpyxl writes no values, and phone previews show only stored values.
  See `march_madness/README.md`.
- **`monopoly/`** — Aaron Brown's "Monopoly 101" (*Wilmott* 2003) as a playing guide
  (`index.html`) and a maths page (`theory.html`), both on GitHub Pages. The guide is for people
  who just want to play better: plain words, a picture for each point, and something to do at the
  table. `analysis/` recomputes the articles (`papers.py`), works out the playing numbers
  (`playing.py`) and plays the games (`experiments.py`, on `engine.py`), all into `results/`;
  `build_site.py` puts `style.css`, the fonts and the numbers into `template.html` and
  `template_theory.html`. A number in the text is `{{name}}`, worked out in `facts()`; the advice
  around it is prose, so read it again if a result changes. After any change:
  - run the `analysis/` scripts whose inputs changed (`experiments.py choices` takes 5 minutes);
  - run `python3 build_site.py`;
  - run `python3 test_pipeline.py`, which must end "All checks passed", and
    `python3 test_pipeline.py --self-test`, which must catch every planted fault.

  The test recomputes every published figure with the standard library and replays a sample of
  the games with a second engine, **without importing the pipeline**; keep it that way. Before
  saying the articles are wrong, look at the PDF page itself: text extraction drops the
  equations, and the July 2026 version "corrected" a rule that was printed exactly right. Brown's
  fitted betas and "maximum" values can't be checked, so don't count them as verified. See
  `monopoly/README.md`.
- **`Lego/`** — Lego builds for the user's daughter, from pieces they already own, listed in
  `pieces.csv` (read off the user's photos). First build: `honey_shop/index.html`, 3D steps on
  GitHub Pages (three.js 0.128.0 from jsDelivr); the design is the page's own `model` JSON,
  with extras such as the pond as later `part`s of the same steps. After
  any change to it or `pieces.csv`, run `python3 Lego/honey_shop/check_design.py` (must end "all
  checks passed") and again with `--self-test`; look at render changes in a browser. The repo is
  public: **don't commit the photos**. `secret_tower/` holds a castle, a tower house and a floating island from the box of 2x4s, generated by
  `design.py`: after any change run its `build.py`, `check_design.py` and `check_design.py --self-test`;
  the check never imports the design, keep it that way. See `Lego/README.md`.
- **`card_trick/`** — the 21 card trick as one self-contained GitHub Pages page, `index.html`, with
  no build step. After a change, step through it in a browser: any card picked must end 11th, and the "Why it works"
  picture's path must match the numbers shown in the steps.
- **`fantasy_premier_league/`** — FPL boards and the weekly planner. The boards (`shots.py`,
  `teams.py`, their `build_*.py` pages) rank what players and clubs have done each gameweek.
  `planner.py` turns them, a weighted fixture ticker (6,5,4,3,2,1) and projected points typed in
  from the user's screenshots into transfer, captain and Free Hit advice. Each week: bring the
  boards up to date, update `data/2026-27/planner/my_team.json` from the user's transfers-page
  screenshot, save the projections as `planner/projections/YYYY-MM-DD.csv`, run
  `python planner.py weekly`, then check team news before advising. Log the advice in
  `planner/record.csv` and run `python build_planner.py`, which writes the GitHub Pages
  `planner.html`; no player's projected points may appear there. The user is chasing the
  mini-league's monthly prizes (top 3), not the season: `league.py` picks between moves that pass the
  rule by their top-3 chance, from the `league_*.csv` files the user sends (gitignored; never name a
  rival anywhere public). It may give up at most half a projected point over three weeks for a better
  chance, a limit that comes from `brown_review.py`, the planner tested against Aaron Brown's ideas on
  the league's first half (its write-up, `brown_review.html`, was made once and is not rebuilt). Chips
  follow `chips.py`: one a week in the last three weeks of a month while within 20 points of 3rd,
  otherwise save them. Put the move that points alone would have picked in `record.csv`'s `on_points`,
  so the two ways can be compared. The rule, set by the user: a transfer needs 3 of 4 checks; captain
  and line-up follow the projections. **Never use the repo's own pre-season projected points for
  this.** Projections are a third party's and the repo is public: they are gitignored, so don't commit
  them. `planner_backtest.py` replays past months with the rules; re-run it, `brown_review.py` and
  `chips.py` before changing any of them. After any change run `python test_planner.py`, which must end
  "All checks passed". See `fantasy_premier_league/README.md`, *The weekly planner*.
- _Other project folders: document here when they are next worked on._

---

## Development Workflows

### Git Workflow

#### Branch Naming Convention
- **Feature branches**: `claude/<descriptive-name>-<session-id>`
- **Bug fixes**: `fix/<issue-description>`
- **Experiments**: `experiment/<name>`
- **Documentation**: `docs/<description>`

#### Commit Message Guidelines
Follow conventional commit format:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks
- `perf`: Performance improvements

**Example**:
```
feat(analysis): add data preprocessing pipeline

Implemented a new preprocessing pipeline that handles:
- Data cleaning and validation
- Feature extraction
- Normalization

Closes #123
```

#### Working with Branches

1. **Create a new branch**:
   ```bash
   git checkout -b claude/<feature-name>-<session-id>
   ```

2. **Make changes and commit**:
   ```bash
   git add .
   git commit -m "descriptive message"
   ```

3. **Push to remote**:
   ```bash
   git push -u origin claude/<feature-name>-<session-id>
   ```

4. **Create Pull Request**:
   ```bash
   gh pr create --title "Title" --body "Description"
   ```

### Development Process

1. **Before Starting Work**:
   - Read relevant documentation
   - Understand the task requirements
   - Check for existing related code
   - Plan the implementation approach

2. **During Development**:
   - Write clean, maintainable code
   - Follow existing code style
   - Add comments for complex logic
   - Write tests for new functionality
   - Keep commits atomic and focused

3. **Before Committing**:
   - Review all changes
   - Run tests (if available)
   - Check for unintended modifications
   - Ensure code follows conventions

4. **Code Review**:
   - Provide clear PR descriptions
   - Respond to feedback constructively
   - Make requested changes promptly

---

## Key Conventions

### Code Style

#### General Principles
- **Clarity over cleverness**: Write code that's easy to understand
- **Consistency**: Follow existing patterns in the codebase
- **Simplicity**: Avoid over-engineering
- **Documentation**: Comment complex logic, document public APIs

#### Naming Conventions
- **Variables/Functions**: Use descriptive names in camelCase or snake_case (depending on language)
- **Classes**: PascalCase
- **Constants**: UPPER_SNAKE_CASE
- **Files**: kebab-case for scripts, match language conventions for source files

#### File Organization
- Group related functionality together
- Keep files focused and reasonably sized
- Use clear, descriptive file names
- Maintain consistent directory structure

### Documentation Standards

#### Code Comments
- Use inline comments sparingly, only for complex logic
- Keep comments up-to-date with code changes
- Explain "why", not "what" (code should be self-explanatory for "what")

#### Documentation Files
- Keep README.md updated with project overview and setup instructions
- Document APIs and public interfaces
- Include examples and usage guidelines
- Maintain a CHANGELOG for significant changes

### Testing Guidelines
_To be defined based on project needs_

---

## AI Assistant Guidelines

### General Behavior

#### DO:
- ✅ Read files before modifying them
- ✅ Use TodoWrite tool for multi-step tasks
- ✅ Follow existing code patterns and conventions
- ✅ Make minimal, focused changes
- ✅ Test changes when possible
- ✅ Provide clear commit messages
- ✅ Ask for clarification when requirements are unclear
- ✅ Document significant changes
- ✅ Use appropriate tools for each task (Read, Edit, Write, Bash)
- ✅ Search for existing implementations before creating new ones

#### DON'T:
- ❌ Make changes to files you haven't read
- ❌ Add unnecessary features or refactoring
- ❌ Create files without necessity
- ❌ Use bash commands for file operations (use Read/Edit/Write tools)
- ❌ Skip error handling for user-facing code
- ❌ Commit without understanding what changed
- ❌ Push to wrong branches
- ❌ Add backwards-compatibility hacks unless required
- ❌ Over-engineer simple solutions

### Task Management

1. **For complex tasks** (3+ steps):
   - Use TodoWrite tool to create task list
   - Break down into manageable steps
   - Mark tasks in_progress before starting
   - Mark completed immediately after finishing

2. **For simple tasks** (1-2 steps):
   - Execute directly without TodoWrite
   - Keep implementation focused

### Code Modification Guidelines

#### Reading Code
```
1. Use Read tool to view the file
2. Understand the context and existing patterns
3. Identify what needs to change
4. Plan the modification approach
```

#### Editing Code
```
1. Use Edit tool for precise changes
2. Preserve existing formatting and style
3. Keep changes minimal and focused
4. Verify the change makes sense in context
```

#### Creating New Files
```
1. Only create when absolutely necessary
2. Follow project structure conventions
3. Use appropriate file naming
4. Include necessary documentation
```

### Git Operations

#### Committing Changes
- Only commit when explicitly requested or task is complete
- Review changes with `git status` and `git diff`
- Write meaningful commit messages following conventions
- Never skip hooks or force operations without explicit permission

#### Pushing Changes
- Always push to the correct branch (usually claude/* branches)
- Use `-u` flag for first push: `git push -u origin <branch-name>`
- Retry up to 4 times with exponential backoff on network failures
- Never force push to main/master without explicit permission

#### Pull Requests
- Create clear, descriptive PR titles
- Include summary of changes in PR body
- Add test plan or verification steps
- Link related issues if applicable

### Security Considerations

Always be vigilant about:
- **Input validation**: Validate user inputs at system boundaries
- **SQL injection**: Use parameterized queries
- **XSS**: Sanitize user-generated content
- **Command injection**: Avoid shell execution with user input
- **Secrets**: Never commit API keys, passwords, or credentials
- **Dependencies**: Be aware of security vulnerabilities in packages

### Error Handling

- Add error handling at system boundaries (user input, external APIs, file I/O)
- Don't add excessive error handling for internal functions
- Trust framework and language guarantees
- Provide meaningful error messages to users
- Log errors appropriately for debugging

---

## Technology Stack

### Current Stack
_To be documented as technologies are added_

### Planned Technologies
_To be documented based on project direction_

### Development Tools
- Git for version control
- GitHub CLI (`gh`) for PR management
- _Additional tools to be added as needed_

---

## Common Tasks

### Setting Up Development Environment
```bash
# Clone the repository
git clone <repository-url>
cd Research

# Create and switch to development branch
git checkout -b claude/<feature-name>-<session-id>

# Install dependencies (when applicable)
# [To be documented based on project type]
```

### Running Tests
_To be documented when test framework is added_

### Building the Project
_To be documented when build process is established_

### Deployment
_To be documented when deployment process is established_

---

## Project-Specific Notes

### Research Areas
_Document specific research focuses, methodologies, or experimental approaches as they emerge_

### Experiment Tracking
_Document how experiments are tracked, results stored, and findings documented_

### Data Management
_Document data storage, processing pipelines, and data governance policies as needed_

---

## Maintenance

### Updating This Document
- Update CLAUDE.md whenever significant changes are made to:
  - Repository structure
  - Development workflows
  - Coding conventions
  - Technology stack
  - Common procedures

- Keep the "Last Updated" date current
- Document new patterns as they emerge
- Remove outdated information

### Regular Reviews
- Review this document quarterly or after major changes
- Ensure guidelines reflect current practices
- Update examples to match current codebase
- Solicit feedback from contributors

---

## Additional Resources

### Documentation
- [Git Documentation](https://git-scm.com/doc)
- [GitHub CLI Documentation](https://cli.github.com/manual/)
- _Add project-specific documentation links as they're created_

### Contact & Support
_To be documented: How to get help, who to contact for specific areas_

---

## Changelog

### 2027-01-01 - monopoly: a playing guide
- Documented `monopoly/`: its two pages, rebuild routine and independent check
- Noted that the articles' equations must be read off the PDF pages, not the extracted text

### 2027-01-01 - card_trick: a picture of why it works
- Noted that its path must match the numbers in the steps

### 2027-01-01 - fantasy_premier_league/ the Aaron Brown review
- Noted the half-point limit on being different, from `brown_review.py`, and the chip rule, from `chips.py`
- Noted that `record.csv` keeps the move that points alone would have picked

### 2026-12-31 - fantasy_premier_league/ weekly planner
- Documented the boards, `planner.py`, its weekly routine and that projections are never committed
- Added its page, `planner.html`, built by `build_planner.py`
- Added `league.py`, the monthly race, and that rivals are never named
- Added `planner_backtest.py`, the rules replayed from August to December

### 2026-12-28 - Add card_trick/
- Documented the 21 card trick page

### 2026-12-24 - Lego: the honey shop
- Documented the first build, where its design lives and its check

### 2026-12-24 - marbles: the grey arc's and orange swoop's channels
- Noted that both run to the right of their middle ring, which kept two pillars apart
- Noted that no solid track may join H and I: the tan double dish could not reach across

### 2026-12-23 - marbles: the bowls' open holes
- Noted that nothing may stand on a blue dish's hole but the steering wheel

### 2026-12-23 - marbles: four more stepped pieces, and the orange legs' height
- Noted the six kinds of piece whose start ring stands a level up, and that the orange legs fill 3

### 2026-12-23 - marbles: the brown squiggle's real shape
- Noted that the squiggle is drawn and checked as the S traced off the user's photo, and that
  its steps name its curl end and window end

### 2026-12-23 - marbles: re-planned from the user's half-built run
- Noted the blue dish's raised spout ring and the yellow block's two levels, from the user's build
- Noted that the page's ticks are kept only for the layout they were made on

### 2026-12-23 - marbles: the grey arc's raised end ring
- Noted that the grey arc's end ring stands a level above its middle ring, in both the design and the test

### 2026-12-23 - marbles: rebuilt from the user's photos of the pieces
- Noted that the pieces follow the user's photos, and the four manual pieces the run must not use

### 2026-12-22 - Add Lego/
- Documented the new folder, its order of work and that the photos stay out of the repo

### 2026-12-12 - hurling: the final's team from media ratings
- Noted that the final's team is built from media player ratings, and where they are kept

### 2026-12-12 - marbles/ 3D page
- Documented `3d.html`, its builder and template, and the independent check's new section on it

### 2026-12-11 - Add marbles/
- Documented the marble-run build, its rebuild routine and its independent check

### 2026-12-11 - hurling: redesign and GitHub Pages
- Noted the Pages URL, the view links and the marker line `build_standalone.py` depends on

### 2026-12-11 - hurling: All-Stars data and view
- Noted the third data file and that the three files join on exact name + county spellings

### 2026-12-07 - TB/ pair colours
- Noted the page's split by pair, which colours the Consolidation tab and is checked by the test

### 2026-12-07 - TB/ cut down to intercompany
- Noted that TB/'s example keeps only the intercompany accounts: two layers, thirteen checks

### 2026-12-07 - expense/ local copies
- Noted that the user edits the app's two main files locally, and how to bring their copies in

### 2026-12-05 - rugby_urc/ one current entry sheet
- Send the user the fresh entry sheet after every update; older copies cannot undo newer lines

### 2026-12-05 - march_madness/ notes
- Documented the Value tutorial, its workbook, their shared sheet layouts and the recalculation step

### 2026-12-05 - TB/ web page
- Documented `TB/build_site.py`, the GitHub Pages page, and the test's check of its engine

### 2026-12-05 - Add TB/
- Documented the intercompany consolidation example, its build steps and its independent check

### 2026-11-17 - expense/ Streamlit version
- Noted that the user runs Streamlit 1.45 locally and the app must be tested against it

### 2026-11-17 - rugby_urc/ power rule
- Documented that the power rule is put to the user before 2027-28, and that picks are not frozen

### 2026-11-16 - Add VAR/
- Documented the VaR site's build, its independent check, and the percentile rule

### 2026-11-15 - rugby_urc/ independent check
- Documented `rugby_urc/test_independent.py`, run after every build

### 2026-11-09 - Add premier_league_handicap/
- Documented the weekly routine and its independent check, `test_pipeline.py`

### 2026-11-04 - Add nfl_report/
- Documented the NFL system's weekly routine and where its bets are kept

### 2026-10-31 - Add rugby_urc/ and bets/
- Documented the URC system's weekly routine and the shared bet log

### 2026-10-11 - Add expense/
- Documented `expense/` and its rule that no real bank data is committed

### 2026-10-10 - Reflect actual repository layout
- Replaced the placeholder directory layout with the real top-level folders
- Documented `hurling/` and its `build_standalone.py` regeneration step

### 2026-01-22 - Initial Creation
- Created comprehensive CLAUDE.md template
- Established basic structure and conventions
- Set up guidelines for AI assistants
- Defined git workflow and branching strategy

---

**Note to AI Assistants**: This document is a living guide. As you work with this repository, help keep it up-to-date by suggesting improvements and documenting new patterns. When in doubt, ask the user for clarification rather than making assumptions.
