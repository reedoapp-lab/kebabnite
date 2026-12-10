"""Builds the 2027 Colour Planner PDF (A4, printable).

Run: python3 build.py
Output: 2027-Colour-Planner.pdf next to this script.
All quotes below are original and unattributed.
"""
import calendar
import datetime as dt
import os

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

W, H = A4
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "2027-Colour-Planner.pdf")
GRID = HexColor("#D0D0D0")
INK = HexColor("#333333")
SOFT = HexColor("#777777")

# (name, dark accent, light tint) for each month
MONTHS = [
    ("January", "#2E5E8C", "#D7E6F5"),
    ("February", "#B0365E", "#F7D6E1"),
    ("March", "#3F8F5A", "#D8F0DF"),
    ("April", "#E08A2E", "#FCE6C8"),
    ("May", "#6BAA3C", "#E0F2CC"),
    ("June", "#D9A520", "#FBF0C4"),
    ("July", "#20A3A3", "#CDEFEF"),
    ("August", "#2C6FBF", "#D4E4F8"),
    ("September", "#8A4FB8", "#E7D8F5"),
    ("October", "#C4572E", "#F8D9CB"),
    ("November", "#6B4E3D", "#E9DED6"),
    ("December", "#C2185B", "#F8D0E0"),
]

MONTH_QUOTES = [
    "Every calendar begins with a blank page and a brave first line.",
    "Warmth is a habit you can practise, even in the short days.",
    "Growth is quiet at first, then suddenly it is everywhere.",
    "Bloom where you are planted, and let the rest follow.",
    "Good days are built from small, unremarkable choices.",
    "Rest is not the opposite of progress. It is part of it.",
    "Light grows longer when you spend it on what matters.",
    "Say yes to the adventure, and plan the route as you go.",
    "Slow down enough to notice what is already working.",
    "Change is easier when you can see it on paper.",
    "Gratitude turns an ordinary season into a generous one.",
    "Close the year gently, and carry forward only what helps.",
]

WEEK_QUOTES = [
    "A new year is a blank page, and you may write it slowly.",
    "Small steps, taken daily, still carry you a long way.",
    "Begin before you feel ready. Readiness often follows action.",
    "Your calendar is a promise you keep to yourself.",
    "Focus on the next good thing, not the whole mountain.",
    "Kindness to yourself is not a luxury. It is fuel.",
    "Progress loves consistency more than intensity.",
    "What you plant this week will shade you next season.",
    "Done is a sturdy foundation for better.",
    "Notice one thing that went well before you plan the next.",
    "Be the calm in your own schedule.",
    "A short walk can settle a long list.",
    "You do not need to do everything. You need to do the right thing.",
    "Let the colours of this week remind you that life is varied.",
    "Ask for help early. Pride is slow to finish anything.",
    "Trust the process, then check the process.",
    "Each honest day adds up to a remarkable year.",
    "Quality rest is part of the work, not a reward for it.",
    "Choose the task that makes the next one easier.",
    "Your future self is grateful for the lists you keep today.",
    "Change one habit at a time, and keep the ones that stick.",
    "Water your goals with attention, not pressure.",
    "Listen to the quiet voice that says, try again tomorrow.",
    "Make space for what you love, and it will make space for you.",
    "Enough is a skill. Practise it on purpose.",
    "Something small and steady beats something big and sporadic.",
    "Celebrate the finish line, even when it looks like a bend.",
    "Where attention goes, energy follows.",
    "A good plan leaves room for surprises.",
    "Be patient with the slow weeks. They prepare the bright ones.",
    "Keep your promises small enough to keep them.",
    "The mind is calmer when the week is written down.",
    "Gentle effort, repeated, becomes strength.",
    "Look up from the screen and find a horizon.",
    "Share a little more joy than you think you have.",
    "Use the weekend to recharge, not to catch up forever.",
    "Discipline is simply care that shows up on schedule.",
    "The hardest week teaches the most useful lessons.",
    "Let go of what you cannot control, and plan what you can.",
    "Sunlight through the window is a reminder to breathe.",
    "Gratitude is the shortest route to contentment.",
    "Rhythm turns effort into a practice.",
    "Some days are for building, others for simply keeping the lights on.",
    "A clear desk makes room for a clear mind.",
    "Cheer for others, and the cheering comes back to you.",
    "Lead with curiosity and the rest will open up.",
    "Revisit your goals, adjust them, and keep moving.",
    "Being present is the best use of any hour.",
    "Make the autumn of your year as warm as the spring.",
    "Take stock, forgive, and begin again with lighter hands.",
    "Every ending is a page turned, not a book closed.",
    "A year well lived is measured in moments, not totals.",
    "Here is to the next chapter, written one week at a time.",
    "You made it through another year. Begin the next with hope.",
]

GOALS_HINT = "Write one clear outcome, then the first step you can take this week."


def hex_(value):
    return HexColor(value)


def wrap(text, font, size, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = word if not line else line + " " + word
        if stringWidth(candidate, font, size) <= max_width:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def draw_quote_centered(c, text, cx, y_top, max_width, font="Helvetica-Oblique", size=13, color=INK):
    c.setFillColor(color)
    c.setFont(font, size)
    y = y_top
    for line in wrap(text, font, size, max_width):
        c.drawCentredString(cx, y, line)
        y -= size + 5
    return y


def cover(c):
    stripe = W / 12
    for i, (_, dark, _) in enumerate(MONTHS):
        c.setFillColor(hex_(dark))
        c.rect(i * stripe, H - 330, stripe, 330, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 80)
    c.drawCentredString(W / 2, H - 470, "2027")
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(W / 2, H - 515, "Colour Your Year")
    c.setFont("Helvetica", 15)
    c.setFillColor(SOFT)
    c.drawCentredString(W / 2, H - 545, "Weekly and monthly planner")
    draw_quote_centered(c, "A year is a canvas. Choose a colour for every week.", W / 2, 230, W - 160, size=16)
    c.setFont("Helvetica", 9)
    c.setFillColor(SOFT)
    c.drawCentredString(W / 2, 60, "Print at 100% on A4 or US Letter. Print double-sided if you like.")
    c.showPage()


def goals_page(c):
    c.setFillColor(hex_("#2E5E8C"))
    c.rect(0, H - 90, W, 90, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 30)
    c.drawString(40, H - 60, "My goals for 2027")
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 11)
    c.drawString(40, H - 115, GOALS_HINT)
    top = H - 140
    box_h = 170
    labels = ["Health and energy", "Money and work", "Relationships", "Learning and fun"]
    for i, label in enumerate(labels):
        col, row = i % 2, i // 2
        x = 40 + col * ((W - 100) / 2 + 20)
        y = top - row * (box_h + 20) - box_h
        bw = (W - 100) / 2
        c.setStrokeColor(GRID)
        c.roundRect(x, y, bw, box_h, 8, stroke=1, fill=0)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 14, y + box_h - 24, label)
        c.setStrokeColor(GRID)
        for k in range(1, 7):
            ly = y + box_h - 24 - k * 20
            c.line(x + 14, ly, x + bw - 14, ly)
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 10)
    c.drawString(40, 70, "Review these goals at the end of each month. Keep what works and change what does not.")
    c.showPage()


def year_page(c):
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 26)
    c.drawString(40, H - 60, "2027 at a glance")
    cell_top = H - 100
    col_w = (W - 80) / 3
    row_h = 185
    for m in range(1, 13):
        name, dark, light = MONTHS[m - 1]
        col, row = (m - 1) % 3, (m - 1) // 3
        x = 40 + col * col_w
        y_top = cell_top - row * row_h
        cw = (col_w - 20) / 7
        c.setFillColor(hex_(dark))
        c.rect(x, y_top - 20, col_w - 20, 20, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(x + 6, y_top - 14, name)
        c.setFillColor(INK)
        c.setFont("Helvetica", 7)
        for d, lbl in enumerate("MTWTFSS"):
            c.drawCentredString(x + cw * d + cw / 2, y_top - 32, lbl)
        for r, week in enumerate(calendar.Calendar(0).monthdayscalendar(2027, m)):
            for d, day in enumerate(week):
                if day:
                    c.drawCentredString(x + cw * d + cw / 2, y_top - 46 - r * 16, str(day))
    c.showPage()


def month_page(c, m):
    name, dark, light = MONTHS[m - 1]
    c.setFillColor(hex_(dark))
    c.rect(0, H - 130, W, 130, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 42)
    c.drawString(40, H - 80, name)
    c.setFont("Helvetica", 20)
    c.drawRightString(W - 40, H - 80, "2027")

    weeks = calendar.Calendar(0).monthdayscalendar(2027, m)
    left, width = 40, W - 80
    cw = width / 7
    top = H - 150
    c.setFillColor(hex_(light))
    c.rect(left, top - 24, width, 24, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 10)
    for d, lbl in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]):
        c.drawCentredString(left + cw * d + cw / 2, top - 16, lbl)
    grid_top = top - 24
    cell_h = min(84, (grid_top - 200) / len(weeks))
    for r, week in enumerate(weeks):
        for d, day in enumerate(week):
            x = left + cw * d
            y = grid_top - (r + 1) * cell_h
            c.setStrokeColor(GRID)
            c.rect(x, y, cw, cell_h, stroke=1, fill=0)
            if day:
                c.setFillColor(hex_(dark))
                c.setFont("Helvetica-Bold", 12)
                c.drawString(x + 6, y + cell_h - 16, str(day))
    quote_y = grid_top - len(weeks) * cell_h - 50
    draw_quote_centered(c, MONTH_QUOTES[m - 1], W / 2, quote_y, W - 140, size=14, color=hex_(dark))
    c.showPage()


def week_page(c, idx, monday, dark, light):
    sunday = monday + dt.timedelta(days=6)
    c.setFillColor(hex_(dark))
    c.rect(0, H - 120, W, 120, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(40, H - 45, f"WEEK {idx + 1} OF 53")
    c.setFont("Helvetica-Bold", 24)
    c.drawString(40, H - 82, f"{monday.day} {monday:%b} to {sunday.day} {sunday:%b %Y}")

    c.setFillColor(hex_(light))
    c.roundRect(40, H - 200, W - 80, 62, 8, stroke=0, fill=1)
    quote = WEEK_QUOTES[idx % len(WEEK_QUOTES)]
    draw_quote_centered(c, quote, W / 2, H - 162, W - 130, size=12, color=hex_(dark))

    row_h = 60
    top = H - 220
    label_w = 115
    for k in range(7):
        day = monday + dt.timedelta(days=k)
        y = top - (k + 1) * row_h
        c.setFillColor(hex_(light))
        c.rect(40, y + 4, label_w, row_h - 8, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(50, y + row_h - 22, f"{day:%A}")
        c.setFont("Helvetica", 10)
        c.drawString(50, y + row_h - 38, f"{day.day} {day:%b}")
        c.setStrokeColor(GRID)
        for j in range(1, 4):
            ly = y + 4 + j * (row_h - 8) / 4
            c.line(40 + label_w + 10, ly, W - 40, ly)

    hb_top = 185
    c.setStrokeColor(GRID)
    c.roundRect(40, 50, W - 80, hb_top - 50, 8, stroke=1, fill=0)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(52, hb_top - 18, "Habit tracker")
    c.setFont("Helvetica", 9)
    for d, lbl in enumerate("MTWTFSS"):
        c.drawCentredString(230 + d * 42, hb_top - 18, lbl)
    for h in range(3):
        y = hb_top - 44 - h * 24
        c.setStrokeColor(GRID)
        c.line(52, y - 3, 210, y - 3)
        for d in range(7):
            c.setStrokeColor(hex_(dark))
            c.rect(224 + d * 42, y - 6, 12, 12, stroke=1, fill=0)
    c.showPage()


def notes_page(c, title):
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(40, H - 60, title)
    c.setFillColor(GRID)
    step = 16
    for x in range(40, int(W - 30), step):
        for y in range(int(H - 90), 50, -step):
            c.circle(x, y, 0.8, stroke=0, fill=1)
    c.showPage()


def build():
    c = canvas.Canvas(OUT, pagesize=A4)
    c.setTitle("2027 Colour Planner")
    c.setAuthor("Planner")
    cover(c)
    goals_page(c)
    year_page(c)
    for m in range(1, 13):
        month_page(c, m)
    start = dt.date(2026, 12, 28)  # Monday of the week containing New Year's Day 2027
    for i in range(53):
        monday = start + dt.timedelta(days=7 * i)
        _, dark, light = MONTHS[monday.month - 1] if monday.year == 2027 else MONTHS[0]
        if monday.year == 2026:
            dark, light = MONTHS[0][1], MONTHS[0][2]
        week_page(c, i, monday, dark, light)
    notes_page(c, "Notes")
    notes_page(c, "Ideas and reflections")
    c.save()
    print("Wrote", OUT)


if __name__ == "__main__":
    build()
