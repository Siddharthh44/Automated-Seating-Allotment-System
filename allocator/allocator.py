import json
import os
import re
import math
import pandas as pd
from collections import defaultdict, deque

ROOMS_JSON_PATH = os.path.join(os.path.dirname(__file__), "rooms.json")

BRANCH_MAP = {
    "AD": "AI&DS", "AI": "AI&ML", "CD": "CD", "CI": "CI",
    "CS": "CSE", "CV": "CV", "EC": "ECE", "EE": "EEE",
    "IS": "ISE", "ME": "ME", "BC": "BCA", "BM": "BME"
}


def load_rooms():
    with open(ROOMS_JSON_PATH, "r") as f:
        data = json.load(f)
    return [(room, int(capacity)) for room, capacity in data.items()]


def infer_branch_from_usn(usn):
    usn = str(usn).upper()
    m = re.findall(r"[A-Z]{2}", usn)
    if m:
        code = m[-1]
        return BRANCH_MAP.get(code, code)
    return "MIXED"

def allocate_students(df, exam_time):
    df = df.copy().fillna("")
    rooms = load_rooms()
    total_capacity = sum(cap for _, cap in rooms)
    colmap = {c.strip().lower(): c for c in df.columns}
    def col(*names):
        for n in names:
            if n.lower() in colmap:
                return colmap[n.lower()]
        return None
    
    usn_col = col("usn")
    name_col = col("student name", "name")
    subc_col = col("subject code", "sub code")
    subn_col = col("subject name", "sub name")
    sem_col = col("semester", "sem")
    if usn_col is None or subc_col is None or subn_col is None:
        raise ValueError("Input sheet missing required columns: USN, Subject Code, or Subject Name")

    groups = defaultdict(deque)
    for _, row in df.iterrows():
        branch = infer_branch_from_usn(row[usn_col])
        sub_key = (
            str(row[subc_col]).strip(),
            str(row[subn_col]).strip(),
            str(row[sem_col]).strip() if sem_col else "",
            branch
        )
        groups[sub_key].append(row)

    total_students = sum(len(q) for q in groups.values())
    if total_students > total_capacity:
        raise ValueError(f"Total students ({total_students}) exceed total capacity ({total_capacity}).")
    
    allocations = []
    room_stream_labels = {}
    serial = 1
    room_idx = 0
    def active_sorted():
        return sorted([k for k in groups if groups[k]], key=lambda k: len(groups[k]), reverse=True)

    while True:
        active = active_sorted()
        if len(active) < 2:
            break
        A = active[0]
        A_branch = A[3]
        B = None
        for k in active[1:]:
            if k[3] != A_branch:
                B = k
                break
        if B is None:
            break
        if room_idx >= len(rooms):
            raise ValueError("Not enough rooms for allocation!")
        room_no, room_capacity = rooms[room_idx]
        benches = room_capacity // 2
        left_cap = benches
        right_cap = benches
        left_block = []
        right_block = []

        for _ in range(left_cap):
            if groups[A]:
                left_block.append(groups[A].popleft())
            else:
                left_block.append("--")
        for _ in range(right_cap):
            if groups[B]:
                right_block.append(groups[B].popleft())
            else:
                right_block.append("--")

        left_label = "MIXED"
        right_label = "MIXED"
        for it in left_block:
            if not isinstance(it, str):
                left_label = infer_branch_from_usn(it[usn_col])
                break
        for it in right_block:
            if not isinstance(it, str):
                right_label = infer_branch_from_usn(it[usn_col])
                break
        room_stream_labels[room_no] = (left_label, right_label)

        for i, L in enumerate(left_block, start=1):
            if not isinstance(L, str):
                allocations.append({
                    "S No": serial,
                    "USN": L[usn_col],
                    "Student Name": L[name_col] if name_col else "",
                    "Subject Code": L[subc_col],
                    "Subject Name": L[subn_col],
                    "Semester": L[sem_col] if sem_col else "",
                    "Room and Seat No": f"{room_no}-{i}",
                    "Exam Time": exam_time
                })
                serial += 1

        for i, R in enumerate(right_block, start=left_cap + 1):
            if not isinstance(R, str):
                allocations.append({
                    "S No": serial,
                    "USN": R[usn_col],
                    "Student Name": R[name_col] if name_col else "",
                    "Subject Code": R[subc_col],
                    "Subject Name": R[subn_col],
                    "Semester": R[sem_col] if sem_col else "",
                    "Room and Seat No": f"{room_no}-{i}",
                    "Exam Time": exam_time
                })
                serial += 1
        room_idx += 1

    while any(groups[k] for k in groups):
        active = [k for k in groups if groups[k]]
        if not active:
            break
        if room_idx >= len(rooms):
            raise ValueError("Not enough rooms for allocation!")
        room_no, room_capacity = rooms[room_idx]
        benches = room_capacity // 2
        if len(active) == 1:
            single_key = active[0]
            left_positions = []
            right_positions = []
            for i in range(benches):
                if groups[single_key]:
                    left_positions.append(groups[single_key].popleft())
                else:
                    left_positions.append("--")
            right_positions = ["--"] * benches
            for i in range(benches):
                pos_left = left_positions[i]
                left_seat_no = i + 1
                right_seat_no = benches + i + 1
                if not isinstance(pos_left, str):
                    allocations.append({
                        "S No": serial,
                        "USN": pos_left[usn_col],
                        "Student Name": pos_left[name_col] if name_col else "",
                        "Subject Code": pos_left[subc_col],
                        "Subject Name": pos_left[subn_col],
                        "Semester": pos_left[sem_col] if sem_col else "",
                        "Room and Seat No": f"{room_no}-{left_seat_no}",
                        "Exam Time": exam_time
                    })
                    serial += 1
            left_label = "MIXED"
            right_label = "MIXED"
            for it in left_positions:
                if not isinstance(it, str):
                    left_label = infer_branch_from_usn(it[usn_col])
                    break
            room_stream_labels[room_no] = (left_label, right_label)
            room_idx += 1
            continue
        active_subjects = [(k, groups[k]) for k in groups if groups[k]]
        left_positions = [None] * benches
        bench_i = 0
        rr_idx = 0
        while bench_i < benches and any(len(q) for _, q in active_subjects):
            active_subjects = [(k, groups[k]) for k in groups if groups[k]]
            if not active_subjects:
                break
            k, q = active_subjects[rr_idx % len(active_subjects)]
            rr_idx += 1
            total_remaining = sum(len(g) for _, g in active_subjects)
            batch_target = max(1, math.ceil(total_remaining / max(1, len(active_subjects))))
            batch = min(len(groups[k]), benches - bench_i, batch_target)
            for _ in range(batch):
                if bench_i >= benches:
                    break
                if groups[k]:
                    left_positions[bench_i] = groups[k].popleft()
                else:
                    left_positions[bench_i] = "--"
                bench_i += 1
        right_positions = [None] * benches
        bench_i = 0
        rr_idx = 0
        while bench_i < benches and any(len(q) for _, q in active_subjects):
            active_subjects = [(k, groups[k]) for k in groups if groups[k]]
            if not active_subjects:
                break
            left_row = left_positions[bench_i] if bench_i < len(left_positions) else None
            left_key = None
            if left_row is not None and not isinstance(left_row, str):
                left_key = (
                    str(left_row[subc_col]).strip(),
                    str(left_row[subn_col]).strip(),
                    str(left_row[sem_col]).strip() if sem_col else "",
                    infer_branch_from_usn(left_row[usn_col])
                )
            chosen_idx = None
            for offset in range(len(active_subjects)):
                idx = (rr_idx + offset) % len(active_subjects)
                cand_k, cand_q = active_subjects[idx]
                if left_key is None or cand_k[3] != left_key[3]:
                    chosen_idx = idx
                    break
            if chosen_idx is None:
                chosen_idx = rr_idx % len(active_subjects)
            rr_idx = chosen_idx + 1
            k, q = active_subjects[chosen_idx]

            total_remaining = sum(len(g) for _, g in active_subjects)
            batch_target = max(1, math.ceil(total_remaining / max(1, len(active_subjects))))
            batch = min(len(groups[k]), benches - bench_i, batch_target)
            for _ in range(batch):
                if bench_i >= benches:
                    break
                if groups[k]:
                    right_positions[bench_i] = groups[k].popleft()
                else:
                    right_positions[bench_i] = "--"
                bench_i += 1
        for i in range(benches):
            left_item = left_positions[i] if left_positions[i] is not None else "--"
            right_item = right_positions[i] if right_positions[i] is not None else "--"
            left_seat_no = i + 1
            right_seat_no = benches + i + 1
            if not isinstance(left_item, str):
                allocations.append({
                    "S No": serial,
                    "USN": left_item[usn_col],
                    "Student Name": left_item[name_col] if name_col else "",
                    "Subject Code": left_item[subc_col],
                    "Subject Name": left_item[subn_col],
                    "Semester": left_item[sem_col] if sem_col else "",
                    "Room and Seat No": f"{room_no}-{left_seat_no}",
                    "Exam Time": exam_time})
                serial += 1
            if not isinstance(right_item, str):
                allocations.append({
                    "S No": serial,
                    "USN": right_item[usn_col],
                    "Student Name": right_item[name_col] if name_col else "",
                    "Subject Code": right_item[subc_col],
                    "Subject Name": right_item[subn_col],
                    "Semester": right_item[sem_col] if sem_col else "",
                    "Room and Seat No": f"{room_no}-{right_seat_no}",
                    "Exam Time": exam_time})
                serial += 1
        left_label = "MIXED"
        right_label = "MIXED"
        for it in left_positions:
            if it is not None and not isinstance(it, str):
                left_label = infer_branch_from_usn(it[usn_col])
                break
        for it in right_positions:
            if it is not None and not isinstance(it, str):
                right_label = infer_branch_from_usn(it[usn_col])
                break
        room_stream_labels[room_no] = (left_label, right_label)

        room_idx += 1
    out = pd.DataFrame(allocations)
    out["LEFT STREAM"] = ""
    out["RIGHT STREAM"] = ""
    for idx, r in out.iterrows():
        roomno = str(r["Room and Seat No"]).split("-")[0]
        if roomno in room_stream_labels:
            out.at[idx, "LEFT STREAM"] = room_stream_labels[roomno][0]
            out.at[idx, "RIGHT STREAM"] = room_stream_labels[roomno][1]

    def _seat_sort_key(val):
        try:
            room, seat = str(val).split("-")
            return (room, int(seat))
        except:
            return (str(val), 0)
    if not out.empty:
        out = out.sort_values(by=["Room and Seat No"], key=lambda s: s.map(_seat_sort_key)).reset_index(drop=True)
    return out

def export_allocation(df, outpath):
    df.to_excel(outpath, index=False)