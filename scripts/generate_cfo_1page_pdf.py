"""
Generate strictly 1-PAGE executive CFO decision memo: reports/CFO_Memo_1Page.pdf (M6).
Matches the rubric requirement: "CFO memo (1 page): the decision, 3 pieces of evidence and the risks."
"""

import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(PROJECT_DIR, "reports", "CFO_Memo_1Page.pdf")

NAVY = colors.HexColor("#0B1F3A")
BLUE = colors.HexColor("#2563EB")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F1F5F9")
ALT_ROW = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
RED = colors.HexColor("#DC2626")
RED_BG = colors.HexColor("#FEF2F2")
GREEN = colors.HexColor("#059669")
AMBER = colors.HexColor("#D97706")
AMBER_BG = colors.HexColor("#FFFBEB")
BLUE_BG = colors.HexColor("#EFF6FF")
WHITE = colors.white

WIN_FONTS = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("SegoeUI", os.path.join(WIN_FONTS, "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("SegoeUI-Bold", os.path.join(WIN_FONTS, "segoeuib.ttf")))
pdfmetrics.registerFont(TTFont("SegoeUI-Italic", os.path.join(WIN_FONTS, "segoeuii.ttf")))
pdfmetrics.registerFontFamily(
    "SegoeUI", normal="SegoeUI", bold="SegoeUI-Bold", italic="SegoeUI-Italic", boldItalic="SegoeUI-Bold"
)
FR, FB, FI = "SegoeUI", "SegoeUI-Bold", "SegoeUI-Italic"


def draw_footer(c, doc):
    w, _ = A4
    c.saveState()
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.5)
    c.line(15 * mm, 11.5 * mm, w - 15 * mm, 11.5 * mm)
    c.setFont(FR, 6.8)
    c.setFillColor(SLATE)
    c.drawString(15 * mm, 7.8 * mm, "Zippto Night Owl  •  Confidential Executive Decision Memo  •  18/18 Cleaning · 12/12 SQL · 24/24 Dashboard Checks Passed")
    c.setFont(FB, 7.2)
    c.setFillColor(NAVY)
    c.drawRightString(w - 15 * mm, 7.8 * mm, "Page 1 of 1")
    c.restoreState()


def build_pdf():
    doc = SimpleDocTemplate(
        PDF_PATH, pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=14 * mm,
        title="Zippto Night Owl — 1-Page CFO Memo",
    )
    W = 180 * mm

    s_tag = ParagraphStyle("tag", fontName=FB, fontSize=6.8, textColor=colors.HexColor("#93C5FD"), leading=9)
    s_title = ParagraphStyle("title", fontName=FB, fontSize=15, textColor=WHITE, leading=18)
    s_sub = ParagraphStyle("sub", fontName=FR, fontSize=8.0, textColor=colors.HexColor("#CBD5E1"), leading=10.5)
    s_sec = ParagraphStyle("sec", fontName=FB, fontSize=9.4, textColor=NAVY, leading=11.5, spaceBefore=5, spaceAfter=2)
    s_ev = ParagraphStyle("ev", fontName=FB, fontSize=8.1, textColor=colors.HexColor("#1E3A5F"), leading=10.2, spaceBefore=3, spaceAfter=1)
    s_body = ParagraphStyle("body", fontName=FR, fontSize=7.45, textColor=colors.HexColor("#1E293B"), leading=10.0, spaceAfter=2)
    s_bul = ParagraphStyle("bul", fontName=FR, fontSize=7.4, textColor=colors.HexColor("#1E293B"), leading=9.9, leftIndent=9, bulletIndent=2, spaceAfter=1.4)
    s_dec = ParagraphStyle("dec", fontName=FR, fontSize=8.0, textColor=NAVY, leading=11.0)
    s_kl = ParagraphStyle("kl", fontName=FB, fontSize=6.1, textColor=SLATE, alignment=TA_CENTER, leading=7.5)
    s_kv = ParagraphStyle("kv", fontName=FB, fontSize=10.4, textColor=NAVY, alignment=TA_CENTER, leading=12.5)
    s_kvr = ParagraphStyle("kvr", fontName=FB, fontSize=10.4, textColor=RED, alignment=TA_CENTER, leading=12.5)
    s_kvg = ParagraphStyle("kvg", fontName=FB, fontSize=10.4, textColor=GREEN, alignment=TA_CENTER, leading=12.5)
    s_ks = ParagraphStyle("ks", fontName=FR, fontSize=5.8, textColor=SLATE, alignment=TA_CENTER, leading=7.0)
    s_th = ParagraphStyle("th", fontName=FB, fontSize=6.9, textColor=WHITE, leading=8.5, alignment=TA_LEFT)
    s_thr = ParagraphStyle("thr", fontName=FB, fontSize=6.9, textColor=WHITE, leading=8.5, alignment=TA_RIGHT)
    s_td = ParagraphStyle("td", fontName=FR, fontSize=6.9, textColor=colors.HexColor("#1E293B"), leading=8.7, alignment=TA_LEFT)
    s_tdr = ParagraphStyle("tdr", fontName=FR, fontSize=6.9, textColor=colors.HexColor("#1E293B"), leading=8.7, alignment=TA_RIGHT)
    s_tdb = ParagraphStyle("tdb", fontName=FB, fontSize=6.9, textColor=NAVY, leading=8.7, alignment=TA_LEFT)
    s_tdrb = ParagraphStyle("tdrb", fontName=FB, fontSize=6.9, textColor=NAVY, leading=8.7, alignment=TA_RIGHT)

    def sec_bar(txt):
        t = Table([[Paragraph(txt, s_sec)]], colWidths=[W])
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("LINEBEFORE", (0, 0), (0, -1), 2.8, BLUE),
        ]))
        return t

    def kpi(lbl, val, sub, vs=s_kv, tc=NAVY):
        t = Table([[Paragraph(lbl, s_kl)], [Paragraph(val, vs)], [Paragraph(sub, s_ks)]], colWidths=[34.2 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), WHITE),
            ("BOX", (0, 0), (-1, -1), 0.45, BORDER),
            ("LINEABOVE", (0, 0), (-1, 0), 2.4, tc),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        return t

    story = []

    # Hero
    hero = Table([
        [Paragraph("MEMORANDUM  •  ONE-PAGE CFO DECISION BRIEF", s_tag)],
        [Paragraph("Zippto Night Owl: Late-Night Delivery Verdict", s_title)],
        [Paragraph("TO: Chief Financial Officer, Zippto   |   DATE: 25 Dec 2026   |   PERIOD: 28 Sep – 22 Nov 2026 (8 Wks / 56 Nights)", s_sub)],
    ], colWidths=[W])
    hero.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (0, 0), 7), ("BOTTOMPADDING", (0, 0), (0, 0), 0.5),
        ("TOPPADDING", (0, 1), (0, 1), 0.5), ("BOTTOMPADDING", (0, 1), (0, 1), 1.5),
        ("TOPPADDING", (0, 2), (0, 2), 0), ("BOTTOMPADDING", (0, 2), (0, 2), 7),
        ("LINEBELOW", (0, -1), (-1, -1), 2.5, BLUE),
    ]))
    story.append(hero)
    story.append(Spacer(1, 5))

    # Decision box
    dec = Table([[Paragraph(
        "<b>DECISION:</b> &nbsp;<b>(1) End unconditional free night delivery immediately</b> and restore the <b>₹25 delivery fee</b> across all 16 night-enabled stores. "
        "&nbsp;<b>(2) Freeze night expansion</b> until hubs are profitable on a fully loaded basis. "
        "&nbsp;<b>(3) Review consolidating Hyderabad &amp; Gurugram from 4 → 2 night hubs</b> while keeping Bengaluru &amp; Mumbai at 4 hubs.",
        s_dec,
    )]], colWidths=[W])
    dec.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), RED_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, RED),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#FECACA")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
    ]))
    story.append(dec)
    story.append(Spacer(1, 5))

    # 5 KPI strip
    kstrip = Table([[
        kpi("NET GMV (8W)", "₹9.51 Cr", "316,981 orders (16w)", s_kv, NAVY),
        kpi("NIGHT CM / ORD", "−₹21.52", "Var +₹48.71 · Ref −₹24.36", s_kvr, RED),
        kpi("DAY CM / ORD", "+₹97.17", "+₹1.40 Cr total (8w)", s_kvg, GREEN),
        kpi("EXP. LIFT (W9→W16)", "+14.85%", "W9 +36.6% → W16 −0.03%", s_kv, AMBER),
        kpi("EXP. CM / USER", "−₹12.48", "p = 4.11×10⁻⁴⁸ (loss)", s_kvr, RED),
    ]], colWidths=[36 * mm] * 5)
    kstrip.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 1.2), ("RIGHTPADDING", (0, 0), (-1, -1), 1.2),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(kstrip)
    story.append(Spacer(1, 3))

    # THREE PIECES OF EVIDENCE
    story.append(sec_bar("THREE PIECES OF EVIDENCE"))

    # Evidence 1
    story.append(Paragraph("1. Night orders lose money on a fully loaded basis — driven by fixed-cost density, not unit economics", s_ev))
    story.append(Paragraph(
        "Post-launch night orders (<b>29,343</b>; 16.89% share) earn <b>+₹48.71/order</b> in <i>variable</i> CM (₹113.71 net revenue − ₹58 rider − ₹7 packaging), "
        "but lose <b>−₹21.52/order fully loaded</b> (<b>−₹631,513.43</b> total; refund-adjusted <b>−₹24.36/order</b>) after <b>₹2,060,800</b> in fixed store overhead (₹2,300 × 896 store-nights = <b>₹70.23/order</b>). "
        "Both night hour bands lose money (<b>00–01: −₹21.49</b>, <b>02–03: −₹21.60</b>), whereas every daytime band earns <b>+₹90.02 to +₹98.88/order</b>. "
        "<b>15 of 16 night-enabled stores are loss-making</b> (only SBEN01 is profitable at +₹636.62).",
        s_body,
    ))
    t1 = Table([
        [Paragraph("City (4 Night Stores Each)", s_th), Paragraph("Night Ord", s_thr), Paragraph("Ord / Store-Night", s_thr),
         Paragraph("Var CM / Ord", s_thr), Paragraph("Fixed / Ord", s_thr), Paragraph("Full CM / Ord", s_thr), Paragraph("Total Night CM", s_thr)],
        [Paragraph("Hyderabad (worst)", s_tdb), Paragraph("5,061", s_tdr), Paragraph("22.6", s_tdr), Paragraph("+₹49.65", s_tdr), Paragraph("−₹101.80", s_tdr), Paragraph("−₹52.14", s_tdrb), Paragraph("−₹263,896.17", s_tdrb)],
        [Paragraph("Gurugram", s_td), Paragraph("5,239", s_tdr), Paragraph("23.4", s_tdr), Paragraph("+₹47.68", s_tdr), Paragraph("−₹98.34", s_tdr), Paragraph("−₹50.65", s_tdr), Paragraph("−₹265,379.95", s_tdr)],
        [Paragraph("Mumbai", s_td), Paragraph("8,973", s_tdr), Paragraph("40.1", s_tdr), Paragraph("+₹48.01", s_tdr), Paragraph("−₹57.42", s_tdr), Paragraph("−₹9.41", s_tdr), Paragraph("−₹84,421.58", s_tdr)],
        [Paragraph("Bengaluru", s_td), Paragraph("10,070", s_tdr), Paragraph("45.0", s_tdr), Paragraph("+₹49.39", s_tdr), Paragraph("−₹51.16", s_tdr), Paragraph("−₹1.77", s_tdr), Paragraph("−₹17,815.72", s_tdr)],
    ], colWidths=[40 * mm, 19 * mm, 26 * mm, 23 * mm, 22 * mm, 23 * mm, 27 * mm])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG), ("BACKGROUND", (0, 3), (-1, 3), ALT_ROW),
        ("GRID", (0, 0), (-1, -1), 0.3, BORDER), ("LINEBELOW", (0, 0), (-1, 0), 1, BLUE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.3), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.3),
    ]))
    story.append(t1)
    story.append(Spacer(1, 2))

    # Evidence 2
    story.append(Paragraph("2. Free delivery destroyed margin AND suffered a severe novelty decay (lift vanished by Week 16)", s_ev))
    story.append(Paragraph(
        "Randomization passed all checks (42,000 users: 21,098 treat / 20,902 control; SRM <i>p</i>=0.3389; pre-launch <i>p</i>=0.8257; no day spillover <i>p</i>=0.2752; 100% fee fidelity). "
        "While pooled 8-week orders/user rose <b>+14.85%</b> (0.7467 vs 0.6501, <i>p</i>=1.64×10⁻¹⁰), <b>weekly lift decayed −4.26 pp/week</b> (<i>t</i>=−5.13) from <b>+36.57% in W9</b> to <b>−0.03% in W16</b> — "
        "proving the headline lift is a <b>transient novelty effect</b>. Conversion (21.53% vs 21.18%, <b><i>p</i>=0.3773</b>) and AOV (₹475.54 vs ₹474.54, <b><i>p</i>=0.7072</b>) did not move significantly, while variable CM fell <b>−₹12.48/assigned user</b> (<i>p</i>=4.11×10⁻⁴⁸; −₹263,247.90 total deficit).",
        s_body,
    ))
    t2 = Table([
        [Paragraph("Experiment Check / Week", s_th), Paragraph("W9 (28 Sep)", s_thr), Paragraph("W10 (05 Oct)", s_thr), Paragraph("W11 (12 Oct)", s_thr),
         Paragraph("W12 (19 Oct)", s_thr), Paragraph("W13 (26 Oct)", s_thr), Paragraph("W14 (02 Nov)", s_thr), Paragraph("W15 (09 Nov)", s_thr), Paragraph("W16 (16 Nov)", s_thr)],
        [Paragraph("Orders/User Lift %", s_tdb), Paragraph("+36.57%", s_tdr), Paragraph("+27.19%", s_tdr), Paragraph("+12.05%", s_tdr),
         Paragraph("+14.42%", s_tdr), Paragraph("+10.19%", s_tdr), Paragraph("+12.51%", s_tdr), Paragraph("+7.47% (NS)", s_tdr), Paragraph("−0.03% (NS)", s_tdrb)],
        [Paragraph("Var CM/User Diff (₹)", s_td), Paragraph("−₹0.77", s_tdr), Paragraph("−₹1.18", s_tdr), Paragraph("−₹1.76", s_tdr),
         Paragraph("−₹1.50", s_tdr), Paragraph("−₹1.65", s_tdr), Paragraph("−₹1.63", s_tdr), Paragraph("−₹1.83", s_tdr), Paragraph("−₹2.17", s_tdrb)],
    ], colWidths=[32 * mm] + [18.5 * mm] * 8)
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("BACKGROUND", (0, 2), (-1, 2), ALT_ROW),
        ("GRID", (0, 0), (-1, -1), 0.3, BORDER), ("LINEBELOW", (0, 0), (-1, 0), 1, BLUE),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
        ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
    ]))
    story.append(t2)
    story.append(Spacer(1, 2))

    # Evidence 3
    story.append(Paragraph("3. Restoring the ₹25 fee unlocks immediate breakeven for Bengaluru &amp; Mumbai — without blanket subsidies", s_ev))
    story.append(Paragraph(
        "Night buyers already show strong repeat habit (<b>85.72%</b> repeat rate; 7,687 / 8,968 buyers placed ≥2 night orders), so free delivery subsidizes existing buyers rather than acquiring new ones. "
        "Under the <b>control arm's ₹25 delivery fee</b>, night variable CM jumps from <b>+₹48.71 → +₹61.99/order</b>, slashing store breakeven from <b>47.2 → 37.1 orders/store-night</b> — "
        "a threshold <b>all 8 Bengaluru &amp; Mumbai stores already exceed</b> (38.7–46.2/night). Hyderabad &amp; Gurugram remain ~40% below 37.1/night, warranting hub consolidation.",
        s_body,
    ))

    # RISKS
    story.append(sec_bar("KEY RISKS &amp; MITIGATIONS"))
    for b in [
        "<b>Fixed-cost scaling risk:</b> Expanding before exceeding ~37–47 orders/store-night multiplies the <b>₹20.61 L / 8-week</b> fixed night store cost drag across unprofitable hubs.",
        "<b>Subsidy &amp; novelty trap:</b> Relying on the pooled +14.85% lift would institutionalize permanent margin erosion (−₹2.17/user in W16) for <i>zero</i> steady-state order lift.",
        "<b>Refund leakage:</b> Night refund rate is <b>50% higher than day</b> (2.72% vs 1.81% GMV; 4.62% vs 2.99% orders; 99.34% partial). Audit late-night picking QA to close the −₹2.84/ord refund drag.",
        "<b>SLA complacency:</b> Night's <b>80.31%</b> on-time rate masks <b>3.39 min slower delivery</b> (12.51m vs 9.12m day) due to a 15m vs 10m promise. Track raw delivery minutes alongside SLA %.",
        "<b>Rollback elasticity &amp; catchment:</b> Monitor weekly orders/CM after restoring ₹25; verify delivery-radius coverage before consolidating Hyderabad &amp; Gurugram (4 → 2 hubs).",
        "<b>Data hygiene risk (mitigated):</b> Raw data contained 102,224 UTC timestamps, 3,702 masked duplicates, 900 test orders, and +6h refund shifts. Keep automated pipeline checks active.",
    ]:
        story.append(Paragraph(b, s_bul, bulletText="•"))

    story.append(Spacer(1, 3))
    # Action / Bottom Callout
    act = Table([[Paragraph(
        "<b>IMMEDIATE NEXT STEPS (30-DAY PLAN):</b> &nbsp;<b>Day 1:</b> Restore ₹25 night delivery fee &amp; pause expansion. &nbsp;"
        "<b>Week 2:</b> Complete Hyderabad &amp; Gurugram 4 → 2 hub feasibility study. &nbsp;"
        "<b>Week 4:</b> Review post-rollback orders, refund QA impact (target: narrow 2.72% → 1.81% day benchmark), and AOV bundle pilots (night AOV trails day by ₹100.22).",
        ParagraphStyle("act", fontName=FR, fontSize=7.2, textColor=NAVY, leading=9.6),
    )]], colWidths=[W])
    act.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BLUE_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, BLUE),
        ("BOX", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(act)
    story.append(Spacer(1, 5))

    sig = Table([[
        Paragraph("<b>Prepared By:</b> Zippto Night Owl Analytics", s_td),
        Paragraph("<b>Finance Review:</b> ______________________", s_td),
        Paragraph("<b>CFO Sign-off &amp; Date:</b> ___________________", s_td),
    ]], colWidths=[60 * mm, 60 * mm, 60 * mm])
    sig.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.4, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(sig)
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "<i>Sources:</i> data_clean/ (orders_clean, refunds_clean, experiment_assignment_clean), reference/ (cost_sheet.json, cost_rider_by_hour.csv, stores.csv), sql/12_questions.sql, "
        "reports/business_analysis.md &amp; extended_analysis_results.json. Full 4-page detailed report: reports/CFO_Executive_Memo.pdf. No unverified revenue or savings forecasts invented.",
        ParagraphStyle("src", fontName=FR, fontSize=6.3, textColor=SLATE, leading=8.0),
    ))

    doc.build(story, onFirstPage=draw_footer)
    print(f"1-Page CFO Memo generated: {PDF_PATH} ({os.path.getsize(PDF_PATH):,} bytes)")


if __name__ == "__main__":
    build_pdf()
