import pandas as pd
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm

def excel_to_pdf(input_excel, output_pdf, college_name="CMR INSTITUTE OF TECHNOLOGY – EXAM HALL ALLOTMENT", exam_date="", exam_session=""):
    df = pd.read_excel(input_excel, dtype=str, header=2).fillna("")
    df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
    df = df.astype(str)

    pdf = SimpleDocTemplate(
        output_pdf,
        pagesize=landscape(A4),
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=1.2*cm,
        bottomMargin=1.2*cm
    )

    styles = getSampleStyleSheet()
    header_style = styles["Heading2"]
    header_style.fontSize = 14
    header_style.leading = 16
    header_style.alignment = 1

    sub_header_style = styles["Normal"]
    sub_header_style.fontSize = 10
    sub_header_style.leading = 12
    sub_header_style.alignment = 1

    body = styles["BodyText"]
    body.fontSize = 9
    body.leading = 11

    story = []
    story.append(Paragraph(f"<b>{college_name}</b>", header_style))
    story.append(Paragraph(f"DATE: {exam_date}    SESSION: {exam_session}", sub_header_style))
    story.append(Paragraph("", sub_header_style))  

    data = [df.columns.tolist()] + df.values.tolist()
    for r in range(len(data)):
        for c in range(len(data[r])):
            value = str(data[r][c]).replace("\n", "<br/>")
            data[r][c] = Paragraph(value, body)

    col_widths = [
        3*cm,  
        3*cm,   
        3*cm,  
        6*cm, 
        2*cm, 
        9*cm, 
        2*cm 
    ]

    from reportlab.platypus import Table
    table = Table(data, colWidths=col_widths)
    table.hAlign = 'CENTER'

    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#D9E1F2")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.black),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ALIGN", (0,0), (-1,-1), "LEFT"),
        ("GRID", (0,0), (-1,-1), 0.3, colors.black),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.whitesmoke]),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))

    story.append(table)
    pdf.build(story)
    return output_pdf
