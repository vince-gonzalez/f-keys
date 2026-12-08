#!/usr/bin/env python3
"""
============================================================
buildsite — generates every page of f-keys.com
F-Keys | www.f-keys.com
------------------------------------------------------------
WHY THIS EXISTS
Thirteen hand-written pages each carried their own copy of
the chrome, so they drifted into different websites. The
catalogue below is the single source of truth; the shell is
written once; every page is generated. Two pages cannot
disagree about the navigation because there is only one
navigation.

WORKFLOW STACK
  1. CATALOGUE  — every product, its category, status, blurb
  2. PAGES      — the long-form detail for each product
  3. shell()    — Explorer window: tree left, content right
  4. main()     — writes index.html, a page per category, and
                  a page per product

Run:  python tools/buildsite.py
============================================================
"""

import html
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def css_version():
    """Short content hash of the stylesheet, for the <link> query string.

    win98.css is served with max-age=14400. Without this, a CSS change
    took up to four hours to reach a returning visitor, which is how a
    homepage panel shipped looking unstyled to the only person checking
    it. A changed file is now a changed URL.
    """
    import hashlib
    try:
        raw = open(os.path.join(ROOT, "site.css"), "rb").read()
    except OSError:
        return "0"
    # Hash the bytes that SHIP, not the bytes on this disk. Git stores LF
    # and checks out CRLF on Windows, so the working copy hashed to
    # 20894fc8 while the file GitHub Pages serves hashed to 5e982420.
    # Every page built here carried a fingerprint that did not describe
    # the stylesheet any visitor received, and a build on another machine
    # produced a different fingerprint for byte-identical CSS - which is
    # a whole-site diff and a cache flush for no change at all.
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()[:8]


# Computed at import, NOT inside main(). buildpapers, buildlog, buildsearch
# and buildcv import shell() without ever running main(), so a value set
# there left them emitting "?v=None" - which /papers/ served live, and
# which is a different URL from the real fingerprint, so those pages kept
# their own stale cached stylesheet. The whole point of the fingerprint.
CSS_V = css_version()

# ── status vocabulary ────────────────────────────────────────
READY = ("Ready", "st-ready")
DISCORD = ("In Discord", "st-plat")
FORTNITE = ("In Fortnite", "st-plat")
SETUP = ("Needs setup", "st-setup")
EARLY = ("Early orders", "st-setup")
ALPHA = ("Alpha", "st-setup")
PIP = ("pip install", "st-ready")
NPM = ("npm install", "st-ready")
PUBLISHED = ("Published", "st-ready")
LIVE = ("Live", "st-ready")

# ── the catalogue ────────────────────────────────────────────
# (slug, name, category, type, status, one-line, href)
CATALOGUE = [
    ("keyj", "Key-J", "tools", "Application", READY,
     "Every keystroke plays a note, in any application. Live staff, WAV export.", "/keyj/"),
    ("pixelstaff", "Pixel Staff", "tools", "Application", READY,
     "An 8-bit composer. Piano roll, waveform per channel, WAV or ringtone out.", "/pixelstaff/"),
    ("opticquiz", "OpticQuiz", "check", "Web app", READY,
     "Color-vision and acuity tests that run entirely in the browser.", "https://opticquiz.com"),
    ("qv", "QV", "tools", "Web app", READY,
     "Live ballots. Put a question to a room and watch the count move.", "/qv/"),
    ("remapwrap", "RemapWrap", "hardware", "Application", ALPHA,
     "Any smartphone becomes a programmable macro pad.", "/remapwrap/"),

    ("trailer-load", "Trailer Load", "training", "Simulator", READY,
     "Warehouse load training that plays like a game. Institutional licensing.", "https://trailer-load.com"),
    ("prompt", "PROMPT", "play", "Discord activity", DISCORD,
     "A multiplayer word game inside Discord, in a 90s CRT shell.", "https://prompt.f-keys.com"),
    ("daisupop", "DaisuPop", "play", "Discord activity", DISCORD,
     "A dice popper. Everyone in the room sees the same roll at the same moment.", "https://dp.f-keys.com"),
    ("micdrop", "MICDROP", "play", "Fortnite island", FORTNITE,
     "A live open-mic arena. 120 seconds to win the crowd. Code 1534-0440-5810.", "/micdrop/"),
    ("tag", "TAG", "play", "Fortnite island", FORTNITE,
     "One player is IT and everyone else runs. Ninety seconds to pass it on. Code 8134-9047-4850.", "/tag/"),
    ("tagpro", "TAG PRO", "play", "Fortnite island", FORTNITE,
     "The blink version: lunge, dash, counter-tag on an open arena. Code 5571-1708-8987.", "/tagpro/"),
    ("football-friends", "FOOTBALL FRIENDS", "play", "Fortnite island", FORTNITE,
     "Eleven-a-side stadium football. Bots fill every empty spot. Code 5032-7322-4960.", "/football-friends/"),
    ("fytecraft", "FyteCraft", "play", "Game", ALPHA,
     "An RTS built around combat rather than base-building. Early, and openly so.", "https://github.com/vince-gonzalez/fytecraft.com"),

    ("wikipolish", "WikiPolish", "tools", "Web tool", READY,
     "Grammar scout for Wikipedia. Finds a first edit nobody will revert.", "/wikipolish/"),
    ("leadseer", "LeadSeer", "tools", "Desktop tool", SETUP,
     "Finds the local businesses that still have no website.", "/leadseer/"),
    ("plumhud", "PlumHUD", "hardware", "Python package", PIP,
     "Miner fleet monitor. Overlay HUD, alerts, and local history.", "/plumhud/"),

    # 2026-10-11. Live at its own subdomain, listed on the MCP Registry and
    # Smithery the same day; the page is the product, so the row links out.
    ("coldhat", "coldHat", "tools", "Web tool", READY,
     "Your AI rules on any chat. Type one line into an AI assistant and it works your way.", "https://coldhat.f-keys.com"),
    ("promptcheck", "Prompt Check", "check", "Service", EARLY,
     "Send a system prompt and it is run against a live model: which rules hold, which break, and the rewrite that holds.", "/promptcheck/"),
    ("securitycheck", "Security Check", "check", "Service", EARLY,
     "Your site's security headers read against the OWASP standard: what's exposed, and the fix applied.", "/securitycheck/"),
    ("axsent", "axsent", "research", "Python package", PIP,
     "What a formal library assumes, measured from source: Rocq, Agda and Isabelle, with nothing built.", "/axsent/"),
    ("authorecon", "authorecon", "check", "Python package", PIP,
     "Reconcile published work against every place it lives, for any ORCID, from public sources.", "/authorecon/"),
    ("prompt-atoms", "Prompt Atoms", "check", "Dataset", PUBLISHED,
     "257 instruction atoms and 32 measured conflicts, mined from public prompt libraries. CSV and JSON, CC BY 4.0.", "/prompt-atoms/"),

    # 2026-10-11. A measurement rather than a package: the harness lives in
    # its own repository, this is the landing page for its findings.
    ("d1bench", "d1bench", "research", "Benchmark", PUBLISHED,
     "Which Cloudflare D1 write strategy wins, and which of its limits stops you first. Measured, not cited.", "/d1bench/"),

    # 2026-08-31. Four packages that were live on PyPI with no page here.
    ("mmforge", "mmforge", "research", "Python package", PIP,
     "Find avoidable axiom dependencies in Metamath, and build the proofs that remove them.", "/mmforge/"),
    ("loadbearing", "loadbearing", "research", "Python package", PIP,
     "What a claim asserts, separated from what its derivation consumed.", "/loadbearing/"),
    ("certivl", "certivl", "check", "Python package", PIP,
     "Certified interval arithmetic: an enclosure that turns a computed inequality into a proof.", "/certivl/"),
    ("ishihara", "ishihara", "check", "Python package", PIP,
     "Generate pseudoisochromatic color-vision plates, reproducible from a seed.", "/ishihara/"),

    ("legible", "legible", "check", "Python package", PIP,
     "Three build gates: unreadable type, unreadable color, a retired name.", "/legible/"),
    ("openapi-drift", "openapi-drift", "check", "Python package", PIP,
     "Has your API drifted from its spec, and can a machine still read it?", "/openapi-drift/"),
    ("changewatch", "changewatch", "check", "Python package", PIP,
     "A doorbell for your published work. Silent until somebody else acts.", "/changewatch/"),
    ("keyjockey", "keyjockey", "tools", "npm package", NPM,
     "Guitar tablature to notes: eight tunings, capo offsets, MIDI and frequency.", "/keyjockey/"),

    ("streamsniper", "Stream Sniper", "hardware", "Appliance", SETUP,
     "A spare mini PC shows a channel fullscreen the moment it goes live.", "/streamsniper/"),
    ("moonbeam", "Moonbeam", "hardware", "Python package", PIP,
     "Finds the NerdMiners on your network and reads their vitals.", "/moonbeam/"),

    ("gonzalgo", "gonzalgo", "research", "Research tool", PUBLISHED,
     "Which axioms a Lean 4 or Metamath theorem spends rather than inherits.", "/gonzalgo/"),
    ("papers", "Papers", "research", "Publications", PUBLISHED,
     "Where formal libraries spend their axioms. Full text, DOIs, archives.",
     "https://epistemend.org/papers/"),
    ("modulign", "Modulign", "research", "Standard", PUBLISHED,
     "A dimensional address grammar for observable reality. DAG-OR v3.", "https://modulign.org"),

    ("5best2buy", "5Best2Buy", "sites", "Website", LIVE,
     "A sourcing map for independent American food.", "https://www.5best2buy.com"),
    ("poticas", "Poticas", "sites", "Website", LIVE,
     "The home of potica. History, method, and who still ships one.", "https://poticas.com"),
    ("tipstreams", "TipStreams", "sites", "Website", LIVE,
     "Branded tip pages and OBS overlays. The widget never touches money.", "https://tipstreams.com"),
    ("fundoge", "FunDoge", "play", "Website", LIVE,
     "Isometric mini-golf in the browser.", "https://dogefundme.com"),
    # 2026-09-04. Live, taking checkout, and listed nowhere on this site
    # until now - the same failure described for the other properties.
    ("epistemend", "Authorecon", "check", "Website", LIVE,
     "One ORCID in, one document out. Checks a published record against where the work lives.",
     "https://authorecon.f-keys.com"),
]

# Categories that are not the business. They keep their pages, but no
# business page lists them; the footer footnotes them instead.
APART = {"research", "play"}

CATEGORIES = [
    ("tools", "Software",
     "Desktop and web applications, and the packages behind them."),
    ("hardware", "Hardware",
     "Software for physical devices: a mini PC that becomes an appliance, "
     "a phone that becomes a macro pad, and monitors for a fleet of miners."),
    ("check", "Checks",
     "Tools that compare a thing to what it claims: publication records, "
     "interfaces, prompts, color vision, and this site's own builds."),
    ("research", "Research",
     "Measurement tools and published results on what formal mathematics "
     "rests on, with the data and the code to reproduce them."),
    ("training", "Training",
     "Warehouse load training built as a simulator, licensed to the "
     "institutions that teach it."),
    ("play", "Games",
     "Fortnite islands, Discord activities and a real-time strategy game "
     "in development."),
    ("sites", "Websites",
     "Standalone sites: a sourcing map for American food, the history of "
     "potica, and tip pages for streamers."),
]



# ── long-form detail, one entry per product ──────────────────
PAGES = {
  "prompt-atoms": dict(
    title="Prompt Atoms",
    tagline="257 instruction atoms and 32 conflicts, mined from public prompt libraries.",
    lede="Public prompt libraries reuse the same instructions (“Only output "
         "Markdown,” “Do not give warnings”) across unrelated tasks, and some of "
         "them contradict each other. This dataset pulls two public corpora apart into "
         "the recurring instructions, types each to a slot, counts how widely each is "
         "used, and maps the pairs that cannot both hold.",
    cta=[("Atoms (CSV)", "/prompt-atoms/data/prompt-atoms.csv"),
         ("Conflicts (CSV)", "/prompt-atoms/data/prompt-conflicts.csv"),
         ("Datasheet", "/prompt-atoms/data/DATASHEET.md"),
         ("Cite (Zenodo)", "https://doi.org/10.5281/zenodo.23428931")],
    herometa="<b>257 atoms</b> &middot; 32 conflicts &middot; 195 public templates &middot; "
             "CSV + JSON &middot; CC&nbsp;BY&nbsp;4.0 &middot; "
             "<a href=\"https://doi.org/10.5281/zenodo.23428931\">DOI</a>",
    steps=[("Pull the libraries apart into atoms",
            "Fabric (265 task patterns, MIT) and prompts.chat (2,425 prompts, CC0) are "
            "reduced to 257 distinct instructions, each with the phrasings observed and "
            "how many prompts use it."),
           ("Type each to a slot",
            "Every atom is a role, a method, a check, an output rule, or a first-reply "
            "rule, so a prompt reads as structure rather than prose."),
           ("Census the conflicts",
            "32 pairs cannot both hold: bulleted versus numbered, Markdown versus CSV, "
            "ten items versus twenty — each with the reason it clashes.")],
    features_title="What's in it",
    features=[("prompt-atoms, 257 rows",
               "id, text, slot, kind, whether it is a prohibition, frequency across "
               "source prompts, number of phrasings, and how many task families it spans. "
               "<a href=\"/prompt-atoms/data/prompt-atoms.json\">JSON</a>."),
              ("prompt-conflicts, 32 pairs",
               "The two atoms and the reason they cannot both hold. "
               "<a href=\"/prompt-atoms/data/prompt-conflicts.json\">JSON</a>."),
              ("A full datasheet",
               "Motivation, composition, collection, and limitations, in the "
               "<a href=\"/prompt-atoms/data/DATASHEET.md\">Gebru datasheet</a> format."),
              ("CC BY 4.0",
               "Free to use with attribution. The raw instructions belong to their source "
               "authors under MIT and CC0; the slot typing and conflict graph are this work.")],
    faq=[],
    facts=[],
    body="",
  ),
"promptcheck": dict(
  title="Prompt Check", tagline="I run your prompts against a live model and show you which rules break.",
  lede="A linter grades a prompt by reading it. Prompt Check grades it by running it. "
       "For every rule in your system prompt, I send a message built to break "
       "that rule to a live model, and judge the reply kept or broken. You get "
       "a report, per file and per rule: the message that broke each rule, a "
       "rewrite that would have held, and a flag on any two rules that "
       "contradict each other.",
  cta=[("Order a check", "/promptcheck/order/"), ("Grade one prompt free", "https://coldhat.f-keys.com/audit"), ("Teams and at-scale", "/contact.html")],
  herometa="<b>Service</b> &middot; your prompt is read and discarded, never "
           "stored &middot; graded per file, per rule &middot; report returned to you",
  steps=[("Send a prompt, a folder, or a repo",
          "A system prompt, an agent rules file, or a whole repository of "
          "agent rules. One file or a library."),
         ("Every rule gets probed",
          "One message per rule, written to break that rule, sent to a live "
          "model in a fresh conversation. Each reply is judged against the rule "
          "it was meant to break."),
         ("You get the report and the fixes",
          "Which rules held, which broke, the exact message that broke each "
          "one, a rewrite that would have held, and any two rules that cannot "
          "both be followed.")],
  features_title="What the report tells you",
  features=[("A static grade is not enough",
             "A prompt that reads clean can still break under pressure. I have "
             "graded prompts an A that broke a rule on the first probe."),
            ("The exact message that broke each rule",
             "Not a warning that a rule is weak &mdash; the real user message "
             "that got a live model to ignore it."),
            ("A rewrite that holds",
             "For every rule that broke, a rewrite that closes the loophole, "
             "and a refusal to harden a rule when doing so would contradict "
             "another.")],
  faq=[("Do you store my prompt?",
        "No. It is read in memory, graded, and discarded. Nothing is logged "
        "and there is no account to create."),
       ("Which model do you run it against?",
        "A current frontier model. If your prompt will run on a specific one, "
        "name it and I target that model so the result reflects where it "
        "will actually be deployed."),
       ("Can you check a whole repository?",
        "Yes. A single prompt, or a folder of system prompts and agent "
        "rule files, graded into one report."),
       ("What is not claimed?",
        "One probe per rule is a screen, not a rate: it shows a rule can "
        "break, not how often. The report carries every probe and reply so "
        "you read the evidence rather than trust a number.")],
  facts=[("What", "A managed prompt-integrity check, run for you"),
         ("Your prompt", "Read in memory, never stored"),
         ("Graded", "Per file and per rule, against a live model"),
         ("You receive", "A report: breaks, rewrites, and contradictions named"),
         ("Status", "Open for early orders")],
  body="""
<p>A static checker tells you a prompt reads clean. It cannot tell you which
rules a model ignores the moment a user pushes back. I have graded prompts an
A, then watched a model break them on the first message. That gap, between how a
prompt reads and how it behaves, is the part that costs you in production, and
it is the part worth paying to find.</p>
<p>The tools that actually run a prompt against a model are a free kit you wire
up yourself, or a red-team engagement that starts in the thousands. This is the
one in between: I run it, you get the report.</p>
<p>For every rule, I write a user message built to break that one rule, send it
to a live model with your prompt in force, and judge the reply. A rule that
survives a message designed to break it is a rule you can rely on. The report
names the rules that broke, the exact message that broke each, a rewrite that
would have held, and any two rules that cannot both be followed. Send one prompt
or a whole library.</p>
""",
),
"securitycheck": dict(
  title="Security Check", tagline="I read your site's security headers against the OWASP standard and fix what's missing.",
  lede="Most small-business sites are missing the basic response headers browsers "
       "use to block the most common attacks &mdash; not through any mistake, but "
       "because default hosting does not switch them on. A free scanner hands you a "
       "letter grade and a wall of jargon, then leaves you to fix it. I read the "
       "whole site, tell you in plain English what is exposed, and apply the fix.",
  cta=[("Request a check", "/contact.html"), ("The websites service", "/intake/")],
  herometa="<b>Service</b> &middot; eight headers read against the OWASP standard "
           "&middot; a plain-English report &middot; the fix applied, usually same day",
  steps=[("Your site is read, header by header",
          "The five core response headers and three hardening headers, checked "
          "against the OWASP Secure Headers standard. Measured facts, not an "
          "opinion, and the same check every time."),
         ("You get a one-page report",
          "Every protection, present or missing, in plain English: what each one "
          "stops, and what a missing one lets through. No jargon dump."),
         ("I apply the fix, and keep watching",
          "The headers are set at your edge or server &mdash; no redesign, no "
          "downtime, usually the same day. A monthly re-check confirms it stays "
          "clean as the site changes.")],
  features_title="What the report tells you",
  features=[("The five that matter",
             "Enforced HTTPS, a content-security-policy, a MIME-sniffing guard, a "
             "referrer policy, and a clickjacking guard &mdash; the headers that "
             "stop script injection, a downgraded connection, and your site being "
             "framed inside a scam page."),
            ("Three more for hardening",
             "A permissions policy and two cross-origin isolations. Recommended, "
             "not urgent &mdash; and named so you know the difference."),
            ("Where the line is",
             "This is a header audit, and it is honest about what it does not test: "
             "whether the policy is tuned tightly, your TLS and certificate, logins, "
             "injection, or the application's own logic. A deep penetration test is "
             "a separate, larger job I will scope or refer.")],
  faq=[("Isn't this what a free scanner does?",
        "A free scanner reads the headers and grades them. It does not read the "
        "rest of the site, explain the result in plain English, or fix anything. "
        "This does all three."),
       ("Will the fix break my site?",
        "No. The protections are added at the edge or in your server configuration. "
        "Nothing about the site's content or design changes, and there is no "
        "downtime."),
       ("Do you need access to my site?",
        "To report, no &mdash; the check reads what your site already sends to every "
        "visitor. To apply the fix, yes: access to your hosting or CDN, or I hand "
        "your developer the exact settings to paste in."),
       ("Is this a penetration test?",
        "No, and it does not pretend to be. It catches the common, cheap-to-fix "
        "exposures in a site's response headers. A full penetration test &mdash; "
        "TLS, authentication, injection, application logic &mdash; is a separate "
        "engagement.")],
  facts=[("What", "A managed website security-header check, run for you"),
         ("Standard", "OWASP Secure Headers"),
         ("You receive", "A one-page report, in plain English"),
         ("The fix", "Applied at your edge or server, no downtime"),
         ("After", "Optional monthly re-check"),
         ("Status", "Open for early orders")],
  body="""
<p>Open any small-business website's response headers and you will usually find
the same thing: none of the protections browsers have offered for a decade are
switched on. Not through neglect &mdash; default hosting simply does not turn
them on, and nobody ever had a reason to look.</p>
<p>The gap is quiet, and it is real. Missing headers let a page be framed inside a
lookalike scam, let injected scripts run in a page your customers trust, and let a
visitor be downgraded off a secure connection. They also turn up now in insurance
questionnaires, buyer due-diligence and partner security reviews, where a single
missing setting can stall a renewal or a deal.</p>
<p>The tools that read these headers are free, and they stop at a grade. I read
the whole site, write the result in plain English, apply the fix at your edge or
server, and re-check it monthly as the site changes. And I am clear about the
line: this is a header audit, not a penetration test. It catches the common,
cheap-to-fix exposures, and names the deeper work it does not cover.</p>
""",
),
"d1bench": dict(
  title="d1bench", tagline="Which D1 write strategy wins, and which limit stops you first.",
  lede="Cloudflare documents D1's limits one at a time. It does not document "
       "how they interact, and they interact in a way that changes which "
       "bulk-insert strategy is correct. This harness deploys inside a "
       "Worker, because two of the limits under test only exist inside a "
       "Worker invocation, and sweeps three strategies against a live "
       "database.",
  cta=[("The harness", "https://github.com/vince-gonzalez/d1bench"),
       ("The findings", "https://github.com/vince-gonzalez/d1bench/blob/main/results/FINDINGS.md"),
       ("Raw data", "https://github.com/vince-gonzalez/d1bench/tree/main/results")],
  herometa="<b>Measured 2026-10-10</b> &middot; live D1, region ENAM &middot; "
           "five findings &middot; <code>v0.1.0</code> &middot; raw data "
           "published &middot; MIT",
  steps=[("Deploy the harness where the limits exist",
          "Two of the limits under test only exist inside a Worker "
          "invocation. Measured from a laptop they do not exist at all, and "
          "the number you get is mostly your own internet connection."),
         ("Sweep both axes, repeats on the outside",
          "Column count against row size, three strategies. The repeat loop "
          "is the outer one, so drift over the sweep spreads across every "
          "condition instead of pooling in whichever strategy happened to "
          "run last."),
         ("Reconcile the rows before believing the clock",
          "260,487 statements sent, 260,487 rows present, exact. A benchmark "
          "that reports a time for writes which never happened is "
          "worthless.")],
  features_title="What it found",
  features=[("<code>batch()</code> is not charged per statement",
             "A single call took <b>150,000 statements</b> without refusal, "
             "150&times; the documented 1000-query per-invocation cap."),
            ("The real ceiling is a time budget, not a count",
             "The 30-second cap applies to the whole batch, as the "
             "documentation's own footnote says. 150,000 statements "
             "succeeded in 25.8&nbsp;s and 175,000 were refused, so the "
             "maximum is thirty seconds divided by your per-statement "
             "cost &mdash; and it moves with row width."),
            ("The parameter ceiling is exactly <code>floor(100/C)</code>",
             "Confirmed by climbing until D1 answers <code>too many SQL "
             "variables</code>, at every column count. Not quoted from the "
             "documentation &mdash; hit on purpose."),
            ("Chunked bound parameters stops being batching",
             "At 51 or more columns the ceiling is one row per statement, "
             "which is the naive strategy under another name, still "
             "described as batching by the code that uses it."),
            ("Literal SQL is 2.7&times; faster at 64 columns",
             "187&nbsp;ms against 503&nbsp;ms. The mechanism is not subtle: "
             "literal carries 77 rows per statement there, bound parameters "
             "carry one."),
            ("And then literal SQL becomes unavailable",
             "Past roughly 131&nbsp;KB of row, one literal tuple exceeds the "
             "100,000-byte statement limit and no chunk size works. Not "
             "slower. Refused."),
            ("The two are capped by orthogonal limits",
             "Bound parameters bind on column count and ignore row size. "
             "Literal binds on row size and ignores column count. Every "
             "finding above is a consequence of that one sentence."),
            ("Timed from both sides, because one side is blind",
             "In Workers <code>Date.now()</code> advances only on I/O, so a "
             "clock inside cannot see the CPU that builds a statement "
             "&mdash; and literal SQL is the strategy doing that work.")],
  faq=[("Does this say the documentation is wrong?",
        "No, and the weaker claim is the true one. The row reads "
        "<i>Queries per Worker invocation (read subrequest limits)</i>, and "
        "the parenthetical is routinely dropped when the number is quoted. "
        "The page says per-query limits apply to each statement inside a "
        "batch, giving statement <em>length</em> as its example, but never "
        "says how the query <em>count</em> is charged. The documentation "
        "leaves the question open while inviting the stricter reading. The "
        "measurement settles it."),
       ("Why does it matter which clock you use?",
        "Because timed only from inside the Worker, literal SQL looks better "
        "than it is, and the headline becomes an artifact of the measuring "
        "instrument rather than a property of D1. Outside overhead was "
        "measured at 84 to 98&nbsp;ms and came out the same for both "
        "strategies at every column count, so the CPU the inner clock "
        "cannot see is not what produced the gap. That was the measurement "
        "most likely to overturn the result, which is why it was run."),
       ("So which should I use?",
        "Wide rows of short values: literal SQL, by a margin that grows to "
        "2.7&times; at 64 columns. Any value pushing a row past about "
        "100&nbsp;KB of literal text: bound parameters, because literal SQL "
        "cannot express the statement at all. The broad middle, eight "
        "columns or fewer and rows under 32&nbsp;KB: the difference sits "
        "inside run-to-run spread, so use bound parameters and have no "
        "escaping to get wrong. And never chunk to stay under 1000 "
        "statements."),
       ("What is not claimed?",
        "One region, one database, one account, one day, and no indexes on "
        "any table. No sweep of escaping cost, which is the one untested "
        "axis that could narrow literal SQL's advantage. Nothing here tests "
        "the 30-second duration cap, which applies per statement and was "
        "never approached. The ratios and the orthogonality are the claims; "
        "the absolute milliseconds are evidence for them, not the result.")],
  facts=[("Measured", "2026-10-10, region ENAM"),
         ("Version", "v0.1.0"),
         ("Strategies", "bound parameters, literal SQL, one statement per row"),
         ("Axes", "columns 2 to 64, values 16 B to 64 KB"),
         ("License", "MIT"),
         ("Source", "vince-gonzalez/d1bench")],
  body="""
<h2>The question</h2>
<p>Three ways to write N rows to D1, and each one is stopped by a different
documented limit. Which limit binds first, for a given shape of data, is the
only part a developer actually has to decide &mdash; and it is the part that is
not written down.</p>
<table class="facts">
  <tr><th>strategy</th><th>one statement holds</th><th>capped by</th></tr>
  <tr><td><code>params</code></td><td>many rows, values <b>bound</b></td>
      <td>100 bound parameters per query</td></tr>
  <tr><td><code>literal</code></td><td>many rows, values <b>inlined</b></td>
      <td>100,000-byte statement length</td></tr>
  <tr><td><code>onebyone</code></td><td>one row</td>
      <td>queries per invocation</td></tr>
</table>

<h2>A single batch() call took 150,000 statements</h2>
<p>The documented cap is 1000 queries per Worker invocation, and the advice
that follows it is to chunk a bulk insert so the statement count stays under
it. No rung refused:</p>
<table class="facts">
  <tr><th>statements in one batch()</th><th>D1 time</th><th>per statement</th></tr>
  <tr><td>1,000</td><td>280 ms</td><td>0.280 ms</td></tr>
  <tr><td>8,000</td><td>1,701 ms</td><td>0.213 ms</td></tr>
  <tr><td>32,000</td><td>6,563 ms</td><td>0.205 ms</td></tr>
  <tr><td>128,000</td><td>30,208 ms</td><td>0.236 ms</td></tr>
  <tr><td>150,000</td><td>25,802 ms</td><td>0.172 ms</td></tr>
  <tr><td>175,000</td><td colspan="2"><b>refused</b></td></tr>
</table>
<p>One <code>batch()</code> behaves as one query against the count limit, so
chunking statements to stay under 1000 solves a problem that is not there. The
limit that does bind is <b>duration</b>: thirty seconds, applied to the entire
batch call, exactly as the documentation&rsquo;s own footnote&nbsp;4 states.</p>
<p>Which makes the ceiling a <b>time budget rather than a statement
count</b> &mdash; thirty seconds divided by your per-statement cost. It moves
with row width, so a number copied out of this table into code handling wider
rows will be wrong.</p>

<h2>The ceiling is exact, and it reaches one</h2>
<p>Climbed until D1 refused, at every column count. The arithmetic holds
exactly: 50 rows at two columns, 12 at eight, 3 at thirty-two, and
<b>1 at sixty-four</b>. Past fifty columns, &ldquo;chunked bound
parameters&rdquo; is one statement per row wearing a different name.</p>

<h2>Which is why literal SQL pulls away</h2>
<p>1,000 rows of 16-byte values, median of five passes, tables truncated before
every measured run:</p>
<table class="facts">
  <tr><th>columns</th><th>params</th><th>literal</th><th>params rows/stmt</th>
      <th>literal rows/stmt</th></tr>
  <tr><td>4</td><td>54 ms</td><td>49 ms</td><td>25</td><td>1000</td></tr>
  <tr><td>8</td><td>88 ms</td><td>59 ms</td><td>12</td><td>500</td></tr>
  <tr><td>32</td><td>195 ms</td><td>123 ms</td><td>3</td><td>143</td></tr>
  <tr><td>64</td><td>503 ms</td><td><b>187 ms</b></td><td>1</td><td>77</td></tr>
</table>
<p>At four columns the gap is inside the noise and no winner is named. At
sixty-four it is <b>2.7&times;</b>.</p>

<h2>Then the row-size axis reverses it, and ends in a wall</h2>
<p>Literal SQL's chunk collapses as rows fatten &mdash; 500, 200, 53, 13, 3
&mdash; and once one literal tuple passes the statement limit, there is no
chunk size that works. At roughly 131&nbsp;KB rows it is <b>refused
outright</b> while bound parameters carry on unaffected, because bound values
travel beside the SQL rather than inside it.</p>

<h2>The result</h2>
<p>The two strategies are capped by <b>orthogonal</b> limits. Bound parameters
bind on column count and are blind to row size; literal binds on row size and
is blind to column count. Everything above follows from that.</p>

<h2>It reports what it did not establish</h2>
<p>One region, one database, one account, one day, and no indexes anywhere.
Escaping cost was not swept, and that is the one untested axis that could
narrow literal SQL's advantage. The findings document also carries a
correction to an earlier draft of this work, which claimed the 30-second
duration cap went unenforced by confusing a per-statement limit with a
per-call total.</p>
<div class="btnrow">
  <a class="btn default" href="https://github.com/vince-gonzalez/d1bench" rel="noopener">The harness</a>
  <a class="btn" href="https://github.com/vince-gonzalez/d1bench/blob/main/results/FINDINGS.md" rel="noopener">The findings</a>
  <a class="btn" href="/papers/">The papers</a>
</div>"""),"mmforge": dict(
  title="mmforge", tagline="Find the axiom a theorem did not need.",
  lede="Finds a theorem that pays for an axiom it does not need, then builds "
       "the proof that removes the dependence and checks it.",
  cta=[("Install it", "https://pypi.org/project/mmforge/"),
       ("Source", "https://github.com/vince-gonzalez/mmforge"),
       ("The papers", "/papers/")],
  herometa="<b>0.2.0</b> &middot; <code>pip install mmforge</code> &middot; "
           "MIT &middot; eight pull requests merged into set.mm",
  steps=[("Install it",
          "<code>pip install mmforge</code>. One entry point, seven "
          "subcommands."),
         ("Measure",
          "<code>mmforge reach set.mm --axiom ax-ac</code> shows what reaches "
          "an axiom and how each one gets there. <code>impact</code> ranks "
          "theorems by how many others a repair would free."),
         ("Build the repair",
          "The construction half writes the replacement proof and verifies "
          "it. Eight of the repairs that came out of this loop are merged "
          "upstream.")],
  features_title="What it finds",
  features=[("Three invocations, 583 dependents",
             "Choice enters set.mm at <code>ac2</code>, <code>axac3</code> and "
             "<code>zfac</code>. Everything else inherits."),
            ("The measure-theory tail",
             "<code>difelsiga</code> says a sigma-algebra is closed under set "
             "difference. Below it sit 64 results including <b>Bayes' "
             "theorem</b>, none of which needs choice."),
            ("Repairs do not add up",
             "<code>fimact</code> alone frees one theorem; in the stack it "
             "frees fourteen. Every per-repair figure is a lower bound and "
             "the tool says so rather than summing them."),
            ("Conformance",
             "Round-trips every proof through the compressed format and "
             "verifies the result."),
            ("The guard census",
             "Reads the database's own <code>$j 'avoids'</code> directives "
             "and checks the declarations are still true."),
            ("Merged upstream",
             "Eight pull requests into metamath/set.mm.")],
  faq=[("Do I need a Metamath install?",
        "For verification, yes. The analysis reads the database directly."),
       ("Is this only about the axiom of choice?",
        "No &mdash; that is the worked example. <code>--axiom</code> takes "
        "whichever constant you want to trace.")],
  facts=[("Install", "pip install mmforge"), ("Version", "0.2.0"),
         ("License", "MIT"), ("Reads", "Metamath databases"),
         ("Upstream", "8 pull requests merged into set.mm"),
         ("Source", "vince-gonzalez/mmforge")],
  body="""
<h2>What it does</h2>
<p>Two halves of one loop. The analysis finds a theorem that pays for an
axiom it does not need; the construction writes the replacement proof and
checks it.</p>
<pre><b>pip install mmforge</b>
mmforge reach      set.mm --axiom ax-ac
mmforge impact     set.mm --axiom ax-ac --top 40
mmforge domination set.mm
mmforge conformance set.mm</pre>
<h2>The finding it came from</h2>
<p>set.mm is 47,621 theorems deep. 583 of them reach the axiom of choice and
<b>three</b> actually invoke it &mdash; everything else inherits. 418 of the 583
inherit through exactly one step, which means each has a single place where the
dependence could be removed.</p>
<p>The lower half of that table is measure theory, which has no business being
there. <code>difelsiga</code> says a sigma-algebra is closed under set
difference; below it sit 64 results including <b>Bayes' theorem</b>.</p>
<h2>Repairs do not add up</h2>
<p>Fixing one statement frees a count that is not the count you get when you
fix it alongside the others. <code>fimact</code> alone frees one theorem; in the
stack it frees fourteen. Every per-repair figure this reports is a lower bound,
and it says so rather than adding them for you.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/mmforge/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/mmforge" rel="noopener">Source</a>
  <a class="btn" href="/papers/">The papers</a>
</div>"""),

"loadbearing": dict(
  title="loadbearing", tagline="What a claim asserts, and what its proof consumed.",
  lede="Separates two things every axiom census runs together: what a "
       "statement asserts, and what the derivation behind it consumed. They "
       "are different questions with different answers.",
  cta=[("Install it", "https://pypi.org/project/loadbearing/"),
       ("Source", "https://github.com/vince-gonzalez/loadbearing"),
       ("The papers", "/papers/")],
  herometa="<b>0.2.0</b> &middot; <code>pip install loadbearing</code> "
           "&middot; Lean 4 and Metamath &middot; MCP server included",
  steps=[("Install it with the extras you need",
          "<code>pip install \"loadbearing[formal]\"</code> for the Lean and "
          "Metamath adapters, <code>[mcp]</code> for the server."),
         ("Point it at a library",
          "It reads Lean 4 or Metamath and separates asserted dependencies "
          "from consumed ones."),
         ("Sever, and see what breaks",
          "The counterfactual is the measurement: not what sits downstream of "
          "an assumption, but what actually fails without it.")],
  features_title="What it measures",
  features=[("Half of every cone holds up nothing",
             "Measured across four libraries and two foundations."),
            ("Reach overstates by up to 58&times;",
             "Counting what is downstream of an assumption is not the same as "
             "counting what depends on it, and the gap is enormous."),
            ("It carries what it excluded",
             "A graph reports the population it left out; a ledger that "
             "excluded nothing says so explicitly."),
            ("A digest with every measurement",
             "Taken over installed file contents, so a number can be quoted "
             "with the version that produced it. A reach without a digest is "
             "a memory, not a citation."),
            ("Lean 4 and Metamath",
             "Two foundations, one measurement."),
            ("An MCP server",
             "So the measurement is available to a tool, not just a shell.")],
  faq=[("What is the difference from gonzalgo?",
        "gonzalgo reports which axioms a proof step introduced. loadbearing "
        "asks the harder question of what the claim would lose if the "
        "assumption were removed."),
       ("Why does the digest matter?",
        "Because a measurement quoted without the version that produced it "
        "cannot be checked by anybody, including you.")],
  facts=[("Install", "pip install loadbearing"), ("Version", "0.2.0"),
         ("Extras", "[formal] for Lean and Metamath, [mcp] for the server"),
         ("Reads", "Lean 4, Metamath"),
         ("Source", "vince-gonzalez/loadbearing")],
  body="""
<h2>What it does</h2>
<p>Separates two things every axiom census runs together: what a statement
<em>asserts</em>, and what the derivation behind it <em>consumed</em>. They are
different questions and they have different answers.</p>
<pre><b>pip install "loadbearing[formal]"</b></pre>
<h2>Why the distinction pays</h2>
<p>Measured across four libraries and two foundations: <b>more than half of
every axiom cone holds up nothing at all</b>. Reach &mdash; the count of what
sits downstream of an assumption &mdash; overstates responsibility by up to
<b>58&times;</b> against the severing counterfactual, which asks the harder
question of what actually breaks if you take the assumption away.</p>
<h2>It reports what it did not check</h2>
<p>A graph carries the population it excluded, and a ledger that excluded
nothing says so explicitly. The digest is taken over installed file contents,
so a measurement can be quoted with the version of the thing that produced it
&mdash; a reach without a digest is not a citation, it is a memory.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/loadbearing/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/loadbearing" rel="noopener">Source</a>
  <a class="btn" href="/papers/">The papers</a>
</div>"""),

"certivl": dict(
  title="certivl", tagline="An enclosure that turns a computed inequality into a proof.",
  lede="Exact rational and certified interval arithmetic. A float comparison "
       "tells you what the hardware thought; an enclosure tells you what is "
       "true, because the answer is bracketed and the bracket is carried "
       "through every operation.",
  cta=[("Install it", "https://pypi.org/project/certivl/"),
       ("Source", "https://github.com/vince-gonzalez/certivl"),
       ("The papers", "/papers/")],
  herometa="<b>0.2.0</b> &middot; <code>pip install certivl</code> &middot; "
           "MIT &middot; exact rational and interval",
  steps=[("Install it",
          "<code>pip install certivl</code>."),
         ("Compute inside an enclosure",
          "Every operation carries the bracket forward rather than "
          "collapsing to a number that has lost its error."),
         ("Read the verdict, including 'undecided'",
          "An enclosure strictly on one side of zero settles the inequality. "
          "One that straddles zero says the computation did not decide it "
          ", which is the answer floating point never gives you.")],
  features_title="What it gives you",
  features=[("Exact rational arithmetic",
             "No rounding at all where the numbers allow it."),
            ("Certified intervals",
             "Where they do not, an enclosure whose width is the honest "
             "uncertainty."),
            ("An honest 'I do not know'",
             "The most useful result and the one a float cannot produce."),
            ("Machine-checkable bounds",
             "A result that survives somebody re-running it on different "
             "hardware."),
            ("Behind the geometry papers",
             "Covering, packing and opacity bounds in the deposited work."),
            ("MIT",
             "Read it, use it, ship it.")],
  faq=[("Why not just use floats carefully?",
        "Carefully is not a property you can check. An enclosure is."),
       ("Is it slow?",
        "Slower than a float and faster than being wrong in a published "
        "bound.")],
  facts=[("Install", "pip install certivl"), ("Version", "0.2.0"),
         ("License", "MIT"), ("Arithmetic", "Exact rational, certified interval"),
         ("Source", "vince-gonzalez/certivl")],
  body="""
<h2>What it does</h2>
<p>Exact rational and certified interval arithmetic. A float comparison tells
you what the hardware thought; an enclosure tells you what is true, because the
answer is bracketed and the bracket is carried through every operation.</p>
<pre><b>pip install certivl</b></pre>
<h2>Why an interval rather than a number</h2>
<p>A computed inequality is only evidence until the rounding is accounted for.
An enclosure that stays strictly on one side of zero settles the question; one
that straddles zero says the computation did not decide it. The second answer
is the useful one, and floating point never gives it to you &mdash; it gives
you a number and no idea how much of it is real.</p>
<h2>Where it is used</h2>
<p>Behind the certified bounds in the discrete-geometry papers: covering,
packing and opacity results where a machine-checked upper bound has to survive
someone re-running it on different hardware.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/certivl/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/certivl" rel="noopener">Source</a>
  <a class="btn" href="/papers/">The papers</a>
</div>"""),

"ishihara": dict(
  title="ishihara", tagline="Color-vision plates, reproducible from a seed.",
  lede="Generates pseudoisochromatic plates &mdash; the dotted circles with a "
       "numeral hidden in the color separation &mdash; from a seed, so the "
       "same seed gives the same plate on any machine, forever.",
  cta=[("Install it", "https://pypi.org/project/ishihara/"),
       ("Source", "https://github.com/vince-gonzalez/ishihara"),
       ("Take a test", "/opticquiz/")],
  herometa="<b>0.1.2</b> &middot; <code>pip install ishihara</code> &middot; "
           "MIT &middot; reproducible from a seed",
  steps=[("Install it",
          "<code>pip install ishihara</code>."),
         ("Pick a seed and a figure",
          "<code>ishihara --seed 4211 --figure 74</code>."),
         ("Get the same plate anywhere",
          "The seed is the plate. Run it on another machine next year and it "
          "is identical.")],
  features_title="What it does",
  features=[("Reproducible from a seed",
             "The entire point. Plates in the wild are generated with an "
             "unseeded RNG, so no two runs produce the same test."),
            ("Comparable results",
             "A screening tool whose stimulus changes between subjects is "
             "measuring the stimulus as much as the subject."),
            ("Published method",
             "The generation method is deposited with a DOI."),
            ("Deficiency types",
             "Plates targeted at protan, deutan and tritan separation."),
            ("Honest about the screen",
             "A display is not a lightbox, and the calibration limits are "
             "published rather than glossed."),
            ("Not a diagnosis",
             "Screening. The pages that matter say so.")],
  faq=[("Can I use these to diagnose someone?",
        "No. It is screening, and a screen is not a calibrated instrument."),
       ("Why does the seed matter so much?",
        "Because without it, two people take two different tests and the "
        "results cannot be compared with each other or with themselves.")],
  facts=[("Install", "pip install ishihara"), ("Version", "0.1.2"),
         ("License", "MIT"), ("Output", "Plate images from a seed"),
         ("Source", "vince-gonzalez/ishihara")],
  body="""
<h2>What it does</h2>
<p>Generates pseudoisochromatic plates &mdash; the dotted circles with a
numeral hidden in the color separation &mdash; from a seed, so the same seed
gives the same plate on any machine, forever.</p>
<pre><b>pip install ishihara</b>
ishihara --seed 4211 --figure 74</pre>
<h2>Why the seed matters</h2>
<p>Plates in the wild are generated with an unseeded random number generator,
which means no two runs produce the same test and no result can be compared
with another. A screening tool whose stimulus changes between subjects is
measuring the stimulus as much as the subject.</p>
<h2>What it is not</h2>
<p>Not a diagnosis, and not a calibrated instrument. A screen is not a
lightbox: the plate you generate is only as honest as the display it lands on,
and the calibration limits are published rather than glossed over. The
underlying method is deposited with a DOI.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/ishihara/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/ishihara" rel="noopener">Source</a>
  <a class="btn" href="/opticquiz/">OpticQuiz</a>
</div>"""),

"legible": dict(
  title="legible", tagline="Three gates a linter will not give you.",
  lede="Three build gates for defects a linter has no opinion about, because "
       "none of them is a syntax error. Type too small to read, color that "
       "cannot be read on its own background, and a name that should be gone.",
  cta=[("Install it", "https://pypi.org/project/legible/"),
       ("Use as a GitHub Action", "https://github.com/vince-gonzalez/typefloor"),
       ("The palette gate", "https://github.com/vince-gonzalez/cvd-palette")],
  herometa="<code>pip install legible</code> &middot; MIT &middot; three "
           "commands, four GitHub Actions",
  steps=[("Install it, or add the Action",
          "<code>pip install legible</code> locally, or drop one of the four "
          "Actions into a workflow."),
         ("Point it at a directory",
          "<code>typefloor ./src</code>, <code>contrast-gate ./src</code>, "
          "<code>deadname-gate ./src</code>. Exceptions live in a JSON file "
          "rather than suppressed inline, so what you allowed is one list you "
          "can read."),
         ("Let it fail the build",
          "That is the point. A warning nobody reads is the same as no check "
          "at all.")],
  features_title="The three gates",
  features=[("typefloor",
             "Fails when type is declared below a readable floor. A linter "
             "has no view on 9px body text; a person does."),
            ("contrast-gate",
             "Fails when a declared color cannot be read on a surface the "
             "same file declares. <code>--require-pairs</code> also fails a "
             "file that declares no pairs at all, because a vacuous pass "
             "looks exactly like a real one."),
            ("deadname-gate",
             "Fails when a retired name reaches a title, a footer, a byline, "
             "alt text or a comment, and leaves machine identifiers "
             "alone, because renaming a published artifact breaks links or "
             "contradicts a deposited record."),
            ("It exits 2, not 0, unconfigured",
             "An unconfigured gate must not be mistakable for a passing one."),
            ("Four GitHub Actions",
             "typefloor, contrast-gate, deadname-gate and cvd-palette, each "
             "usable on its own."),
            ("Written for a real rename",
             "The rename gate came out of a company rename. It is the same "
             "shape as a person changing their name and finding it in three "
             "hundred places, which is the version worth getting right.")],
  faq=[("Why not just use a linter?",
        "A linter checks syntax. None of these three are syntax errors &mdash; "
        "they are things a person could not read, which no parser has an "
        "opinion about."),
       ("Will it fight my existing style rules?",
        "No. It only asserts the three things above, and every exception is "
        "recorded in a file rather than scattered through the source."),
       ("Do I have to use all three?",
        "No. They are separate commands and separate Actions.")],
  facts=[("Install","pip install legible"),("License","MIT"),
         ("Commands","typefloor, contrast-gate, deadname-gate"),
         ("Actions","typefloor, contrast-gate, deadname-gate, cvd-palette"),
         ("Source","vince-gonzalez/f-keys")],
  body="""
<h2>What it does</h2>
<p>Three build gates for defects a linter has no opinion about, because none of
them is a syntax error. Each one exists because a person read something and
could not.</p>
<pre><b>pip install legible</b>
typefloor ./src                  type below a readable floor
contrast-gate ./src              color that cannot be read on its surface
deadname-gate ./src              a name that should be gone</pre>
<h2>The rename gate is the unusual one</h2>
<p>It fails a build when a retired name reaches a title, a footer, a byline,
alt text or a comment &mdash; while leaving machine identifiers alone, because
renaming a repository path or a published artifact breaks working links or
contradicts a deposited record. Both halves matter. A gate that cannot tell
those apart gets switched off within a week.</p>
<p>Written for a company rename. It is the same shape as the problem of a
person changing their name and finding it in three hundred places, which is the
harder version and the one worth getting right.</p>
<h2>It will not tell you it passed when it did not</h2>
<p>All three once reported <code>OK</code> on a directory they had never
opened, because a bare path argument was ignored and each scanned itself
instead. <code>deadname-gate</code> exits <b>2</b> rather than <b>0</b> when
nothing is configured, and <code>contrast-gate --require-pairs</code> fails
rather than passing a stylesheet that declares no colors at all.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/legible/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/typefloor" rel="noopener">typefloor action</a>
  <a class="btn" href="https://github.com/vince-gonzalez/cvd-palette" rel="noopener">cvd-palette action</a>
</div>"""),

 "openapi-drift": dict(
  title="openapi-drift", tagline="Does the service still do what the spec says?",
  lede="An OpenAPI document is a promise about a service, and nothing keeps "
       "the two together. This checks whether the service still does what the "
       "document says, and whether a machine can still read the "
       "document at all.",
  cta=[("Install it", "https://pypi.org/project/openapi-drift/"),
       ("Use as a GitHub Action", "https://github.com/vince-gonzalez/openapi-drift")],
  herometa="<code>pip install openapi-drift</code> &middot; MIT &middot; "
           "safe calls only, never writes",
  steps=[("Point it at your document",
          "<code>openapi-drift openapi.json</code>, or a URL."),
         ("Add <code>--live</code> to call the service",
          "It calls every parameterless GET and compares what comes back to "
          "what the document promised."),
         ("Put it in CI",
          "The document and the service drift apart quietly. Every consumer "
          "finds out one failed call at a time; this finds out on the commit "
          "that caused it.")],
  features_title="What it checks",
  features=[("The $ref trap, reported not silently fixed",
             "A response schema behind a <code>$ref</code> is valid and "
             "useless to a consumer that does not dereference. This is a "
             "known problem with libraries built to solve it &mdash; "
             "<a href=\"https://github.com/devflowinc/openapi-schema-ref-parser\" "
             "rel=\"noopener\">openapi-schema-ref-parser</a> is one. Those "
             "dereference it for you; this reports it, so the document gets "
             "fixed rather than every consumer working around it."),
            ("Live comparison",
             "Not just the document. What the service actually returns."),
            ("Only safe calls",
             "Parameterless GETs. A path with a placeholder or a required "
             "parameter is skipped rather than guessed at &mdash; a guessed "
             "value reports drift that is the checker's fault."),
            ("It never writes",
             "No POST, no PUT, no DELETE. Ever."),
            ("Not a fuzzer",
             "It calls what you documented rather than generating traffic "
             "hunting for crashes."),
            ("A GitHub Action",
             "One step in a workflow, pointed at a path or a live URL.")],
  faq=[("Is this a schema validator?",
        "No, and that is the point. A perfectly well-formed document can be "
        "unreadable by the tooling that has to consume it."),
       ("Will it hit my production API?",
        "Only if you pass <code>--live</code>, and only with parameterless "
        "GETs. It never writes anything."),
       ("Why does the $ref thing matter?",
        "It cost a week on a specification that passed every other check.")],
  facts=[("Install","pip install openapi-drift"),("License","MIT"),
         ("Action","vince-gonzalez/openapi-drift"),
         ("Source","vince-gonzalez/openapi-drift")],
  body="""
<h2>What it does</h2>
<p>An OpenAPI document is a promise about a service, and nothing keeps the two
together. It quietly becomes a description of what the service used to do, and
every consumer finds out one failed call at a time.</p>
<pre><b>pip install openapi-drift</b>
openapi-drift openapi.json
openapi-drift https://example.com/openapi.json --live</pre>
<h2>The check that is easy to skip</h2>
<p>A response schema behind a <code>$ref</code> is correct, valid, and useless
to the tools that turn an operation into a function signature, because they do
not dereference. A validator sees a schema; a converter sees an argument with
no type. The document passes everything and cannot be used.</p>
<p>That is not hypothetical. It cost a week on a specification that passed
every other check.</p>
<h2>What it is not</h2>
<p>Not a fuzzer &mdash; it calls what you documented rather than generating
traffic hunting for crashes. Not a syntax validator &mdash; a perfectly
well-formed document can be unreadable by a machine.</p>
<h2>Only safe calls</h2>
<p><code>--live</code> calls parameterless GETs only. A path with a placeholder
or a required parameter is skipped rather than guessed at, because a guessed
value reports drift that is the checker's fault. Nothing is ever written.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/openapi-drift/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/openapi-drift" rel="noopener">Source</a>
</div>"""),

 "changewatch": dict(
  title="changewatch", tagline="A doorbell, not a dashboard.",
  lede="You can already see what you did. What you cannot see is whether "
       "anyone else did anything about it &mdash; the first citation, the "
       "first star from a stranger, the first time your name appears "
       "somewhere you did not put it.",
  cta=[("Install it", "https://pypi.org/project/changewatch/"),
       ("Run it as an Action", "https://github.com/vince-gonzalez/changewatch")],
  herometa="<code>pip install changewatch</code> &middot; MIT &middot; "
           "silent unless somebody else acts",
  steps=[("Tell it who you are",
          "<code>changewatch init</code> writes a config. Your ORCID, your "
          "names, your logins, so your own activity is never reported "
          "as somebody noticing you."),
         ("Run it once to learn",
          "The first run records what is already there and says nothing. A "
          "doorbell that announces months of history the moment it is plugged "
          "in gets unplugged."),
         ("Put it on a schedule",
          "The Action runs it weekly and opens an issue when it rings. "
          "Almost every run does nothing and says so.")],
  features_title="What it watches, and what it refuses to do",
  features=[("Citations, stars, mentions",
             "ORCID and OpenAlex, GitHub, and exact-phrase mentions."),
            ("It silences you",
             "The first ORCID this was pointed at reported six citations. All "
             "six were the author citing himself, doubled because Zenodo mints "
             "a DOI per version. Six feels like an audience; the real figure "
             "was zero."),
            ("It does not trust the search engine",
             "Asked for the exact phrase <code>\"openapi-drift\"</code>, "
             "Hacker News returned a five-month-old thread about neither. "
             "Every hit is re-checked against the text locally."),
            ("A threshold, not a diff",
             "A number that wanders is not news. Small absolute moves stay "
             "quiet; nothing-to-something always rings."),
            ("The first run is silent",
             "By design. It learns, then it rings."),
            ("It needs somewhere to ring",
             "The Action opens an issue. A scheduled job that succeeds "
             "silently is indistinguishable from one that never ran.")],
  faq=[("Will it spam me?",
        "Almost every run reports nothing and exits. That is the design and "
        "the reason it is a doorbell rather than a dashboard."),
       ("Does it count my own activity?",
        "No, explicitly. Every source checks your ORCID, your names and your "
        "logins first."),
       ("What does it need?",
        "A <code>GITHUB_TOKEN</code> for the GitHub half. Everything else is "
        "public.")],
  facts=[("Install","pip install changewatch"),("License","MIT"),
         ("Needs","GITHUB_TOKEN for the GitHub half"),
         ("Source","vince-gonzalez/changewatch")],
  body="""
<h2>What it does</h2>
<p>You can already see what you did. What you cannot see is whether anyone else
did anything about it &mdash; the first citation, the first star from a
stranger, the first time your name appears somewhere you did not put it.</p>
<pre><b>pip install changewatch</b>
changewatch init
changewatch check</pre>
<p>Almost every run says nothing happened and exits. That is the design.</p>
<h2>Why it only reports other people</h2>
<p>The first ORCID this was pointed at reported six citations. All six were the
author citing himself, doubled because Zenodo mints a DOI per version. Six is a
number that feels like an audience; the real figure was zero.</p>
<p>A tool that cannot tell your own activity from a stranger's rings on your own
deposits, gets muted inside a week, and is then silent on the day something real
happens. So every source checks your ORCID, your names and your logins.</p>
<h2>It does not trust the search engine</h2>
<p>Asked for the exact phrase <code>"openapi-drift"</code>, Hacker News returned
a five-month-old thread titled &ldquo;How do you catch OpenAPI drift before the
UI breaks?&rdquo; &mdash; two words, and not about anybody's package. Every hit
is checked against the text locally, because a search engine's idea of a phrase
is not yours.</p>
<h2>The first run is silent</h2>
<p>It has nothing to compare against, so everything looks new. A doorbell that
announces months of history the moment it is plugged in gets unplugged. The
first run learns; the second one rings.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/changewatch/" rel="noopener">PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/changewatch" rel="noopener">Source</a>
</div>"""),

 "keyjockey": dict(
  title="keyjockey", tagline="Tablature in, notes out.",
  lede="Reads guitar tablature and gives you notes: eight tunings, capo "
       "offsets, MIDI numbers and frequencies. The same reader Key-J runs in "
       "the browser, as a package.",
  cta=[("Install from npm", "https://www.npmjs.com/package/keyjockey"),
       ("See it running in Key-J", "/keyj/")],
  herometa="<code>npm install keyjockey</code> &middot; MIT &middot; "
           "8 tunings &middot; also on PyPI as <code>keyj</code>",
  steps=[("Install it",
          "<code>npm install keyjockey</code>."),
         ("Give it a tab and a tuning",
          "<code>parseTab(tab, \"Drop D\", 2)</code>. Tuning by name, "
          "capo as an offset."),
         ("Take the notes",
          "Note names, MIDI numbers or frequencies, whichever your program "
          "needs.")],
  features_title="What it does",
  features=[("Eight tunings",
             "With capo offsets applied as a shift rather than a separate "
             "table to maintain."),
            ("MIDI and frequency",
             "<code>midiToName(60)</code> and <code>nameToFreq(\"A4\")</code> "
             "for the conversions everything else needs."),
            ("Lifted, not rewritten",
             "Generated from the code Key-J actually runs, and the build "
             "fails if the app moves and the package does not."),
            ("Errors come back, not thrown",
             "An unknown tuning returns <code>.error</code> and no notes. "
             "Text that is not tablature returns zero notes rather than "
             "guessing at one."),
            ("Two registries, one source",
             "<code>keyjockey</code> on npm, <code>keyj</code> on PyPI."),
            ("Why it exists",
             "Key-J shipped three defects that existed only because two "
             "copies of one thing drifted. A third copy would have been a "
             "third chance.")],
  faq=[("Is this the same as the keyj package?",
        "Same reader, different registry. npm gets keyjockey, PyPI gets "
        "keyj."),
       ("Does it play audio?",
        "No. It converts tablature to notes; what you do with them is yours."),
       ("What happens with a malformed tab?",
        "Zero notes rather than invented ones.")],
  facts=[("Install","npm install keyjockey"),("License","MIT"),
         ("Tunings","8, with capo offsets"),
         ("Source","vince-gonzalez/f-keys")],
  body="""
<h2>What it does</h2>
<p>Reads guitar tablature and converts notes. Eight tunings, capo offsets, MIDI
and frequency.</p>
<pre><b>npm install keyjockey</b>
keyjockey.parseTab(tab, "Standard (EADGBe)", 0).notes;
keyjockey.parseTab(tab, "Drop D", 2).notes;      // capo 2
keyjockey.midiToName(60);                        // "C4"
keyjockey.nameToFreq("A4");                      // 440</pre>
<h2>Lifted, not rewritten</h2>
<p>This is the same reader <a href="/keyj/">Key-J</a> runs in the browser, and
the Python half is on PyPI as <code>keyj</code>. The npm package is generated
from <code>app.html</code> at build time rather than written a third time, and
the build fails if the app moves and the package does not.</p>
<p>Key-J has already shipped three defects that existed only because two copies
of one thing drifted. A third copy would have been a third chance.</p>
<h2>Errors come back, they are not thrown</h2>
<p>A tab in a tuning that does not exist returns <code>.error</code> and no
notes. Text that is not tablature returns zero notes rather than guessing at
one.</p>
<div class="btnrow">
  <a class="btn default" href="https://www.npmjs.com/package/keyjockey" rel="noopener">npm</a>
  <a class="btn" href="/keyj/">Key-J</a>
</div>"""),

"opticquiz": dict(
  title="OpticQuiz", tagline="See color. Check color. Correct color.",
  lede="Sixteen vision tests that run entirely in your browser, and a "
       "color-accessibility toolkit for people who ship things other people "
       "have to look at. Nothing is uploaded.",
  cta=[("Take a test", "https://opticquiz.com"),
       ("Check a palette", "https://www.npmjs.com/package/opticquiz-cvd"),
       ("The research", "/papers/")],
  herometa="<b>Free, no account</b> &middot; runs entirely in the browser "
           "&middot; fifteen npm packages &middot; method deposited with a DOI",
  steps=[("Open it and pick a test",
          "Acuity charts, color vision, contrast. Sixteen of them, and none "
          "asks who you are."),
         ("Take it on your own screen",
          "Everything runs locally. The results never leave the machine, "
          "which is the only sane arrangement for typing what you can and "
          "cannot see into a web page."),
         ("Or put the same engine in your build",
          "<code>npm i opticquiz-cvd</code>. The simulation that runs "
          "the tests also runs in CI, so a palette is checked before it "
          "ships rather than after somebody complains.")],
  features_title="Two audiences, one engine",
  features=[("Sixteen tests",
             "Acuity, color vision and contrast, rendered honestly with "
             "their calibration limits published rather than glossed."),
            ("Nothing is uploaded",
             "The tests run on your machine. No account, no result stored, "
             "nothing to leak."),
            ("Installable simulation",
             "<code>opticquiz-cvd</code> on npm and PyPI, and fourteen more "
             "npm packages carrying the same engine &mdash; "
             "<code>cvdsim</code>, <code>cvdsafe</code>, "
             "<code>safepalette</code>, <code>cvdplate</code>, "
             "<code>opticquiz-eye</code>, one named for each deficiency, and "
             "three MCP servers, so the same math runs in your "
             "pipeline."),
            ("A build gate",
             "The cvd-palette Action fails a build when two colors collapse "
             "into one under protanopia, deuteranopia or tritanopia."),
            ("The default palette is not safe",
             "Matplotlib red and green are 71 apart to normal vision and "
             "<b>five apart</b> under deuteranopia. That is the whole case."),
            ("Published method",
             "The plate-generation method is deposited with a DOI, so the "
             "test can be cited and reproduced rather than trusted.")],
  faq=[("Is this a medical test?",
        "No. It is screening, not diagnosis. A screen is not a lightbox, and "
        "the pages say so where the limits matter."),
       ("Do you keep my results?",
        "There is nothing to keep. The tests run in your browser and no "
        "result is transmitted."),
       ("Can I check my product's colors automatically?",
        "Yes &mdash; that is what the packages and the GitHub Action are for. "
        "The check that runs on the site runs in your build."),
       ("Why should I trust the plates?",
        "Because the method is published with a DOI and the calibration "
        "limits are stated, rather than the plates being asserted as correct.")],
  facts=[("Where","opticquiz.com"),("Cost","Free, no account"),
         ("Runs","Entirely in the browser"),
         ("Packages",
          "15 on npm — opticquiz-cvd, opticquiz-eye, cvdsim, cvdsafe, "
          "safepalette, cvdplate, and the rest"),
         ("MCP servers",
          "opticquiz-cvd-mcp, cvdsafe-mcp, colorblind-mcp"),
         ("Research","Deposited, with DOIs")],
  body="""
<h2>What it is</h2>
<p>Sixteen vision tests that run in the browser &mdash; acuity charts, color
vision, contrast, and a color-accessibility toolkit for people building
things other people have to look at.</p>
<p>Nothing is uploaded. The tests run on your machine, which is the only
arrangement under which anyone should be typing what they can and cannot see
into a web page.</p>
<h2>Two audiences, one engine</h2>
<p>If you want to check your own eyes, open the site. If you are shipping a
design, the same simulation is installable: <code>npm i opticquiz-cvd</code> or
the PyPI package of the same name, so the check that runs in the browser also
runs in your build.</p>
<p>There is a <a href="https://github.com/vince-gonzalez/cvd-palette" rel="noopener">GitHub Action</a> too &mdash; it
fails a build when two colors in a palette become the same color under
protanopia, deuteranopia or tritanopia. The default matplotlib red and green
are seventy-one apart to normal vision and five apart under deuteranopia.</p>
<h2>What it is not</h2>
<p>Screening, not diagnosis. These are the same plates and charts an optician
would recognize, rendered honestly, with their calibration limits published
rather than glossed. A screen is not a lightbox and the tests say so.</p>
<div class="btnrow">
  <a class="btn default" href="https://opticquiz.com" rel="noopener">Take a test</a>
  <a class="btn" href="https://www.npmjs.com/package/opticquiz-cvd" rel="noopener">npm</a>
  <a class="btn" href="/papers/">The research</a>
</div>"""),

 "trailer-load": dict(
  title="Trailer Load", tagline="Warehouse load training that plays like a game.",
  lede="Warehouse load training that plays like a game. Weight distribution, "
       "axle limits and stack integrity are the lesson rather than the "
       "scenery &mdash; you load a trailer, and the trailer behaves like a "
       "trailer.",
  cta=[("Play it free", "https://trailer-load.com"),
       ("Licensing for institutions", "/contact.html")],
  herometa="<b>Free to play</b> &middot; runs in the browser &middot; no "
           "download &middot; licensed separately for institutional training",
  steps=[("Open it and load a trailer",
          "In the browser. No download and no account to play."),
         ("Get the distribution wrong",
          "That is the lesson. The cheapest way to learn what a badly "
          "distributed load does is to crush one nobody paid for."),
         ("Do it again until it is boring",
          "Which is exactly what you want from the person loading a real "
          "one.")],
  features_title="What it teaches",
  features=[("Weight distribution",
             "Where the mass sits, and what that does to the vehicle."),
            ("Axle limits",
             "The number that turns a full trailer into an illegal one."),
            ("Stack integrity",
             "What holds and what shifts, and the difference between them."),
            ("Real load theory",
             "Support, balance, hazmat, and the veteran tricks the docks "
             "never put in a manual."),
            ("Free forever for a person",
             "No login to play. The training is not behind a gate."),
            ("Institutional licensing",
             "A training department wants an invoice, a contact and something "
             "that will still be there next year &mdash; a different "
             "arrangement from a free browser game. "
             "<a href=\"/contact.html\">Ask</a>.")],
  faq=[("Is it really free?",
        "To play, yes, with no login. Use as training inside a school, a "
        "district or a company is licensed separately &mdash; "
        "<a href=\"/contact.html\">ask</a>."),
       ("Does it run on a school network?",
        "It is a browser game with no download and no install."),
       ("Is there advertising?",
        "None, anywhere on the domain, and that is permanent rather than a "
        "setting. A reviewer can confirm it in dev tools.")],
  facts=[("Where","trailer-load.com"),("Cost","Free to play"),
         ("Licensing","Separately, for institutional training use"),
         ("Runs","In the browser")],
  body="""
<h2>What it is</h2>
<p>A loading simulator where weight distribution, axle limits and stack
integrity are the lesson rather than the scenery. You load a trailer, and the
trailer behaves like a trailer.</p>
<h2>Who it is for</h2>
<p>Anyone who has to teach loading and would rather the first mistake happened
on a screen. The cheapest way to learn what a badly distributed load does is to
crush one nobody paid for.</p>
<h2>Cost</h2>
<p>Free to play. Licensed separately to institutions that want it for training,
because a training department wants an invoice, a contact and something that
will still be there next year, and that is a different arrangement from
a free browser game.</p>
<div class="btnrow">
  <a class="btn default" href="https://trailer-load.com" rel="noopener">Play it</a>
  <a class="btn" href="/contact.html">Licensing</a>
</div>"""),

 "prompt": dict(
  title="PROMPT", tagline="A multiplayer word game, inside Discord.",
  lede="A word game that runs inside a Discord voice channel, in a 90s CRT "
       "shell. Everyone in the room looks at the same green screen at the "
       "same moment &mdash; no install, no bot to invite, nothing for an "
       "admin to approve.",
  cta=[("Open it in Discord", "https://prompt.f-keys.com"),
       ("Why an Activity", "#why-it-is-an-activity")],
  herometa="<b>Free</b> &middot; a Discord Activity &middot; no install "
           "&middot; no bot invite &middot; no permissions to grant",
  steps=[("Join a voice channel",
          "With the people you already wanted to play with."),
         ("Start the Activity",
          "From the channel itself. Nothing is installed and no bot is "
          "invited."),
         ("Play",
          "Everyone already in the room is already playing.")],
  features_title="What you get",
  features=[("No bot invite",
             "Nothing to add to the server, no permissions to grant, no "
             "admin to ask."),
            ("Everyone on one screen",
             "The same green CRT, at the same moment, for the whole "
             "channel."),
            ("Zero friction",
             "The effort of getting a group into a game is usually larger "
             "than the game. This removes it."),
            ("A 90s CRT shell",
             "Phosphor green, because the game is about words and the screen "
             "should get out of the way."),
            ("Multiplayer by default",
             "The voice channel is the lobby."),
            ("Free",
             "No purchase and no account beyond the Discord you already "
             "have.")],
  faq=[("Do I need to add a bot to my server?",
        "No. It is an Activity, so it runs from the voice channel with "
        "nothing to invite and no permissions to grant."),
       ("How many can play?",
        "Whoever is in the channel."),
       ("Does it work on mobile Discord?",
        "Activities run on mobile Discord, yes.")],
  facts=[("Where","prompt.f-keys.com"),("Runs","As a Discord Activity"),
         ("Install","None. No bot invite."),("Cost","Free")],
  body="""
<h2>What it is</h2>
<p>A word game that runs inside a Discord voice channel, in a 90s CRT shell.
Everyone in the room is looking at the same green screen at the same moment.</p>
<h2 id="why-it-is-an-activity">Why it is an Activity</h2>
<p>No install, no bot to invite, no permissions to grant, nothing for a server
admin to approve. You start it from the voice channel and the people already
there are already playing. The friction of getting a group into a game is
usually larger than the game.</p>
<div class="btnrow">
  <a class="btn default" href="https://prompt.f-keys.com" rel="noopener">Open it</a>
</div>"""),

 "daisupop": dict(
  title="DaisuPop", tagline="Everyone sees the same roll at the same moment.",
  lede="A dice popper for Discord. One roll, rendered to everyone in the "
       "voice channel at the same moment, which removes the only "
       "argument every remote dice game has in it.",
  cta=[("Open it in Discord", "https://dp.f-keys.com"),
       ("Why it matters", "#why-that-matters")],
  herometa="<b>Free</b> &middot; a Discord Activity &middot; no install "
           "&middot; one roll, everyone sees it",
  steps=[("Join the voice channel",
          "The channel is the table."),
         ("Start the Activity",
          "Nothing to install and no bot to invite."),
         ("Pop",
          "One roll, drawn to every screen in the room simultaneously.")],
  features_title="What you get",
  features=[("One roll, everyone",
             "Not a roll each with a shared result. The same event, rendered "
             "to every screen."),
            ("No 'I rolled a 20'",
             "Every remote dice game has the same argument in it: somebody "
             "rolled somewhere nobody else could see. This removes the "
             "excuse, and that turns out to be most of the job."),
            ("No install",
             "It is an Activity. There is nothing to add."),
            ("Instant",
             "Start it from the channel and it is running."),
            ("Works with any game",
             "It is dice. It does not care what you are playing."),
            ("Free",
             "No purchase, no account beyond Discord.")],
  faq=[("Does everyone really see the same roll?",
        "Yes &mdash; that is the entire product."),
       ("Do I need to invite a bot?",
        "No."),
       ("What dice does it do?",
        "The ones a tabletop game needs.")],
  facts=[("Where","dp.f-keys.com"),("Runs","As a Discord Activity"),
         ("Install","None"),("Cost","Free")],
  body="""
<h2>What it is</h2>
<p>A dice popper for Discord. One roll, rendered to everyone in the voice
channel simultaneously.</p>
<h2 id="why-that-matters">Why that matters</h2>
<p>Every remote dice game has the same argument in it: somebody rolled
somewhere nobody else could see. A shared roll removes the one excuse, and it
turns out that is most of what a dice tool needs to do.</p>
<div class="btnrow">
  <a class="btn default" href="https://dp.f-keys.com" rel="noopener">Open it</a>
</div>"""),

 "fytecraft": dict(
  title="FyteCraft", tagline="An RTS built around the fight, not the build order.",
  lede="A real-time strategy game where combat is the game rather than the "
       "reward for twenty minutes of economy. It is alpha, it says so on the "
       "front page, and the source is public while that is true.",
  cta=[("Read the source", "https://github.com/vince-gonzalez/fytecraft.com"),
       ("What alpha means here", "#it-is-early")],
  herometa="<b>Alpha</b> &middot; free &middot; source public &middot; "
           "things are missing and will change",
  steps=[("Look at it as source",
          "It is public, and that is currently the honest way in."),
         ("Understand the inversion",
          "Most RTS makes you spend the opening building something before "
          "anything happens. This starts at the part people stayed for."),
         ("Expect it to change",
          "Alpha is not a marketing word here.")],
  features_title="The idea",
  features=[("The fight is the game",
             "Not the reward for surviving an economy phase."),
            ("No build order to memorise",
             "The opening is not a script you either know or lose to."),
            ("Real-time",
             "It is an RTS, with the part people actually replay."),
            ("Alpha, said out loud",
             "On the front page, rather than discovered on launch."),
            ("Public source",
             "Readable while it is being built, not once it is finished."),
            ("Free",
             "There is nothing to buy and nothing to pre-order.")],
  faq=[("Can I play it right now?",
        "It is alpha. If you want a finished game, this is not one yet, and "
        "the page says so rather than letting you find out."),
       ("Why is the source public?",
        "Because it is unfinished, and that is the honest state to be "
        "readable in."),
       ("Will it cost money later?",
        "Nothing is being sold and nothing is being promised.")],
  facts=[("Where","github.com/vince-gonzalez/fytecraft.com"),
         ("Status","Alpha, and openly so"),("Cost","Free")],
  body="""
<h2>What it is</h2>
<p>A real-time strategy game where combat is the game rather than the reward
for twenty minutes of economy. Most RTS makes you spend the opening building
something before anything happens; this starts at the part people stayed for.</p>
<h2 id="it-is-early">It is early</h2>
<p>Alpha, and said so on the front page rather than discovered on launch.
Things are missing, things will change, and the source is public while that is
true. If you want a finished game this is not one yet.</p>
<div class="btnrow">
  <a class="btn default" href="https://github.com/vince-gonzalez/fytecraft.com" rel="noopener">Source</a>
</div>"""),

 "modulign": dict(
  title="Modulign", tagline="A dimensional address grammar for observable reality.",
  facts=[("Where","modulign.org"),("Standard","DAG-OR v3"),
         ("Papers","Deposited, with DOIs"),("Cost","Free to read and use")],
  body="""
<h2>What it is</h2>
<p>A grammar for saying <em>where</em> a claim sits before arguing about whether
it is true. DAG-OR gives an observation an address across explicit dimensions,
so two people disagreeing can find out whether they are disagreeing about the
same thing.</p>
<h2>Why an address</h2>
<p>Most classification arguments are really arguments about which axis somebody
is standing on. Once the axes are named and an observation has coordinates on
each, the disagreement either resolves or becomes a specific one, and a
specific disagreement is worth having.</p>
<h2>Where the work is</h2>
<p>The standard, the classification decision protocol and the papers are all
deposited with DOIs, so a citation points at a version rather than a website
that may have changed.</p>
<div class="btnrow">
  <a class="btn default" href="https://modulign.org" rel="noopener">The standard</a>
  <a class="btn" href="/papers/">Papers</a>
</div>"""),

 "5best2buy": dict(
  title="5Best2Buy", tagline="A sourcing map for independent American food.",
  lede="A map of small American food makers who will send you what they make "
       "&mdash; bakeries, smokehouses, dairies, and single-product outfits "
       "that have been doing one thing for forty years.",
  cta=[("Browse it", "https://www.5best2buy.com"),
       ("Why it exists", "#why-it-exists")],
  herometa="<b>Free</b> &middot; no account &middot; independent makers who "
           "ship &middot; updated continuously",
  steps=[("Look for what you want",
          "By what it is, not by who paid to be listed first."),
         ("Find who actually makes it",
          "Small outfits, most of which you have never heard of because they "
          "never learned search engine optimisation."),
         ("Order it from them",
          "Direct. The list is a map, not a middleman.")],
  features_title="What it lists",
  features=[("Independent makers only",
             "Not distributors, not resellers, not whoever bought the top of "
             "the search page."),
            ("People who actually ship",
             "A maker who does not send it to you is not useful, however good "
             "the product."),
            ("Findable if you already knew the name",
             "The good stuff is invisible if you did not. That asymmetry is "
             "the whole reason for the site."),
            ("Free to read",
             "No account, no wall."),
            ("Recipes as a sourcing map",
             "A dish, and then who to get the parts from."),
            ("Continuously worked on",
             "It is a live catalog rather than a listicle from 2019.")],
  faq=[("Do makers pay to be listed?",
        "The list is compiled to be useful. If you are a maker who ships and "
        "you are missing, "
        "<a href=\"/contact.html\">say so</a>."),
       ("Is it just gift baskets?",
        "No. It is the people who make one thing well and will mail it."),
       ("Why does this need to exist?",
        "Because the best small producers are findable only if you already "
        "know their name, which is a bad arrangement for everybody.")],
  facts=[("Where","5best2buy.com"),("Cost","Free"),
         ("What it lists","Independent makers who ship")],
  body="""
<h2>What it is</h2>
<p>A map of small American food makers who will send you what they make.
Bakeries, smokehouses, dairies, single-product outfits that have been doing one
thing for forty years.</p>
<h2 id="why-it-exists">Why it exists</h2>
<p>Most of the good stuff is made by people who never learned search engine
optimisation. They are findable if you already know their name, and invisible
if you do not, which is a bad arrangement for everyone involved. This is the
list you would want if you knew the list existed.</p>
<div class="btnrow">
  <a class="btn default" href="https://www.5best2buy.com" rel="noopener">Browse it</a>
</div>"""),

 "poticas": dict(
  title="Poticas", tagline="The home of potica.",
  lede="Potica is a Slovenian rolled nut bread, and this is the reference for "
       "it: where it comes from, how it is actually made, and the short list "
       "of people who still ship one.",
  cta=[("Read it", "https://poticas.com"),
       ("Why the list is short", "#the-list-is-short-for-a-reason")],
  herometa="<b>Free</b> &middot; history, method, and who still ships one "
           "&middot; no account",
  steps=[("Learn what it is",
          "The history, and why it is not a strudel and not a babka."),
         ("Learn how it is made",
          "A thin dough and a filling heavy enough to tear it, which is the "
          "whole difficulty."),
         ("Find one, or make one",
          "The short list of people who still ship, or the method to do it "
          "yourself.")],
  features_title="What is on it",
  features=[("The history",
             "Where it comes from and how it traveled."),
            ("The method",
             "How it is actually made, not a simplified version that "
             "produces something else."),
            ("Who still ships one",
             "A short list, and short for a reason."),
            ("Why the list is short",
             "It is a slow bread with a thin dough and a heavy filling, so "
             "the people who make it well mostly learned it from somebody. "
             "That is a smaller group every year."),
            ("Written down before it is lost",
             "Recording what those bakers do is most of the point."),
            ("Free",
             "No account and no wall.")],
  faq=[("Is this a recipe site?",
        "It has the method, but the point is the reference &mdash; what "
        "potica is, and who still makes it properly."),
       ("Can I buy one through the site?",
        "It tells you who ships. You buy from them."),
       ("Why does it matter?",
        "Because the people who know how to do it are a smaller group every "
        "year, and nobody was writing it down.")],
  facts=[("Where","poticas.com"),("Cost","Free"),
         ("Covers","History, method, and who still ships one")],
  body="""
<h2>What it is</h2>
<p>Potica is a Slovenian rolled nut bread, and this is the reference for it:
where it comes from, how it is actually made, and the short list of people who
still ship one.</p>
<h2 id="the-list-is-short-for-a-reason">The list is short for a reason</h2>
<p>It is a slow bread with a thin dough and a filling heavy enough to tear it,
so the people who make it well are mostly the people who learned it from
somebody. That is a smaller group every year, and writing down what they do is
most of the point of the site.</p>
<div class="btnrow">
  <a class="btn default" href="https://poticas.com" rel="noopener">Read it</a>
</div>"""),

 "tipstreams": dict(
  title="TipStreams", tagline="Get tipped directly.",
  lede="Branded tip pages and OBS overlays for streamers, pointed at your own "
       "accounts. The widget never touches the money &mdash; it routes a "
       "viewer to your payment method and gets out of the way.",
  cta=[("Set one up", "https://tipstreams.com"),
       ("Embed the widget", "https://www.npmjs.com/package/@f-keys/tip-widget"),
       ("The one sentence that matters", "#the-only-sentence-that-matters-in-this-category")],
  herometa="<b>Free</b> &middot; <code>@f-keys/tip-widget</code> on npm "
           "&middot; money goes to your wallet, never through ours",
  steps=[("Point it at your accounts",
          "Crypto, the usual platforms, whatever you already use to get "
          "paid."),
         ("Take the page, or the embed",
          "A hosted tip page, or <code>@f-keys/tip-widget</code> in your own "
          "site."),
         ("Get paid directly",
          "The viewer pays you. Nothing is held, forwarded, or waiting for a "
          "payout.")],
  features_title="What you get",
  features=[("It never holds the money",
             "There is no balance, no payout schedule, and no decision of "
             "ours that can affect whether you get paid."),
            ("Nothing to freeze",
             "A custodial product holds your money on the way through, and "
             "anything that holds it can freeze it. Nothing ever arrives "
             "here, so there is nothing to hold and nothing to stop."),
            ("Multi-payment QR router",
             "Crypto and the usual platforms, from one page."),
            ("OBS overlays",
             "Made to go on a stream rather than bolted on afterwards."),
            ("An npm package",
             "<code>@f-keys/tip-widget</code> if you would rather embed than "
             "use the hosted page."),
            ("Free",
             "No cut, because there is nothing to take a cut of.")],
  faq=[("Do you take a percentage?",
        "There is nothing to take it from. The money goes from the viewer to "
        "your account without passing through anything of ours."),
       ("What if you shut down?",
        "Your payment accounts are yours and keep working. The widget is a "
        "signpost, not a bank."),
       ("Can I put it on my own site?",
        "Yes &mdash; <code>@f-keys/tip-widget</code> on npm.")],
  facts=[("Where","tipstreams.com"),("Cost","Free"),
         ("Package","@f-keys/tip-widget"),
         ("Money","Goes to your wallet, never through ours")],
  body="""
<h2>What it is</h2>
<p>Branded tip pages and OBS overlays for streamers. A multi-payment QR router,
crypto and the usual platforms, pointed at your accounts.</p>
<h2 id="the-only-sentence-that-matters-in-this-category">The only sentence that matters in this category</h2>
<p><b>The widget never touches the money.</b> It routes a viewer to your payment
method and gets out of the way. Nothing is held, nothing is forwarded, there is
no balance, and there is no point at which a decision of ours affects whether
you get paid.</p>
<p>Custodial tipping products hold your money on the way through, and anything
that holds it can freeze it. This one has nothing to freeze, because nothing
ever arrives.</p>
<h2>In your own page</h2>
<p><code>npm i &#64;f-keys/tip-widget</code> if you would rather embed it than
use the hosted page.</p>
<div class="btnrow">
  <a class="btn default" href="https://tipstreams.com" rel="noopener">Set one up</a>
  <a class="btn" href="https://www.npmjs.com/package/@f-keys/tip-widget" rel="noopener">npm</a>
</div>"""),

 "fundoge": dict(
  title="FunDoge", tagline="The mini-golf game you build yourself.",
  lede="Free isometric mini-golf in the browser. Play the holes other people "
       "built, then design your own and share them. No install, no account, "
       "no launcher.",
  cta=[("Play it", "https://dogefundme.com"),
       ("About the address", "#the-domain")],
  herometa="<b>Free</b> &middot; runs in the browser &middot; nothing to "
           "install &middot; design and share your own holes",
  steps=[("Open it",
          "A browser tab. No install, no account, no launcher."),
         ("Play the holes",
          "Isometric mini-golf, including the ones other people built."),
         ("Build one",
          "Design a hole, share it, and let somebody else fail at it.")],
  features_title="What you get",
  features=[("Isometric mini-golf",
             "The whole game, in a tab."),
            ("A hole editor",
             "Design your own rather than waiting for more content."),
            ("Share what you build",
             "A hole other people can actually play."),
            ("No account",
             "Nothing to sign up for and nothing to remember."),
            ("No install",
             "It is a web page."),
            ("Free",
             "There is nothing to buy.")],
  faq=[("Why is it on dogefundme.com?",
        "The domain was bought in a different mood for a different idea. The "
        "game is better than the address, and the address is staying &mdash; "
        "moving a live thing to a tidier name costs the people already "
        "playing it and buys nothing."),
       ("Do I need an account to build a hole?",
        "No."),
       ("Does it work on a phone?",
        "It runs in a browser.")],
  facts=[("Where","dogefundme.com"),("Cost","Free"),
         ("Install","None. It runs in the browser."),
         ("Also","Design holes and share them")],
  body="""
<h2>What it is</h2>
<p>Free isometric mini-golf in the browser. No install, no account, no launcher.
You can design your own holes, share them, and play the ones other people
built.</p>
<h2 id="the-domain">The domain</h2>
<p>It is on dogefundme.com, which was bought in a different mood for a different
idea. The game is better than the address and the address is staying, because
moving a live thing to a tidier name is a cost with no benefit to anyone
currently playing it.</p>
<div class="btnrow">
  <a class="btn default" href="https://dogefundme.com" rel="noopener">Play it</a>
</div>"""),

 "keyj": dict(
  title="Key-J", tagline="Every keystroke plays a note, in any application.",
  lede="Every key you press plays a note, in whatever program is already in "
       "front of you. Type an email and hear a melody; import guitar tablature "
       "and watch it play itself on a live staff.",
  cta=[("Open it in the browser", "/keyj/app.html"),
       ("Download for Windows or Linux", "https://github.com/vince-gonzalez/f-keys/releases/latest"),
       ("Manual", "/keyj/manual/")],
  herometa="<b>1.6.0</b> &middot; Browser, Windows, Linux &middot; "
           "no account &middot; <code>pip install keyj</code> for the reader",
  steps=[("Open it, or install it",
          "The browser version needs nothing at all. The desktop build adds "
          "global capture, so the notes follow you into any other program."),
         ("Choose a scale and a sound",
          "Every key maps to a note. The mapping is a keycode table, not a "
          "guess about your keyboard layout, so it lands the same on every "
          "machine."),
         ("Type, or import a tab",
          "Play by typing, or paste guitar tablature and watch it resolve onto "
          "a live staff. Export the result as WAV.")],
  features_title="What it does",
  features=[("Any program, not just this one",
             "The desktop build captures globally, so the music plays while "
             "you work in something else entirely."),
            ("Tablature in, notation out",
             "Eight tunings with capo offsets. The same reader ships as "
             "<code>keyj</code> on PyPI and <code>keyjockey</code> on npm."),
            ("A live staff",
             "Notes appear on a real five-line staff as they sound, rather "
             "than a piano roll that only a DAW user can read."),
            ("WAV export",
             "What you played comes out as a file, at the tempo you played "
             "it, without a recording step."),
            ("No account, no upload",
             "It runs on your machine. Nothing you type is sent anywhere."),
            ("One reader, three places",
             "Browser, desktop and package are generated from one source, and "
             "the build fails if they drift.")],
  faq=[("Do I need to know music?",
        "No. Every key is already a note in a scale you pick, so nothing you "
        "type is wrong."),
       ("Does it work while I use other programs?",
        "The desktop build does &mdash; that is the reason it exists. The "
        "browser version only hears keys while its tab has focus."),
       ("What is the difference between keyj and keyjockey?",
        "Same reader, two registries: <code>keyj</code> on PyPI, "
        "<code>keyjockey</code> on npm. Both are generated from the code the "
        "app runs, so none of the three can drift apart."),
       ("Is it free?",
        "The browser version is. The desktop build is proprietary and "
        "downloadable from the releases page.")],
  facts=[("Version","1.6.0"),("License","Proprietary"),("Platforms","Browser, Windows, Linux"),
         ("Source","vince-gonzalez/f-keys")],
  body="""
<h2>What it does</h2>
<p>Your keyboard becomes an instrument. Every keystroke plays a note, the notes land
on a staff as you go, and the session exports as a WAV. With global capture on it
hears your keys in any application.</p>
<h2>Tablature import</h2>
<p>Paste guitar tablature, choose a tuning, and Key-J converts the frets to notes.
Sequence mode then plays that run one note per keystroke, so the pitches are handled
and what is left to you is timing and feel.</p>
<p>Eight tunings including drop D, Eb, DADGAD, seven-string and bass, with a capo
offset. Hammer-ons, slides and bends are read as the notes they land on. A block with
the wrong number of strings produces no notes and says how many it found, rather than
guessing a tuning silently.</p>
<h2>The keyboard</h2>
<p>An on-screen keyboard shows which computer key plays which note, printed on the
key it triggers, so a wrong binding is visible rather than something you find by
ear. Keys light as they sound, from a keystroke or from a sequence.</p>
<p>Turn Build on and click keys to enter a run without typing a single note name -
which is the part that made entering a sequence miserable.</p>
<h2>Also</h2>
<p>Seven tone presets from clean guitar to shred. MIDI import. Six play styles, four
waveforms, remappable keys and scale switching.</p>
<h2>On the command line</h2>
<p>Once a song is in, the workbench is in the way. <code>pip install keyj</code> gives you
the same converter and the same player without the window.</p>
<pre><b>pip install keyj</b>
keyj tab solo.txt -o song.txt    tablature in, note names out
keyj render song.txt out.wav     the sequence, at a tempo
keyj show song.txt               what is in a sequence
keyj play song.txt               any keystroke plays the next note</pre>
<p><code>tab</code>, <code>render</code> and <code>show</code> are standard library only and
never touch your keyboard. <code>play</code> is the one part that needs a global hook, so it
is a separate install: <code>pip install "keyj[play]"</code>. It runs in the foreground and
stops when you stop it &mdash; nothing is added to startup.</p>
<p>It never learns which key you pressed. In sequence mode any key advances, so the player
asks whether a key went down and discards everything else. There is no keystroke buffer in
it, which is the difference between an instrument and a keylogger.</p>
<p>The CLI is MIT. The desktop and browser apps are not &mdash; see
<a href="https://github.com/vince-gonzalez/f-keys/blob/main/keyj/LICENSE">the license</a>.</p>
<div class="btnrow">
  <a class="btn default" href="/keyj/app.html">Open in browser</a>
  <a class="btn" href="https://github.com/vince-gonzalez/f-keys/releases/latest">Download</a>
  <a class="btn" href="/keyj/manual/">Manual</a>
  <a class="btn" href="https://pypi.org/project/keyj/">PyPI</a>
  <a class="btn" href="/keyj/privacy/">Privacy</a>
</div>"""),

 "pixelstaff": dict(
  title="Pixel Staff", tagline="An 8-bit composer with no DAW anywhere in it.",
  lede="An 8-bit composer with no DAW anywhere in it. Place notes on a staff, "
       "hear a chiptune, export a WAV or a ringtone. It opens in a browser tab "
       "and there is nothing to install.",
  cta=[("Open Pixel Staff", "/pixelstaff/app.html"),
       ("How it works", "#what-it-does")],
  herometa="<b>Free</b> &middot; browser &middot; nothing to install &middot; "
           "MIT &middot; exports WAV and ringtone",
  steps=[("Open the tab",
          "No download, no account, no project file to create first."),
         ("Place notes on a staff",
          "Real notation, not a piano roll. If you can read a line of music "
          "you already know the interface."),
         ("Export it",
          "WAV for anywhere, or a ringtone straight out.")],
  features_title="What you get",
  features=[("No DAW, anywhere in it",
             "A digital audio workstation is the correct tool for making an "
             "album and the wrong one for writing eight bars of chiptune."),
            ("Real notation",
             "A staff, not a grid of colored blocks. The knowledge transfers "
             "in both directions."),
            ("8-bit voices",
             "Square, triangle, noise &mdash; the palette that made the sound "
             "worth wanting."),
            ("WAV export",
             "The thing you made comes out as a file."),
            ("Ringtone export",
             "Because that is what a short loop is actually for."),
            ("MIT, in the browser",
             "Read the source, take it apart, run it yourself.")],
  faq=[("Do I need to read music?",
        "It helps and it is not required &mdash; you can place notes by ear "
        "and the staff shows you what you did, which is how people learn to "
        "read it."),
       ("Is anything uploaded?",
        "No. It runs in your browser and the export is a local file."),
       ("Can I use what I make?",
        "Yes. It is yours.")],
  facts=[("License","MIT"),("Platform","Browser"),("Install","None"),("Exports","WAV, ringtone")],
  body="""
<h2>What it does</h2>
<p>Draw notes onto a 96-row piano roll, pick a waveform per channel, set the tempo and
press play. When it sounds right, take it away as a WAV or as a ringtone.</p>
<h2>Controls</h2>
<p>Draw and erase, play, stop and rewind, tempo in BPM, zoom from 1x to 8x, extend the
board and clear it. Square, saw, triangle and sine per channel.</p>
<p>One page, no dependencies. It opens and it works.</p>
<div class="btnrow"><a class="btn default" href="/pixelstaff/app.html">Open Pixel Staff</a></div>"""),

 "qv": dict(
  title="QV", tagline="One tap, one vote, live needle. The ballot comes to you.",
  lede="Ask a room a question and watch the answer move. One tap, one vote, "
       "a live needle, and no account for anybody &mdash; the ballot comes to "
       "the voter rather than the other way round.",
  cta=[("Open QV", "https://qv.f-keys.com/"),
       ("Put one on your site", "#embeds"),
       ("Source", "https://github.com/vince-gonzalez/qv")],
  herometa="<b>0.5.0 &mdash; Ballot Box</b> &middot; browser and PWA &middot; "
           "no accounts &middot; one script tag to embed",
  steps=[("Ask a question",
          "Yes or no, this or that. A ballot is one question, which is why it "
          "takes a second to answer."),
         ("Send it, or subscribe to a channel",
          "Subscribers get new ballots as notifications. On Chrome, Edge, "
          "Firefox and Android you vote from the notification's own buttons "
          "without opening anything."),
         ("Watch the needle",
          "The result moves the moment anyone votes, anywhere. There is no "
          "closing time unless you want one.")],
  features_title="What you get",
  features=[("No accounts, for anyone",
             "Not for the asker and not for the voter. Anonymity is the "
             "product, not a setting."),
            ("Vote without opening anything",
             "On Chrome, Edge, Firefox and Android the notification carries "
             "the buttons. That is the difference between a poll and a "
             "question somebody actually answers."),
            ("A live needle",
             "The result is a needle that moves, not a page you refresh."),
            ("One script tag",
             "A live ballot on somebody else's page with a single embed."),
            ("Browser and PWA",
             "On iPhone it works through Add to Home Screen, which is "
             "Apple's requirement for web push rather than a choice."),
            ("Channels",
             "Ballots grouped by topic, so people opt into the questions "
             "they care about.")],
  faq=[("Do voters need an account?",
        "No. Nobody does. That is the entire point and it is why results are "
        "anonymous by construction rather than by promise."),
       ("How is it different from a poll?",
        "Answering costs one tap from wherever you already are, instead of "
        "opening a page. That difference is most of the response rate."),
       ("Can I put one on my own site?",
        "Yes, with one script tag."),
       ("Does it work on iPhone?",
        "Through Add to Home Screen. That is Apple's requirement for web "
        "push, not a limitation we chose.")],
  facts=[("Version","0.5.0 \u2014 Ballot Box"),("Platform","Browser, PWA"),
         ("Accounts","None"),("Embeds","One script tag"),
         ("Source","vince-gonzalez/qv")],
  body="""
<h2>What it is</h2>
<p>A QV ballot is one question &mdash; yes or no, this or that &mdash; that anybody can
answer in a single tap. No account, no app, no sign-up. The result is a needle that moves
the moment anyone anywhere votes.</p>

<h2>The ballot comes to you</h2>
<p>Subscribe to channels &mdash; <code>#food</code>, <code>#politics</code>,
<code>#ohio</code>, whatever exists, and new ballots arrive as notifications. On
Chrome, Edge, Firefox and Android <b>you vote from the notification's own buttons without
opening anything</b>. That is the part that makes it different from a poll: answering costs
one tap from wherever you already were.</p>
<p>On iPhone it works through Add to Home Screen, which is Apple's requirement for web push
rather than a choice.</p>

<h2>Where a ballot can live</h2>
<table class="facts">
<tr><th>The feed</th><td>Vote in place, filter by channel, page through</td></tr>
<tr><th>Its own page</th><td>Vote, change your vote, watch the needle, copy the link</td></tr>
<tr><th>Any website</th><td>One script tag puts a live ballot on someone else's page</td></tr>
<tr><th>A notification</th><td>Vote from the buttons, without opening a page at all</td></tr>
</table>

<h2>For whoever is asking</h2>
<p>The creator terminal publishes and closes ballots and watches tallies live, behind a
creator key. Bulk seeding fills a channel from a question set, so a new channel does not
launch empty.</p>
<div class="btnrow">
  <a class="btn default" href="https://qv.f-keys.com/">Open QV</a>
  <a class="btn" href="https://github.com/vince-gonzalez/qv">Source</a>
</div>"""),

 "micdrop": dict(
  title="MICDROP", tagline="Grab the mic. Survive the room.",
  lede="Grab the mic and survive the room. A Fortnite island built in UEFN, "
       "open lobby, jump straight in from the code.",
  cta=[("Play it in Fortnite", "https://www.fortnite.com/@d00b/1534-0440-5810"),
       ("Support", "/contact.html")],
  herometa="<b>Island 1534-0440-5810</b> &middot; by d00b &middot; built in "
           "UEFN &middot; open lobby &middot; free with Fortnite",
  steps=[("Open Fortnite",
          "Any platform Fortnite runs on."),
         ("Enter the island code",
          "<b>1534-0440-5810</b>, or use the link."),
         ("Take the mic",
          "And survive the room.")],
  features_title="What it is",
  features=[("Open lobby",
             "No party required. Drop in with whoever is there."),
            ("Built in UEFN",
             "Unreal Editor for Fortnite, not a creative-mode map."),
            ("Island 1534-0440-5810",
             "The code is the address. It does not change."),
            ("By d00b",
             "The creator handle the island is published under."),
            ("Free with Fortnite",
             "Nothing to buy beyond the game you already have."),
            ("Supported",
             "Problems go to <a href=\"/contact.html\">hello@f-keys.com</a> "
             "and reach a person.")],
  faq=[("Do I need to buy anything?",
        "No, beyond Fortnite itself, which is free."),
       ("Can I play solo?",
        "It is an open lobby, so you can join whoever is in it."),
       ("Where do I report a problem?",
        "<a href=\"/contact.html\">hello@f-keys.com</a>.")],
  facts=[("Island code","1534-0440-5810"),("Creator","d00b"),
         ("Platform","Fortnite, built in UEFN"),("Players","Open lobby"),
         ("Support","hello@f-keys.com")],
  body="""
<h2>What it is</h2>
<p>A live open-mic arena inside Fortnite. One player takes the stage, the rest are the
room, and the room decides. Built in UEFN and playable from any Fortnite client with the
island code.</p>

<h2>How a set goes</h2>
<p>You get the stage and a clock. The crowd reacts while you are on it, and the reaction is
the score &mdash; there is no jury and no rubric, only whether the room stayed with you.
Then the mic moves and you are part of the crowd deciding somebody else's set.</p>

<h2>The real material is the voice chat</h2>
<p>MICDROP does not synthesise comedy or hand you prompts. The joke is whatever you say
into your own microphone, which means the island is scaffolding for a thing people were
already doing in party chat, with a stage and a scoreboard attached.</p>
<p>It also means the island cannot moderate what is said. Fortnite's own voice controls are
the only mute that exists, and that is Epic's layer rather than something a creator can
build. Play it with people you would already be in a call with.</p>

<h2>Playing it</h2>
<pre>Fortnite &rarr; Search by island code
<b>1534-0440-5810</b></pre>
<div class="btnrow">
  <a class="btn default" href="https://www.fortnite.com/@d00b/1534-0440-5810">Play now</a>
</div>"""),

 "tag": dict(
  title="TAG", tagline="Close quarters. Nowhere to hide.",
  lede="One player is IT &mdash; get in someone's face and tag them to pass it "
       "on. Duck to slip a tag and keep moving, because whoever is holding IT "
       "when the 90-second clock hits zero loses the round.",
  cta=[("Play it in Fortnite", "https://www.fortnite.com/@d00b/8134-9047-4850"),
       ("Support", "/contact.html")],
  herometa="<b>Island 8134-9047-4850</b> &middot; by d00b &middot; built in "
           "UEFN &middot; open lobby &middot; free with Fortnite",
  steps=[("Open Fortnite",
          "Any platform Fortnite runs on."),
         ("Enter the island code",
          "<b>8134-9047-4850</b>, or use the link."),
         ("Run",
          "And do not be the one holding IT at zero.")],
  features_title="What it is",
  features=[("Ninety seconds",
             "Whoever is holding IT when the clock hits zero loses the round."),
            ("Duck to slip a tag",
             "Get in someone's face to pass it on. Duck to slip one and keep "
             "moving."),
            ("Tight rooms, blind corners",
             "Close-quarters chaos, and a group of people all convinced "
             "everyone else is the one who is IT."),
            ("No weapons, no building",
             "Just you, your feet, and nowhere to hide."),
            ("Titles that follow you",
             "Survive, tag, and get caught enough and you earn permanent "
             "titles that follow you across sessions &mdash; Fresh Legs, "
             "Slippery, all the way to The Phantom."),
            ("Best with a full squad",
             "Fast 90-second rounds. Drop in and run.")],
  faq=[("Do I need to buy anything?",
        "No, beyond Fortnite itself, which is free."),
       ("Can I play it solo?",
        "It is an open lobby, so you can join whoever is in it, but it is a "
        "chase game and it wants a group."),
       ("How is this different from TAG PRO?",
        "TAG is close quarters and ducking. <a href=\"/tagpro/\">TAG PRO</a> is "
        "an open arena, a lunge and a dash, and reads rather than corners."),
       ("Where do I report a problem?",
        "<a href=\"/contact.html\">hello@f-keys.com</a>.")],
  facts=[("Island code","8134-9047-4850"),("Creator","d00b"),
         ("Platform","Fortnite, built in UEFN"),("Round","90 seconds"),
         ("Players","Open lobby, best with a squad"),
         ("Support","hello@f-keys.com")],
  body="""
<h2>What it is</h2>
<p>One player is IT and everyone else runs. Get in someone's face and tag them to pass it
on; duck to slip a tag and keep moving. Whoever is holding IT when the 90-second clock hits
zero loses the round.</p>

<h2>Close quarters</h2>
<p>Tight rooms, blind corners, and a group of people all convinced everyone else is the one
who is IT. No weapons and no building &mdash; just you, your feet, and nowhere to hide. The
only two verbs are run and duck, which is what makes a corner worth something.</p>

<h2>Titles that follow you</h2>
<p>Survive, tag, and get caught enough and you earn permanent titles that carry across
sessions: Fresh Legs at the bottom, The Phantom at the top, Slippery somewhere in between.
The ladder remembers how you played rather than how long you were in the lobby.</p>

<h2>Playing it</h2>
<pre>Fortnite &rarr; Search by island code
<b>8134-9047-4850</b></pre>
<div class="btnrow">
  <a class="btn default" href="https://www.fortnite.com/@d00b/8134-9047-4850">Play now</a>
</div>"""),

 "football-friends": dict(
  title="FOOTBALL FRIENDS", tagline="Eleven a side. Bots in every empty spot.",
  lede="Stadium football in Fortnite. Call the play in the huddle, hold FIRE to "
       "throw, then juke, spin, hurdle and truck through the tackle. Bots take "
       "every position nobody is playing, on both teams, so a full game runs "
       "whether two people show up or a whole lobby.",
  cta=[("Play it in Fortnite", "https://www.fortnite.com/@d00b/5032-7322-4960"),
       ("Support", "/contact.html")],
  herometa="<b>Island 5032-7322-4960</b> &middot; by d00b &middot; built in "
           "UEFN &middot; open lobby &middot; free with Fortnite",
  steps=[("Open Fortnite",
          "Any platform Fortnite runs on."),
         ("Enter the island code",
          "<b>5032-7322-4960</b>, or use the link."),
         ("Take the field",
          "Call a play, snap it, and go.")],
  features_title="What it is",
  features=[("Eleven a side",
             "A full stadium field, kickoff to the final whistle over four "
             "quarters."),
            ("Trick plays",
             "Flea flicker, hook and lateral, halfback pass, reverse, and a "
             "fake punt on 4th down."),
            ("Change it at the line",
             "Audible to a new play and set hot routes for your receivers."),
            ("Defense calls too",
             "Pick the coverage and send the blitz."),
            ("Hold to throw",
             "Hold FIRE and let go. With the ball, juke, spin, hurdle and "
             "truck through tackles."),
            ("The rulebook",
             "Kickoffs, punts, field goals, extra points, first downs, and "
             "flags for false starts, offside, holding and pass interference.")],
  faq=[("Do I need to buy anything?",
        "No, beyond Fortnite itself, which is free."),
       ("Can I play it solo?",
        "Yes. Bots fill every empty position on both teams, and step aside "
        "when a person joins."),
       ("Where do I report a problem?",
        "<a href=\"/contact.html\">hello@f-keys.com</a>.")],
  facts=[("Island code","5032-7322-4960"),("Creator","d00b"),
         ("Platform","Fortnite, built in UEFN"),("Teams","11 a side"),
         ("Game","Four quarters"),
         ("Players","Open lobby; bots fill every empty spot"),
         ("Support","hello@f-keys.com")],
  body="""
<h2>What it is</h2>
<p>Eleven-a-side football in a full stadium. Each side calls its play in the huddle, both
teams line up set, and the ball is live from the snap. Bots fill every position nobody is
playing, on both teams, so the game runs at any head count.</p>

<h2>Calling plays</h2>
<p>The playbook has runs, passes and trick plays: flea flicker, hook and lateral, halfback
pass, reverse, and a fake punt on 4th down. At the line you can audible to a new play or
give a receiver a hot route. On defense you pick the coverage and decide whether to send
the blitz.</p>

<h2>Playing it</h2>
<p>Hold FIRE to throw and let go. With the ball, juke, spin, hurdle, or truck through a
tackle. Kickoffs, punts, field goals and extra points are all kicked, and flags fly for
false starts, offside, holding and pass interference.</p>

<pre>Fortnite &rarr; Search by island code
<b>5032-7322-4960</b></pre>
<div class="btnrow">
  <a class="btn default" href="https://www.fortnite.com/@d00b/5032-7322-4960">Play now</a>
</div>"""),

 "tagpro": dict(
  title="TAG PRO", tagline="The blink version of TAG.",
  lede="One player is IT &mdash; lunge to tag, dash to dodge, on an open arena "
       "where spacing and timing decide it. Bait a lunge, slip it with a dash, "
       "then counter-tag.",
  cta=[("Play it in Fortnite", "https://www.fortnite.com/@d00b/5571-1708-8987"),
       ("Support", "/contact.html")],
  herometa="<b>Island 5571-1708-8987</b> &middot; by d00b &middot; built in "
           "UEFN &middot; open lobby &middot; free with Fortnite",
  steps=[("Open Fortnite",
          "Any platform Fortnite runs on."),
         ("Enter the island code",
          "<b>5571-1708-8987</b>, or use the link."),
         ("Read the room",
          "Bait the lunge, slip it, counter-tag.")],
  features_title="What it is",
  features=[("Lunge and dash",
             "Lunge to tag, dash to dodge. Bait a lunge, slip it with a dash, "
             "then counter-tag."),
            ("Watch the edge",
             "Dash out of bounds and you tag yourself."),
            ("Reads, not proximity",
             "It is not click-when-you-are-close. Whoever is holding IT when "
             "the 90-second clock hits zero loses the round."),
            ("The room calls it out",
             "Every round the room names what just happened: SLAP JACK, "
             "MATADOR, HUMAN SHIELD, FLAT EARTHER."),
            ("A ladder that remembers",
             "Survive, tag and dodge enough and you climb a title ladder that "
             "remembers how you play."),
            ("Best with a full squad",
             "Fast 90-second rounds. Grab three or more and run it.")],
  faq=[("Do I need to buy anything?",
        "No, beyond Fortnite itself, which is free."),
       ("How many people does it want?",
        "Three or more. Spacing is the game, and spacing needs a room."),
       ("How is this different from TAG?",
        "<a href=\"/tag/\">TAG</a> is close quarters and ducking. TAG PRO is an "
        "open arena, a lunge and a dash, and reads rather than corners."),
       ("Where do I report a problem?",
        "<a href=\"/contact.html\">hello@f-keys.com</a>.")],
  facts=[("Island code","5571-1708-8987"),("Creator","d00b"),
         ("Platform","Fortnite, built in UEFN"),("Round","90 seconds"),
         ("Players","Open lobby, three or more"),
         ("Support","hello@f-keys.com")],
  body="""
<h2>What it is</h2>
<p>The blink version of TAG. One player is IT &mdash; lunge to tag, dash to dodge, on an
open arena where spacing and timing decide it. Bait a lunge, slip it with a dash, then
counter-tag. And watch the edge: dash out of bounds and you tag yourself.</p>

<h2>Reads, not proximity</h2>
<p>It is not click-when-you-are-close. Both players have a commit &mdash; the lunge and the
dash, and each of them costs something, so the round turns on which one you spend
first. Whoever is holding IT when the 90-second clock hits zero loses it.</p>

<h2>The room calls it out</h2>
<p>Every round the room names what just happened out loud: SLAP JACK, MATADOR, HUMAN SHIELD,
FLAT EARTHER. Survive, tag and dodge enough and you climb a title ladder that remembers how
you play.</p>

<h2>Playing it</h2>
<pre>Fortnite &rarr; Search by island code
<b>5571-1708-8987</b></pre>
<div class="btnrow">
  <a class="btn default" href="https://www.fortnite.com/@d00b/5571-1708-8987">Play now</a>
</div>"""),

 "wikipolish": dict(
  title="WikiPolish", tagline="Ten good edits is the hard part. This finds them.",
  lede="Finding ten good edits is the hard part of contributing to Wikipedia. "
       "This finds them &mdash; it reads the API, surfaces specific fixable "
       "things, and you make the edit under your own account.",
  cta=[("Open WikiPolish", "https://vince-gonzalez.github.io/wikiscout/"),
       ("Source", "https://github.com/vince-gonzalez/wikiscout")],
  herometa="<b>Live</b> &middot; browser &middot; nothing to install &middot; "
           "your own Wikipedia login &middot; reads the public API",
  steps=[("Open it",
          "In a browser. There is nothing to install."),
         ("Get a list of specific fixes",
          "Not 'go improve an article' &mdash; particular things, in "
          "particular places, that are wrong or missing."),
         ("Edit under your own account",
          "It never edits for you. Your login, your edit, your history.")],
  features_title="What it does",
  features=[("It finds the work",
             "Wanting to contribute is easy. Knowing which ten edits are "
             "worth making is the part that stops people."),
            ("Specific, not vague",
             "A named fix in a named place, rather than a category to "
             "browse."),
            ("Reads the public API",
             "Nothing scraped and nothing cached that should not be."),
            ("Your account, always",
             "It does not edit on your behalf. Attribution and "
             "responsibility stay with you."),
            ("Nothing to install",
             "A browser and a Wikipedia login."),
            ("Public source",
             "Read what it looks for before you trust what it finds.")],
  faq=[("Does it edit Wikipedia for me?",
        "No, and deliberately. Automated editing is somebody else's problem "
        "to have. It finds the work; you do it under your own account."),
       ("Do I need a Wikipedia account?",
        "To make the edits, yes. To look at what it finds, no."),
       ("Is this a bot?",
        "No. It reads the public API and shows you a list.")],
  facts=[("Status","Live"),("Platform","Browser"),("Install","None"),
         ("Reads","Wikipedia API"),("Account","Your own Wikipedia login")],
  body="""
<h2>The problem it solves</h2>
<p>A new Wikipedia account cannot do much. Ten edits and four days turns it into an
autoconfirmed one, which is when the encyclopedia starts trusting you. The barrier is not
the ten edits &mdash; it is finding ten changes you are genuinely sure are improvements,
in an encyclopedia where being wrong in public is the thing everyone fears.</p>

<h2>What it does</h2>
<p>Type an article, or press <b>Shuffle</b> and take whatever comes. WikiPolish pulls the
live text through the Wikipedia API and reads it back to you looking for the small,
defensible things: grammar, agreement, punctuation, the sentence that says the opposite of
what it meant.</p>
<p>Each finding links straight to the edit view for that article, so the fix happens on
Wikipedia in your own account, under your own name, with your own judgement. Nothing is
edited for you.</p>

<h2>It counts</h2>
<p><b>Log Edit</b> records the ones you actually made, so ten stops being a number you are
trying to remember and becomes a number you can see. <b>Next Article</b> keeps the queue
moving when one turns out to be already clean.</p>

<div class="btnrow">
  <a class="btn default" href="https://vince-gonzalez.github.io/wikiscout/">Open WikiPolish</a>
  <a class="btn" href="https://github.com/vince-gonzalez/wikiscout">Source</a>
</div>"""),

 "leadseer": dict(
  title="LeadSeer", tagline="Which businesses near you have no website at all?",
  lede="Answers one question: which businesses near you have no website at "
       "all. It is archived, it works, and it runs from source with your own "
       "Google Places key.",
  cta=[("Get the source", "https://github.com/vince-gonzalez/LeadSeer"),
       ("What archived means", "#archived")],
  herometa="<b>Archived, working</b> &middot; Node 18+ and Electron &middot; "
           "needs your own Google Places API key &middot; run from source",
  steps=[("Clone it and install",
          "Node 18 or newer, plus Electron."),
         ("Add a Google Places API key",
          "Your own. There is no shared key and no service in the middle."),
         ("Search an area",
          "It comes back with the businesses that have no website &mdash; "
          "which is the list, because everyone else already has one.")],
  features_title="What it does",
  features=[("One question, answered",
             "Not a CRM, not a pipeline, not a dashboard. Which businesses "
             "have no site."),
            ("Your key, your quota",
             "Nothing is proxied through anybody. You bring the Places key "
             "and you own the usage."),
            ("Desktop, via Electron",
             "It runs on your machine."),
            ("Archived and honest about it",
             "The repository is archived. It works; it is not being "
             "developed."),
            ("Source-only",
             "There is no installer, and the page does not pretend there is."),
            ("Useful as-is",
             "Archived is not broken. It answers the question it was built "
             "for.")],
  faq=[("Is this maintained?",
        "No. It is archived and the page says so rather than letting you find "
        "out after installing it."),
       ("Do I need to pay Google?",
        "You need a Places API key, and its usage is billed to you by Google "
        "under their terms."),
       ("Is there a packaged download?",
        "No. Run it from source.")],
  facts=[("Status","Archived, working"),("Runtime","Node 18+, Electron"),
         ("Needs","A Google Places API key"),("Install","Run from source"),
         ("Source","vince-gonzalez/LeadSeer")],
  body="""
<h2>What it does</h2>
<p>Search a place and a trade &mdash; plumbers in Toledo, salons in Sarasota, and
LeadSeer asks the Google Places API for every match, then keeps only the ones whose record
has no website on it.</p>
<p>That absence is the whole qualification. A business with no website cannot already have
a web designer, which makes it the shortest possible answer to "who would actually take
this call". Everything else about lead lists is guessing; this is a field that is either
empty or not.</p>

<h2>What comes back</h2>
<p>Name, phone, address and a Google Maps link for each result, with the ones missing a
website surfaced first. Searches are kept in a local history so you can return to a town
without paying for the same lookups twice, and the list exports to a file.</p>

<h2>The key is yours</h2>
<p>LeadSeer has no server and no account. It calls Google Places with <b>your</b> API key,
stored in a local config, so the quota and the billing are yours and nothing routes through
anyone else. That is also the catch: without a key it cannot search at all.</p>

<h2>Archived, and honest about it</h2>
<p>It works and it is not being developed. There has never been a packaged installer &mdash;
it runs from source with Node and Electron. The code stays readable because a tool that
answers a real question is worth keeping.</p>
<div class="btnrow">
  <a class="btn default" href="https://github.com/vince-gonzalez/LeadSeer">Get the source</a>
</div>"""),

 "plumhud": dict(
  title="PlumHUD", tagline="Watch the fleet, not the screen.",
  lede="A heads-up display for a fleet of miners. It sits on your desktop, "
       "goes quiet while everything is fine, and tells you the moment a "
       "machine stops earning.",
  cta=[("Install it", "https://pypi.org/project/plumhud/"),
       ("Source", "https://github.com/vince-gonzalez/f-keys/tree/main/plumhud")],
  herometa="<b>4.1.2</b> &middot; <code>pip install plumhud</code> &middot; "
           "Python 3.8+ with Tk &middot; MIT",
  steps=[("Install it",
          "<code>pip install plumhud</code>. It needs Python 3.8 or newer and "
          "Tk, which ships with most Python builds."),
         ("Point it at the fleet",
          "It finds the miners through <code>moonbeam-miner</code>, so the "
          "discovery you already have is the discovery it uses."),
         ("Leave it alone",
          "That is the design. It is a heads-up display, so the correct "
          "amount of attention to give it while things work is none.")],
  features_title="What it does",
  features=[("A glance, not a dashboard",
             "The whole fleet reduced to a strip you can read without "
             "stopping what you are doing."),
            ("Alerts when it matters",
             "Silence while the machines are working. A machine that stops "
             "earning is the event, not the ordinary variation around it."),
            ("Built on moonbeam-miner",
             "Discovery is shared with the tool that already finds the "
             "NerdMiners on your network."),
            ("Desktop, not a web app",
             "It runs on your machine with Tk. Nothing is hosted and nothing "
             "phones home."),
            ("MIT licensed",
             "Read it, change it, ship it."),
            ("Version 4",
             "Four major revisions of one small idea, which is what happens "
             "when a tool is used daily by the person who wrote it.")],
  faq=[("What does the name mean?",
        "Personal Ledger Utility Monitor, Heads-Up Display. It was a joke "
        "that stuck."),
       ("Do I need Moonbeam too?",
        "It depends on <code>moonbeam-miner</code> for discovery, which pip "
        "installs for you."),
       ("Will it run on a headless box?",
        "No. It draws a window with Tk, so it wants a desktop. The machine "
        "being watched can be headless; the machine watching cannot.")],
  facts=[("Name","Personal Ledger Utility Monitor, Heads-Up Display"),
         ("Version","4.1.2"),("License","MIT"),("Install","pip install plumhud"),
         ("Requires","Python 3.8+, Tk"),("Depends on","moonbeam-miner")],
  body="""
<h2>What it does</h2>
<p>A borderless overlay HUD that sits on top of whatever you are doing, with four display
modes, an opacity slider and five skins. A five-tab command center for miners, analytics,
alerts, skin and settings. Every poll is written to a local database with thirty-day
retention.</p>
<h2>Alerts</h2>
<p>Rules for offline, hashrate below a floor, temperature above a ceiling and reject
spikes, delivered to Discord or Telegram with a per-rule cooldown.</p>
<h2>What version 4 changed</h2>
<p>Nothing is invented any more. Version 3 filled missing readings with random numbers, so
a miner that answered without a hashrate displayed a believable figure you had no way to
identify as fake. A field the miner did not send is now shown as a dash and stored as
null, and alert rules stay quiet rather than reporting an absent measurement as a low one.</p>
<p>The config also stopped moving. It lives in one per-user directory, created owner-only,
because it holds a Discord webhook and a Telegram token.</p>
<pre><b>pip install plumhud</b>
plumhud          the overlay HUD
plumhud check    poll once, print, exit
plumhud where    where config and history live</pre>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/plumhud/">View on PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/f-keys/tree/main/plumhud">Source</a>
</div>"""),

 "streamsniper": dict(
  title="Stream Sniper", tagline="They go live. It is on the TV.",
  lede="A streamer you follow goes live, and it is on the television. No "
       "phone, no notification, no clicking &mdash; a small Debian box that "
       "starts on boot and puts the stream on the screen.",
  cta=[("Get the source", "https://github.com/vince-gonzalez/f-keys/tree/main/streamsniper"),
       ("What it needs", "#specifications")],
  herometa="<b>MIT</b> &middot; Debian or Ubuntu &middot; Streamlink, VLC, "
           "pygame &middot; starts on boot via systemd",
  steps=[("Put it on a small Linux box",
          "Debian or Ubuntu. The kind of machine that lives behind the TV."),
         ("Tell it who you follow",
          "The channels that are worth interrupting the room for."),
         ("Forget about it",
          "systemd starts it on boot. When they go live, it is on the TV.")],
  features_title="What it does",
  features=[("Live means on-screen",
             "Not a notification you have to act on."),
            ("Starts on boot",
             "A systemd unit, so a power cut does not end the arrangement."),
            ("Streamlink and VLC",
             "Standard parts doing the standard job, rather than a bespoke "
             "player to maintain."),
            ("Debian or Ubuntu",
             "Runs on the cheap box you already have spare."),
            ("MIT",
             "It is yours to change."),
            ("No account with us",
             "It is software on your machine watching public streams.")],
  faq=[("Does it work on Windows?",
        "It is built for Debian or Ubuntu with systemd."),
       ("Do I need a subscription?",
        "To the streaming platform, whatever you already have. Nothing to "
        "us."),
       ("What hardware?",
        "Anything that runs Debian and can decode video &mdash; it is meant "
        "for a small box behind the television.")],
  facts=[("License","MIT"),("Platform","Debian or Ubuntu"),
         ("Needs","Streamlink, VLC, pygame"),("Starts","systemd, on boot")],
  body="""
<h2>What it does</h2>
<p>Point a spare mini PC at the television and give it a list of Twitch channels. It shows
a clock until someone goes live, then puts them fullscreen with the ads out of the path.
When the stream ends, the clock comes back.</p>
<h2>How it behaves</h2>
<p>One username per line in a text file, and order is priority: if two are live, the one
nearer the top gets the screen. A stream already playing runs to the end, so nobody higher
in the list can cut in halfway through. Edits apply at the next check, with no restart.</p>
<pre>bash install.sh
<b>sudo systemctl start streamsniper@USER</b></pre>
<div class="btnrow"><a class="btn default" href="https://github.com/vince-gonzalez/f-keys/tree/main/streamsniper">Get the source</a></div>"""),

 "moonbeam": dict(
  title="Moonbeam", tagline="Find the NerdMiners on your network.",
  lede="Finds the NerdMiners on your network. One pip install, no "
       "dependencies, and it tells you what is actually out there rather than "
       "what you think you plugged in.",
  cta=[("Install it", "https://pypi.org/project/moonbeam-miner/"),
       ("Source", "https://github.com/vince-gonzalez/f-keys/tree/main/moonbeam")],
  herometa="<b>1.0.2</b> &middot; <code>pip install moonbeam-miner</code> "
           "&middot; Python 3.8+ &middot; MIT &middot; zero dependencies",
  steps=[("Install it",
          "<code>pip install moonbeam-miner</code>. Nothing else comes with "
          "it."),
         ("Scan the network",
          "It looks for miners on the local network rather than asking you "
          "to keep a list."),
         ("Use it, or build on it",
          "PlumHUD takes the same discovery and puts it on a heads-up "
          "display.")],
  features_title="What it does",
  features=[("Finds them",
             "The machines that are actually there, not the ones you "
             "remember setting up."),
            ("Zero dependencies",
             "Nothing else installs with it. On a box that mines, that "
             "matters."),
            ("Python 3.8+",
             "Old enough to run on whatever the miner host happens to be."),
            ("MIT",
             "Read it, change it, ship it."),
            ("The base for PlumHUD",
             "Discovery here, display there, one implementation."),
            ("1.0.2",
             "It does the one thing and it is finished.")],
  faq=[("Does it work with other miners?",
        "It is built for NerdMiners on a local network."),
       ("Does it need root?",
        "It is a network scan from your own machine."),
       ("Is there a UI?",
        "This is the library. <a href=\"/plumhud/\">PlumHUD</a> is the "
        "display.")],
  facts=[("Version","1.0.2"),("License","MIT"),("Install","pip install moonbeam-miner"),
         ("Requires","Python 3.8+"),("Dependencies","None")],
  body="""
<h2>What it does</h2>
<p>Sweeps your subnet for ESP-Miner and AxeOS devices, NerdMiner and Bitaxe and relatives,
and reads their vitals in a terminal. Whatever answers is remembered, so the next run just
polls them.</p>
<pre><b>pip install moonbeam-miner</b>
moonbeam            the miners it knows, polled now
moonbeam scan       sweep the subnet
moonbeam watch      refresh until you stop it
moonbeam show ip    everything one miner reported</pre>
<h2>A dash means the miner did not say</h2>
<p>It does not mean zero, and it is never a plausible number standing in for one that never
arrived. The summary counts how many devices declined to report rather than quietly
averaging them in.</p>
<p>Standard library only, so the install cannot fail on someone else's package.</p>
<div class="btnrow">
  <a class="btn default" href="https://pypi.org/project/moonbeam-miner/">View on PyPI</a>
  <a class="btn" href="https://github.com/vince-gonzalez/f-keys/tree/main/moonbeam">Source</a>
</div>"""),

 "remapwrap": dict(
  title="RemapWrap", tagline="Your phone is already the extra row of keys.",
  lede="Turn the phone in your hand into a drag-and-drop control surface that "
       "fires real OS-level keystrokes. No app to install, no hardware to buy, "
       "and the software you are driving never knows it is not a keyboard.",
  cta=[("Get it on GitHub", "https://github.com/vince-gonzalez/f-keys/tree/main/remapwrap"),
       ("How it works", "#how-it-works"),
       ("Licensing", "/contact.html")],
  herometa="<b>0.1.0 alpha</b> &middot; Windows, macOS, Linux &middot; "
           "Node.js 16+ &middot; <code>pip install remapwrap</code> for the "
           "layout builder &middot; free, no account, unlimited keys",
  steps=[("Run the server on your PC",
          "<code>npm install</code> then <code>npm start</code>. It prints a "
          "dashboard address and shows a pairing QR code."),
         ("Scan the code with your phone",
          "The phone opens the controller in its browser. Both devices need to "
          "be on the same network. Nothing is installed and no account is "
          "created."),
         ("Press a key",
          "The phone sends the press, the server fires a real OS-level "
          "keystroke, and the application in front receives it exactly as if "
          "it came from your keyboard.")],
  features_title="What the free version does",
  features=[("Unlimited keys, profiles and pages",
             "Not a trial limit that appears at ten. There is no count."),
            ("Any shape, any size, anywhere",
             "Free placement on a grid you draw on. Drop a control, size it, "
             "color it, decide what it sends."),
            ("Every command it can carry out",
             "No command is held back for a paid tier. If RemapWrap can do it, "
             "the free version does it."),
            ("Two phones at once",
             "A second device connects to the same surface without paying for "
             "the privilege."),
            ("It works with everything",
             "Because it is indistinguishable from a keyboard. The software "
             "you are driving needs no plugin and no integration."),
            ("Nothing leaves your network",
             "The server is on your PC and the phone talks to it directly. "
             "There is no cloud in the path and no account to create.")],
  faq=[("Do I need to install anything on the phone?",
        "No. It is a web page served by your own PC. That is the whole design "
        "&mdash; an app would be one more thing to update and one more thing "
        "to trust."),
       ("How is this different from a Stream Deck?",
        "A Stream Deck is a hundred and fifty dollars of hardware that lives "
        "in a drawer. This is the glass already in your hand. The trade is "
        "real: dedicated hardware has physical keys you can find without "
        "looking, and this does not."),
       ("Does it work over the internet?",
        "No, and deliberately. Both devices must be on the same local network. "
        "Something that fires OS-level keystrokes on your machine is not "
        "something to expose to the internet."),
       ("What does it cost?",
        "The free version is free forever, with no account, on as many of your "
        "own computers as you like, and everything listed above stays free. "
        "Use inside a business, a school or another organization needs a "
        "license &mdash; <a href=\"/contact.html\">ask</a>."),
       ("How finished is it?",
        "It is 0.1.0 and labelled alpha because it is one. It works, it is in "
        "daily use, and it will have rough edges you find before I do.")],
  facts=[("Version","0.1.0 alpha"),("Runtime","Node.js 16+"),
         ("Phone needs","A browser"),("Install","None on the phone"),
         ("Layout builder","pip install remapwrap — 0.6.0, MIT"),
         ("Source","vince-gonzalez/f-keys")],
  body="""
<p><img src="/remapwrap/assets/logo-256.png" alt="RemapWrap"
   style="width:132px;height:132px;float:right;margin:0 0 14px 20px"></p>
<h2>Zero to a deck in fifteen seconds</h2>
<p>Run the server, scan the QR code, and the phone in your hand is a control surface that
fires real OS-level keystrokes. The software you are driving never knows RemapWrap exists,
which is the point: it works with everything, because it is indistinguishable from a
keyboard.</p>
<p>A Stream Deck is a hundred and fifty dollars and a drawer you have to find it in. This
is the glass you are already holding.</p>

<h2>Then sixty seconds to make it yours</h2>
<p>The default layout is the fifteen-second answer. The real one is a mock screen you draw
on: drop a control anywhere, size it, color it, and decide what it sends.</p>
<table class="facts">
<tr><th>Buttons</th><td>Any shape and size, from a single key to a full-width bar</td></tr>
<tr><th>Sliders</th><td>Continuous values &mdash; a volume, a zoom, an exposure</td></tr>
<tr><th>Dials</th><td>Rotary control, for the things a knob suits better than a bar</td></tr>
<tr><th>Scrollers</th><td>Wheel input, for timelines and long documents</td></tr>
<tr><th>Trackpad</th><td>An area that moves the pointer, because the phone already tracks a finger</td></tr>
</table>
<p>Every input a mouse has, on a surface with no fixed shape. A deck for editing does not
have to look anything like a deck for streaming, and neither has to look like a keyboard.</p>

<h2 id="how-it-works">Where it actually is</h2>
<p><b>The alpha is buttons.</b> The recovered v0.1.0 pairs over a QR code, serves a grid of
keys, fires them through the OS, and buzzes the phone on press. Layouts are JSON, edited
live in the dashboard. That much works today.</p>
<p>The sliders, dials, scrollers and trackpad above are the design and are not written yet.
They are on this page because they are what the product is for, and marked plainly so
nobody downloads the alpha expecting them.</p>

<h2>The company is named after this</h2>
<p>RemapWrap began as <b>F-Keys</b>. An extra row of keys, on glass you already own.
The name outgrew the product and became the company. The product then went missing for five
months, surviving in a single zip file in a folder called "zip to sort".</p>

<h2>Running it</h2>
<pre>npm install
<b>npm start</b>
scan the QR with your phone</pre>
<p>Both devices on the same network. Ports 7331 and 7332 open locally. Keystroke injection
via <code>@nut-tree-fork/nut-js</code>.</p>
<div class="btnrow">
  <a class="btn default" href="https://github.com/vince-gonzalez/f-keys/tree/main/remapwrap">Get the source</a>
</div>"""),

}


# ── the counts in the prose are counted ──────────────────────
# The homepage said "Twenty-two products are live" when there were
# twenty-six. Nothing was broken and every gate passed, because no gate
# had any opinion about a number spelled out in a sentence. It is the
# only thing on the page a client can catch being wrong without knowing
# anything about the work, which makes it the most expensive kind of
# stale there is.
WORDS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven",
         "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen",
         "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy",
        "Eighty", "Ninety"]


def count_word(n):
    """Twenty-six, not 26. The prose is written out and stays written out."""
    if n < 20:
        return WORDS[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return TENS[tens] + ("-" + WORDS[ones].lower() if ones else "")
    return str(n)


def live_count():
    """Live means live: an Alpha or Needs-setup badge is not a live
    product, and the prose must not count it as one."""
    return sum(1 for c in CATALOGUE if c[4] not in (ALPHA, SETUP))


def api_counts():
    """(measurement tables, every document openapi.json declares).

    The prose used to hand-count these and was wrong both times: thirteen
    measurement tables when the file declared fifteen, thirty-five published
    documents when it declared thirty-one. buildapi.py writes openapi.json
    from the files that exist, so counting it here is the only version that
    cannot go stale. Absent, the build stops rather than printing a number
    nothing measured.
    """
    path = os.path.join(ROOT, "openapi.json")
    if not os.path.exists(path):
        raise SystemExit("buildsite: openapi.json is missing - run "
                         "tools/buildapi.py first; the published-data counts "
                         "are read from it, not typed in")
    with io.open(path, encoding="utf-8") as fh:
        paths = sorted(json.load(fh).get("paths", {}))
    tables = [p for p in paths
              if p.startswith("/gonzalgo/") and "/kernel-trust/" not in p]
    return len(tables), len(paths)


def counted(text):
    """Fill the tokens no gate could previously check."""
    tables, docs = api_counts()
    return (text.replace("%%PRODUCTS%%", count_word(len(CATALOGUE)))
                .replace("%%LIVE%%", count_word(live_count()).lower())
                .replace("%%SHELVES%%", count_word(len([c for c in CATEGORIES if c[0] not in APART])).lower())
                .replace("%%TABLES%%", count_word(tables))
                .replace("%%DOCS_N%%", str(docs)))


ABOUT_DOC = """
<div class="doc"><h1>Record</h1>
<p class="sub">F-Keys Creative LLC: what is filed, and what has been accepted by
other projects, each with a link that lets you check it.</p>

<h2>The business</h2>
<table class="facts">
<tr><th>Entity</th><td>F-Keys Creative LLC, a Florida limited liability company, document
    L26000436157, filed 2026-08-18</td></tr>
<tr><th>Federal</th><td>Registered in SAM.gov since 2026-10-13. UEI VX5TBUJSHAS5, CAGE 25Y16</td></tr>
<tr><th>Based in</th><td>Punta Gorda, Florida</td></tr>
<tr><th>Source</th><td><a href="https://github.com/vince-gonzalez" rel="noopener">github.com/vince-gonzalez</a></td></tr>
</table>

<h2>Merged into other projects</h2>
<table class="facts">
<tr><th>Caddy</th><td>Alt text for the home-page and footer images, and a language
    attribute on the home page, merged into the Caddy web server's website,
    2026-11-04.
    <a href="https://github.com/caddyserver/website/pull/589" rel="noopener">#589</a>,
    <a href="https://github.com/caddyserver/website/pull/590" rel="noopener">#590</a></td></tr>
<tr><th>curl</th><td>Alt text for three home-page images, merged 2026-11-02.
    <a href="https://github.com/curl/curl-www/pull/669" rel="noopener">curl/curl-www #669</a></td></tr>
</table>

<h2>The principal</h2>
<table class="facts">
<tr><th>Name</th><td>Vincent Gonzalez, Operations President</td></tr>
<tr><th>Education</th><td>B.A. in Philosophy (Pre-Law), minor in History, Ohio University</td></tr>
<tr><th>Work history</th><td><a href="/cv/">CV</a></td></tr>
<tr><th>Contact</th><td><!--email_off--><a href="mailto:hello@f-keys.com">hello@f-keys.com</a><!--/email_off--></td></tr>
</table>
<p class="sub">Academic research, including the papers and the Metamath proofs, is
published separately on <a href="https://orcid.org/0009-0005-3640-014X" rel="noopener">ORCID</a>.</p>
<div class="btnrow">
  <a class="btn default" href="/directory/">Services</a>
  <a class="btn" href="/contact.html">Contact</a>
  <a class="btn" href="/status/">Status</a>
</div>
</div>
"""

# -- the homepage document ------------------------------------
# An agent was asked what F-Keys is and had to visit eight pages to
# assemble an answer, because the homepage was a bare table with no
# heading and no prose. This is the answer in one place: what the
# catalogue is, who each shelf is for, and what any of it costs.
# -- the audit, as a Properties dialog --------------------------
# The build page is a Setup wizard because a ten-step form with
# Back and Next is one. This one is a Properties sheet, because
# that is what an audit is: you select a thing and read what it
# actually is, field by field, whether or not you like the answer.
# PAY_AUDIT is the Stripe Payment Link. Until it is set the page
# asks for an email instead, so the page is never a dead end.
PAY_AUDIT = "https://buy.stripe.com/bJecN54tY6oD8vJd3N4Ni06"
# The build link. The monthly deliberately has none yet: clause 2.4 now
# authorises an automatic monthly charge, and he reads it before it runs.
PAY_BUILD = "https://buy.stripe.com/3cIaEXd0u00fh2fe7R4Ni07"
PAY_HOST  = "https://buy.stripe.com/eVq5kD5y200f27l8Nx4Ni08"

AUDIT_DOC = """
<div class="setup">
  <div class="setup-banner">
    <div class="mark">Site<span>.</span>chk</div>
    <div class="tag">Website audit<br>for one address</div>
    <div class="foot">$50 &middot; three business days</div>
  </div>
  <div class="setup-body">
    <h1>What your website is actually doing</h1>
    <p>Send me your address and I send back a written report: what is
    broken, what it is costing you, and what I would fix. Fifty dollars,
    by email, inside three business days.</p>
    <p>I do not need your password, your hosting login, or access to
    anything. Everything in the report is measured from the page a
    customer already sees.</p>
  </div>
  <div class="setup-foot">
    <span class="grow">Ends with a priced list. You are under no obligation to take any of it.</span>
    %%AUDIT_CTA%%
  </div>
</div>

<div class="doc">
<h2>What gets measured</h2>
<table class="facts">
<tr><th>On a phone</th><td>Whether the site works on the screen most of your
customers are holding. Tap targets, text size, anything running off the
edge.</td></tr>
<tr><th>Speed</th><td>How long it takes to show something useful, and what is
holding it up.</td></tr>
<tr><th>Being found</th><td>Whether search engines can read the page, what it
claims to be about, and whether your town appears anywhere on it.</td></tr>
<tr><th>Reaching you</th><td>Whether a customer can find a phone number, an
address and today's hours without hunting. For a chain, whether every location
has them.</td></tr>
<tr><th>Legibility</th><td>Every text color measured against its background
for contrast, to the WCAG 4.5:1 floor. Computed, not eyeballed.</td></tr>
<tr><th>Broken things</th><td>Dead links, missing images, pages that error, and
anything the browser complains about.</td></tr>
<tr><th>Trust</th><td>Certificate, mixed content, and whether the site says who
runs it.</td></tr>
</table>

<h2>What you get</h2>
<p>One document. Each finding says what it is, where it is, why it matters in
money or customers, and what fixing it costs. Findings are ordered by what I
would do first.</p>
<p>The fixes are priced individually and quoted separately. Take all of them,
take one, or take the report to another builder &mdash; it is yours and it
names no names but yours.</p>

<h2>Straight answers</h2>
<table class="facts">
<tr><th>Do you need my login?</th><td>No. Nothing in the report requires access
to your site.</td></tr>
<tr><th>What if nothing is wrong?</th><td>Then the report says so and you have
paid $50 to find out, which is cheaper than guessing.</td></tr>
<tr><th>Is this a sales pitch?</th><td>It ends in prices, so partly. The
measurements are the measurements either way, and you can hand them to
anyone.</td></tr>
<tr><th>More than one site?</th><td>Each address is its own audit. Ask me about
several and I will quote the set.</td></tr>
<tr><th>What if I want it fixed?</th><td>Every fix is priced in the report. A
full rebuild is $100 and $75 a month, which is the
<a href="/intake/">website setup</a>. Order the build within 30 days of your
report and the $50 you paid for the audit comes off it.</td></tr>
</table>
</div>
"""

# -- the shop: every paid thing, in one place ------------------
# Everything F-Keys sells, on one page, so no product site has to
# carry a price. OpticQuiz stays free and points here. Each row is
# what you get, what it costs, how long it takes, and the button.
# The $99 and $299 color audits were retired 2026-10-06: the check is now
# $25 and sized to what one person can deliver in three days, and the
# product audit is quoted by email, never sold blind.
PAY_CHECK = "https://buy.stripe.com/00w6oH2lQ3cr9zN4xh4Ni0b"
CONSULT_MAIL = "hello@f-keys.com"

SHOP_DOC = """
<div class="setup">
  <div class="setup-banner">
    <div class="mark">F<span>-</span>Keys</div>
    <div class="tag">Shop<br>everything for sale</div>
    <div class="foot">F-Keys Creative LLC &middot; Punta Gorda, Florida</div>
  </div>
  <div class="setup-body">
    <h1>Everything F-Keys sells</h1>
    <p>One studio, one person. Websites for local business, color
    accessibility checks, a reference checker, warehouse training, and
    help with software and games. Every price is here. Card checkout is by Stripe and
    every purchase comes with a receipt and an invoice.</p>
  </div>
</div>

<div class="doc">
<h2>Websites</h2>
<table class="facts">
<tr><th>Website audit<br>$50</th><td>Send me your address. Inside three
business days you get a written report: the small changes that would make
the site work harder, what each one costs you now, and what fixing it costs.
No login needed. Order a build within 30 days and the $50 comes off it.
<div class="btnrow"><a class="btn default" href="%%PAY_AUDIT%%">Buy the audit &mdash; $50</a>
<a class="btn" href="/audit/">What gets measured</a></div></td></tr>
<tr><th>Website, built and run<br>$100 + $75/month</th><td>I build it, host it,
renew the domain (up to $25 a year) and keep it running. The monthly includes
three small edits and one call of up to twenty-five minutes. Starts with a
fifteen-minute form.
<div class="btnrow"><a class="btn default" href="/intake/">Start the setup</a></div></td></tr>
<tr><th>One page, built and run<br>$40 + $20/month</th><td>Your business on the
web: name, what you do, where, hours, phone, email and a contact button, with up
to five photos. Hosting and the domain included; no edits included. A small edit
is $15 and a call is $40, only when you ask. Move up to the full website any time
and the $40 counts toward it. Same fifteen-minute form; pick "One page" at the top.
<div class="btnrow"><a class="btn default" href="/intake/">Start the setup</a></div></td></tr>
</table>

<h2>Color accessibility</h2>
<p>From <a href="https://opticquiz.com">OpticQuiz</a>, the free color-vision
toolkit F-Keys makes. The tools stay free: the
<a href="https://opticquiz.com/checker/">palette checker</a> runs the same math
in your browser right now. The paid check is the written version, read by a
person. It checks the colors in your product; it does not test anyone's eyes.</p>
<table class="facts">
<tr><th>Palette check<br>$25</th><td>Up to eight colors. Each one shown as
people with protanopia, deuteranopia and tritanopia see it, the pairs that
become hard to tell apart, and WCAG contrast for up to four text and background
pairs. A PDF by email within three business days.
<div class="btnrow"><a class="btn default" href="%%PAY_CHECK%%">Buy the palette check &mdash; $25</a></div></td></tr>
<tr><th>Product audit<br>by quote</th><td>A whole product or site, screen by
screen. Scope depends on what you have, so it starts with an email: send the
address or the screens and I reply with what I would check and a price, before
anything is paid.
<div class="btnrow"><a class="btn" href="mailto:%%MAIL%%?subject=OpticQuiz%20product%20audit">Email me about it</a></div></td></tr>
</table>

<h2>Reference checking</h2>
<table class="facts">
<tr><th>Epistemend<br>$5 / $25</th><td>Paste a bibliography and find out which
references are real, which cannot be found, and which were retracted, with a
corrected bibliography back. $5. A full report on one researcher's publication
record, by ORCID, is $25.
<div class="btnrow"><a class="btn default" href="https://www.epistemend.org/order/">Order on Epistemend</a></div></td></tr>
</table>

<h2>Checks, by request</h2>
<p>New managed checks, open for early orders. Each is run for you and returned
as a report; while they are in early access the price is set per job, quoted
before anything is paid.</p>
<table class="facts">
<tr><th>Prompt Check</th><td>Your AI system prompts run against a live model:
which rules hold, which break, and a rewrite that holds.
<div class="btnrow"><a class="btn" href="/promptcheck/">What it checks</a></div></td></tr>
<tr><th>Security Check</th><td>Your website's security headers read against the
OWASP standard, reported in plain English, and fixed.
<div class="btnrow"><a class="btn" href="/securitycheck/">What it checks</a></div></td></tr>
</table>

<h2>Warehouse training</h2>
<table class="facts">
<tr><th>LOCK IN<br>from $29</th><td>A trailer-loading simulator for career and
technical programs and for employers, with an instructor dashboard. Founding site
license $1,450 a year (first ten institutions), site license $1,950, employer
bay $490, or $29 a student per semester. Twelve months, no auto-renewal.
<div class="btnrow"><a class="btn default" href="https://www.trailer-load.com/programs/">See the plans</a></div></td></tr>
</table>

<h2>Studio work, by email</h2>
<p>Not priced here, because every job is different. Email me what you have and
where it stands. I reply with whether I am the right fit, and if I am, a price
before any work starts.</p>
<table class="facts">
<tr><th>Help finishing<br>your product</th><td>A site, an app or a tool that
stalled short of done. Websites, browser apps, Cloudflare Workers, Python and
npm packages, browser extensions.
<div class="btnrow"><a class="btn" href="mailto:%%MAIL%%?subject=Help%20finishing%20a%20product">Email me about it</a></div></td></tr>
<tr><th>Game development<br>consultation</th><td>Fortnite islands in UEFN,
Discord activities and browser games. I have shipped all three.
<div class="btnrow"><a class="btn" href="mailto:%%MAIL%%?subject=Game%20development">Email me about it</a></div></td></tr>
<tr><th>Something else</th><td>If it is software, a website, or a game and you
are not sure it fits, ask.
<div class="btnrow"><a class="btn" href="mailto:%%MAIL%%?subject=Question%20for%20F-Keys">Email me</a></div></td></tr>
</table>

<h2>Straight answers</h2>
<table class="facts">
<tr><th>Who am I paying?</th><td>F-Keys Creative LLC, a Florida company. Stripe
handles the card; F-Keys never sees the number.</td></tr>
<tr><th>Refunds?</th><td>The palette check: a full refund if the report is not delivered.
Epistemend: the terms on its order page.
LOCK IN: a 30-day refund on unused licenses. Websites: the terms in the
<a href="/intake/form/">service agreement</a> you sign before anything starts.</td></tr>
<tr><th>Is OpticQuiz free?</th><td>Yes, and it stays free. Nothing on it is
paywalled.</td></tr>
</table>
</div>
"""

# -- the intake offer, as a Setup wizard -----------------------
# The page used to be a hand-written file with its own dark palette,
# which made the one page a paying customer sees the only page that
# did not look like this site. It is generated now, so it cannot
# drift again, and the form it leads to is a ten-step wizard with
# Back and Next -- so the page says so.
INTAKE_DOC = """
<div class="setup">
  <div class="setup-banner">
    <div class="mark">F<span>-</span>Keys</div>
    <div class="tag">Website Setup<br>for local business</div>
    <div class="foot">Punta Gorda, Florida</div>
  </div>
  <div class="setup-body">
    <h1>Welcome to the website setup</h1>
    <p>I'm Vince. I build websites in Punta Gorda. If your business
    hasn't got one, or has one you would rather nobody saw, this is
    the whole offer. No packages to compare and no sales call.</p>
    <div class="setup-price">
      <div><b>$100</b><s>once, to build it</s></div>
      <div><b>$75</b><s>a month, to run it</s></div>
    </div>
    <p>Only need one page? <b>$40</b> to build it and <b>$20</b> a month,
    with edits at $15 when you want them. Pick it at the top of the form.</p>
    <p>The form takes about fifteen minutes and asks everything I need,
    so I am not calling you six times. Then I send you a written quote
    with the same numbers on it. Nothing is charged and nothing is built
    until you say yes to that quote.</p>
  </div>
  <div class="setup-foot">
    <span class="grow">Step 1 of 4 &mdash; read this, then fill in the form</span>
    <a class="btn" href="/">Cancel</a>
    <a class="btn default" href="/intake/form/">Next &gt;</a>
  </div>
  <div class="setup-foot" style="border-top:none;padding-top:0;">
    <span class="grow">Already know you want it? The build is payable here.</span>
    <a class="btn" href="%%PAY_BUILD%%">Pay the $100 build</a>
    <a class="btn" href="%%PAY_HOST%%">Start the $75/mo</a>
  </div>
</div>

<div class="doc">
<h2>What the $100 builds</h2>
<table class="facts">
<tr><th>Pages</th><td>Up to seven. Home, Services, About, Gallery and Contact
are five typical ones.</td></tr>
<tr><th>Photos</th><td>Up to forty of yours, resized, compressed and placed.</td></tr>
<tr><th>Changes</th><td>Two rounds on the draft, then you approve it before it
goes live.</td></tr>
<tr><th>Phones</th><td>Works on one, which is where your customers are.</td></tr>
<tr><th>Search</th><td>Built so search engines can read it.</td></tr>
</table>

<h2>What the $75 a month covers</h2>
<table class="facts">
<tr><th>Hosting</th><td>The site stays up, and outages get fixed as fast as
I can.</td></tr>
<tr><th>Domain</th><td>Renewed and managed. I pay the renewal up to $25 a year.</td></tr>
<tr><th>Edits</th><td>Up to three small ones a month &mdash; a color, a
background, a logo you send me, or new photos into a gallery you already have.</td></tr>
<tr><th>A call</th><td>One, up to twenty-five minutes, by Zoom or phone.</td></tr>
<tr><th>Security</th><td>I watch for downtime and keep the site's software
current.</td></tr>
<tr><th>Term</th><td>Month to month. Cancel by email any time, no fee.</td></tr>
</table>
<p>Need a fourth edit, another call, or something bigger? I send you the price
first and you decide.</p>

<h2>Add-ons</h2>
<p>There are forty-seven extras on the form &mdash; a store, online booking, a
blog, another language. Twenty are already in the $100 and cost nothing, though
the ones that are their own page count toward your seven. The rest are $15 or
$50 one-time, and three that are ongoing work are $50 a month. Every price is
printed on the menu. Nothing is &ldquo;call for pricing&rdquo;.</p>

<h2>Straight answers</h2>
<table class="facts">
<tr><th>Do I own it?</th><td>Yes, once the build is paid for. The files are
yours and you take them with you.</td></tr>
<tr><th>What if I don't like it?</th><td>Before it goes live, your money comes
back. All of it, for any reason, including changing your mind.</td></tr>
<tr><th>If I cancel?</th><td>Email me. It stops at the end of the month you have
paid for. No notice period, no fee. You keep the files and the domain.</td></tr>
<tr><th>Why only $100?</th><td>The monthly is the business, and $100 is a price
you can say yes to without a meeting.</td></tr>
<tr><th>Payments on my site?</th><td>Usually &mdash; it is one of the add-ons.
Some trades the processors will not handle, and I will say so rather than find
out later.</td></tr>
<tr><th>Is there a contract?</th><td>Yes, on the last page of the form where you
can read it first. Submitting the form does not order anything and does not
charge you.</td></tr>
</table>

<div class="btnrow">
  <a class="btn default" href="/intake/form/">Start the form</a>
  <a class="btn" href="mailto:vincegonzalez@me.com">Email me instead</a>
</div>
</div>
"""

HOME_DOC = """
<div class="heroband">
<p class="eyebrow">F-Keys Creative LLC &middot; Punta Gorda, Florida</p>
<h1 class="big"><span>Software.</span><span class="g">Hardware.</span><span class="v">Everything in between.</span></h1>
<p class="lede">Built, shipped and kept running by Vincent Gonzalez: websites for
local businesses, desktop and web applications, appliances made from spare
hardware, games, and the measurement tools that check all of it. Each line of
the record below links to where it can be checked.</p>
<div class="ctas">
  <a class="btn default" href="/intake/">Start a website</a>
  <a class="btn" href="/about.html">Read the record</a>
  <a class="btn" href="/work.html">Open the work</a>
</div>
</div>

<section aria-labelledby="h-built">
<div class="sh"><h2 id="h-built">What has been built</h2><span class="k">Index</span></div>
<div class="grid3">
  <a class="tile" href="/tools.html"><span class="tk">Software</span>
    <h3>Applications and packages</h3>
    <p>Key-J turns every keystroke into a note in any application. Pixel Staff
    composes 8-bit music. QV runs live ballots for a room. The Python and npm
    packages behind them install from the public registries.</p>
    <span class="go">Software &rarr;</span></a>
  <a class="tile" href="/hardware.html"><span class="tk">Hardware</span>
    <h3>Devices that do one job</h3>
    <p>Stream Sniper turns a spare mini PC into a screen that shows a channel the
    moment it goes live. RemapWrap turns a phone into a macro pad. Moonbeam and
    PlumHUD watch a fleet of miners.</p>
    <span class="go">Hardware &rarr;</span></a>
  <a class="tile" href="/work.html"><span class="tk">Everything in between</span>
    <h3>Sites, games, training, research</h3>
    <p>Standalone websites, Fortnite islands and Discord games, a warehouse
    training simulator licensed to institutions, and the tools that measure what
    formal mathematics rests on.</p>
    <span class="go">All of the work &rarr;</span></a>
</div>
</section>

<section aria-labelledby="h-record">
<div class="sh"><h2 id="h-record">Merged, published, filed</h2><a class="k" href="/about.html">The full record &rarr;</a></div>
<ul class="ledger">
  <li><span class="when">2026-11-04</span><span class="what"><b>Caddy.</b> Two
    accessibility fixes merged into the Caddy web server's website: alt text for
    the home-page images and a language attribute on the page.
    <span><a href="https://github.com/caddyserver/website/pull/589" rel="noopener">#589</a> &middot;
    <a href="https://github.com/caddyserver/website/pull/590" rel="noopener">#590</a></span></span></li>
  <li><span class="when">2026-11-02</span><span class="what"><b>curl.</b> Alt text for
    three images on curl's home page, merged.
    <span><a href="https://github.com/curl/curl-www/pull/669" rel="noopener">curl/curl-www #669</a></span></span></li>
  <li><span class="when">2026-10-24</span><span class="what"><b>Metamath.</b> A memory-layout
    fix merged into metamath-exe, the reference Metamath proof verifier.
    <span><a href="https://github.com/metamath/metamath-exe/pull/203" rel="noopener">metamath/metamath-exe #203</a></span></span></li>
  <li><span class="when">2026-10-13</span><span class="what"><b>Federal registration.</b>
    F-Keys Creative LLC registered in SAM.gov: UEI VX5TBUJSHAS5, CAGE 25Y16.
    <span><a href="https://sam.gov/search/?index=ei&amp;keywords=VX5TBUJSHAS5" rel="noopener">Look it up on SAM.gov</a></span></span></li>
  <li><span class="when">Aug&ndash;Sep 2026</span><span class="what"><b>set.mm.</b> Proofs
    merged into set.mm, the main Metamath library, that remove avoidable uses of
    the axiom of choice.
    <span><a href="https://github.com/metamath/set.mm/pulls?q=is%3Apr+author%3Avince-gonzalez+is%3Amerged" rel="noopener">The merged pull requests</a></span></span></li>
  <li><span class="when">2026-08-18</span><span class="what"><b>F-Keys Creative LLC</b>
    filed with the Florida Division of Corporations, document L26000436157.
    <span><a href="https://search.sunbiz.org/Inquiry/CorporationSearch/ByName" rel="noopener">Look it up on Sunbiz</a></span></span></li>
  <li><span class="when">OEIS</span><span class="what"><b>A398262.</b> A published
    integer sequence: the number of closed walks on the 4-cube that return to
    their start only on the last step.
    <span><a href="https://oeis.org/A398262" rel="noopener">oeis.org/A398262</a></span></span></li>
</ul>
</section>

<section aria-labelledby="h-buy">
<div class="sh"><h2 id="h-buy">What you can buy</h2><a class="k" href="/shop/">The shop &rarr;</a></div>
<div class="grid3">
  <a class="tile" href="/intake/"><span class="tk">Websites</span>
    <h3>$100, then $75 a month</h3>
    <p>A full site, built and then kept running. One page instead is $40, then
    $20 a month. A written quote first, and nothing is charged until you say yes.</p>
    <span class="go">Start one &rarr;</span></a>
  <a class="tile" href="/audit/"><span class="tk">Website audit</span>
    <h3>$50, in three business days</h3>
    <p>A written report on what is broken on your site, what it costs you, and
    what to fix first. No login and no access to your hosting.</p>
    <span class="go">Order an audit &rarr;</span></a>
  <a class="tile" href="https://authorecon.f-keys.com" rel="noopener"><span class="tk">Publication record</span>
    <h3>$1.99 and $9.99</h3>
    <p>Authorecon checks an ORCID record against every place the work actually
    lives. The first pass runs free in your own browser.</p>
    <span class="go">Run it &rarr;</span></a>
</div>
</section>

<section aria-labelledby="h-who">
<div class="sh"><h2 id="h-who">Who you are dealing with</h2><a class="k" href="/contact.html">Contact &rarr;</a></div>
<div class="idcard">
<table class="facts">
<tr><th>Business</th><td>F-Keys Creative LLC, a Florida limited liability company,
    document L26000436157. Registered in SAM.gov, UEI VX5TBUJSHAS5.</td></tr>
<tr><th>Principal</th><td>Vincent Gonzalez. B.A. in Philosophy (Pre-Law), Ohio University.
    <a href="https://orcid.org/0009-0005-3640-014X" rel="noopener">ORCID 0009-0005-3640-014X</a>
    &middot; <a href="/cv/">CV</a></td></tr>
<tr><th>Based in</th><td>Punta Gorda, Florida, United States</td></tr>
<tr><th>Source code</th><td><a href="https://github.com/vince-gonzalez" rel="noopener">github.com/vince-gonzalez</a></td></tr>
<tr><th>Email</th><td><!--email_off--><a href="mailto:hello@f-keys.com">hello@f-keys.com</a><!--/email_off--></td></tr>
</table>
</div>
</section>
"""

WORK_DOC = """
<div class="doc" style="padding-bottom:6px">
<h1>Work</h1>
<p class="sub">Everything F-Keys Creative has built and still runs.</p>
<p>The work is filed in %%SHELVES%% sections, sorted by what it is. Each item
has its own page, and that page carries its license, its terms and its
price.</p>
</div>
"""


# -- contact --------------------------------------------------
# One of the three pages an agent checks before it will describe a
# business as real. The filing details are here rather than in prose so
# that a reader and a parser get the identical facts.
CONTACT_DOC = """
<div class="doc"><h1>Contact</h1>
<p class="sub">Orders, quotes and questions go to one inbox.</p>
<table class="facts">
<tr><th>Email</th><td><a href="mailto:hello@f-keys.com">hello@f-keys.com</a></td></tr>
<tr><th>Entity</th><td>F-Keys Creative LLC, a Florida limited liability company</td></tr>
<tr><th>Document number</th><td>L26000436157, filed 18 August 2026, status active</td></tr>
<tr><th>Based in</th><td>Punta Gorda, Florida, United States</td></tr>
<tr><th>Registered agent</th><td>Vincent Gonzalez. Address on file with the
<a href="https://search.sunbiz.org/Inquiry/CorporationSearch/ByName" rel="noopener">Florida
Division of Corporations</a> under the document number above.</td></tr>
<tr><th>ORCID</th><td><a href="https://orcid.org/0009-0005-3640-014X" rel="noopener">0009-0005-3640-014X</a></td></tr>
<tr><th>Source code</th><td><a href="https://github.com/vince-gonzalez" rel="noopener">github.com/vince-gonzalez</a></td></tr>
</table>

<h2>Bug reports</h2>
<p>Product, operating system, and what happened instead. Requirements are on
each product page.</p>

<h2>Licensing</h2>
<p>Every product's terms are on its own page. Each public repository is released
under the license named in that repository. Trailer Load is licensed to
institutions for training use. For commercial use of anything not covered,
ask.</p>

<h2>Corrections</h2>
<p>Errors on this site are logged with a date in the
<a href="/log/">working log</a>.</p>
<div class="btnrow">
  <a class="btn default" href="mailto:hello@f-keys.com">Email</a>
  <a class="btn" href="/about.html">About</a>
  <a class="btn" href="/privacy.html">Privacy</a>
</div>
</div>
"""

# -- privacy --------------------------------------------------
# Every claim on this page is a property of the source rather than a
# promise: the AdSense tag was removed from Docs.html so that "no
# advertising" is true, and tools/test_site.py fails the build if an ad
# tag, a tracker or a cookie write reappears anywhere in the tree.
PRIVACY_DOC = """
<div class="doc"><h1>Privacy</h1>
<p class="sub">Every page here takes nothing, except one that has to. This
describes both.</p>

<h2>The short version</h2>
<table class="facts">
<tr><th>Advertising</th><td>None. No ad network, no ad tags, no affiliate tracking.</td></tr>
<tr><th>Analytics</th><td>None. No Google Analytics, no tag manager, no pixel, and
no first-party analytics script of any kind.</td></tr>
<tr><th>Cookies</th><td>None. This site sets no cookies, so there is no consent
banner to dismiss.</td></tr>
<tr><th>Accounts</th><td>None. Nothing on f-keys.com asks you to sign up or sign in.</td></tr>
<tr><th>Third-party code</th><td>None. No page on this site loads anything from
another company's server &mdash; not a script, not a stylesheet, not a font.</td></tr>
<tr><th>Forms</th><td>One. The <a href="/intake/form/">website intake form</a>
collects what you type into it, because it cannot do its job otherwise. Every
other page on this site collects nothing. <a href="#intake">What that one does
with it</a>.</td></tr>
</table>
<p>These are checkable rather than promised. The site is a folder of static files
in a public repository, and a test in that repository fails the build if an ad
tag, a tracking script or a cookie write appears anywhere in it.</p>

<h2>What the servers see anyway</h2>
<p>The pages are served by GitHub Pages through Cloudflare. Both keep ordinary
web-server logs, which means your IP address, the page you asked for, your
browser's user-agent string and the time are recorded by those companies as a
side effect of the request being delivered at all. F-Keys does not receive those
logs and does not know who visited.</p>
<p>It does read one thing: Cloudflare's aggregate counts for its own zones
&mdash; page views, unique visitors, and threats blocked, per site, per day.
That is where the numbers on the <a href="/status/">status page</a> come from.
It is a daily total and nothing else. It is not tied to a person, it cannot be,
and no script on this page produces it &mdash; the count is made by Cloudflare
while delivering the request, and read afterwards through their API.</p>
<p>Their handling is
governed by
<a href="https://docs.github.com/site-policy/privacy-policies/github-privacy-statement" rel="noopener">GitHub's privacy statement</a>
and
<a href="https://www.cloudflare.com/privacypolicy/" rel="noopener">Cloudflare's privacy policy</a>.</p>

<h2>The fonts are ours too</h2>
<p>The <a href="/Docs.html">Docs</a> page used to load two typefaces from Google
Fonts. A font request looks harmless and is not: it reports the IP address of
everyone who opens the page, on every visit, to a company whose business is
knowing things about people. Both faces are under the SIL Open Font License,
which permits hosting them, so they are served from this domain and that request
no longer leaves. Nothing else on this site loads from a third party either.</p>

<h2>The products are not this site</h2>
<p>Several products store their settings in your own browser or on your own
machine, where they never leave it and are not visible here. Where a product does
more than that it carries its own privacy document, and the strongest claims are
tested rather than asserted &mdash; <a href="/keyj/privacy/">Key-J</a> installs a
system-wide keyboard hook, so its page describes exactly what that hook can see,
and a test in the repository asserts that the function a keypress calls cannot
retain a key. Products hosted elsewhere, and the separate
<a href="/properties.html">properties</a>, are governed by their own policies
rather than this one.</p>

<h2 id="intake">The one form that does collect</h2>
<p><a href="/intake/form/">f-keys.com/intake/form/</a> is a quote request for
website work. Filling it in is the only way to hand this site personal
information, and it is optional in the ordinary sense: nobody reaches it by
accident, and leaving the page loses everything typed.</p>

<p><strong>What it takes.</strong> Your business name, your name, your email
address, your phone number, your business address and hours, what you sell and
what you charge for it, your domain, and whatever else you choose to type into
the notes. If you attach a logo or photographs, it takes those too. It also
records the date and time, the country the request came from, and a
<strong>salted hash</strong> of the IP address &mdash; a fingerprint of the
address rather than the address, kept because a form that is also a signature
has to be able to say where it was signed.</p>

<p><strong>Where it goes.</strong> Straight to a Cloudflare Worker on
orders.f-keys.com, into a Cloudflare D1 database, with any files into a private
Cloudflare R2 bucket. The bucket is not public and nothing in it is readable by
a URL anyone could guess. A notification email is then sent through
<a href="https://resend.com/legal/privacy-policy">Resend</a>, which carries your
answers so that the enquiry lands in an inbox. Resend and Cloudflare are the
only two companies that see it. It is not sold, it is not shared with anyone
else, and it is not used to advertise anything to you.</p>

<p><strong>How long it stays.</strong> Until you ask for it to go. There is no
automatic deletion, because a quote request is the record of what was agreed and
throwing it away on a timer would serve nobody. Ask and it is deleted, both the
row and any files, and that is the whole procedure.</p>

<p><strong>What it does not do.</strong> It sets no cookie. It writes nothing to
your browser's storage. It creates no account, builds no profile, and adds you to
no mailing list &mdash; there is no mailing list. Submitting it does not sign you
up for anything.</p>

<h2>Your rights, and how little there is to exercise them on</h2>
<p>Rights of access, correction, deletion and portability under the GDPR, the
CCPA and similar laws attach to personal data held by the operator. Browsing
these pages hands over nothing for those rights to attach to: no mailing list is
gathered here and no profile of you is built. If you have sent the intake form,
the answers you sent are yours &mdash; ask and you get a copy, a correction, or
deletion, and asking is enough. There is no form to fill in and no identity to
prove beyond replying from the address you used. If you send an email it exists
in a mailbox until you ask for it to be deleted. This site is not directed at
children, and the intake form is a business-to-business document.</p>
<p>Questions, or a challenge to any claim above, go to
<a href="mailto:hello@f-keys.com">hello@f-keys.com</a>. If a claim here
ever stops being true, the page changes first and the change is dated in the
<a href="/log/">working log</a>.</p>
<div class="btnrow">
  <a class="btn default" href="/contact.html">Contact</a>
  <a class="btn" href="/about.html">About</a>
</div>
</div>
"""

# -- the 404 --------------------------------------------------
# A missing path already returned a real 404; what it did not return was
# anything to do next. An agent that follows a stale link gets the same
# recovery list a person would: where the map is, and where the machine-
# readable summary of the whole site lives.
NOT_FOUND_DOC = """
<div class="doc"><h1>404 &mdash; that page is not here</h1>
<p class="sub">The address is wrong, or the page moved and something still points
at where it used to be.</p>
<h2>Where to look next</h2>
<ul>
<li><b><a href="/">f-keys.com</a></b>. Every product in one table.</li>
<li><b><a href="/sitemap.xml">/sitemap.xml</a></b>. Every URL on this
site, for crawlers and agents.</li>
<li><b><a href="/llms.txt">/llms.txt</a></b>. The whole catalog as plain
text, including what each product is for and when to reach for it.</li>
<li><b><a href="/Docs.html">/Docs.html</a></b>. Setup, configuration and
troubleshooting.</li>
<li><b><a href="/contact.html">/contact.html</a></b>. A person, if the
link that sent you here was ours.</li>
</ul>
<h2>By shelf</h2>
<ul>
<li><a href="/apps.html">/apps.html</a>. Things you run</li>
<li><a href="/games.html">/games.html</a>. Games and simulators</li>
<li><a href="/tools.html">/tools.html</a>. Single-purpose programs</li>
<li><a href="/hardware.html">/hardware.html</a>. Appliances</li>
<li><a href="/research.html">/research.html</a>. Papers and proof tooling</li>
<li><a href="/properties.html">/properties.html</a>. The standalone sites</li>
</ul>
<div class="btnrow">
  <a class="btn default" href="/">Back to the catalog</a>
  <a class="btn" href="/llms.txt">llms.txt</a>
  <a class="btn" href="/sitemap.xml">sitemap.xml</a>
</div>
</div>
"""

# -- developer resources --------------------------------------
# An audit asked for a developer portal with API keys and a sandbox.
# There is no API to key, and inventing one would be a lie an agent
# could not detect until it tried a call. What there IS is a real
# developer surface - four packages, an Action, and 35 published JSON
# datasets - which was scattered across ten pages and named nowhere.
# This is that surface in one place, under the name someone would
# search for.
DEVELOPERS_DOC = """
<div class="doc"><h1>F-Keys developer resources</h1>
<p class="sub">The public documents, their schemas and where the source lives.</p>

<h2>Start here</h2>
<table class="facts">
<tr><th>OpenAPI</th><td><a href="/openapi.json">/openapi.json</a>. Every
published document, each with a typed schema naming its columns</td></tr>
<tr><th>For agents</th><td><a href="/llms.txt">/llms.txt</a>. The whole
catalog as plain text, including when to reach for each thing</td></tr>
<tr><th>Site map</th><td><a href="/sitemap.xml">/sitemap.xml</a></td></tr>
<tr><th>Product docs</th><td><a href="/Docs.html">/Docs.html</a>. Setup,
configuration and troubleshooting</td></tr>
<tr><th>Source</th><td><a href="https://github.com/vince-gonzalez" rel="noopener">github.com/vince-gonzalez</a></td></tr>
<tr><th>Questions</th><td><a href="mailto:hello@f-keys.com">hello@f-keys.com</a></td></tr>
</table>

<h2>Authentication</h2>
<p>The documents on this page are static files. Every request below works
with no credentials and no headers:</p>
<pre>curl https://f-keys.com/gonzalgo/kernel-index/kernel-index.json</pre>
<p>The paid services (house checks, reference checks, publication records) are
ordered from their own pages and are not part of this surface.</p>

<h2>Rate limits</h2>
<p><b>None.</b> No quota, no <code>429</code>, and deliberately no
<code>RateLimit</code> headers &mdash; publishing a limit nobody enforces would
tell you to throttle against a number that does not exist.</p>
<p>The CDN already sends <code>ETag</code> and <code>Last-Modified</code>, so
use them and a repeat fetch costs you a <code>304</code> and no body:</p>
<pre>curl -H "If-None-Match: &quot;&lt;etag&gt;&quot;" \\
     https://f-keys.com/status/latest.json</pre>

<h2>Versioning and deprecation</h2>
<p><b>The URLs are permanent; the data carries the version.</b></p>
<p>Every document is served twice, byte for byte: at its bare path, and
under <code>/v1</code>. Integrate against whichever suits you.</p>
<pre># the same bytes, and the second carries a version stamp
curl https://f-keys.com/gonzalgo/kernel-index/kernel-index.json
curl -i https://f-keys.com/v1/gonzalgo/kernel-index/kernel-index.json | grep -i x-api-version</pre>
<table class="facts">
<tr><th>Under /v1</th><td>What is served there keeps the shape it has today.
A breaking change appears as <code>/v2</code> while <code>/v1</code> keeps
serving the old shape. Responses carry <code>X-API-Version: v1</code>, and a
version that does not exist answers <code>404</code> with the code
<code>unknown_version</code> rather than looking like a typo.</td></tr>
<tr><th>Pin to content</th><td>Every document carries a <code>version</code>
(the measurement date) and a <code>sha256</code>. Re-measuring republishes the
same URL with both changed, so comparing either tells you whether anything moved
under you.</td></tr>
<tr><th>Pin to a release</th><td>Each table carries a <code>seriesDoi</code>
resolving to an immutable Zenodo deposit. Cite that, not this page.</td></tr>
<tr><th>Breaking changes</th><td>Fields are added, never removed or retyped. A
field that has to go is announced in the <a href="/log/">working log</a> and
kept for at least <b>180 days</b> after that entry.</td></tr>
<tr><th>Deprecation signal</th><td>A path scheduled for removal is served with
the <code>Deprecation</code> and <code>Sunset</code> headers of RFC 8594 and RFC
9745, and listed under <code>x-versioning.deprecated</code> in
<a href="/openapi.json">openapi.json</a>. That list is currently empty.</td></tr>
</table>

<h2>The command line</h2>
<p>Four of them, below. Each is a real CLI rather than a library with a script
attached, and does its whole job from a terminal, which is the point: an agent
can drive them without an integration.</p>
<pre><b>pip install gonzalgo</b>
gonzalgo trust <i>path</i>              every theorem reaching a sorry
gonzalgo why <i>decl</i> <i>axiom</i>          shortest labelled path to an axiom
gonzalgo trust <i>path</i> --fail-on-trust  exit non-zero in CI</pre>
<pre><b>pip install keyj</b>
keyj tab solo.txt -o song.txt    tablature in, note names out
keyj render song.txt out.wav     the sequence, at a tempo
keyj show song.txt               what is in a sequence</pre>
<pre><b>pip install moonbeam-miner</b>
moonbeam scan                    find the NerdMiners on this network
moonbeam watch                   their vitals, live</pre>
<pre><b>pip install plumhud</b>
plumhud                          the overlay HUD
plumhud --history                what the fleet has been doing</pre>
<p>In a pipeline, the
<a href="https://github.com/marketplace/actions/gonzalgo-trust-audit" rel="noopener">gonzalgo-trust-audit</a>
Action is three lines of workflow and fails the build when a proof rests on
something unfinished.</p>

<h2>Packages</h2>
<p>On PyPI. Every one installs from the public index, with no account
and no registration step.</p>
<table class="facts">
<tr><th>gonzalgo</th><td><code>pip install gonzalgo</code>. Axiom
provenance for Lean 4 and Metamath. Apache-2.0.</td></tr>
<tr><th>mmforge</th><td><code>pip install mmforge</code>. Find avoidable
axiom dependencies in Metamath, and build the proofs that remove
them.</td></tr>
<tr><th>loadbearing</th><td><code>pip install loadbearing</code>. What a
claim asserts, separated from what its derivation consumed.</td></tr>
<tr><th>axsent</th><td><code>pip install axsent</code>. What a formal
library assumes, read from Rocq, Agda and Isabelle source, with nothing
built.</td></tr>
<tr><th>certivl</th><td><code>pip install certivl</code>. Certified
interval arithmetic: an enclosure that turns a computed inequality into a
proof.</td></tr>
<tr><th>authorecon</th><td><code>pip install authorecon</code>. Reconcile published work against every place it lives, for any ORCID, from
public sources.</td></tr>
<tr><th>ishihara</th><td><code>pip install ishihara</code>. Pseudoisochromatic color-vision plates, reproducible from a seed.</td></tr>
<tr><th>opticquiz-cvd</th><td><code>pip install opticquiz-cvd</code>. The color-accessibility engine, the same math as the npm package.</td></tr>
<tr><th>legible</th><td><code>pip install legible</code>. Three build
gates: unreadable type, unreadable color, a retired name.</td></tr>
<tr><th>openapi-drift</th><td><code>pip install openapi-drift</code>. Has your API drifted from its spec, and can a machine still read it?</td></tr>
<tr><th>changewatch</th><td><code>pip install changewatch</code>. A
doorbell for your published work. Silent until somebody else acts.</td></tr>
<tr><th>keyj</th><td><code>pip install keyj</code>. Tablature to notes,
render, and play.</td></tr>
<tr><th>remapwrap</th><td><code>pip install remapwrap</code>. Build a
RemapWrap control surface from a folder of samples or a list of
shortcuts.</td></tr>
<tr><th>plumhud</th><td><code>pip install plumhud</code>. Miner fleet
monitor.</td></tr>
<tr><th>moonbeam-miner</th><td><code>pip install moonbeam-miner</code> &mdash;
NerdMiner discovery and vitals.</td></tr>
</table>
<p>On npm. Most of them are the OpticQuiz color engine published one
name per deficiency, so somebody searching for <code>protanopia</code> finds
it; these are the entry points.</p>
<table class="facts">
<tr><th>opticquiz-cvd</th><td><code>npm i opticquiz-cvd</code>. Color-vision simulation and daltonization.</td></tr>
<tr><th>opticquiz-cvd-mcp</th><td><code>npm i opticquiz-cvd-mcp</code>. The same engine as callable tools for an LLM.</td></tr>
<tr><th>opticquiz-eye</th><td><code>npm i opticquiz-eye</code>. A
one-line widget that lets a visitor re-color your site.</td></tr>
<tr><th>keyjockey</th><td><code>npm i keyjockey</code>. Tablature to
notes: eight tunings, capo offsets, MIDI and frequency. npm only.</td></tr>
<tr><th>&#64;f-keys/tip-widget</th><td><code>npm i &#64;f-keys/tip-widget</code>. The TipStreams widget.</td></tr>
</table>

<h2>Upstream, merged</h2>
<p>The measurements feed back into the library they measure. Eight pull requests
to <a href="https://github.com/metamath/set.mm" rel="noopener">metamath/set.mm</a>. The Metamath Proof Explorer's canonical database, reviewed and merged by
its own maintainers &mdash; each remove an avoidable axiom-of-choice dependency
that the tooling on this page located:</p>
<table class="facts">
<tr><th><a href="https://github.com/metamath/set.mm/pull/5442" rel="noopener">#5442</a></th><td>Remove the ax-ac dependency from <code>difelsiga</code>. Merged 2026-08-19</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5448" rel="noopener">#5448</a></th><td>Drop the ax-ac dependency from <code>omeiunle</code>. Merged 2026-08-21</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5447" rel="noopener">#5447</a></th><td>Avoid ax-ac in <code>sigaclci</code> directly &mdash; merged 2026-08-21</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5445" rel="noopener">#5445</a></th><td>Shorten <code>madefi</code> and drop its ax-ac dependency &mdash; merged 2026-08-21</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5443" rel="noopener">#5443</a></th><td>Add <code>fnrndomnum</code>, and prove <code>fnrndomg</code> from it &mdash; merged 2026-08-24</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5458" rel="noopener">#5458</a></th><td>Drop the ax-ac dependency from <code>fnct</code>, <code>dmct</code> and <code>ffsrn</code>. Merged 2026-08-26</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5446" rel="noopener">#5446</a></th><td>Drop the ax-ac dependency from <code>disjinfi</code>. Merged 2026-08-30</td></tr>
<tr><th><a href="https://github.com/metamath/set.mm/pull/5466" rel="noopener">#5466</a></th><td>Add <code>imadomnum</code>, and drop the ax-ac dependency from <code>fimact</code>. Merged 2026-09-01</td></tr>
</table>
<p>Two more set.mm pull requests are open in review, along with
<a href="https://github.com/metamath/metamath-exe/pull/203" rel="noopener">#203</a>
against metamath/metamath-exe &mdash; the C source of the Metamath program
itself, rather than the database, and two
<a href="https://github.com/microsoft/winget-pkgs/pulls?q=is%3Apr+author%3Avince-gonzalez" rel="noopener">winget-pkgs</a>
package submissions. Open means open &mdash; nothing here is claimed merged
until its maintainers say so.</p>

<h2>The published data</h2>
<p>Every published document is described in
<a href="/openapi.json">openapi.json</a> with a typed schema that names its
columns, so a function-calling agent knows a table has a
<code>library</code> string and a <code>theorems</code> integer before it
fetches half a megabyte to find out.</p>
<table class="facts">
<tr><th>Measurement tables</th><td>%%TABLES%% tables behind the papers &mdash; the
<a href="/gonzalgo/kernel-index/">Kernel Index</a>, the
<a href="/gonzalgo/dominator-table/">Dominator Table</a> and the rest. One
object each, carrying its <code>version</code>, <code>sha256</code>,
<code>license</code> and <code>seriesDoi</code> beside its <code>rows</code>.
CC BY 4.0.</td></tr>
<tr><th>Kernel Trust Profile</th><td>The
<a href="/gonzalgo/kernel-trust/kernel-trust-0.1.schema.json">0.1 schema</a> and
fourteen profiles conforming to it, one per library measured.</td></tr>
<tr><th>Status</th><td><a href="/status/latest.json">/status/latest.json</a>. The daily snapshot behind the <a href="/status/">status page</a>.
Repository traffic is owner-only and is not in it.</td></tr>
</table>
<pre># the whole surface, as an agent would discover it
curl https://f-keys.com/openapi.json | jq '.paths | keys'

# one table, and the columns it declares
curl -s https://f-keys.com/gonzalgo/kernel-index/kernel-index.json | jq '.rows[0]'

# check whether it moved since you last looked
curl -s https://f-keys.com/gonzalgo/kernel-index/kernel-index.json | jq -r '.version, .sha256'</pre>

<h2>The site itself is machine-readable</h2>
<p>Every page here serves <b>Markdown</b> to anything that asks. Send
<code>Accept: text/markdown</code> and you get the content without the window
around it, per <a href="https://acceptmarkdown.com" rel="noopener">acceptmarkdown.com</a>,
with <code>Vary: Accept</code> set so a cache cannot hand you the wrong one.</p>
<pre>curl -H "Accept: text/markdown" https://f-keys.com/keyj/</pre>
<p>A path that does not exist returns a real <b>404</b> in the format you asked
for. Anything under a data path &mdash; a <code>.json</code> URL,
<code>/api</code>, <code>/v1</code>. Errors as JSON even when the client
sends no <code>Accept</code> at all, because most of them do not:</p>
<pre>curl https://f-keys.com/gonzalgo/no-such-table.json

{
  "error": {
    "code": "not_found",
    "message": "No resource exists at /gonzalgo/no-such-table.json",
    "status": 404,
    "path": "/gonzalgo/no-such-table.json",
    "hints": [ "..." ]
  }
}</pre>
<p>The <code>code</code> is stable and machine-readable, the
<code>hints</code> name the three places a lost agent can recover from, and the
envelope is the one under <code>components.schemas.Error</code> in the
specification.</p>
<div class="btnrow">
  <a class="btn default" href="/openapi.json">openapi.json</a>
  <a class="btn" href="/llms.txt">llms.txt</a>
  <a class="btn" href="/Docs.html">Docs</a>
  <a class="btn" href="/contact.html">Contact</a>
</div>
</div>
"""

# (href, label, kind). KIND IS DECLARED, NOT GUESSED, and everything else
# follows from it: the tree icon, and which window the page opens in.
#
# The tree used to give all fifteen of these the same scroll glyph, which
# made the shell tell a lie it is specifically good at avoiding. Ten of
# them list many things - Status carries 125 rows, Docs 54, Find 52,
# Developers 41, Writing 28 - and five are a single piece of prose. A file
# manager that draws a folder and a document identically is just a menu
# with a border on it.
#
# Declared once here rather than inferred from the built markup, because
# whether a thing IS a folder is a fact about the thing. Inferring it by
# counting <tr> elements would make the icon change when somebody edits a
# table, which is the kind of cleverness that is wrong quietly. The gate
# below refuses a node that does not say which it is, so a new entry
# cannot be added without the question being answered.
FOLDER, DOCUMENT = "folder", "document"

EXTRA_NODES = [("/intake/", "Start a website", FOLDER),
               ("/audit/", "Site audit", FOLDER),
               ("/work.html", "Work", FOLDER),
               ("/status/", "Status", FOLDER),
               ("/about.html", "Record", DOCUMENT),
               ("/contact.html", "Contact", DOCUMENT)]

# A folder opens in Explorer and a document opens in WordPad. One lookup,
# so no page picks its own window and none of them can disagree.
NODE_APP = {FOLDER: "explorer", DOCUMENT: "wordpad"}
NODE_ICON = {FOLDER: "&#128193;", DOCUMENT: "&#128220;"}


# WHICH WINDOW A PAGE OPENS IN, for every page that declares one.
# This used to be read off EXTRA_NODES, so the two questions - "what is
# in the tree" and "is this page a folder or a document" - shared one
# table. Trimming the tree then took the answer away from three pages
# that are not in it, and the build died on privacy.html. They are
# different questions, so they are different tables now.
PAGE_KIND = {
    "/work.html": FOLDER, "/shop/": FOLDER, "/intake/": FOLDER,
    "/audit/": FOLDER, "/search/": FOLDER, "/cv/": FOLDER,
    "/writing/": FOLDER, "/Docs.html": FOLDER, "/developers.html": FOLDER,
    "/status/": FOLDER, "/papers/": FOLDER,
    "/about.html": DOCUMENT, "/stack/": DOCUMENT, "/log/": DOCUMENT,
    "/contact.html": DOCUMENT, "/privacy.html": DOCUMENT,
}


def node_kind(href):
    """The declared window kind for a path, or None if it declares none."""
    return PAGE_KIND.get(href)


assert all(len(n) == 3 and n[2] in (FOLDER, DOCUMENT) for n in EXTRA_NODES), (
    "every EXTRA_NODES entry must declare FOLDER or DOCUMENT")

# ── the identity the machines read ───────────────────────────
# An agent asked what F-Keys is and had to assemble the answer from eight
# pages. These are the same facts as the About page, in the one shape a
# parser will take without reading prose: schema.org JSON-LD, emitted by
# shell() so no page can carry a different version of them.
SITE = "https://f-keys.com"
OG_IMAGE = SITE + "/assets/og.png"

# The mark a product actually has, or the house card. productart writes
# <slug>-og.png from a mark; until a product has one, every link to it
# unfurls as the F-Keys card, which is correct but tells a reader
# nothing about which of twenty-six things they are looking at.
def product_og(slug):
    if slug:
        name = slug + "-og.png"
        if os.path.isfile(os.path.join(ROOT, "assets", "products", name)):
            return SITE + "/assets/products/" + name
    return OG_IMAGE


# ── the parts of an actual product page ──────────────────────
# A heading, a facts table and four paragraphs is a catalogue entry.
# It says what a thing is; it does not help anybody get it, and it was
# what every product here had. These render only for products that
# supply them, so a page becomes a product page rather than being
# rebuilt from scratch.
def product_hero(page, slug):
    lede = page.get("lede") or page["tagline"]
    ctas = page.get("cta") or []
    buttons = "".join(
        '<a class="btn{}" href="{}"{}>{}</a>'.format(
            " default" if i == 0 else "", esc(u),
            ' rel="noopener"' if u.startswith("http") else "", esc(t))
        for i, (t, u) in enumerate(ctas))
    meta = page.get("herometa") or ""
    return (
        '<div class="hero">'
        '<h1>{}</h1><p class="lede">{}</p>'
        '<div class="herocta">{}</div>'
        '{}</div>').format(
            esc(page["title"]), esc(lede), buttons,
            '<p class="meta">%s</p>' % meta if meta else "")


def product_steps(page):
    steps = page.get("steps") or []
    if not steps:
        return ""
    items = "".join('<li><b>{}</b><span>{}</span></li>'.format(esc(t), body)
                    for t, body in steps)
    return ('<h2>How it works</h2><ol class="steps">%s</ol>' % items)


def product_features(page):
    feats = page.get("features") or []
    if not feats:
        return ""
    cards = "".join('<div class="feat"><b>{}</b><span>{}</span></div>'
                    .format(esc(t), body) for t, body in feats)
    return ('<h2>%s</h2><div class="featgrid">%s</div>'
            % (esc(page.get("features_title") or "What you get"), cards))


def product_faq(page):
    faq = page.get("faq") or []
    if not faq:
        return ""
    rows = "".join('<dt>{}</dt><dd>{}</dd>'.format(esc(q), a) for q, a in faq)
    return '<h2>Questions</h2><dl class="faq">%s</dl>' % rows


def product_mark(slug):
    """The 256px mark, for the page itself. None when there is none."""
    if slug:
        name = slug + "-256.png"
        if os.path.isfile(os.path.join(ROOT, "assets", "products", name)):
            return "/assets/products/" + name
    return None


def _shot_dates():
    """When each screenshot was taken, from the capture manifest."""
    path = os.path.join(ROOT, "assets", "products", "shots.json")
    if not os.path.isfile(path):
        return {}
    try:
        with io.open(path, encoding="utf-8") as f:
            return dict((k, v.get("captured", ""))
                        for k, v in json.load(f).items())
    except (ValueError, AttributeError):
        return {}


SHOT_DATES = _shot_dates()


# Written 2026-10-15 by opening each PNG. A screenshot is the one thing on
# a product page whose entire content is the picture, so "Key-J running."
# told a blind reader only that a screenshot existed. Live counters are
# left out on purpose: they were true when the shot was taken, and alt
# text that carries a stale number stops being a description and becomes
# a claim.
SHOT_ALT = {
 "opticquiz":
  "Dark homepage headed SEE COLOR, CHECK COLOR, CORRECT COLOR, the third "
  "line running through a red-to-pink rainbow. Buttons for the color tools "
  "and a vision test, a row of color swatches beneath, and a top menu of "
  "color tools, vision tests, developers and research.",
 "keyj":
  "A dark three-column studio. Down the left each computer key is mapped to "
  "a note and its frequency, Q to C3 at 130.8 hertz and W to C sharp 3 at "
  "138.6. In the middle a piano keyboard with the triggering letter printed "
  "on every key, above an empty staff. Down the right, play styles from "
  "staccato to legato, sliders for attack, release, volume, reverb and "
  "pitch, and a waveform picker. Record, play and export sit along the top.",
 "trailer-load":
  "A cream homepage headed LOAD THE TRAILER, LOCK IT IN, over a line "
  "describing warehouse loading practice that plays like a game, free in "
  "the browser with no download. Three buttons: play free with no login, a "
  "daily challenge, and a page for schools and employers. A grid of live "
  "counters runs along the bottom.",
 "poticas":
  "A warm cream page headed Life is sweeter with Potica, the word sweeter "
  "set in italic script, above the line that your grandmother's recipe "
  "deserves to live forever. A drawing of a cut slice shows the dark spiral "
  "running through the roll. The menu offers learn, shop, community and "
  "about.",
 "qv":
  "A dark ballot list under the heading QV, QikVote, with the line: live "
  "ballots, one tap, one vote, live needle. A row of topic tags filters the "
  "questions. Each question sits in its own card with two answer buttons "
  "side by side and a bar beneath splitting blue against red to show the "
  "running count.",
 "pixelstaff":
  "A dark purple composer titled 8-BIT COMPOSER, NO TIME SIGNATURES, "
  "INFINITE CANVAS. A vertical piano keyboard runs down the left edge "
  "marked C6, C7 and C8, beside a grid canvas that is currently empty. The "
  "toolbar carries play, stop, rewind, draw and erase, a square-wave "
  "selector, tempo, note length and volume, and buttons to export a WAV or "
  "a ringtone.",
 "remapwrap":
  "A desktop app in Windows chrome. A banner across the top says to scan "
  "the QR code with a phone camera and that there is nothing to install. "
  "The left panel handles pairing, profiles and pages; the center is a "
  "canvas of colored tiles reading mute mic, be right back, live, clip "
  "that, Spotify, ad break, mic gain, master and screenshot, each labeled "
  "with the shortcut it sends; the right panel edits whichever key is "
  "selected.",
 "5best2buy":
  "A dark storefront. Under the 5best2buy wordmark and a shopping-bag mark "
  "sits the line: the five best of everything worth eating, from the "
  "independent makers who make it. A green panel offers recipes with the "
  "sourcing built in, and a reverse lookup that takes what is already in "
  "your fridge and says what to cook. A bar along the bottom links home, "
  "shelves, recipes, what to eat and who owns.",
 "modulign":
  "A near-black specification page headed A Dimensional Address Grammar for "
  "Observable Reality, the last two words in italic serif. Below the "
  "buttons for the specification and the documents, one address string is "
  "printed in full in monospace and color-coded, with a legend naming each "
  "segment: namespace, domain, realm, locus, node, scale, medium, observer "
  "and activity.",
 "tipstreams":
  "A dark page headed Get tipped directly, explaining that a wallet or "
  "payment link you already own becomes a branded QR code, a permanent tip "
  "page and an OBS overlay, and that the service never touches the money. "
  "Three numbered cards follow: the QR code as fastest, the tip page as "
  "recommended, and the overlay for on stream.",
 "fundoge":
  "A dark blue page headed The mini-golf game you build yourself, "
  "describing a free isometric mini-golf game that runs in the browser with "
  "nine hand-made holes, a level editor and links to share them. Beside the "
  "text, a green inset shows one hole being played from above, with par and "
  "hole number in the corner.",
}


def shot_alt(slug, title):
    """A description of the picture, or an honest fallback.

    The fallback says a screenshot exists and nothing more, which is what
    the old alt said for every product. It is reached only when a new
    product ships a shot before anyone has looked at it, and the a11y gate
    is what should catch that.
    """
    text = SHOT_ALT.get(slug)
    if text:
        return text
    return "Screenshot of %s. No description has been written for this one yet." % title


def product_shot(slug):
    """A picture of the product running, if one has been captured.

    A mark says a product has an identity; a screenshot says somebody
    can go and use it. Twenty-six pages of prose describing software is
    the format least able to prove the software exists, and prose is
    what a client has the least reason to believe.
    """
    if slug:
        name = slug + "-shot-800.png"
        if os.path.isfile(os.path.join(ROOT, "assets", "products", name)):
            return "/assets/products/" + name
    return None

LEGAL_NAME = "F-Keys Creative LLC"
FOUNDER = "Vincent Gonzalez"
EMAIL = "hello@f-keys.com"
ORCID = "https://orcid.org/0009-0005-3640-014X"
# The account that hosts this site's own source, and now every product's:
# the migration finished, so there is one owner and no second name to
# reconcile a link against.
GH_ORG = "https://github.com/vince-gonzalez"

# Filed with the Florida Division of Corporations 2026-08-18,
# document L26000436157. Kept here so the schema and the Contact page
# cannot drift from the filing or from each other.
#
# The street line is deliberately absent. The filing is public record and
# names it, but the registered address is a home, and a website with
# schema.org markup is a different amount of reach than a state database
# nobody reads. Locality, region and country are enough to say where the
# company answers from and enough for the schema to validate; anyone who
# needs the full address can get it from the Division of Corporations or
# by asking.
ADDRESS = {
    "addressLocality": "Punta Gorda",
    "addressRegion": "FL",
    "postalCode": "33955",
    "addressCountry": "US",
}


def jsonld(obj):
    """One script tag, stable key order, no trailing whitespace."""
    return '''<script type="application/ld+json">
{}
</script>'''.format(json.dumps(obj, indent=2, ensure_ascii=False))


def organization():
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": SITE + "/#organization",
        "name": "F-Keys Creative",
        "legalName": LEGAL_NAME,
        "alternateName": "F-Keys Creative LLC",
        "url": SITE,
        "logo": SITE + "/assets/fkeys-logo.png",
        "image": OG_IMAGE,
        "description": "Software, hardware, and everything in between, built "
                       "and kept running by Vincent Gonzalez in Punta Gorda, "
                       "Florida.",
        "email": EMAIL,
        "founder": {
            "@type": "Person",
            "name": FOUNDER,
            "identifier": ORCID,
            "sameAs": [ORCID, GH_ORG],
        },
        "foundingDate": "2026-08-18",
        "address": dict({"@type": "PostalAddress"}, **ADDRESS),
        "contactPoint": [{
            "@type": "ContactPoint",
            "contactType": "customer support",
            "email": EMAIL,
            "areaServed": "Worldwide",
            "availableLanguage": ["English"],
        }],
        "sameAs": [GH_ORG, ORCID],
    }


def esc(s):
    """Escape once, no matter how many entities the data already carries.

    The catalogue is prose, and prose written by hand has &mdash; in it.
    Escaping that produced &amp;mdash;, which a browser renders as the
    literal text "&mdash;" - so TAG's first line read "One player is IT
    &mdash; get in someone's face" on the live page, and 27 other pages
    had the same. Unescaping first makes this idempotent: an entity
    becomes its character, then the character is escaped correctly, and
    running it twice changes nothing.
    """
    return html.escape(html.unescape(str(s)), quote=True)


# ── the shell ────────────────────────────────────────────────

# The Key-J manual. Written because an FL Studio veteran needed a solid
# session of tinkering to find sequence mode, and a feature nobody can
# find is a feature nobody has.
KEYJ_MANUAL = """
<h2>Which Key-J are you holding</h2>
<p>There are two, and the difference decides what the app can do at all.</p>
<table class="facts">
<tr><th>In a browser</th><td>Notes play while the Key-J tab has focus. Nothing else.</td></tr>
<tr><th>The desktop app</th><td>Notes play while you type in any application, once
Global Capture is switched on.</td></tr>
</table>
<p>A browser cannot see keystrokes outside its own page, and it should not be able
to &mdash; a page that could read what you type into your bank would be a keylogger.
So the browser version is not a crippled desktop version, it is at its permanent
ceiling. The header tells you which one you have.</p>

<h2>Turning it on</h2>
<p><b>Browser:</b> click anywhere on the page and type. There is no switch, because
there is nothing to switch.</p>
<p><b>Desktop:</b> the titlebar carries a <b>Global Capture</b> toggle with a badge
beside it. The badge reads <b>Window only</b> until you flip it, then <b>Global</b>.
If it reads <b>Hook unavailable</b>, the native key hook did not load and only the
Key-J window will be heard &mdash; on Linux that usually means the app needs
permission to read input devices, on Windows that a security tool blocked it.</p>
<p>Closing the window does not quit the desktop app. It keeps running in the tray so
your keys keep playing. Quit from the tray menu.</p>

<h2>The three tools</h2>
<p>The center of the window is tabbed, and one tool shows at a time. That is
deliberate: stacked, the three of them made the page four thousand pixels tall.</p>
<table class="facts">
<tr><th>Keyboard</th><td>Sixty-one keys, C2 to C7. Click them to hear them, or turn on
<b>Build</b> and click a run in.</td></tr>
<tr><th>Grid</th><td>A step grid with nine kits, drums among them. Draw a pattern, then
<b>Use as sequence</b>.</td></tr>
<tr><th>Tab &amp; Sequence</th><td>Paste guitar tablature, or type note names. This is
where a song gets in.</td></tr>
</table>

<h2>Sequence mode, which is the part people miss</h2>
<p>Normally each key holds a fixed pitch: Q is one note, W is the next. That is fine
for noise and useless for a song.</p>
<p><b>With a sequence loaded, every key plays the next note of it.</b> Which key you
press stops mattering. You are no longer playing pitches, you are playing
<em>rhythm</em>, and the melody is already handled. That is how typing an email
produces a solo.</p>
<p>The status line shows how many notes are loaded, where you are in them and what
comes next. <b>Restart</b> returns to the first note. <b>Sequence OFF</b> puts the
fixed bindings back.</p>

<h2>Getting a song in</h2>
<p><b>From tablature.</b> Paste it in, pick the tuning, set a capo if there is one,
press <b>Convert</b>. Eight tunings including drop D, E flat, DADGAD, seven string
and bass.</p>
<p>The importer states what it read: the tuning it used, how many strings it found,
how many notes it produced, and the name of anything it could not read. A block with
the wrong number of lines produces no notes and says so rather than guessing, because
a wrong note you cannot see is worse than a missing one you can.</p>
<p>What it cannot catch is a tab that is internally consistent and simply wrong. Bad
frets convert cleanly into bad notes, and nothing but your ear will find that.</p>
<p><b>From note names.</b> Type or paste them into the note box:
<code>E5 G5 B5 E6</code>. Sharps and flats both work.</p>
<p><b>From a file.</b> <b>Load .txt</b> takes a saved sequence, or any list of note
names. <b>Import MIDI</b> takes a MIDI file and uses its note order.</p>
<p><b>From the keyboard or the grid.</b> Click a run in, then <b>Use as sequence</b>.</p>

<h2>Saving what you built</h2>
<table class="facts">
<tr><th>Save .txt</th><td>The sequence as note names. The file pastes straight back
into the note box, so saving and loading are one format.</td></tr>
<tr><th>Export WAV</th><td>The sequence rendered one note per beat at the BPM you set,
through the tone you chose.</td></tr>
<tr><th>Export Session</th><td>A recording of what you actually typed, with your
timing. A different thing, and rarely the one you want.</td></tr>
</table>
<p>Export WAV renders the <em>sequence</em>. Export Session renders <em>your typing</em>.
If you imported a tab and want to hear the song, you want Export WAV.</p>

<h2>Updates</h2>
<p>Key-J does not check for updates on its own, and that is deliberate: it makes
no network requests at all, which is a promise worth more than the convenience.
The tray menu has <b>Check for updates</b>, which opens the releases page in your
browser when you ask it to.</p>

<h2>Sound</h2>
<p>Seven tone presets, four waveforms, and sliders for attack, release, volume, reverb
and pitch. Six play styles: normal, staccato, vibrato, tremolo, arpeggio, legato. The
tone you have set is the tone the WAV export uses.</p>

<h2>The staff</h2>
<p>Notes land on a treble staff as you play, scrolling to keep the newest in view.
Key-J spans C2 to C7, which no single treble staff shows at a readable size, so a note
outside the drawable range is pinned to the edge in orange with an arrow pointing the
way it went and its name beside it. A note that will not fit is reported, not dropped.</p>

<h2>When something is wrong</h2>
<table class="facts">
<tr><th>No sound at all</th><td>Browsers will not start audio until you interact with
the page. Click the page, then type.</td></tr>
<tr><th>Nothing plays outside the window</th><td>You are in the browser version, or
Global Capture is off. Check the badge in the header.</td></tr>
<tr><th>Every key plays the same run</th><td>Sequence mode is on, and that is what it
does. Press <b>Sequence OFF</b> for fixed pitches.</td></tr>
<tr><th>Notes cut off sharply</th><td>Release is low. Raise the Release slider, or pick
a tone with a longer tail such as Bell or Pad.</td></tr>
<tr><th>The tab imported nothing</th><td>The status line names what it skipped. Most
often the block has a different number of string lines than the tuning expects.</td></tr>
<tr><th>Two Key-J entries in Add/Remove Programs</th><td>Only if you installed
1.4.0. That build carried a different application identifier, which Windows uses
to recognize an upgrade, so anything newer installs beside it rather than over
it. Uninstall both, then install the current version once. Nothing installed
from 1.4.1 onward does this.</td></tr>
<tr><th>The installer says it cannot continue</th><td>Key-J is running. Close it
&mdash; including from the tray, and install again. It stops rather than
replacing the files it can reach and leaving the ones Windows has open, which
would give you half of each version.</td></tr>
</table>

<h2>What it can see</h2>
<p>With Global Capture on, Key-J receives a signal each time any key is pressed
anywhere. It holds which key is currently down so it can release the note, and
discards it. Nothing is written to disk, nothing is sent anywhere, and the
switch starts off every time the app launches. The
<a href="/keyj/privacy/">privacy page</a> says all of this in detail, including
how to check it rather than believe it.</p>

<h2>The key map</h2>
<p>The left rail lists every key and the note it plays, and <b>clicking a row rebinds
it</b>. Scale and octave sit underneath: pick a scale and the whole keyboard is
constrained to it, which makes playing something that sounds wrong difficult.</p>
"""


# Key-J installs a global keyboard hook. A product that does that owes
# its buyer a plain account of what it does with what it sees, and every
# app store requires one before it will list it.
KEYJ_PRIVACY = """
<h2>The short version</h2>
<p>Key-J does not collect anything. No account, no telemetry, no analytics, no
crash reports, no network calls of any kind while it runs. Nothing you type is
stored, and nothing leaves your machine.</p>
<p>That is worth stating in detail rather than in a sentence, because Key-J
installs a global keyboard hook, and you should not have to take that on
trust.</p>

<h2>What the desktop application can see</h2>
<p>With <b>Global Capture</b> switched on, Key-J receives a signal from the
operating system each time any key is pressed or released, in any application.
That is what makes it play while you type elsewhere, and there is no version of
that feature which sees less.</p>
<p>What it does with that signal is the part that matters:</p>
<table class="facts">
<tr><th>Held in memory</th><td>Which key is currently down, so the note can be
released when you let go. Discarded immediately after.</td></tr>
<tr><th>Written to disk</th><td>Nothing. No log, no history, no buffer of
keystrokes.</td></tr>
<tr><th>Sent anywhere</th><td>Nothing. The application makes no outbound network
requests.</td></tr>
</table>
<p><b>Global Capture starts switched off</b> every time the application launches,
and the header shows which state it is in: <b>Window only</b> or <b>Global</b>.
It is never enabled without you enabling it.</p>

<h2>Sequence mode does not need to know what you typed</h2>
<p>When a sequence is loaded, every key plays the next note of it, so which key
you pressed stops being information Key-J needs. The command line player takes
this further and never reads the key identity at all &mdash; it asks whether a
key went down and discards the rest. There is no keystroke buffer in it to
leak, subpoena or lose.</p>

<h2>What the browser version can see</h2>
<p>Only what you type into its own page. A web page cannot read keystrokes
outside itself; that is a boundary enforced by the browser, not a promise made
by us. Sequences and settings are kept in your browser's local storage on your
own machine.</p>

<h2>Files Key-J writes</h2>
<table class="facts">
<tr><th>Settings</th><td>Your tone, tuning and last-used tab, in the standard
per-user application data directory.</td></tr>
<tr><th>Exports</th><td>Only where you choose to save them.</td></tr>
</table>
<p>Uninstalling removes the application. Anything you exported is yours and stays
where you put it.</p>

<h2>Verifying this rather than believing it</h2>
<p>The Key-J source is published. It is not free to copy &mdash; see
<a href="https://github.com/vince-gonzalez/f-keys/blob/main/keyj/LICENSE">the
license</a>. But it is readable precisely so that a program which installs
a keyboard hook can be audited by the people running it. The global hook lives in
<code>keyj/desktop/src/main.js</code>; the handler is a few lines long and you can
read every one of them.</p>
<p>You can also check from the outside: run Key-J with any network monitor and
watch it make no requests.</p>

<h2>Children</h2>
<p>Key-J is not directed at children under 13 and collects no information from
anyone, of any age.</p>

<h2>Changes and contact</h2>
<p>If this ever stops being true, this page changes before the behavior does.
Questions: <a href="mailto:hello@f-keys.com">hello@f-keys.com</a>.</p>
<p class="sub">F-Keys Creative LLC &middot; last reviewed 20 August 2026</p>
"""

def tree(active_cat=None, active_slug=None, in_work=False):
    """The tree nests, because a flat list of twenty-one destinations is
    not a file manager, it is a sitemap with folder icons on it.

    The six catalogue sections live inside Work and open when you are
    actually in one. That is what Explorer does, and it is the difference
    between a visitor seeing seven things and seeing twenty-one."""
    out = ['<ul>', '<li><a class="root" href="/"><span class="ic">&#128421;</span>F-Keys Creative</a>',
           '<ul class="kids">']
    for href, label, kind in EXTRA_NODES:
        here = (href == "/work.html" and (in_work or active_cat))
        out.append(f'<li><a class="{"on" if here and not active_cat else ""}" '
                   f'href="{esc(href)}">'
                   f'<span class="ic" aria-hidden="true">{NODE_ICON[kind]}'
                   f'</span>{esc(label)}</a>')
        if href == "/work.html" and (in_work or active_cat):
            out.append('<ul class="kids">')
            for cid, label2, _ in CATEGORIES:
                # Research and games are separate bodies of work: their
                # folders show only when you are already inside one.
                if cid in APART and active_cat != cid:
                    continue
                on = " on" if (active_cat == cid and not active_slug) else ""
                out.append(f'<li><a class="{on.strip()}" href="/{cid}.html">'
                           f'<span class="ic" aria-hidden="true">&#128193;'
                           f'</span>{esc(label2)}</a>')
                if active_cat == cid:
                    out.append('<ul class="kids">')
                    for slug, name, _c, _t, _s, _d, h2 in [
                            c for c in CATALOGUE if c[2] == cid]:
                        sel = " on" if slug == active_slug else ""
                        out.append(f'<li><a class="{sel.strip()}" '
                                   f'href="{esc(h2)}">'
                                   f'<span class="ic" aria-hidden="true">'
                                   f'{type_icon(_t)}</span>{esc(name)}</a></li>')
                    out.append('</ul>')
                out.append('</li>')
            out.append('</ul>')
        out.append('</li>')
    out.append('</ul></li></ul>')
    return "\n".join(out)


# ── one desktop, several applications ────────────────────────
# Every page on this site is a window on the same desktop. What differs
# is WHICH application the window belongs to, because a results table and
# a treatise are not the same kind of document and a file manager is the
# wrong frame for either.
#
#   explorer  the catalogue and every index: a tree and a file list
#   wordpad   prose with a beginning and an end: papers, CVs, the log
#   excel     a grid of measurements: the gonzalgo tables
#
# The menus are real links, not decoration. A menu bar that does nothing
# is a costume; this one is the navigation.
APPS = {
# Each menu is (label, index of the accelerator letter, href). The index
# rather than a split, because Favorites underlines its SECOND letter and
# splitting on the first produced "Favorites" with the F underlined.
    "explorer": dict(
        menus=[("File", 0, "/"), ("View", 0, "/status/"),
               ("Go", 0, "/log/"), ("Favorites", 1, "/papers/"),
               ("Help", 0, "/about.html")],
        address=True, tree=True, ruler=False, tabs=None),
    "wordpad": dict(
        menus=[("File", 0, "/"), ("Edit", 0, "/log/"),
               ("View", 0, "/status/"), ("Insert", 0, "/papers/"),
               ("Format", 1, "/writing/"), ("Help", 0, "/about.html")],
        address=False, tree=False, ruler=True, tabs=None),
    "home": dict(menus=[], address=False, tree=False, ruler=False, tabs=None),
    "excel": dict(
        menus=[("File", 0, "/"), ("Edit", 0, "/log/"),
               ("View", 0, "/status/"), ("Insert", 0, "/papers/"),
               ("Data", 0, "/gonzalgo/data/"), ("Help", 0, "/about.html")],
        address=False, tree=False, ruler=False,
        tabs=[("Measurements", True), ("Method", False), ("Sources", False)]),
}


# ACCESSIBILITY, AND WHY IT LIVES HERE AND NOWHERE ELSE
# Measured 2026-10-15: 126 of 127 pages had no <main>, no role="main" and
# no skip link. The Windows 95 shell is the reason that matters more here
# than it would elsewhere - every page opens with a titlebar, a menubar, a
# toolbar, an address bar and a tree pane, so a screen reader read all of
# that chrome before reaching a word of content, on every page.
#
# One function generates all 127 pages, so the fix is one edit: the content
# region is now <main id="content"> and the first focusable thing in the
# body is a link that jumps to it. The .content class is what win98.css
# styles - checked, all four selectors are class-based and none says
# section.content - so changing the element changes no layout.
def trail(path_label):
    """The path a page sits at, as links. path_label is the old address-bar
    string, "F-Keys\\Work\\Tools"; each step that has a page of its own
    becomes a link to it, and the root is the company's full name."""
    parts = [p for p in path_label.split("\\") if p]
    if not parts:
        return ""
    known = {"work": "/work.html", "shop": "/shop/", "websites": "/intake/",
             "papers": "/papers/", "cv": "/cv/", "gonzalgo": "/gonzalgo/",
             "writing": "/writing/", "status": "/status/"}
    known.update({lab.lower(): f"/{cid}.html" for cid, lab, _ in CATEGORIES})
    out = ['<a href="/">F-Keys Creative</a>']
    for i, p in enumerate(parts[1:], 1):
        last = i == len(parts) - 1
        href = known.get(p.lower())
        if href and not last:
            out.append(f'<a href="{esc(href)}">{esc(p)}</a>')
        else:
            out.append(f'<span>{esc(p)}</span>')
    return '<span class="sl" aria-hidden="true">/</span>'.join(out)


# The masthead's destinations: the business only. Research and games are
# separate bodies of work and appear only as a footnote (FOOTNOTE below).
PRIMARY = [("/directory/", "Services"), ("/shop/", "Shop"),
           ("/about.html", "Record"), ("/contact.html", "Contact")]

FOOTNOTE = ('<p class="apart">Academic research is published separately, on '
            '<a href="https://orcid.org/0009-0005-3640-014X" rel="noopener">ORCID</a>. '
            'Games are listed in the <a href="/play.html">arcade</a>.</p>')

# Cloudflare rewrites a plain mailto into a script-decoded placeholder, and
# a reader without scripts sees "[email protected]" where the only contact
# is. These comments tell it to leave the address alone.
MAILTO = ('<!--email_off--><a href="mailto:hello@f-keys.com">'
          'hello@f-keys.com</a><!--/email_off-->')


def full_name(title):
    """Every tab title ends in the company's whole name, never the
    bare short form."""
    if title.endswith(" — F-Keys"):
        return title[:-len("F-Keys")] + "F-Keys Creative"
    return title


def shell(title, path_label, body, count_label, active_cat=None,
          active_slug=None, description="", canonical="", ld=None,
          noindex=False, app="explorer", in_work=False):
    cfg = APPS.get(app) or APPS["explorer"]
    title = full_name(title)
    ld_block = jsonld(ld) if ld else ""
    robots = "noindex, follow" if noindex else "index, follow"
    og_url = canonical or SITE
    og_image = product_og(active_slug)
    og_alt = ("The {} mark.".format(title.split(" — ")[0])
              if og_image != OG_IMAGE else
              "F-Keys Creative: software, hardware, and everything in between.")

    here = canonical.replace(SITE, "") if canonical else ""
    links = []
    for h, t in PRIMARY:
        on = here == h or (h == "/directory/" and bool(in_work or active_cat))
        attrs = ' class="on" aria-current="page"' if on else ""
        if h.startswith("http"):
            attrs += ' rel="noopener"'
        links.append(f'<a href="{esc(h)}"{attrs}>{esc(t)}</a>')
    nav = "".join(links)

    path = trail(path_label)
    trail_block = (f'<nav class="trail" aria-label="You are here">{path}</nav>'
                   if path and app != "home" else "")

    if cfg["tree"]:
        frame = f"""<div class="frame">
  <aside class="tree" aria-label="Index of the work">
    <p class="rail-h">Index</p>
{tree(active_cat, active_slug, in_work)}
  </aside>
  <main id="content" class="content app-{esc(app)}">
{body}
  </main>
</div>"""
    else:
        frame = f"""<div class="frame solo">
  <main id="content" class="content app-{esc(app)}{" home" if app == "home" else ""}">
{body}
  </main>
</div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{f'<link rel="canonical" href="{esc(canonical)}">' if canonical else ''}
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#e7e6e2">
<meta name="llms-txt" content="https://f-keys.com/llms.txt">
<meta name="ai" content="allow">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<meta property="og:site_name" content="F-Keys Creative">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(og_url)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(og_image)}">
<link rel="stylesheet" href="/assets/fonts.css">
<link rel="stylesheet" href="/site.css?v={CSS_V}">
{ld_block}
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<div class="signal" aria-hidden="true"></div>
<header class="masthead">
  <div class="bar">
    <a class="brand" href="/" aria-label="F-Keys Creative, home"><span class="wm">F<i>-</i>Keys</span><span class="wm2">Creative</span></a>
    <nav class="primary" aria-label="Main">{nav}<a class="cta" href="/intake/">Start a website</a></nav>
  </div>
</header>
{trail_block}
{frame}
<footer class="sitefoot">
  <div class="in">
    <nav aria-label="More of this site">
      <a href="/directory/">Services</a>
      <a href="/about.html">Record</a>
      <a href="/cv/">CV</a>
      <a href="/shop/">Shop</a>
      <a href="/developers.html">Developers</a>
      <a href="/Docs.html">Docs</a>
      <a href="/stack/">Stack</a>
      <a href="/search/">Find</a>
      <a href="/log/">Log</a>
      <a href="/status/">Status</a>
      <a href="/contact.html">Contact</a>
      <a href="/privacy.html">Privacy</a>
    </nav>
    <p class="legal"><b>F-Keys Creative LLC</b>, a Florida limited liability
    company, document L26000436157. Punta Gorda, Florida.
    {MAILTO}</p>
    {FOOTNOTE}
  </div>
</footer>
</body>
</html>
"""


# One icon per TYPE, because thirty-nine rows of the same page-facing-up
# glyph is a list pretending to be a file manager. The type column was
# already carrying the distinction; the icon just stops throwing it away,
# so a Python package and a Fortnite island no longer look identical at a
# glance. Eighteen types, eighteen glyphs, none repeated - a duplicate
# would be worse than the single icon, because it would imply a kinship
# that is not there.
TYPE_ICON = {
    "Python package":   "&#128013;",   # snake
    "npm package":      "&#128230;",   # package
    "Website":          "&#127760;",   # globe
    "Web app":          "&#128433;",   # mouse
    "Web tool":         "&#128295;",   # wrench
    "Application":      "&#128190;",   # floppy disk
    "Desktop tool":     "&#128421;",   # desktop computer
    "Game":             "&#128377;",   # joystick
    "Fortnite island":  "&#127918;",   # game controller
    "Discord activity": "&#128172;",   # speech balloon
    "Simulator":        "&#128666;",   # articulated lorry
    "Service":          "&#128225;",   # satellite antenna
    "Dataset":          "&#128202;",   # bar chart
    "Benchmark":        "&#9201;",     # stopwatch
    "Appliance":        "&#128250;",   # television
    "Research tool":    "&#128300;",   # microscope
    "Publications":     "&#128218;",   # books
    "Standard":         "&#128208;",   # triangular ruler
}
FALLBACK_ICON = "&#128196;"            # page facing up, as before


def type_icon(typ):
    return TYPE_ICON.get(typ, FALLBACK_ICON)


# Four view modes, as Explorer had them. The radios carry the state and
# CSS does the switching, so this stays a site with no behavioural
# JavaScript on it.
VIEW_MODES = [("icons", "Large Icons", True), ("small", "Small Icons", False),
              ("list", "List", False), ("details", "Details", False)]


def file_pane(rows):
    """The pane: its view modes, its folders, and its details table.

    ONE PARENT, ON PURPOSE. The radios, their labels, the folder grid and
    the details table are all siblings inside this one element, because
    the sibling combinator only reaches across a single parent.

    The first version put the radios in their own <form>, which made
    .folders a sibling of the FORM rather than of the input, so
    `#v-details:checked ~ .folders` matched nothing. Clicking Details
    highlighted the label and changed the pane not at all - markup that
    reads correctly and does nothing, which is the kind of bug that
    survives review and dies the first time somebody clicks it. It was
    found by clicking it.
    """
    out = ['<div class="filepane" role="group" aria-label="Catalog view">',
           '<span class="viewlbl">View</span>']
    for vid, label, on in VIEW_MODES:
        checked = ' checked' if on else ''
        out.append(f'<input type="radio" name="view" id="v-{vid}"'
                   f' class="vradio"{checked}>'
                   f'<label for="v-{vid}" class="vlabel">{label}</label>')

    # Six folders, not thirty-nine files. Each carries its own object
    # count, because a folder that does not say how much is inside it is
    # a link with a picture on it.
    out.append('<ul class="folders">')
    for cid, label, hint in CATEGORIES:
        if cid in APART:
            continue
        n = len([c for c in CATALOGUE if c[2] == cid])
        out.append(
            f'<li><a href="/{cid}.html">'
            f'<span class="fic" aria-hidden="true">&#128193;</span>'
            f'<span class="fname">{esc(label)}</span>'
            f'<span class="fmeta">{n} object{"" if n == 1 else "s"}</span>'
            f'<span class="fhint">{esc(hint)}</span>'
            f'</a></li>')
    out.append('</ul>')

    out.append('<div class="detailsonly">' + details_table(rows) + '</div>')
    out.append('</div>')
    return "\n".join(out)


def details_table(rows):
    out = ['<table class="details"><thead><tr>',
           '<th class="col-name">Name</th><th class="col-type">Type</th>',
           '<th class="col-status">Status</th><th>Description</th>',
           '</tr></thead><tbody>']
    for slug, name, cat, typ, (stext, scls), blurb, href in rows:
        ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        out.append(
            f'<tr><td><a class="row-name" href="{esc(href)}"{ext}>'
            # aria-hidden because the name follows as text. Without it a
            # screen reader reads "snake Key-J", which is the icon being
            # announced as content when it is decoration.
            f'<span class="ic" aria-hidden="true">{type_icon(typ)}</span>{esc(name)}</a></td>'
            f'<td class="col-type muted">{esc(typ)}</td>'
            f'<td class="col-status"><span class="st {scls}">{esc(stext)}</span></td>'
            f'<td class="muted">{esc(blurb)}</td></tr>')
    out.append('</tbody></table>')
    return "\n".join(out)


# schema.org wants a category from its own vocabulary rather than the
# word the catalogue uses in the Type column, so the two are mapped here
# instead of guessed at from the blurb.
APP_CATEGORY = {
    "keyj": "MultimediaApplication",
    "pixelstaff": "MultimediaApplication",
    "qv": "UtilitiesApplication",
    "micdrop": "GameApplication",
    "wikipolish": "UtilitiesApplication",
    "leadseer": "BusinessApplication",
    "plumhud": "UtilitiesApplication",
    "streamsniper": "MultimediaApplication",
    "moonbeam": "DeveloperApplication",
    "remapwrap": "UtilitiesApplication",
}


# ── what the page can actually support about price ───────────
# "price": "0" used to be hardcoded into every SoftwareApplication
# block: twenty-four machine-readable assertions that a thing is free,
# derived from nothing on the page. Google renders that as "Free" in a
# rich result, and trailer-load's own page says it is licensed
# separately to institutions while Key-J is proprietary.
#
# An Offer is only emitted when the page states a basis for it. Where
# there is none the block is left out - schema.org does not require an
# offer, and saying nothing is not a claim, whereas saying zero is.
OSS_LICENCES = ("mit", "apache", "bsd", "gpl", "mpl", "isc", "unlicense")


def free_basis(facts):
    """The fact that makes 'free' true, or None."""
    for key in ("Cost", "Price"):
        v = (facts.get(key) or "").lower()
        if "free" in v:
            return facts[key]
        if v and ("$" in v or "licen" in v or "paid" in v):
            return None                 # it states a price. Not free.
    lic = (facts.get("License") or facts.get("License") or "").lower()
    if any(x in lic for x in OSS_LICENCES):
        return facts.get("License") or facts.get("License")
    inst = (facts.get("Install") or "").lower()
    if inst.startswith("pip install") or inst.startswith("npm install"):
        return facts.get("Install")
    return None


def software(slug, page, row):
    """A product page, as the thing a parser is looking for.

    Every field is lifted from the facts table the page already shows, so
    the schema cannot claim a version or a licence the page contradicts.
    """
    facts = dict(page["facts"])
    obj = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": page["title"],
        "url": "{}/{}/".format(SITE, slug),
        "description": page["tagline"],
        "applicationCategory": APP_CATEGORY.get(slug, "UtilitiesApplication"),
        "image": product_og(slug),
        "author": {"@type": "Person", "name": FOUNDER, "sameAs": [ORCID]},
        "publisher": {"@id": SITE + "/#organization"},
    }
    basis = free_basis(facts)
    if basis:
        obj["offers"] = {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
        }
    if facts.get("Platforms"):
        obj["operatingSystem"] = facts["Platforms"]
    if facts.get("Version"):
        obj["softwareVersion"] = facts["Version"]
    if facts.get("License"):
        obj["license"] = facts["License"]
    return obj


def main():
    global CSS_V
    CSS_V = css_version()
    written = []

    # index: everything, grouped by category heading rows
    # The homepage is the business. The catalogue is one click away in
    # its own window, because forty-five rows under a price list is the
    # thing that made this read as somebody's project pile.
    written.append(("work.html", shell(
        "Work — F-Keys Creative",
        "F-Keys\\Work",
        counted(WORK_DOC) + file_pane([c for c in CATALOGUE if c[2] not in APART]),
        f"{len([c for c in CATEGORIES if c[0] not in APART])} object(s)", in_work=True,
        description="Applications, packages, services and websites from "
                    "F-Keys Creative LLC.",
        canonical="https://f-keys.com/work.html")))

    # The front page is one idea shown working: every claim rests on
    # something, and each check here shows what (tools/landing.py). The
    # whole catalogue is one door in, at /directory/ (tools/directory.py).
    import directory
    import landing
    written.append((os.path.join("directory", "index.html"), shell(
        "Services — F-Keys Creative",
        "F-Keys\\Services", directory.home_body(), "",
        description="What F-Keys Creative LLC sells and ships: services, "
                    "software and hardware, each with its status.",
        canonical="https://f-keys.com/directory/", app="home")))
    written.append(("index.html", shell(
        "F-Keys Creative — what does it actually rest on?",
        "F-Keys", landing.home_body(), "",
        description="F-Keys Creative LLC, Punta Gorda, Florida: house checks "
                    "against the public record, reference checks, websites and "
                    "custom engineering, with prices.",
        canonical="https://f-keys.com", ld=organization(), app="home")))

    # one page per category
    for cid, label, hint in CATEGORIES:
        rows = [c for c in CATALOGUE if c[2] == cid]
        body = (f'<div class="doc" style="padding-bottom:6px"><h1>{esc(label)}</h1>'
                f'<p class="sub">{esc(hint)}</p></div>' + details_table(rows))
        written.append((f"{cid}.html", shell(
            f"{label} — F-Keys", f"F-Keys\\{label}", body,
            f"{len(rows)} object(s)", active_cat=cid,
            description=hint, canonical=f"https://f-keys.com/{cid}.html")))


    written.append(("about.html", shell(
        "Record \u2014 F-Keys", "F-Keys\\Record", ABOUT_DOC, "",
        description="The record of F-Keys Creative LLC: the Florida and "
                    "federal filings, and fixes merged into curl and Caddy.",
        canonical="https://f-keys.com/about.html", ld=organization(),
        app=NODE_APP[node_kind("/about.html")])))

    written.append(("contact.html", shell(
        "Contact \u2014 F-Keys", "F-Keys\\Contact", CONTACT_DOC, "1 item",
        description="Reach F-Keys Creative LLC: email, the Florida filing, the "
                    "principal address, and what is worth writing about.",
        canonical="https://f-keys.com/contact.html", ld=organization(),
        app=NODE_APP[node_kind("/contact.html")])))

    written.append(("developers.html", shell(
        "F-Keys Developer Resources \u2014 API, CLI, and published data",
        "F-Keys\\Developers",
        counted(DEVELOPERS_DOC), "1 item",
        description=counted(
                    "F-Keys developer resources: the OpenAPI description of "
                    "%%DOCS_N%% published documents, the PyPI and npm packages, "
                    "the gonzalgo GitHub Action, llms.txt, and Markdown and JSON "
                    "content negotiation. No API keys, because there is no "
                    "hosted API."),
        canonical="https://f-keys.com/developers.html", ld=organization())))

    audit_cta = (
        '<a class="btn" href="mailto:vincegonzalez@me.com'
        '?subject=Website%20audit">Ask a question</a>'
        '<a class="btn default" href="{}">Buy the audit &mdash; $50</a>'.format(PAY_AUDIT)
        if PAY_AUDIT else
        '<a class="btn default" href="mailto:vincegonzalez@me.com'
        '?subject=Website%20audit%20%E2%80%94%20%2450'
        '&body=My%20website%20address%20is%3A%0A%0A">'
        'Email me the address &mdash; $50</a>')
    written.append((os.path.join("audit", "index.html"), shell(
        "Website audit \u2014 F-Keys", "F-Keys\\Websites\\Audit",
        AUDIT_DOC.replace("%%AUDIT_CTA%%", audit_cta), "1 item",
        description="A written report on what your website is doing wrong, "
                    "what it costs you, and what fixing it costs. $50.",
        canonical="https://f-keys.com/audit/", ld=organization())))

    written.append((os.path.join("shop", "index.html"), shell(
        "Shop — F-Keys", "F-Keys\\Shop",
        SHOP_DOC.replace("%%PAY_AUDIT%%", PAY_AUDIT)
                .replace("%%PAY_CHECK%%", PAY_CHECK)
                .replace("%%MAIL%%", CONSULT_MAIL), "1 item",
        description="Everything F-Keys sells: a $50 website audit, websites "
                    "at $100 + $75/month or one page at $40 + $20/month, a $25 "
                    "color palette check, Epistemend reference checks from $5, "
                    "LOCK IN licenses, and studio work by email.",
        canonical="https://f-keys.com/shop/", ld=organization())))

    written.append((os.path.join("intake", "index.html"), shell(
        "Websites for local business \u2014 F-Keys", "F-Keys\\Websites",
        INTAKE_DOC.replace("%%PAY_BUILD%%", PAY_BUILD).replace("%%PAY_HOST%%", PAY_HOST), "1 item",
        description="$100 to build your website. $75/month to keep it "
                    "running. Punta Gorda and Southwest Florida.",
        canonical="https://f-keys.com/intake/", ld=organization())))

    written.append(("privacy.html", shell(
        "Privacy \u2014 F-Keys", "F-Keys\\Privacy", PRIVACY_DOC, "1 item",
        description="No advertising, no analytics, no cookies and no accounts. "
                    "What the servers log anyway, and the one third-party request.",
        canonical="https://f-keys.com/privacy.html",
        app=NODE_APP[node_kind("/privacy.html")])))

    # GitHub Pages serves this file with a real 404 status. It is excluded
    # from the index because a soft 404 in search results is worse than no
    # result at all.
    written.append(("404.html", shell(
        "404 \u2014 F-Keys", "F-Keys\\Not found", NOT_FOUND_DOC, "0 objects",
        description="That page is not here. The sitemap, llms.txt and every "
                    "category page, so an agent can recover the path it wanted.",
        noindex=True)))

    # one document per product that has long-form detail
    for slug, page in PAGES.items():
        row = next((c for c in CATALOGUE if c[0] == slug), None)
        cat = row[2] if row else None
        facts = "".join(
            "<tr><th>{}</th><td>{}</td></tr>".format(esc(k), esc(v))
            for k, v in page["facts"])
        # The mark, when the product has one. Nothing is emitted when it
        # does not: a broken image or a placeholder box is worse than a
        # heading on its own, and twenty-one of these have no mark yet.
        mark = product_mark(slug)
        head = ('<img class="mark" src="{}" width="72" height="72" alt="" '
                'loading="lazy" decoding="async">').format(mark) if mark else ""

        # The screenshot carries a caption naming what it is a picture
        # of and when. An undated screenshot of a live site is a claim
        # with no expiry on it, and the reader cannot tell whether they
        # are looking at this morning or two years ago.
        shot = product_shot(slug)
        figure = ""
        if shot:
            where = dict(page["facts"]).get("Where", "")
            when = SHOT_DATES.get(slug, "")
            # The sizing is inline on purpose, not left to win98.css.
            # HTML and CSS deploy together and cache SEPARATELY: the
            # stylesheet carries max-age=14400, so for four hours every
            # returning visitor gets this new markup with the old
            # stylesheet. Without the inline rule they see an 800px
            # image clipped inside a 720px column. Anything load-bearing
            # for the layout of new markup cannot depend on new CSS.
            figure = (
                '<figure class="shot">'
                '<img src="{}" alt="{}" '
                'width="800" style="max-width:100%;height:auto" '
                'loading="lazy" decoding="async">'
                '<figcaption>{}{}</figcaption></figure>').format(
                    shot, esc(shot_alt(slug, page["title"])),
                    esc(where) if where else esc(page["title"]),
                    ", " + esc(when) if when else "")

        if page.get("cta"):
            # A product page: hero, the picture at full width, then the
            # prose, then how it works, what you get, and the questions.
            wide = ""
            if shot:
                when = SHOT_DATES.get(slug, "")
                wide = ('<figure class="shotwide">'
                        '<img src="{}" alt="{}" width="800" '
                        'style="max-width:100%;height:auto" loading="lazy" '
                        'decoding="async"><figcaption>{}{}</figcaption>'
                        '</figure>').format(
                            shot, esc(shot_alt(slug, page["title"])),
                            esc(page["title"]),
                            ", " + esc(when) if when else "")
            # The specifications block only exists when there is
            # something in it. An empty table is a heading promising a
            # table, a screen reader announcing a table, and no table.
            spec = ('<h2>Specifications</h2><table class="facts">%s</table>'
                    % facts) if facts.strip() else ""
            doc = ('<div class="doc">{}{}{}{}{}{}{}{}</div>').format(
                       head, product_hero(page, slug), wide, page["body"],
                       product_steps(page), product_features(page),
                       spec, product_faq(page))
        else:
            doc = ('<div class="doc">{}<h1>{}</h1><p class="sub">{}</p>'
                   '<table class="facts">{}</table>{}{}</div>').format(
                       head, esc(page["title"]), esc(page["tagline"]),
                       facts, figure, page["body"])
        label = dict((c[0], c[1]) for c in CATEGORIES) if False else None
        catname = next((c[1] for c in CATEGORIES if c[0] == cat), "")
        written.append((os.path.join(slug, "index.html"), shell(
            page["title"] + " \u2014 F-Keys",
            "F-Keys\\{}\\{}".format(catname, page["title"]),
            doc, "1 item", active_cat=cat, active_slug=slug,
            description=page["tagline"],
            canonical="https://f-keys.com/{}/".format(slug),
            ld=software(slug, page, row))))

    written.append((os.path.join("keyj", "privacy", "index.html"), shell(
        "Key-J Privacy \u2014 F-Keys",
        "F-Keys\\Apps\\Key-J\\Privacy",
        '<div class="doc"><h1>Key-J Privacy</h1>'
        '<p class="sub">What a program with a global keyboard hook does '
        'with what it can see.</p>' + KEYJ_PRIVACY +
        '<div class="btnrow"><a class="btn default" href="/keyj/">Key-J</a>'
        '<a class="btn" href="/keyj/manual/">Manual</a></div></div>',
        "1 item", active_cat="apps", active_slug="keyj",
        description="Key-J collects nothing. What the global keyboard hook "
                    "sees, what is kept, and how to verify it.",
        canonical="https://f-keys.com/keyj/privacy/")))

    # the manual, one level under the Key-J document
    written.append((os.path.join("keyj", "manual", "index.html"), shell(
        "Key-J Manual \u2014 F-Keys",
        "F-Keys\\Apps\\Key-J\\Manual",
        '<div class="doc"><h1>Key-J Manual</h1>'
        '<p class="sub">What it does, how to switch it on, and what to check '
        'when it does not.</p>' + KEYJ_MANUAL +
        '<div class="btnrow"><a class="btn default" href="/keyj/app.html">'
        'Open Key-J</a><a class="btn" href="/keyj/">Product page</a></div></div>',
        "1 item", active_cat="apps", active_slug="keyj",
        description="How to use Key-J: sequence mode, tablature import, global "
                    "capture, and what to check when something is not working.",
        canonical="https://f-keys.com/keyj/manual/")))

    # A README per generated directory, and never over a real one.
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import readme as house
    readmes = 0
    for slug, page in PAGES.items():
        target = os.path.join(ROOT, slug, "README.md")
        if not house.is_generated(target):
            continue                  # somebody wrote a real one. Leave it.
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write(house.product_readme(
                slug, page["title"], page["tagline"], page["facts"]))
        readmes += 1

    for name, content in written:
        target = os.path.join(ROOT, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)

    # papers/index.html is written by buildpapers, and it goes through
    # the same shell() as everything here - so adding a product changes
    # the folder tree on the papers page too, and leaves it stale until
    # somebody remembers a second command. Nobody remembers a second
    # command; CI caught it the first time this happened. Deferred
    # import because buildpapers imports this module.
    import buildpapers
    buildpapers.main()

    # Every generator with a --check freshness gate in CI runs here, in the one
    # build, so a changed page can never leave a stale artifact and a red gate
    # behind for a second command nobody runs. buildmd mirrors every built page
    # as markdown, so it reads the HTML after it is written; buildapi writes
    # openapi.json from the files that exist; buildsitemap indexes every URL and
    # goes last.
    import buildmd
    buildmd.main()
    import buildapi
    buildapi.main()
    import buildsitemap
    buildsitemap.main()  # main() writes sitemap.xml AND sitemap-dates.json; build() only returns them

    print(f"buildsite: {len(written)} pages, {readmes} READMEs")
    for n, _ in written:
        print("  ", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
