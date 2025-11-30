from flask import Flask, render_template, request, send_file, redirect, url_for, flash
import os
import pandas as pd
import zipfile
from datetime import datetime
from allocator.parser import read_student_data
from allocator.allocator import allocate_students, export_allocation
from excel_writer import format_excel
from pdf_writer import excel_to_pdf
import classroom_pdf_writer as cpw

app = Flask(__name__)
app.secret_key = 'somerandomonkey'

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
CLASSROOM_PDF_DIR = os.path.join(OUTPUT_FOLDER, 'classroom_pdfs')
CLASSROOM_ZIP = os.path.join(OUTPUT_FOLDER, 'classroom_pdfs.zip')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(CLASSROOM_PDF_DIR, exist_ok=True)

def format_date_ddmmyyyy(date_str):
    try:
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d"):
            try:
                return datetime.strptime(date_str, fmt).strftime("%d/%m/%Y")
            except:
                pass
        return date_str
    except:
        return date_str

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    college_name = request.form.get('college_name', '').strip()
    if not college_name:
        college_name = "CMR INSTITUTE OF TECHNOLOGY"
    if "EXAM HALL ALLOTMENT" not in college_name.upper():
        college_title = college_name + " – EXAM HALL ALLOTMENT"
    else:
        college_title = college_name

    exam_date_raw = request.form.get('exam_date')
    exam_date = format_date_ddmmyyyy(exam_date_raw)
    session = request.form.get('session')

    if not exam_date:
        flash("Please enter an exam date.")
        return redirect(url_for('index'))
    if not session:
        flash("Please select a session.")
        return redirect(url_for('index'))

    if 'file' not in request.files:
        flash('No file selected.')
        return redirect(url_for('index'))

    file = request.files['file']
    if file.filename == '':
        flash('No file selected.')
        return redirect(url_for('index'))

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    try:
        df = read_student_data(filepath)
    except Exception as e:
        print("EXCEL READ ERROR:", e)      # DEBUG
        flash(f'Error reading Excel file: {e}')
        return redirect(url_for('index'))

    try:
        allocation_df = allocate_students(df, session)
        raw_path = os.path.join(OUTPUT_FOLDER, 'output.xlsx')
        export_allocation(allocation_df, raw_path)

        formatted_path = os.path.join(OUTPUT_FOLDER, 'final_output.xlsx')
        format_excel(
            input_file=raw_path,
            output_file=formatted_path,
            exam_date=exam_date,
            exam_time=session,
            college_title=college_name
        )

        pdf_path = os.path.join(OUTPUT_FOLDER, 'final_output.pdf')
        excel_to_pdf(formatted_path, pdf_path, college_name=college_title, exam_date=exam_date, exam_session=session)
        for f in os.listdir(CLASSROOM_PDF_DIR):
            try:
                os.remove(os.path.join(CLASSROOM_PDF_DIR, f))
            except:
                pass
        if os.path.exists(CLASSROOM_ZIP):
            try:
                os.remove(CLASSROOM_ZIP)
            except:
                pass

        generated = cpw.generate_all_classroom_pdfs(
            allocation_excel_path=raw_path,
            output_dir=CLASSROOM_PDF_DIR,
            school_title=college_title,
            exam_date=exam_date,
            session=session
        )
        with zipfile.ZipFile(CLASSROOM_ZIP, 'w', zipfile.ZIP_DEFLATED) as zf:
            for p in generated:
                arcname = os.path.basename(p)
                zf.write(p, arcname=arcname)

        flash("Seating plan generated successfully! Scroll down to download.")

    except Exception as e:
        print("ALLOCATION ERROR:", e)     # DEBUG
        flash(f'Error during allocation: {e}')
        return redirect(url_for('index'))

    preview_df = pd.read_excel(formatted_path).head(10)
    return render_template(
        'result.html',
        preview_table=preview_df.to_html(
            classes='table table-bordered table-sm text-center',
            index=False,
            escape=False
        ),
        download_file="final_output.xlsx",
        college_name=college_name,
        exam_date=exam_date,
        session=session
    )

@app.route('/download')
def download_output():
    formatted_path = os.path.join(OUTPUT_FOLDER, 'final_output.xlsx')
    if os.path.exists(formatted_path):
        return send_file(formatted_path, as_attachment=True)
    flash('No generated file found.')
    return redirect(url_for('index'))

@app.route('/download_pdf')
def download_pdf():
    pdf_path = os.path.join(OUTPUT_FOLDER, 'final_output.pdf')
    if os.path.exists(pdf_path):
        return send_file(pdf_path, as_attachment=True)
    flash('PDF not found.')
    return redirect(url_for('index'))

@app.route('/download_classroom_pdfs')
def download_classroom_pdfs():
    if os.path.exists(CLASSROOM_ZIP):
        return send_file(CLASSROOM_ZIP, as_attachment=True)
    flash('Classroom PDFs not found. Generate the seating plan first.')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)