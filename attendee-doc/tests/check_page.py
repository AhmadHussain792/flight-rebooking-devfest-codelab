"""Structural checks for the Part 2 attendee page (stdlib only).

Run:  python attendee-doc/tests/check_page.py
Exit code 0 = all checks pass.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "index.html"
STEPS = ["before", "setup", "server", "agent", "team", "trace", "newtool", "cleanup"]
CATCHUP = {"agent": "step3", "team": "step4", "newtool": "step6"}
VIZ_NEEDED = ["checklist", "where", "server", "privilege", "workflow", "passengers",
              "approval", "trace", "cost", "tools"]
SPEC_NAMES = ["get_disrupted_flights", "get_affected_passengers", "find_available_seats",
              "rebook_passenger", "issue_hotel_voucher", "setup.sh", "check.sh", "run-server.sh",
              "enable-vouchers.sh", "adk web",
              "--otel_to_cloud", "tools/cost_report.py", "LR101", "LR205", "LR318"]


class Collector(HTMLParser):
    """Collects sections, <pre> blocks (with classes), viz names and asset URLs."""

    def __init__(self):
        super().__init__()
        self.sections = {}          # id -> text inside
        self.section_stack = []
        self.pres = []              # (classes, text, section id)
        self.in_pre = None
        self.viz = []
        self.asset_urls = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and "step" in a.get("class", "").split():
            self.section_stack.append(a.get("id", ""))
            self.sections.setdefault(a.get("id", ""), "")
        if tag == "pre":
            self.in_pre = [a.get("class", ""), "", self.section_stack[-1] if self.section_stack else ""]
        if "data-viz" in a:
            self.viz.append(a["data-viz"])
        for key in ("src",):
            if key in a:
                self.asset_urls.append(a[key])
        if tag == "link" and "href" in a:
            self.asset_urls.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "pre" and self.in_pre is not None:
            self.pres.append(tuple(self.in_pre))
            self.in_pre = None
        if tag == "section" and self.section_stack:
            self.section_stack.pop()

    def handle_data(self, data):
        for sid in self.section_stack:
            self.sections[sid] += data
        if self.in_pre is not None:
            self.in_pre[1] += data


def main():
    failures = []

    def check(cond, msg):
        if not cond:
            failures.append(msg)

    if not PAGE.exists():
        print(f"FAIL: {PAGE} does not exist")
        return 1
    html = PAGE.read_text(encoding="utf-8")
    c = Collector()
    c.feed(html)

    # Offline: no external assets, no @import / url(http)
    check(not [u for u in c.asset_urls if re.match(r"(?i)^(https?:)?//", u)],
          "external asset URL in src/href")
    check(not re.search(r"(?i)@import|url\(\s*['\"]?https?:", html), "external CSS import/url()")

    # Sections
    for s in STEPS:
        check(s in c.sections, f"missing step section #{s}")
        check(html.count(f'id="{s}"') == 1, f"section #{s} appears {html.count(f'id=\"{s}\"')} times (want 1)")

    # Copy blocks + copy JS
    copies = [p for p in c.pres if "copy" in p[0].split()]
    check(len(copies) >= 15, f"expected >= 15 copy blocks, found {len(copies)}")
    check("function initCopy" in html, "initCopy() missing")
    check("execCommand" in html, "clipboard fallback (execCommand) missing")

    # agy prompts: name a file, end with the guard sentence
    prompts = [p for p in copies if "prompt" in p[0].split()]
    check(len(prompts) == 3, f"expected exactly 3 agy prompts, found {len(prompts)}")
    for cls, text, sid in prompts:
        t = " ".join(text.split())
        check(t.endswith("Do not change other files.") or t.endswith("Do not change any files."),
              f"prompt in #{sid} does not end with the guard sentence: …{t[-60:]}")
    edit_prompts = [p for p in prompts if p[2] in ("agent", "team", "newtool")]
    check(len(edit_prompts) == 3, f"expected exactly 3 code-writing prompts, found {len(edit_prompts)}")
    for cls, text, sid in edit_prompts:
        check(re.search(r"\b[\w/]+\.py\b", text), f"code prompt in #{sid} names no .py file")

    # Catch-up commands
    for sid, step in CATCHUP.items():
        check(f"cp -r checkpoints/{step}/* ." in c.sections.get(sid, ""),
              f"#{sid} lacks catch-up 'cp -r checkpoints/{step}/* .'")

    # Flow fixes from review (regressions)
    check("Handle flight LR318 only" in c.sections.get("trace", ""), "step 5 must scope the run to one flight (fewer approval cards)")
    check("approve 3" in c.sections.get("team", ""), "step 4 must say attendees needn't answer every card")
    check("approval" in c.sections.get("newtool", "") and "Handle flight LR318 again" in c.sections.get("newtool", ""),
          "step 6 must warn vouchers need approval and rerun the team on LR318 only")
    check("PENDING_APPROVAL or APPROVED" in c.sections.get("newtool", ""),
          "step 6 prompt must match the server: no voucher while a rebooking request is pending or approved")
    for gone in ('id="bonus"', "connect-antigravity", "delay-flight", "data-viz=\"clients\"", "Skip to ★", "/quit"):
        check(gone not in html, f"removed bonus / old text still on the page: {gone}")

    # Step 0: attendees make their own project and link the event credits (no project is handed out)
    step0 = html[html.index('id="before"'):html.index('id="setup"')]
    for must in ("projectcreate", "billing/linkedaccount", "Project ID", "gcloud config set project",
                 "billingEnabled", "Authorize", "Terms of Service"):
        check(must in step0, f"step 0 must cover '{must}'")
    check("provided for" not in html, "no project is provided for this session; attendees create their own")
    check("Use a Google Cloud project" in c.sections.get("setup", ""), "step 1 must give the agy project sign-in fallback")
    check("/exit" in html, "agy is left with /exit")
    check("PLACEHOLDER" not in c.sections.get("cleanup", ""), "cleanup.sh exists now; no placeholder")
    for sid in ("agent", "team", "trace", "newtool"):
        check("./run-agents.sh" in c.sections.get(sid, ""), f"#{sid} should start the chat with ./run-agents.sh")
    check("issue_hotel_voucher'] }" not in html and "allow: ['rebook_passenger', 'issue_hotel_voucher']" in html,
          "Executor allow-list in the privilege visual must include issue_hotel_voucher")

    # Visuals
    for v in VIZ_NEEDED:
        check(v in c.viz, f"missing visual data-viz='{v}'")
        check(re.search(r"\b" + re.escape(v) + r"\s*\(el\)|\b" + re.escape(v) + r"\s*:\s*\(?el", html),
              f"no VIZ initialiser for '{v}'")

    # Credit, fonts, colours, a11y, names
    check(html.count("Developed by GDGoC: PolyU") >= 2, "credit should appear in sidebar and footer")
    check('"Google Sans"' in html, "font stack must start with Google Sans")
    for col in ("#4285F4", "#EA4335", "#FBBC04", "#34A853"):
        check(col.lower() in html.lower(), f"Google colour {col} unused")
    check("prefers-reduced-motion" in html, "no reduced-motion handling")
    for name in SPEC_NAMES:
        check(name in html, f"spec name '{name}' not on page")
    check("PLACEHOLDER" not in html, "every placeholder has been filled in")
    check("switch Events to Traces" in c.sections.get("trace", ""), "step 5 reads the trace in adk web")

    if failures:
        print(f"FAIL ({len(failures)}):")
        for f in failures:
            print("  -", f)
        return 1
    print(f"PASS: {len(STEPS)} sections, {len(copies)} copy blocks, {len(prompts)} prompts, "
          f"{len(set(c.viz))} visuals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
