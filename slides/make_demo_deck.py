"""Builds the product demo deck (PPTX) from app screenshots.

Run: .venv/bin/python slides/make_demo_deck.py <screenshot_dir>
Writes slides/CampusFest_Growth_Center_Demo_Suman_Kumar.pptx
"""
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

SHOTS = Path(sys.argv[1])
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "CampusFest_Growth_Center_Demo_Suman_Kumar.pptx"
CROP = ROOT / "demo_shots"
CROP.mkdir(exist_ok=True)

NAVY, INDIGO, PINK, GREEN, AMBER = "14213D", "4F46E5", "DB2777", "059669", "D97706"
INK, SOFT, TINT, WHITE, LINE = "14213D", "4A5568", "EEF0FF", "FFFFFF", "E2E8F0"
LINK = "https://growth-center-risa-labs.streamlit.app/"
REPO = "github.com/sktechno7102003/growth-center"


def rgb(h):
    return RGBColor.from_string(h)


def crop(name, top=0, bottom=2000, left=760, right=3200):
    """Drop the sidebar (and optionally top/bottom) so the content is readable."""
    out = CROP / f"{name}.png"
    Image.open(SHOTS / f"{name}.png").crop((left, top, right, bottom)).save(out)
    return out


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def box(slide, x, y, w, h, fill=None, shape=MSO_SHAPE.RECTANGLE, line=None, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    """runs: str or list of paragraphs; each paragraph a str or list of (text, {opts})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        for seg in (para if isinstance(para, list) else [(para, {})]):
            t, o = seg if isinstance(seg, tuple) else (seg, {})
            r = p.add_run(); r.text = t
            f = r.font
            f.name = "Calibri"; f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False); f.color.rgb = rgb(o.get("color", color))
            if o.get("link"):
                r.hyperlink.address = o["link"]
    return tb


def pic(slide, path, x, y, w=None, h=None, border=True):
    im = Image.open(path)
    ar = im.width / im.height
    if w and not h:
        h = w / ar
    if h and not w:
        w = h * ar
    if w / h > ar:          # fit inside the box
        w = h * ar
    else:
        h = w / ar
    if border:
        frame = box(slide, x - 0.06, y - 0.06, w + 0.12, h + 0.12, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=LINE)
        frame.adjustments[0] = 0.03
    p = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return p, w, h


def header(slide, step, title, color=INDIGO):
    pill = box(slide, 0.6, 0.42, 2.3, 0.4, fill=color, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    pill.adjustments[0] = 0.5
    text(slide, 0.6, 0.42, 2.3, 0.4, step, size=13, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.6, 0.95, 12.1, 0.8, title, size=30, bold=True)
    text(slide, 9.3, 0.47, 3.45, 0.35, "Growth Center demo · Suman Kumar", size=11, color=SOFT, align=PP_ALIGN.RIGHT)


def callouts(slide, x, y, w, items, gap=0.22, color=PINK):
    """Numbered callouts: (header, body). Returns the y after the last one."""
    for i, (h, b) in enumerate(items, 1):
        c = box(slide, x, y + 0.02, 0.42, 0.42, fill=color, shape=MSO_SHAPE.OVAL)
        text(slide, x, y + 0.02, 0.42, 0.42, str(i), size=14, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        import math
        tw = w - 0.58
        hl = math.ceil(len(h) / max(8, tw * 9.0))      # 16pt bold header lines
        bl = math.ceil(len(b) / max(10, tw * 10.0))    # 14pt body lines
        hgt = 0.08 + 0.32 * hl + 0.27 * bl
        text(slide, x + 0.58, y, w - 0.58, hgt, [[(h, {"bold": True, "size": 16})], [(b, {"size": 14, "color": SOFT})]])
        y += hgt + gap
    return y


def content_slide(step, title, shot, items, notes, crop_args=None, color=INDIGO):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 13.333, 7.5, fill=WHITE)
    header(s, step, title, color)
    path = crop(shot, **(crop_args or {}))
    _, w, h = pic(s, path, 0.66, 1.95, w=8.1, h=5.05)
    callouts(s, 0.66 + w + 0.45, 2.0, 12.73 - (0.66 + w + 0.45), items)
    s.notes_slide.notes_text_frame.text = notes
    return s


# ------------------------------------------------------------------ 1. title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=NAVY)
text(s, 0.8, 0.8, 11, 0.4, "RISA LABS · GROWTH APM ASSIGMENT · CHALLENGE A".replace("ASSIGMENT", "ASSIGNMENT"), size=14, color="A5B4FC", bold=True)
text(s, 0.8, 1.35, 11.8, 0.9, "Growth Center: product demo", size=44, color=WHITE, bold=True)
text(s, 0.8, 2.45, 11.5, 0.9, "The command center a festival growth team would use to measure, diagnose, decide and act, with an AI copilot that answers from live data.",
     size=20, color="CBD5E1")
text(s, 0.8, 3.45, 11.5, 0.45, [[("Suman Kumar", {"bold": True, "color": WHITE}), ("   ·   Live app: ", {"color": "CBD5E1"}),
                                  (LINK, {"color": "F9A8D4", "link": LINK})]], size=18)
stats = [("7", "pages: measure,\ndiagnose, decide, act"), ("16", "AI tools, every number\ntraced to data"),
         ("21/21", "metric tests\npassing"), ("17/18", "live copilot\neval cases")]
for i, (n, l) in enumerate(stats):
    x = 0.8 + i * 3.0
    card = box(s, x, 4.55, 2.75, 1.95, fill="1E2B55", shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    card.adjustments[0] = 0.08
    text(s, x + 0.3, 4.75, 2.3, 0.85, n, size=40, color="F9A8D4" if i % 2 else "A5B4FC", bold=True)
    text(s, x + 0.3, 5.6, 2.3, 0.8, l, size=14, color="CBD5E1")
s.notes_slide.notes_text_frame.text = ("This deck walks through one complete workflow in the Growth Center, using real screenshots of the deployed app. "
                                       "Every number comes from the 2025 attendee dataset after deduplication and filtering to external, verified visitors.")

# ------------------------------------------------------------------ 2. workflow
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=WHITE)
header(s, "THE WORKFLOW", "One loop from insight to action, in six steps")
steps = [("Spot", "Command Center shows\nwe are 150 short", INDIGO), ("Explain", "Campaigns and\nDiagnostics show why", "7C3AED"),
         ("Re-plan", "Planner re-allocates\nthe budget instantly", "0EA5E9"), ("Ask AI", "Copilot answers with\ntraced numbers", PINK),
         ("Act", "AI proposes a task,\nyou confirm", AMBER), ("Track", "KPI before vs after\nthe task", GREEN)]
for i, (t, d, c) in enumerate(steps):
    x = 0.66 + i * 2.07
    circ = box(s, x + 0.45, 2.3, 0.95, 0.95, fill=c, shape=MSO_SHAPE.OVAL)
    text(s, x + 0.45, 2.3, 0.95, 0.95, str(i + 1), size=28, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < len(steps) - 1:
        arr = box(s, x + 1.55, 2.62, 0.55, 0.32, fill="CBD5E1", shape=MSO_SHAPE.RIGHT_ARROW)
    text(s, x, 3.45, 1.85, 0.45, t, size=20, bold=True, align=PP_ALIGN.CENTER, color=c)
    text(s, x, 3.95, 1.85, 0.9, d, size=14, color=SOFT, align=PP_ALIGN.CENTER)
panel = box(s, 0.66, 5.25, 12.0, 1.55, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
panel.adjustments[0] = 0.1
text(s, 1.0, 5.45, 11.4, 1.2, [[("Why it matters: ", {"bold": True, "color": INDIGO}),
      ("the dashboard, the planner and the copilot all read one metric engine, so their numbers never disagree. "
       "A sidebar date replays any day of the campaign with no future data leaking in, and every edit to the data recalculates everything.", {})]], size=16)
s.notes_slide.notes_text_frame.text = "The next slides follow these six steps in order, each with a screenshot from the live app."

# ------------------------------------------------------------------ 3-13 content
content_slide("STEP 1 · SPOT", "Command Center: 150 short, and the waterfall says why",
              "01_command_center",
              [("2,050 of 2,200 visitors", "KPI cards track every target: visitors, registrations, identified people and spend vs budget."),
               ("The gap is registrations", "Waterfall: −275 from registration volume, 0 from show-up, +125 walk-ins."),
               ("Pacing and budget", "Cumulative registrations vs target pace, and spend vs the ₹3L budget.")],
              "The Command Center answers 'where do we stand' in one screen. The waterfall decomposes the gap: registrations were 400 short of goal, which at the planned 68.75% show-up costs 275 visitors; show-up itself was on plan.",
              crop_args={"bottom": 1700})
content_slide("STEP 1 · REPLAY", "Snapshot date: replay the campaign as it was on 1 March",
              "02_replay_1mar",
              [("Projection, not actuals", "Before the event, visitors show as a run-rate projection: 1,810."),
               ("Right target version", "The launch plan (1,800 visitors, ₹2.4L) applies until it was revised on 15 March."),
               ("No future leakage", "Nothing recorded after the selected day is counted, on any page or in the copilot.")],
              "Clicking 1 Mar in the sidebar replays the whole app on that date. This is how the team would have run the campaign live, and it proves the data handling: snapshots respect the end-of-day cutoff in IST.",
              crop_args={"bottom": 1700})
content_slide("STEP 2 · EXPLAIN", "Campaigns: Scale / Keep / Change / Stop, with the reason",
              "03_campaigns_flags",
              [("Flags with reasons", "Paid Social: ₹274 per visitor, 192% of blended → Stop / cut."),
               ("Spend share vs result share", "Paid Social + Creators: 56% of spend, 25% of visitors."),
               ("Efficiency matrix", "Cost per visitor vs show-up places each campaign in Scale, Fix or Cut.")],
              "Thresholds are explicit: stop at 150% of blended cost, change at 120–150% or when show-up is under 60%, scale at 80% or less. The campaign plan below this table is editable, and each change is logged as a decision.",
              crop_args={"bottom": 1700})
content_slide("STEP 2 · DIAGNOSE", "Diagnostics: find the stage where each campaign leaks",
              "05_diagnostics",
              [("Bottleneck heatmap", "Paid Social and Creators lose half their registrants before the gate."),
               ("Weekly trends", "Paid Social's cost per registration rose after February: ad fatigue."),
               ("What changed", "Pick two dates to see which campaigns drove the new registrations.")],
              "Diagnostics explains a number instead of just reporting it: stage conversion per campaign, weekly cost trends, a two-date comparison, cohort show-up by registration week, and nurture email engagement.",
              crop_args={"bottom": 1700})
content_slide("STEP 3 · RE-PLAN", "Budget Planner: cut to ₹2L, get a new plan instantly",
              "06_planner_200k",
              [("Range, not one number", "₹2L → P50 2,243 visitors; P10 2,063, P90 2,463."),
               ("Re-allocation pays", "Same ₹2L at the 2025 mix gives only 1,718."),
               ("Diminishing returns", "Response curves per channel with spend caps; tornado shows the riskiest assumption.")],
              "The planner is how the product answers 'what if the constraint changes'. It optimises in ₹1,000 steps by marginal visitors, runs 2,000 Monte Carlo simulations, and the allocation can be saved to the campaign plan.",
              color="0EA5E9", crop_args={"bottom": 1700})
content_slide("STEP 4 · ASK AI", "AI Copilot: a grounded answer, with every calculation traced",
              "08_copilot_answer",
              [("Answers from live data", "Recommends cutting Paid Social, using the same metrics as the dashboard."),
               ("How this was calculated", "Expand to see each tool call, its inputs and its result."),
               ("Follow-ups work", "“And its show-up rate?” → 50%, from the conversation context.")],
              "The copilot runs on Groq with 16 tools over the metric engine. It never does arithmetic in its head; a calculate tool handles derived numbers, and a planner tool answers any what-if.",
              color=PINK)
content_slide("STEP 4 · HONESTY", "When the data cannot answer, the copilot says so",
              "10_copilot_cannot_answer",
              [("“How many visitors were female?”", "There is no gender field, so it says it cannot answer."),
               ("Says what is needed", "It names the data that would be required to answer."),
               ("Before the event", "Asked about attendance on 1 March, it says nobody has attended yet.")],
              "Known gaps (no demographics, revenue, college or capacity data) live in a tool the copilot checks. Earlier testing caught it calling confirmed registrations 'attendees' before the event; a data-level guard fixed that.",
              color=PINK, crop_args={"top": 950, "bottom": 1960})
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=WHITE)
header(s, "STEP 5 · ACT", "The copilot proposes; nothing is saved until you confirm", AMBER)
p1 = crop("11_copilot_proposal", top=300, bottom=1900)
p2 = crop("12_copilot_confirmed", top=900, bottom=1900)
_, w1, h1 = pic(s, p1, 0.66, 1.95, w=6.0, h=4.3)
_, w2, h2 = pic(s, p2, 7.05, 1.95, w=5.65, h=4.3)
text(s, 0.66, 1.95 + h1 + 0.2, 6.0, 0.7, [[("1  Proposal: ", {"bold": True, "color": AMBER}),
     ("owner Nisha Rao, due date, KPI, reason. Unknown owners or campaigns are rejected.", {"color": SOFT})]], size=15)
text(s, 7.05, 1.95 + h2 + 0.2, 5.65, 0.7, [[("2  Confirm: ", {"bold": True, "color": AMBER}),
     ("only the Confirm button writes to the database.", {"color": SOFT})]], size=15)
s.notes_slide.notes_text_frame.text = "Write actions (create task, update task, change campaign status, log decision) are proposals. The UI shows Confirm and Cancel; only Confirm saves."
content_slide("STEP 6 · TRACK", "Tasks: the confirmed task lands with an owner and KPI",
              "13_tasks_board",
              [("Kanban board", "To do / In progress / Done, overdue tasks flagged, copilot tasks marked."),
               ("Action → result", "Each task's KPI: 14 days before vs after its baseline, so totals can't fake progress."),
               ("Decision log", "Every scale, stop or budget change is recorded with its evidence.")],
              "Task #4 was created by the copilot on the previous slide. The action-to-result view compares per-day and period metrics, not cumulative totals, and is explicit that it is not causal proof.",
              color=GREEN, crop_args={"bottom": 1700})
content_slide("DATA YOU CAN TRUST", "Data & Quality: cleaning, known gaps and live edits",
              "15_data_quality",
              [("Cleaning report", "Duplicates removed (2 / 4 / 20), 60 internal/staff/test people excluded."),
               ("Known gaps listed", "No demographics, revenue or capacity data; reach is not unique people."),
               ("Change the data", "Edit or upload campaign data and every page and the copilot recalculate.")],
              "Reviewers can test changed data here: edit a spend row, save, and the dashboard, planner and copilot all reflect it. A reset button restores the original source pack.",
              color=NAVY, crop_args={"bottom": 1700})

# ------------------------------------------------------------------ closing
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=NAVY)
text(s, 0.8, 0.8, 11, 0.4, "TRY IT YOURSELF", size=14, color="A5B4FC", bold=True)
text(s, 0.8, 1.3, 11.8, 1.0, "Open the live app and run this 3-minute test", size=38, color=WHITE, bold=True)
tests = ["Command Center: read the waterfall (why we missed the goal)",
         "Sidebar → 1 Mar: the whole app replays that day",
         "Budget Planner → 200000: instant re-plan with a range",
         "Data & Quality → edit a spend row → Save: everything recalculates",
         "Copilot: “Which campaign should we cut?”, then “And its show-up rate?”",
         "Copilot: “How many visitors were female?” → honest “cannot answer”",
         "Copilot: “Create a task for the weakest campaign’s owner” → Confirm"]
for i, t in enumerate(tests):
    y = 2.45 + i * 0.52
    box(s, 0.8, y + 0.04, 0.36, 0.36, fill="DB2777" if i >= 4 else INDIGO, shape=MSO_SHAPE.OVAL)
    text(s, 0.8, y + 0.04, 0.36, 0.36, str(i + 1), size=12, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 1.35, y + 0.02, 10.5, 0.45, t, size=17, color="E2E8F0")
text(s, 0.8, 6.3, 11.8, 0.8, [[("Live app: ", {"color": "CBD5E1"}), (LINK, {"color": "F9A8D4", "link": LINK, "bold": True})],
                              [("Code and README: ", {"color": "CBD5E1"}), (REPO, {"color": "F9A8D4", "link": "https://" + REPO})]], size=16)
s.notes_slide.notes_text_frame.text = "The first load can take about 30 seconds while the free Streamlit server wakes up."

prs.save(OUT)
print("saved", OUT, len(prs.slides._sldIdLst), "slides")
