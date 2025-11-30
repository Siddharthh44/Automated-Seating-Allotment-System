import re
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, Border, Side, PatternFill

DEFAULT_COLLEGE_TITLE = "CMR INSTITUTE OF TECHNOLOGY – EXAM HALL ALLOTMENT"

BRANCH_MAP = {
    "AD": "AI&DS", "AI": "AI&ML", "CD": "CD", "CI": "CI",
    "CS": "CSE", "CV": "CV", "EC": "ECE", "EE": "EEE",
    "IS": "ISE", "ME": "ME"}

def extract_room(room_seat_value):
    s = str(room_seat_value).strip()
    return s.split("-")[0].strip() if "-" in s else s

def extract_branch_from_usn(usn):
    usn = str(usn).strip().upper()
    matches = re.findall(r"[A-Z]{2}", usn)
    return BRANCH_MAP.get(matches[-1], matches[-1]) if matches else ""

def chunk_usns(usn_list, per_line=4):
    chunks = [usn_list[i:i+per_line] for i in range(0, len(usn_list), per_line)]
    return "\n".join([", ".join(chunk) for chunk in chunks])

def format_excel(input_file, output_file, exam_date, exam_time, college_title=None):
    if not college_title:
        college_title = DEFAULT_COLLEGE_TITLE
    else:
        college_title = college_title.strip()
        if "EXAM HALL ALLOTMENT" not in college_title.upper():
            college_title = f"{college_title} – EXAM HALL ALLOTMENT"

    df = pd.read_excel(input_file, dtype=str).fillna("")
    cols = {c.strip().lower(): c for c in df.columns}
    def get_col(*names):
        for n in names:
            if n.lower() in cols:
                return cols[n.lower()]
        return None

    usn_col = get_col("usn")
    subj_code_col = get_col("subject code", "sub code")
    subj_name_col = get_col("subject name", "sub name")
    sem_col = get_col("semester", "sem")
    roomseat_col = get_col("room and seat no")
    df["Room No"] = df[roomseat_col].apply(extract_room)
    grouped = df.groupby(["Room No", subj_code_col, subj_name_col, sem_col], sort=False)
    rows = []

    for (room_no, sub_code, sub_name, sem), g in grouped:
        usns = g[usn_col].astype(str).tolist()
        usn_str = chunk_usns([u.strip() for u in usns if u.strip()], per_line=4)
        total = len([u for u in usns if u.strip()])
        branch = extract_branch_from_usn(usns[0]) if usns else ""

        rows.append({
            "Room No": room_no,
            "Branch": branch,
            "Sub code": sub_code,
            "Sub Name": sub_name,
            "Sem": sem,
            "ALLOTTED USN'S": usn_str,
            "TOTAL": total
        })

    branch_totals = {}
    for r in rows:
        br = r["Branch"]
        branch_totals[br] = branch_totals.get(br, 0) + r["TOTAL"]

    sorted_branches = sorted(branch_totals.keys(), key=lambda b: branch_totals[b], reverse=True)
    
    sorted_rows = []
    for br in sorted_branches:
        branch_rows = [r for r in rows if r["Branch"] == br]
        sorted_rows.extend(branch_rows)

    rows = sorted_rows

    wb = Workbook()
    ws = wb.active
    ws.title = "Hall Allotment"
    max_col = 7
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    t = ws.cell(row=1, column=1)
    t.value = college_title
    t.font = Font(bold=True, size=14)
    t.alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    h2 = ws.cell(row=2, column=1)
    h2.value = f"DATE : {exam_date}     SESSION : {exam_time}"
    h2.font = Font(bold=True, size=11)
    h2.alignment = Alignment(horizontal="center", vertical="center")

    headers = ["Room No", "Branch", "Sub code", "Sub Name", "Sem", "ALLOTTED USN'S", "TOTAL"]
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

    for ci, h in enumerate(headers, start=1):
        c = ws.cell(row=3, column=ci, value=h)
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.fill = header_fill

    start_row = 4
    thin = Side(border_style="thin", color="000000")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    alt_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

    cur_row = start_row

    for r in rows:
        if cur_row > start_row:
            ws.row_dimensions[cur_row].height = 5
            cur_row += 1

        ws.cell(row=cur_row, column=1, value=r["Room No"])
        ws.cell(row=cur_row, column=2, value=r["Branch"])
        ws.cell(row=cur_row, column=3, value=r["Sub code"])
        ws.cell(row=cur_row, column=4, value=r["Sub Name"])
        ws.cell(row=cur_row, column=5, value=r["Sem"])

        usn_cell = ws.cell(row=cur_row, column=6, value=r["ALLOTTED USN'S"])
        usn_cell.alignment = Alignment(wrap_text=True, horizontal="left", vertical="top")

        ws.cell(row=cur_row, column=7, value=r["TOTAL"])

        for c in range(1, max_col + 1):
            cell = ws.cell(row=cur_row, column=c)
            cell.border = border
            if cur_row % 2 == 0:
                cell.fill = alt_fill

        ws.row_dimensions[cur_row].height = 45
        cur_row += 1

    ws.column_dimensions['A'].width = 10
    ws.column_dimensions['B'].width = 10
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 25
    ws.column_dimensions['E'].width = 8
    ws.column_dimensions['F'].width = 45
    ws.column_dimensions['G'].width = 8

    wb.save(output_file)