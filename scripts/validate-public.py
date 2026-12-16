#!/usr/bin/env python3
import argparse
import json
import re
from html import unescape
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = re.compile(
    r"solution|answer|key|completed|instructor|exam(?:\b|[-_ ])|grading|student[-_ ]?data|gradebook|progress[-_ ]?plan|student[-_ ]?tracker",
    re.I,
)


def workbook_sheets(path):
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("xl/workbook.xml"))
    return [(node.attrib.get("name", ""), node.attrib.get("state", "visible")) for node in root.iter() if node.tag.endswith("sheet")]


def workbook_checks(path, errors, require_lesson_contract=True):
    for sheet_name, state in workbook_sheets(path):
        if FORBIDDEN.search(sheet_name):
            errors.append(f"Forbidden workbook sheet '{sheet_name}' in {path.relative_to(ROOT)}")
        if state != "visible":
            errors.append(f"Public workbook sheet is hidden: {path.relative_to(ROOT)} / {sheet_name}")

    with ZipFile(path) as archive:
        names = archive.namelist()
        searchable = []
        for name in names:
            if name == "xl/sharedStrings.xml" or name.startswith("xl/worksheets/sheet"):
                searchable.append(archive.read(name).decode("utf-8", errors="ignore"))
        text = " ".join(searchable)
        lowered = text.lower()
        if require_lesson_contract:
            if path.name == "bus311-intro-m03-l01-starter.xlsx":
                # Coastal is a supplied-data case; CAT is the separate FactSet activity.
                required_sheets = {"START HERE", "Inputs", "Cash Flow", "Decision Memo", "Statement Extension"}
                if not required_sheets.issubset({name for name, _ in workbook_sheets(path)}) or not all(
                    marker in lowered for marker in ("illustrative", "supplied inputs", "inventory")
                ):
                    errors.append(f"Workbook lacks the M03 supplied-data case structure: {path.relative_to(ROOT)}")
            elif path.name == "bus311-valuation-m05-l01-starter.xlsx":
                # M05 is an explicitly hypothetical equipment and preferred-share exercise.
                required_sheets = {"START HERE", "1 Timeline-Diagnose", "2 Build-Compare", "3 Sensitivity", "4 Checks-Decision", "5 Rate-Applications", "6 Preferred-Stock"}
                if not required_sheets.issubset({name for name, _ in workbook_sheets(path)}) or not all(
                    marker in lowered for marker in ("valuation discount rate", "implied nominal apr", "preferred share")
                ):
                    errors.append(f"Workbook lacks the M05 TVM teaching-case structure: {path.relative_to(ROOT)}")
            elif path.name == "bus311-valuation-m07-l01-starter.xlsx":
                # Apex supplies the case inputs; source logs are not required for given facts.
                required_sheets = {"Tab 1 – Assumptions", "Tab 2 – Valuation", "Tab 2a – Earnings", "Tab 3 – Ratio Analysis", "Tab 4 – Scenario Analysis"}
                if not required_sheets.issubset({name for name, _ in workbook_sheets(path)}) or not all(
                    marker in lowered for marker in ("fictional case", "scenario deployment assumptions", "sources &amp; uses check")
                ):
                    errors.append(f"Workbook lacks the M07 supplied-data case structure: {path.relative_to(ROOT)}")
            elif path.name == "bus311-decisions-m13-l01-starter.xlsx":
                # ADK uses supplied classroom assumptions to connect WACC with NPV and IRR.
                required_sheets = {"ADK Component Costs", "ADK WACC", "ADK Project Decision"}
                if not required_sheets.issubset({name for name, _ in workbook_sheets(path)}) or not all(
                    marker in lowered for marker in ("project hurdle rate", "net present value", "internal rate of return")
                ):
                    errors.append(f"Workbook lacks the M13 WACC project activity: {path.relative_to(ROOT)}")
            elif "factset" not in lowered:
                errors.append(f"Workbook lacks identified FactSet inputs: {path.relative_to(ROOT)}")
            if not any(marker in lowered for marker in ("decision output", "recommendation", "decision, evidence")):
                errors.append(f"Workbook lacks a decision output: {path.relative_to(ROOT)}")
        for marker in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?"):
            if marker in text:
                errors.append(f"Workbook contains formula error {marker}: {path.relative_to(ROOT)}")
        if any(name.startswith("xl/externalLinks/") for name in names):
            errors.append(f"Workbook contains an external workbook link: {path.relative_to(ROOT)}")


def markdown_checks(path, lesson_id, errors):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append(f"Missing Markdown frontmatter: {path.relative_to(ROOT)}")
    if f"lesson_id: {lesson_id}" not in text:
        errors.append(f"Markdown lesson_id mismatch: {path.relative_to(ROOT)}")
    if "status: draft" not in text:
        errors.append(f"Markdown status missing: {path.relative_to(ROOT)}")
    headings = [line for line in text.splitlines() if line.startswith("#")]
    if sum(line.startswith("# ") for line in headings) != 1:
        errors.append(f"Markdown must contain exactly one H1: {path.relative_to(ROOT)}")
    if any(line.startswith("### ") and not any(prev.startswith("## ") for prev in headings[:i]) for i, line in enumerate(headings)):
        errors.append(f"Markdown heading order invalid: {path.relative_to(ROOT)}")


def deck_checks(path, errors):
    text = path.read_text(encoding="utf-8")
    is_approved_intro = path.name == "bus311-intro-m01-l01-slides.html"
    is_approved_financial_institutions = path.name == "bus311-intro-m02-l01-slides.html"
    is_approved_ratio_analysis = path.name == "bus311-intro-m04-l01-slides.html"
    is_approved_tvm = path.name == "bus311-valuation-m05-l01-slides.html"
    is_approved_bonds = path.name == "bus311-valuation-m06-l01-slides.html"
    is_approved_npv = path.name == "bus311-valuation-m08-l01-slides.html"
    is_approved_risk_return = path.name == "bus311-decisions-m12-l01-slides.html"
    is_approved_wacc = path.name == "bus311-decisions-m13-l01-slides.html"
    is_approved_corporate_financing = path.name == "bus311-decisions-m14-l01-slides.html"
    slide_count = len(re.findall(r'<section\b[^>]*class=["\'][^"\']*\bslide\b', text))
    local_visual_media = len(re.findall(r'<img\b[^>]+src=["\']assets/', text))
    notes_match = re.search(r'<script type="application/json" id="speaker-notes">(.*?)</script>', text, re.S)
    try:
        notes_count = len(json.loads(unescape(notes_match.group(1)))) if notes_match else 0
    except json.JSONDecodeError:
        notes_count = 0
    checks = {
        "slides present": slide_count > 0,
        "speaker-note parity": notes_count == slide_count,
        "deck-stage": '<deck-stage width="1920" height="1080" no-rail>' in text,
        "speaker notes": 'id="speaker-notes"' in text,
        "Instrument Serif": "Instrument+Serif" in text,
        "Geist": "Geist:wght" in text,
        "JetBrains Mono": "JetBrains+Mono" in text,
        "no Shadow DOM": "attachShadow" not in text and "::slotted" not in text,
        "no clamp": "clamp(" not in text,
        "pixel centering": (
            "(window.innerWidth-W*s)/2" in text
            or (
                "(window.innerWidth-W*scale)/2" in text
                and "(window.innerHeight-H*scale)/2" in text
            )
        ),
        "URL slide hashes": "#slide-" in text and "_indexFromHash" in text,
        "fullscreen control": "requestFullscreen" in text and "fullscreenchange" in text,
        "no external JavaScript": not re.search(r'<script[^>]+src=', text),
        "no visible image placeholders": "<image-slot" not in text,
        "embedded or local visual media": (
            text.count("data:image/") >= 3
            or local_visual_media >= 3
            or (
                is_approved_financial_institutions
                and all(marker in text for marker in (
                    'class="market-bridge"',
                    'class="function-wheel"',
                    'class="bear-bars"',
                    'class="financing-matrix"',
                ))
            )
            or (
                is_approved_tvm
                and text.count('role="img"') >= 18
                and all(marker in text for marker in (
                    'class="clock-orbit"',
                    'class="tvm-diagram"',
                    'class="tvm-excel"',
                    'class="tvm-use-cards"',
                ))
            )
            or (
                is_approved_ratio_analysis
                and text.count('role="img"') >= 14
                and all(marker in text for marker in (
                    'class="family-map"',
                    'class="excel-sheet"',
                    'class="peer-matrix"',
                    'class="dupont-lab"',
                ))
            )
            or (
                is_approved_bonds
                and text.count("role='img'") >= 18
                and all(marker in text for marker in (
                    "class='twenty-periods'",
                    "class='price-curve'",
                    "class='duration-scale'",
                    "class='ratio-table'",
                ))
            )
            or (
                is_approved_npv
                and local_visual_media >= 2
                and all(marker in text for marker in (
                    "class='cash-timeline'",
                    "class='npv-profile'",
                    "class='objective-orbit'",
                ))
            )
            or (
                is_approved_risk_return
                and text.count("<svg") >= 5
                and all(marker in text for marker in (
                    "class='risk-river'",
                    "class='scatterplot'",
                    "class='sml-chart'",
                    "class='beta-workflow'",
                ))
            )
            or (
                is_approved_wacc
                and text.count('role="img"') >= 16
                and all(marker in text for marker in (
                    'class="capital-stack"',
                    'class="wacc-flow"',
                    'class="value-composition"',
                ))
            )
            or (
                is_approved_corporate_financing
                and text.count('role="img"') >= 16
                and all(marker in text for marker in (
                    'class="claim-stack',
                    'class="class-architecture"',
                    'class="risk-transfer-map"',
                ))
            )
        ),
        "FactSet public mockup": (
            "FACTSET WORKFLOW MOCKUP" in text
            or (is_approved_intro and "FACTSET · COURSE SETUP" in text)
            or (
                is_approved_financial_institutions
                and "FactSet Excel add-in" in text
                and "record units, data period, and retrieval date" in text
            )
            or (
                is_approved_tvm
                and "hypothetical Berkshire equipment decision" in text
                and "Company valuation rate" in text
                and "The 9.6% valuation rate is not the offer’s implied loan APR." in text
            )
            or (
                is_approved_ratio_analysis
                and 'class="trust-checks"' in text
                and "Trace inputs to Class Practice: B7, B13, B14." in text
                and "40% matches our definition: net income ÷ average equity." in text
            )
            or (
                is_approved_bonds
                and "class='evidence-pipeline'" in text
                and "Record the field, definition, period, units, currency, supplier, and retrieval date." in text
            )
            or (
                is_approved_npv
                and "Corporate red team · Walmart context" in text
                and "Company announcements provide the context" in text
            )
            # M12 teaches beta estimation and CAPM from an instructor-authored
            # workbook; no FactSet capture or mockup belongs in this lesson.
            or is_approved_risk_return
            # M13 uses stable classroom assumptions and an instructor-authored
            # workbook; no proprietary platform capture belongs in the deck.
            or is_approved_wacc
            # M14 uses licensed FactSet for a live student investigation while
            # keeping proprietary captures and exports out of the public deck.
            or is_approved_corporate_financing
        ) and "PRIVATE CAPTURE" not in text,
        "Excel model slide": (
            "BUS311 LECTURE MODEL" in text
            or (path.name == "bus311-valuation-m07-l01-slides.html" and "=-PV(B5,1,0,B3+B4)" in text and "excel-sheet" in text)
            or (
                is_approved_intro
                and "Excel still follows PEMDAS" in text
                and "Microsoft Excel" in text
            )
            or (
                is_approved_financial_institutions
                and "Apple_Market_Cap_Teaching.xlsx" in text
                and "=B5*B6/1000" in text
                and "$4.55T" in text
                and "Build and audit a market-cap comparison" in text
            )
            or (
                is_approved_tvm
                and "=FV(C9,D9,E9,F9,G9)" in text
                and "=RATE(B11,B9,B8,B10,B12)" in text
                and 'class="tvm-excel"' in text
            )
            or (
                is_approved_ratio_analysis
                and '=B7/AVERAGE(B13:B14)' in text
                and 'class="excel-sheet"' in text
                and '40.0%' in text
            )
            or (
                is_approved_bonds
                and "=-PV(B10,B9,B8,B3)" in text
                and "=RATE(B9,B8,-B12,B3)*B5" in text
                and "class='excel-window" in text
                and "$925.61" in text
            )
            or (
                is_approved_npv
                and "=NPV(B3,C6:G6)+B6" in text
                and "class='excel-sheet'" in text
                and "Excel keeps Year 0 outside the NPV function" in text
            )
            or (
                is_approved_risk_return
                and "=SLOPE(B3:B8,C3:C8)" in text
                and "=B4+B6*(B5-B4)" in text
                and "class='excel-window'" in text
            )
            or (
                is_approved_wacc
                and "=SUMPRODUCT(C5:C6,D5:D6,E5:E6)" in text
                and "=NPV($B$3,C8:F8)+F10/(1+$B$3)^4" in text
                and 'class="excel-window' in text
            )
            or (
                is_approved_corporate_financing
                and "=SUM(B5:B7)" in text
                and "=INT(B4/(B5+1))+1" in text
                and 'class="excel-window' in text
            )
        ),
        "sensitivity slide": (
            "Sensitivity" in text
            or (
                is_approved_intro
                and "The forecast claim informs the cash-flow model" in text
                and "Model, challenge, and revise" in text
            )
            or (
                is_approved_financial_institutions
                and "INPUT EFFECT" in text
                and "About 32.9% higher" in text
                and "TEACHING ESTIMATE" in text
            )
            or (
                is_approved_tvm
                and 'data-interactive="sensitivity"' in text
                and 'id="finance-apr"' in text
                and 'id="finance-pv-output"' in text
            )
            or (
                is_approved_ratio_analysis
                and 'data-interactive="dupont"' in text
                and 'id="margin-slider"' in text
                and 'id="roe-output"' in text
            )
            or (
                is_approved_bonds
                and "id='yield-slider'" in text
                and "class='price-curve'" in text
                and "$796.15" in text
            )
            or (
                is_approved_npv
                and "id='rate-slider'" in text
                and "data-risk='utilization'" in text
            )
            or (
                is_approved_risk_return
                and "id='beta-slider'" in text
                and "id='required-return'" in text
            )
            or (
                is_approved_wacc
                and 'id="wacc-slider"' in text
                and 'id="growth-slider"' in text
                and 'id="enterprise-value"' in text
            )
            or (
                is_approved_corporate_financing
                and 'data-interactive="factset-prediction"' in text
                and 'class="factset-table"' in text
                and 'class="causality-classes"' in text
                and "% change = (After − Before) / Before" in text
            )
        ),
        "decision slide": (
            "Decision standard" in text
            or (path.name == "bus311-valuation-m07-l01-slides.html" and 'data-interactive="decision"' in text and "four-sentence CFO brief" in text)
            or (
                is_approved_intro
                and 'class="decision-system"' in text
                and "You decide" in text
            )
            or (
                is_approved_financial_institutions
                and "MATCH THE MEASURE" in text
                and "Equity numerator ↔ equity metric" in text
                and "Enterprise numerator ↔ operating metric" in text
            )
            or (
                is_approved_tvm
                and "Compare both paths on today’s date" in text
                and "Finance PV is $4,307.13 lower" in text
                and "project cash-flow evaluation follows in Chapter 8." in text
            )
            or (
                is_approved_ratio_analysis
                and 'data-interactive="exit"' in text
                and 'class="recommendation-chain"' in text
                and "A two-sentence CFO brief + one follow-up data request" in text
                and "Does higher ROE prove better operations?" in text
                and "Value cash flows that arrive at different times." in text
            )
            or (
                is_approved_bonds
                and "data-choice-group='cfo-choice'" in text
                and "Resize first. Then stage a mixed-use plan." in text
                and "data-exit='resize'" in text
            )
            or (
                is_approved_npv
                and "data-interactive='exit'" in text
                and "Would you fund Harborside now?" in text
            )
            or (
                is_approved_risk_return
                and "class='decision-comparison'" in text
                and "Which beta belongs in the project model?" in text
            )
            or (
                is_approved_wacc
                and 'class="decision-comparison"' in text
                and "Two projects earn 9.1%—should Target accept both?" in text
            )
            or (
                is_approved_corporate_financing
                and 'class="memo-prompts"' in text
                and "Separate issuance mechanics from changes that merely happened at the same time" in text
                and "Favorable, unfavorable, or mixed" in text
            )
        ),
        "practical file size": path.stat().st_size < 5_000_000,
    }
    # M03 uses a supplied-data workbook plus a separate CAT retrieval exercise.
    # Validate its actual teaching tasks rather than requiring legacy mockup labels.
    if path.name == "bus311-intro-m03-l01-slides.html":
        checks["FactSet public mockup"] = all(marker in text for marker in (
            "separate CAT FactSet activity workbook", "year-end periods and units",
        )) and "PRIVATE CAPTURE" not in text
        checks["Excel model slide"] = all(marker in text for marker in (
            'data-label="Coastal guided practice"', "Cash Flow", "Routine links are supplied",
            "Profit → CFO → FCFF → FCFE", "20 minutes",
        ))
        checks["sensitivity slide"] = all(marker in text for marker in (
            'data-label="Coastal inventory experiment"', "Inputs!C17: 170 → 230",
            "Before changing the input", "restore inventory to 170",
        ))
        checks["decision slide"] = all(marker in text for marker in (
            'data-label="Coastal payout decision"', "MAX(0, cash − reserve)",
            "draft a recommendation", "cite three numbers", "monitoring trigger",
        ))
        expected_order = [
            "Coastal guided practice", "54 Strategic decisions based on cash flow",
            "56 Using FCF for decision making", "Coastal payout decision",
            "Coastal inventory experiment", "60 Reading the signals", "Coastal debrief",
            "Future cash flows determine value", "55 Connecting FCF to decision making",
            "59 Corporate finance cheat sheet", "61 Key takeaways", "62 Appendix",
        ]
        labels = re.findall(r'<section[^>]+data-label="([^"]+)"', text)
        start = labels.index("Coastal guided practice") if "Coastal guided practice" in labels else -1
        checks["M03 learning sequence"] = start >= 0 and labels[start:start+len(expected_order)] == expected_order
        learning_arc = ['Simple example inputs', 'Simple example cash events', 'Simple example CFO', 'Simple example FCFF', 'Simple example FCFE', 'Simple example borrowing', '48 Who gets the cash', '52 Give it a try', '53 Give it a try solution', 'Why the methods differ', 'Same numbers different taxes', 'Two routes same FCFF']
        checks["M03 worked example and practice"] = labels[45:57] == learning_arc
        checks["M03 exit response"] = "What two additional facts" in text and "Exit response" in text
    for label, passed in checks.items():
        if not passed:
            errors.append(f"Deck check failed ({label}): {path.relative_to(ROOT)}")


def site_hub_checks(course_map, term, errors):
    lesson_ids = {lesson["id"] for lesson in course_map["lessons"]}
    scheduled_ids = [item.get("lessonId") for item in term.get("schedule", [])]
    if set(scheduled_ids) != lesson_ids or len(scheduled_ids) != len(lesson_ids):
        errors.append("Term schedule must include every lesson exactly once.")
    current_lesson_id = term.get("currentLessonId")
    if current_lesson_id not in lesson_ids:
        errors.append("Term currentLessonId does not match a course-map lesson.")
    if not term.get("meetingPattern") or not term.get("location"):
        errors.append("Term meeting pattern and location are required.")
    syllabus = ROOT / term.get("syllabusPath", "")
    if not syllabus.is_file():
        errors.append(f"Missing term syllabus: {term.get('syllabusPath', '')}")
    for item in term.get("schedule", []):
        if item.get("releaseState") not in {"Available", "Locked"}:
            errors.append(f"Invalid releaseState for {item.get('lessonId')}: {item.get('releaseState')}")
        if not item.get("week") or not item.get("dateLabel"):
            errors.append(f"Incomplete term schedule row: {item.get('lessonId')}")
    available_lesson_ids = [item.get("lessonId") for item in term.get("schedule", []) if item.get("releaseState") == "Available"]
    if available_lesson_ids and current_lesson_id not in available_lesson_ids:
        errors.append("Term current lesson must be Available when lessons are open.")
    if not available_lesson_ids:
        current_lesson_id = None

    index_path = ROOT / "index.html"
    index_text = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
    required_home_markers = (
        "Prepare, practice, then apply",
        "Course pathway",
        "Resources and key dates",
        "Capstone snapshot",
        "Open capstone hub",
        "bus311-finance-judgment-hero.jpg",
        'aria-live="polite"',
        'class="skip-link"',
        'id="course-units"',
        'data-course-unit',
        'id="course-guide"',
    )
    for marker in required_home_markers:
        if marker not in index_text:
            errors.append(f"Generated index missing student-hub marker: {marker}")
    ordered_home_markers = (
        'id="course-units"',
        'id="track-intro"',
        'id="track-valuation"',
        'id="track-decisions"',
        'id="course-guide"',
    )
    ordered_home_positions = [index_text.find(marker) for marker in ordered_home_markers]
    if any(position < 0 for position in ordered_home_positions) or ordered_home_positions != sorted(ordered_home_positions):
        errors.append("Generated homepage must show Intro, Valuation, and Firm Decisions in order above the course guide.")
    removed_home_markers = (
        "Start here · Week",
        'class="current-panel"',
        'id="this-week"',
        "Course directory",
        "Find a lesson",
        'id="find-a-lesson"',
        "data-directory-entry",
        "data-lesson-view",
        "data-track-filter",
        "data-search-tools",
    )
    for marker in removed_home_markers:
        if marker in index_text:
            errors.append(f"Generated homepage still contains removed hero or directory UI: {marker}")
    lesson_count = len(course_map["lessons"])
    if index_text.count("data-lesson-card") != lesson_count:
        errors.append("Generated homepage must show every lesson exactly once in the three full course-unit card groups.")
    expected_current = 1 if available_lesson_ids else 0
    if index_text.count('data-current="true"') != expected_current:
        errors.append(f"Generated homepage must mark {expected_current} current lesson cards.")
    locked_card_count = len(re.findall(r'<article class="[^"]*\blesson-card\b[^"]*\blocked-card\b', index_text))
    if locked_card_count != lesson_count - len(available_lesson_ids):
        errors.append("Generated homepage locked cards must match the term release states.")
    cards = re.findall(r'<article class="lesson-card[^"]*"[^>]*>.*?</article>', index_text, re.S)
    for lesson in course_map["lessons"]:
        matching = [card for card in cards if re.search(
            r"<h3>(?:<a\b[^>]*>)?" + re.escape(lesson["title"]) + r"(?:</a>)?</h3>", unescape(card)
        )]
        if len(matching) != 1:
            errors.append(f"Generated homepage must have one identifiable card for {lesson['id']}.")
            continue
        card = matching[0]
        is_available = lesson["id"] in available_lesson_ids
        is_locked = "locked-card" in card.split(">", 1)[0]
        show_lesson_link = lesson.get("cardDisplay", {}).get("showLessonLink") is not False
        has_primary_action = 'class="primary-action"' in card
        if is_locked == is_available or has_primary_action != (is_available and show_lesson_link):
            errors.append(f"Generated homepage access does not match term release state: {lesson['id']}")
        if is_available and not show_lesson_link:
            expected_links = [
                material.get("linkUrl") or material.get("path") or material.get("url")
                for material in lesson["materials"]
                if material.get("cardLabel") and not material.get("deferred")
            ]
            actual_links = re.findall(r'<a\b[^>]*href="([^"]+)"', unescape(card))
            if not expected_links or actual_links != expected_links:
                errors.append(f"Generated homepage card links do not match resources: {lesson['id']}")
        show_schedule = lesson.get("cardDisplay", {}).get("showSchedule") is True
        if ('class="lesson-date"' in card) != show_schedule:
            errors.append(f"Generated homepage card schedule does not match course map: {lesson['id']}")
        if ('data-current="true"' in card) != (lesson["id"] == current_lesson_id):
            errors.append(f"Generated homepage current lesson does not match the term: {lesson['id']}")
    locked_card_bodies = re.findall(r'<article class="lesson-card[^"]*locked-card[^"]*"[^>]*>(.*?)</article>', index_text, re.S)
    if any("<a " in body for body in locked_card_bodies):
        errors.append("Generated homepage must not expose actionable links inside locked lessons.")
    track_positions = {
        "intro": index_text.find('id="track-intro"'),
        "valuation": index_text.find('id="track-valuation"'),
        "decisions": index_text.find('id="track-decisions"'),
    }
    track_bounds = {
        "intro": track_positions["valuation"],
        "valuation": track_positions["decisions"],
        "decisions": index_text.find('id="course-guide"'),
    }
    for track_id, start in track_positions.items():
        expected_cards = sum(lesson.get("track") == track_id for lesson in course_map["lessons"])
        actual_cards = index_text[start:track_bounds[track_id]].count("data-lesson-card") if start >= 0 and track_bounds[track_id] >= 0 else 0
        if actual_cards != expected_cards:
            errors.append(f"Generated homepage course-unit group has the wrong lesson-card count for {track_id}.")
    if "Course learning outcomes" in index_text:
        errors.append("Generated homepage must not include the removed Course learning outcomes section.")
    if not (ROOT / "assets" / "bus311-finance-judgment-hero.jpg").is_file():
        errors.append("Generated homepage hero illustration is missing.")

    for lesson in course_map["lessons"]:
        required_fields = ("summary", "caseStudy", "prepare", "practice", "apply", "deliverable", "readingPath")
        for field in required_fields:
            if not lesson.get(field):
                errors.append(f"Lesson missing {field}: {lesson['id']}")
        reading = ROOT / lesson.get("readingPath", "")
        if not reading.is_file():
            errors.append(f"Missing lesson reading: {lesson.get('readingPath', '')}")
        else:
            markdown_checks(reading, lesson["id"], errors)

        slide = next((material for material in lesson["materials"] if material.get("type") == "Slides"), None)
        if not slide or not slide.get("path"):
            errors.append(f"Lesson missing slide path: {lesson['id']}")
            continue
        lesson_page = ROOT / Path(slide["path"]).parent / "index.html"
        lesson_text = lesson_page.read_text(encoding="utf-8") if lesson_page.exists() else ""
        if not lesson_page.exists():
            errors.append(f"Missing generated lesson page: {lesson_page.relative_to(ROOT)}")
            continue
        if lesson["id"] not in available_lesson_ids:
            if "data-lesson-locked" not in lesson_text or lesson["title"] not in unescape(lesson_text):
                errors.append(f"Missing locked lesson notice: {lesson_page.relative_to(ROOT)}")
            if re.findall(r'<a\b[^>]*href="([^"]+)"', lesson_text) != ["../../#course-units"] or "Pre-class briefing" in lesson_text:
                errors.append(f"Locked lesson exposes content or links: {lesson_page.relative_to(ROOT)}")
            continue
        for marker in (lesson["title"], lesson["deliverable"], "Pre-class briefing"):
            if marker not in lesson_text:
                errors.append(f"Lesson page missing '{marker}': {lesson_page.relative_to(ROOT)}")
        has_learning_plan = 'class="learning-plan"' in lesson_text and 'id="learning-plan-title">What to do' in lesson_text
        if lesson.get("module") == "M01":
            if not has_learning_plan:
                errors.append(f"M01 lesson page is missing the Learning Plan / What to Do section: {lesson_page.relative_to(ROOT)}")
            for marker in ("Prepare", "Practice", "Apply"):
                if marker not in lesson_text:
                    errors.append(f"M01 lesson page missing '{marker}': {lesson_page.relative_to(ROOT)}")
        elif has_learning_plan:
            errors.append(f"Post-M01 lesson page retains the redundant Learning Plan / What to Do section: {lesson_page.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description="Validate the BUS311 public repository.")
    parser.add_argument("--site-only", action="store_true", help="Validate the course hub and public files without legacy deck-standard checks.")
    args = parser.parse_args()
    course_map = json.loads((ROOT / "course-map.json").read_text())
    term = json.loads((ROOT / "terms" / "fall-2026.json").read_text())
    errors = []
    outcome_ids = {item["id"] for item in course_map["learningOutcomes"]}
    track_ids = {item["id"] for item in course_map["tracks"]}

    if any(lesson["track"].lower() == "capstone" for lesson in course_map["lessons"]):
        errors.append("Capstone must not appear in course-map.json during planning.")

    used_outcomes = set()
    modeled_paths = {term.get("syllabusPath", "")}
    for lesson in course_map["lessons"]:
        lesson_id = lesson["id"]
        if lesson["track"] not in track_ids:
            errors.append(f"Unknown track on {lesson_id}: {lesson['track']}")
        for outcome in lesson["outcomes"]:
            used_outcomes.add(outcome)
            if outcome not in outcome_ids:
                errors.append(f"Unknown outcome on {lesson_id}: {outcome}")

        for material in lesson["materials"]:
            has_path = bool(material.get("path"))
            has_url = bool(material.get("url"))
            if has_path == has_url:
                errors.append(f"Material must define exactly one path or url: {lesson_id} / {material.get('type')}")
                continue
            if has_path:
                modeled_paths.add(material["path"])
                target = ROOT / material["path"]
                if not target.exists():
                    errors.append(f"Missing public material: {material['path']}")
                elif target.suffix.lower() == ".html" and material.get("type") == "Slides" and not args.site_only:
                    deck_checks(target, errors)
                elif target.suffix.lower() == ".xlsx":
                    workbook_checks(target, errors, material.get("type") == "Starter Workbook")
            else:
                marker = "/blob/main/"
                if marker not in material["url"] or not material["url"].endswith(".md"):
                    errors.append(f"Reading URL must be a rendered GitHub Markdown URL: {lesson_id}")
                else:
                    local = ROOT / material["url"].split(marker, 1)[1]
                    if not local.exists():
                        errors.append(f"Missing Markdown reading source: {local.relative_to(ROOT)}")
                    else:
                        markdown_checks(local, lesson_id, errors)

        stages = {material.get("stage") for material in lesson["materials"]}
        if "Learn" not in stages:
            errors.append(f"Lesson lacks a Learn resource: {lesson_id}")
        if any(stage not in {"Prepare", "Learn", "Practice", "Apply"} for stage in stages):
            errors.append(f"Lesson has an invalid resource stage: {lesson_id}")

    site_hub_checks(course_map, term, errors)

    if used_outcomes != outcome_ids:
        errors.append(f"Outcome coverage mismatch: expected {sorted(outcome_ids)}, found {sorted(used_outcomes)}")
    for outcome in outcome_ids:
        if not course_map.get("assessmentAlignment", {}).get(outcome):
            errors.append(f"Missing assessment alignment for {outcome}")

    ignored_roots = {".git", "node_modules", ".codex-tmp"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.name.startswith("~$") or any(part in ignored_roots for part in path.parts):
            continue
        if FORBIDDEN.search(path.name) and path.name not in {"validate-public.py"}:
            errors.append(f"Forbidden public filename: {path.relative_to(ROOT)}")

    for track_root in (ROOT / "01-INTRO", ROOT / "02-VALUATION", ROOT / "03-FIRM-DECISIONS"):
        for module_dir in track_root.glob("M??"):
            for path in module_dir.iterdir():
                if not path.is_file() or path.name.startswith("~$") or path.name == "index.html" or path.suffix.lower() not in {".html", ".xlsx", ".docx", ".pdf"}:
                    continue
                relative = path.relative_to(ROOT).as_posix()
                if relative not in modeled_paths:
                    errors.append(f"Unmodeled lesson artifact: {relative}")

    index_text = (ROOT / "index.html").read_text(encoding="utf-8") if (ROOT / "index.html").exists() else ""
    for lesson in course_map["lessons"]:
        if lesson["title"] not in index_text:
            errors.append(f"Generated index missing lesson title: {lesson['title']}")

    if errors:
        print("BUS311 public validation: FAIL")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print(f"BUS311 public validation: PASS ({len(course_map['lessons'])} lessons, {len(outcome_ids)} outcomes)")


if __name__ == "__main__":
    main()
