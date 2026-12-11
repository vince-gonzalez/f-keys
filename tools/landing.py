# The f-keys.com front page: the six businesses of F-Keys Creative LLC and
# nothing else. Each card says what the business does, who it is for, what
# it costs and where to start. Every price and every term below was read
# off the live page that sells it on 2026-12-11; change one here only after
# reading that page again.
#
# Ruling: Desktop\claude\SPECS\f-keys-site\RULING.md, DECISIONS, 2026-12-11.
import html

e = html.escape

# (kind, name, who it is for, what it is, price, [(href, link text), ...])
BUSINESSES = [
    ("Websites for local business", "Websites",
     "For a business that needs a site, or a better one.",
     "A site built, hosted and kept running, with three small edits and a call of up to "
     "twenty-five minutes each month. One page is $40 + $20 a month. Already have a site: "
     "a $50 written audit, taken off the build if you order one within 30 days.",
     "$100 + $75 a month",
     [("/intake/", "Start a website"), ("/audit/", "Order an audit, $50")]),
    ("House check", "Lotfile", "Before you make an offer.",
     "A Florida listing, line by line, against the public record: permits, flood zone, sales, "
     "what is owed. Every fact names its source and the date it was read.",
     "$29.99 a report",
     [("https://lotfile.f-keys.com", "Check a house")]),
    ("Reference check", "Epistemend", "Before you submit.",
     "Paste a bibliography. Find out which references are real, which cannot be found, "
     "and which were retracted, with a corrected list back.",
     "$5 / $25",
     [("https://epistemend.org", "Check references")]),
    ("Warehouse loading training", "LOCK IN",
     "For CTE programs, trade schools and warehouse teams.",
     "A freight loading simulator where weight distribution, axle limits and stack integrity "
     "are the lesson. Free to play, with no account. Instructors follow a crew on the "
     "dashboard; a program license adds every student and the CSV export.",
     "Free to play · site license $1,950 a year",
     [("https://trailer-load.com/programs/", "Pricing and pilots"),
      ("https://trailer-load.com/", "Play it")]),
    ("Phone as a control surface", "RemapWrap", "For your own desk, a school or an office.",
     "Turn the phone in your hand into a drag-and-drop control surface that fires real "
     "keystrokes on your computer. No app to install and no hardware to buy. Free for your "
     "own computers; use inside a business, a school or another organization is licensed.",
     "Free · alpha 0.1.0",
     [("/remapwrap/", "See RemapWrap"), ("/Docs.html", "Setup guide")]),
    ("Color accessibility", "OpticQuiz",
     "For designers, developers and colorblind readers.",
     "Free online vision tests, and a color platform built on one published method: check a "
     "palette, fix it, and correct color live in the browser, on Windows or through a phone "
     "camera. An API and npm and PyPI packages carry the same engine. A palette check read "
     "by a person, with a written report, is $25.",
     "Tests free · palette check $25",
     [("https://opticquiz.com", "Open OpticQuiz"), ("%%PAY_CHECK%%", "Buy a palette check")]),
]

MERGED = [
    ("curl", "Alt text for the project's home page, merged 2026-11-02."),
    ("Caddy", "Alt text and a language attribute for the web server's site, merged 2026-11-04."),
]


def cards(pay_check):
    out = []
    for kind, name, who, what, price, links in BUSINESSES:
        anchors = []
        for href, text in links:
            href = href.replace("%%PAY_CHECK%%", pay_check)
            rel = ' rel="noopener"' if href.startswith("http") else ""
            anchors.append('<a class="ck-a" href="%s"%s>%s</a>' % (e(href), rel, e(text)))
        out.append(
            '<article class="ck"><p class="ck-k">%s</p><h3>%s</h3><p class="ck-w">%s</p>'
            '<p>%s</p><p class="ck-p">%s</p><p class="ck-l">%s</p></article>'
            % (e(kind), e(name), e(who), e(what), e(price), "".join(anchors)))
    return "".join(out)


def merged():
    return "".join('<li><b>%s</b> %s</li>' % (e(n), e(t)) for n, t in MERGED)


def home_body(pay_check):
    return """<div class="land">
<section class="hero">
  <div class="hero-copy">
    <h1 class="eyebrow">F-Keys Creative LLC · Punta Gorda, Florida</h1>
    <p class="big">Websites, record checks, training and color&nbsp;accessibility.</p>
    <p class="lede">Each business below says what it does, who it is for, what it costs and where to start.</p>
    <p class="ctas"><a class="go" href="/intake/">Start a website</a><a class="go2" href="#businesses">The businesses</a></p>
  </div>
  <img class="seal" src="/assets/fkeys-creative-mark-512.webp" width="512" height="512" alt="F-Keys Creative" fetchpriority="high">
</section>

<section class="three" aria-labelledby="businesses">
  <h2 id="businesses">The businesses</h2>
  <div class="cks">%s</div>
</section>

<section class="reg" aria-labelledby="h-reg">
  <h2 id="h-reg">Registered to do the work</h2>
  <dl>
    <div><dt>Company</dt><dd>F-Keys Creative LLC, Florida</dd></div>
    <div><dt>Federal registration</dt><dd>SAM.gov active, all awards</dd></div>
    <div><dt>UEI</dt><dd>VX5TBUJSHAS5</dd></div>
    <div><dt>CAGE</dt><dd>25Y16</dd></div>
    <div><dt>Primary NAICS</dt><dd>541511, custom computer programming</dd></div>
    <div><dt>Size</dt><dd>Small business</dd></div>
    <div><dt>Custom work</dt><dd>Software and data work, quoted per job</dd></div>
  </dl>
  <p class="more"><a href="/contact.html">Ask for a quote or the capability statement</a></p>
</section>

<section class="kept" aria-labelledby="h-kept">
  <div>
    <h2 id="h-kept">Accepted upstream</h2>
    <p>Accessibility fixes, reviewed and merged by the projects' maintainers.</p>
  </div>
  <ul class="merged">%s</ul>
  <p class="more"><a href="/about.html">The record, with every link</a></p>
</section>

</div>""" % (cards(pay_check), merged())
