import pandas as pd

def read_student_data(file_path):
    try:
        df = pd.read_excel(file_path, header=3)
        df = df.dropna(how='all')
        df.columns = [col.strip() for col in df.columns]

        expected_cols = ['S No', 'USN', 'Student Name', 'Subject Code', 'Subject Name', 'Semester']
        for col in expected_cols:
            if col not in df.columns:
                raise ValueError(f"Missing Expected Column: {col}")

        df['USN'] = df['USN'].astype(str).str.strip().str.upper()
        df['Student Name'] = df['Student Name'].astype(str).str.strip()
        df['Subject Code'] = df['Subject Code'].astype(str).str.strip().str.upper()
        df['Subject Name'] = df['Subject Name'].astype(str).str.strip()

        return df.reset_index(drop=True)
    except Exception as e:
        raise RuntimeError(f"Error reading Student data: {e}")
