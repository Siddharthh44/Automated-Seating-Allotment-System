import os
import json
import math
import pandas as pd
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, KeepTogether)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from datetime import datetime

ROOMS_JSON_PATH = os.path.join(os.path.dirname(__file__), "rooms.json")

def format_date_ddmmyyyy(date_str):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%d/%m/%Y")
        except:
            pass
    return date_str

def _ensure_room_col(df):
    if "Room No" in df.columns:
        return df
    if "Room and Seat No" in df.columns:
        df = df.copy()
        df["Room No"] = df["Room and Seat No"].apply(
            lambda x: str(x).split("-")[0] if "-" in str(x) else "")
    return df

def _extract_seat_no(v):
    try:
        return int(str(v).split("-")[1])
    except:
        return None

def _prepare_seats(df_room, benches):
    left = ["--"] * benches
    right = ["--"] * benches
    for _, row in df_room.iterrows():
        s = _extract_seat_no(row.get("Room and Seat No", ""))
        if not s:
            continue
        if 1 <= s <= benches:
            left[s - 1] = row
        elif benches + 1 <= s <= benches * 2:
            right[s - (benches + 1)] = row
    return left, right


def _cell_usn(r):
    if isinstance(r, str):
        return "--"
    return str(r.get("USN", "")).strip() or "--"


def create_classroom_pdf_for_room(
    df, room_no, output_path,
    benches_per_row=None, rows=None,
    school_title="CMR INSTITUTE OF TECHNOLOGY",
    exam_date="", session="", capacity=30):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    df = _ensure_room_col(df)
    df_room = df[df["Room No"] == str(room_no)]
    exam_date = format_date_ddmmyyyy(exam_date)
    benches = capacity // 2
    left_list, right_list = _prepare_seats(df_room, benches)
    left_label = right_label = "MIXED"
    sample = df_room.head(1)
    if not sample.empty:
        left_label = sample.iloc[0].get("LEFT STREAM", "MIXED") or "MIXED"
        right_label = sample.iloc[0].get("RIGHT STREAM", "MIXED") or "MIXED"

    pdf = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        leftMargin=0.7 * cm,
        rightMargin=0.7 * cm,
        topMargin=0.7 * cm,
        bottomMargin=0.7 * cm
    )
    styles = getSampleStyleSheet()
    title_style = styles["Heading2"]
    title_style.alignment = 1
    subtitle_style = styles["Heading4"]
    subtitle_style.alignment = 1
    body = styles["BodyText"]
    body.fontSize = 8
    story = []
    story.append(Paragraph(f"<b>{school_title}</b>", title_style))
    header_line = (
        f"<b>CLASSROOM: {room_no} &nbsp;&nbsp;&nbsp;&nbsp; "
        f"DATE : {exam_date} &nbsp;&nbsp;&nbsp;&nbsp; "
        f"SESSION : {session}</b>"
    )
    story.append(Paragraph(header_line, subtitle_style))
    story.append(Spacer(1, 8))

    if benches_per_row is None:
        benches_per_row = math.ceil(benches / 3) if benches >= 3 else benches
    if rows is None:
        rows = math.ceil(benches / benches_per_row) if benches_per_row > 0 else 1

    inner_tables = []
    bench_no = 1
    for r in range(rows):
        tbl = []
        tbl.append([
            Paragraph("<b>Bench</b>", body),
            Paragraph(f"<b>LEFT ({left_label})</b>", body),
            Paragraph(f"<b>RIGHT ({right_label})</b>", body)
        ])
        for b in range(benches_per_row):
            if bench_no > benches:
                break
            L = left_list[bench_no - 1]
            R = right_list[bench_no - 1]
            tbl.append([
                Paragraph(str(bench_no), body),
                Paragraph(_cell_usn(L), body),
                Paragraph(_cell_usn(R), body)
            ])
            bench_no += 1
        t = Table(tbl, colWidths=[2.2 * cm, 3.5 * cm, 3.5 * cm], repeatRows=1)
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.35, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "TOP")
        ]))
        inner_tables.append(t)

    if not inner_tables:
        empty_tbl = Table([[Paragraph("No students allocated", body)]])
        story.append(empty_tbl)
    else:
        outer = Table([inner_tables], colWidths=[(2.2 + 3.5 + 3.5) * cm] * len(inner_tables))
        outer.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP")
        ]))
        story.append(KeepTogether(outer))

    pdf.build(story)
    return output_path


def generate_all_classroom_pdfs(
    allocation_excel_path, output_dir,
    benches_per_row=None, rows=None,
    school_title="CMR INSTITUTE OF TECHNOLOGY",
    exam_date="", session=""):
    os.makedirs(output_dir, exist_ok=True)
    df = pd.read_excel(allocation_excel_path, dtype=str).fillna("")
    df = _ensure_room_col(df)
    exam_date = format_date_ddmmyyyy(exam_date)

    try:
        with open(ROOMS_JSON_PATH, "r") as f:
            room_caps = json.load(f)
    except Exception:
        room_caps = {}

    rooms_present = sorted([r for r in df["Room No"].unique() if str(r).strip() != ""], key=lambda x: str(x))
    generated = []
    for r in rooms_present:
        capacity = int(room_caps.get(r, 30))
        output = os.path.join(output_dir, f"classroom_{r}.pdf")
        create_classroom_pdf_for_room(
            df, r, output,
            benches_per_row=benches_per_row,
            rows=rows,
            school_title=school_title,
            exam_date=exam_date,
            session=session,
            capacity=capacity
        )
        generated.append(output)
    return generated

