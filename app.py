
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sqlite3
import os
from io import StringIO

# -------------------- PAGE SETTINGS --------------------

st.set_page_config(
    page_title="Student Performance Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("Student Performance Analytics and Management System")
st.write("Analyze student performance, explore patterns and manage student records.")

# -------------------- DATASET LOADING --------------------

CSV_FILE = "StudentPerformanceFactors.csv"
DB_FILE = "student_performance.db"

if not os.path.exists(CSV_FILE):
    st.error("CSV file not found. Keep StudentPerformanceFactors.csv in the same folder as app.py.")
    st.stop()

df = pd.read_csv(CSV_FILE)

# -------------------- MISSING VALUE HANDLING --------------------

missing_before = df.isnull().sum()

for col in df.columns:
    if df[col].isnull().sum() > 0:
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna(df[col].mode()[0])

# -------------------- NUMPY AND PANDAS --------------------

df["Study_Efficiency"] = np.where(
    df["Hours_Studied"] > 0,
    df["Exam_Score"] / df["Hours_Studied"],
    0
)

df["Performance_Category"] = np.where(
    df["Exam_Score"] >= 80,
    "Excellent",
    np.where(df["Exam_Score"] >= 60, "Good", "Needs Improvement")
)

# -------------------- DATABASE CONNECTION --------------------

def connect_db():
    return sqlite3.connect(DB_FILE)

def initialize_database():

    conn = connect_db()
    cursor = conn.cursor()

    columns = []

    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            columns.append(f'"{col}" REAL')
        else:
            columns.append(f'"{col}" TEXT')

    create_query = """
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        Age INTEGER,
        """ + ", ".join(columns) + ")"

    cursor.execute(create_query)

    cursor.execute("SELECT COUNT(*) FROM students")
    count = cursor.fetchone()[0]

    # Insert original CSV records only once
    if count == 0:

        column_names = list(df.columns)

        placeholders = ", ".join(["?"] * len(column_names))

        insert_query = (
            "INSERT INTO students (" +
            ", ".join([f'"{col}"' for col in column_names]) +
            ") VALUES (" + placeholders + ")"
        )

        records = []

        for row in df[column_names].itertuples(index=False, name=None):
            clean_row = []

            for value in row:
                if pd.isna(value):
                    clean_row.append(None)
                elif hasattr(value, "item"):
                    clean_row.append(value.item())
                else:
                    clean_row.append(value)

            records.append(tuple(clean_row))

        cursor.executemany(insert_query, records)

    conn.commit()
    conn.close()


initialize_database()

# -------------------- DATABASE FUNCTIONS --------------------

def read_students():
    conn = connect_db()
    data = pd.read_sql_query("SELECT * FROM students", conn)
    conn.close()
    return data


def search_student(student_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE student_id = ?",
        (student_id,)
    )

    result = cursor.fetchone()
    columns = [description[0] for description in cursor.description]

    conn.close()

    if result:
        return pd.DataFrame([result], columns=columns)

    return None


# -------------------- TABS --------------------

tab1, tab2, tab3 = st.tabs([
    "NumPy and Pandas",
    "Data Visualization",
    "Database Management"
])

# ==========================================================
# TAB 1: NUMPY AND PANDAS
# ==========================================================

with tab1:

    st.header("1. NumPy and Pandas Analysis")

    st.subheader("First 10 Student Records")
    st.dataframe(df.head(10), use_container_width=True)

    st.subheader("Dataset Information")

    info = StringIO()
    df.info(buf=info)

    st.text(info.getvalue())

    st.subheader("Dataset Description")
    st.dataframe(df.describe(), use_container_width=True)

    st.subheader("Missing Values")

    missing_data = pd.DataFrame({
        "Missing Before Cleaning": missing_before,
        "Missing After Cleaning": df.isnull().sum()
    })

    st.dataframe(missing_data, use_container_width=True)

    st.success("Missing values have been handled successfully.")

    st.subheader("NumPy Statistical Calculations")

    exam_scores = df["Exam_Score"].to_numpy()
    study_hours = df["Hours_Studied"].to_numpy()

    col1, col2, col3 = st.columns(3)

    col1.metric("Mean Exam Score", f"{np.mean(exam_scores):.2f}")
    col2.metric("Median Exam Score", f"{np.median(exam_scores):.2f}")
    col3.metric("Standard Deviation", f"{np.std(exam_scores):.2f}")

    col4, col5, col6 = st.columns(3)

    col4.metric("Minimum Study Hours", f"{np.min(study_hours):.0f}")
    col5.metric("Maximum Study Hours", f"{np.max(study_hours):.0f}")
    col6.metric("Students Scoring Above 80", int(np.sum(exam_scores > 80)))

    st.subheader("New Calculated Columns")

    st.write("Study Efficiency = Exam Score / Hours Studied")

    st.write("Performance Category:")
    st.write("- Excellent: Exam Score >= 80")
    st.write("- Good: Exam Score between 60 and 79")
    st.write("- Needs Improvement: Exam Score below 60")

    st.dataframe(
        df[[
            "Hours_Studied",
            "Exam_Score",
            "Study_Efficiency",
            "Performance_Category"
        ]].head(10),
        use_container_width=True
    )


# ==========================================================
# TAB 2: DATA EXPLORATION AND VISUALIZATION
# ==========================================================

with tab2:

    st.header("2. Student Performance Dashboard")

    st.subheader("Interactive Filters")

    col1, col2 = st.columns(2)

    with col1:
        gender_filter = st.multiselect(
            "Select Gender",
            df["Gender"].dropna().unique(),
            default=list(df["Gender"].dropna().unique())
        )

        parental_filter = st.multiselect(
            "Parental Involvement",
            df["Parental_Involvement"].dropna().unique(),
            default=list(df["Parental_Involvement"].dropna().unique())
        )

    with col2:
        resource_filter = st.multiselect(
            "Access to Resources",
            df["Access_to_Resources"].dropna().unique(),
            default=list(df["Access_to_Resources"].dropna().unique())
        )

        motivation_filter = st.multiselect(
            "Motivation Level",
            df["Motivation_Level"].dropna().unique(),
            default=list(df["Motivation_Level"].dropna().unique())
        )

    filtered_df = df[
        (df["Gender"].isin(gender_filter)) &
        (df["Parental_Involvement"].isin(parental_filter)) &
        (df["Access_to_Resources"].isin(resource_filter)) &
        (df["Motivation_Level"].isin(motivation_filter))
    ]

    st.subheader("Overall Student Statistics")

    if len(filtered_df) > 0:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Average Exam Score",
            f"{filtered_df['Exam_Score'].mean():.2f}"
        )

        col2.metric(
            "Average Study Hours",
            f"{filtered_df['Hours_Studied'].mean():.2f}"
        )

        col3.metric(
            "Average Attendance",
            f"{filtered_df['Attendance'].mean():.2f}%"
        )

        st.write("Filtered Student Records")
        st.dataframe(filtered_df, use_container_width=True)

        # BAR CHART

        st.subheader("Average Exam Score Based on Gender")

        gender_scores = filtered_df.groupby("Gender")["Exam_Score"].mean()

        fig, ax = plt.subplots()
        gender_scores.plot(kind="bar", ax=ax)

        ax.set_xlabel("Gender")
        ax.set_ylabel("Average Exam Score")
        ax.set_title("Average Exam Score by Gender")
        ax.tick_params(axis="x", rotation=0)

        st.pyplot(fig)
        plt.close(fig)

        # PIE CHART

        st.subheader("Performance Category Distribution")

        category_count = filtered_df["Performance_Category"].value_counts()

        fig, ax = plt.subplots()

        ax.pie(
            category_count,
            labels=category_count.index,
            autopct="%1.1f%%",
            startangle=90
        )

        ax.set_title("Student Performance Categories")

        st.pyplot(fig)
        plt.close(fig)

        # HISTOGRAM

        st.subheader("Distribution of Examination Scores")

        fig, ax = plt.subplots()

        ax.hist(
            filtered_df["Exam_Score"],
            bins=10,
            edgecolor="black"
        )

        ax.set_xlabel("Exam Score")
        ax.set_ylabel("Number of Students")
        ax.set_title("Examination Score Distribution")

        st.pyplot(fig)
        plt.close(fig)

        # SCATTER PLOT

        st.subheader("Study Hours vs Examination Scores")

        fig, ax = plt.subplots()

        ax.scatter(
            filtered_df["Hours_Studied"],
            filtered_df["Exam_Score"],
            alpha=0.5
        )

        ax.set_xlabel("Hours Studied")
        ax.set_ylabel("Exam Score")
        ax.set_title("Study Hours and Exam Score Relationship")

        st.pyplot(fig)
        plt.close(fig)

        # COMPARATIVE TABLE

        st.subheader("Parental Involvement Comparison")

        parental_summary = (
            filtered_df.groupby("Parental_Involvement")["Exam_Score"]
            .mean()
            .reset_index()
        )

        parental_summary.columns = [
            "Parental Involvement",
            "Average Exam Score"
        ]

        st.dataframe(
            parental_summary.round(2),
            use_container_width=True
        )

        # CSV DOWNLOAD

        st.subheader("Download Filtered Records")

        csv_data = filtered_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Student Records as CSV",
            data=csv_data,
            file_name="filtered_student_records.csv",
            mime="text/csv"
        )

    else:
        st.warning("No student records found for the selected filters.")


# ==========================================================
# TAB 3: SQLITE DATABASE MANAGEMENT
# ==========================================================

with tab3:

    st.header("3. Student Database Management")

    st.write("Database Name: student_performance.db")
    st.write("Table Name: students")

    st.success("SQLite database is connected successfully.")

    db_tab1, db_tab2, db_tab3, db_tab4, db_tab5 = st.tabs([
        "Create",
        "Read",
        "Update",
        "Delete",
        "Search"
    ])

    # -------------------- CREATE --------------------

    with db_tab1:

        st.subheader("Add New Student")

        with st.form("add_student_form"):

            gender = st.selectbox(
                "Gender",
                ["Male", "Female"]
            )

            age = st.number_input(
                "Age",
                min_value=1,
                max_value=100,
                value=18
            )

            hours = st.number_input(
                "Hours Studied",
                min_value=0,
                max_value=24,
                value=5
            )

            attendance = st.number_input(
                "Attendance",
                min_value=0,
                max_value=100,
                value=80
            )

            exam_score = st.number_input(
                "Exam Score",
                min_value=0,
                max_value=100,
                value=70
            )

            parental = st.selectbox(
                "Parental Involvement",
                ["Low", "Medium", "High"]
            )

            resources = st.selectbox(
                "Access to Resources",
                ["Low", "Medium", "High"]
            )

            motivation = st.selectbox(
                "Motivation Level",
                ["Low", "Medium", "High"]
            )

            submitted = st.form_submit_button("Add Student")

            if submitted:

                conn = connect_db()
                cursor = conn.cursor()

                cursor.execute(
                    """
                    INSERT INTO students
                    (Age, Gender, Hours_Studied, Attendance,
                    Exam_Score, Parental_Involvement,
                    Access_to_Resources, Motivation_Level)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        age,
                        gender,
                        hours,
                        attendance,
                        exam_score,
                        parental,
                        resources,
                        motivation
                    )
                )

                conn.commit()
                conn.close()

                st.success("New student added successfully!")
                st.rerun()

    # -------------------- READ --------------------

    with db_tab2:

        st.subheader("All Student Records from SQLite")

        database_df = read_students()

        st.dataframe(database_df, use_container_width=True)

        st.write("Total Students:", len(database_df))

    # -------------------- UPDATE --------------------

    with db_tab3:

        st.subheader("Update Student Details")

        update_id = st.number_input(
            "Enter Student ID to Update",
            min_value=1,
            step=1,
            key="update_id"
        )

        selected_student = search_student(update_id)

        if selected_student is not None:

            st.write("Current Student Details")
            st.dataframe(selected_student, use_container_width=True)

            with st.form("update_student_form"):

                new_gender = st.selectbox(
                    "Gender",
                    ["Male", "Female"],
                    index=0 if selected_student.iloc[0]["Gender"] == "Male" else 1
                )

                new_age = st.number_input(
                    "Age",
                    min_value=1,
                    max_value=100,
                    value=int(selected_student.iloc[0]["Age"])
                    if pd.notna(selected_student.iloc[0]["Age"]) else 18
                )

                new_hours = st.number_input(
                    "Hours Studied",
                    min_value=0,
                    max_value=24,
                    value=int(selected_student.iloc[0]["Hours_Studied"])
                )

                new_attendance = st.number_input(
                    "Attendance",
                    min_value=0,
                    max_value=100,
                    value=int(selected_student.iloc[0]["Attendance"])
                )

                new_score = st.number_input(
                    "Exam Score",
                    min_value=0,
                    max_value=100,
                    value=int(selected_student.iloc[0]["Exam_Score"])
                )

                update_button = st.form_submit_button("Update Student")

                if update_button:

                    conn = connect_db()
                    cursor = conn.cursor()

                    cursor.execute(
                        """
                        UPDATE students
                        SET Gender = ?, Age = ?, Hours_Studied = ?,
                        Attendance = ?, Exam_Score = ?
                        WHERE student_id = ?
                        """,
                        (
                            new_gender,
                            new_age,
                            new_hours,
                            new_attendance,
                            new_score,
                            update_id
                        )
                    )

                    conn.commit()
                    conn.close()

                    st.success("Student record updated successfully!")
                    st.rerun()

        else:
            st.info("Enter an existing Student ID to update the record.")

    # -------------------- DELETE --------------------

    with db_tab4:

        st.subheader("Delete Student Record")

        delete_id = st.number_input(
            "Enter Student ID to Delete",
            min_value=1,
            step=1,
            key="delete_id"
        )

        delete_student = search_student(delete_id)

        if delete_student is not None:

            st.write("Student Record")
            st.dataframe(delete_student, use_container_width=True)

            if st.button("Delete Student"):

                conn = connect_db()
                cursor = conn.cursor()

                cursor.execute(
                    "DELETE FROM students WHERE student_id = ?",
                    (delete_id,)
                )

                conn.commit()
                conn.close()

                st.success("Student deleted successfully!")
                st.rerun()

        else:
            st.info("No student found with this ID.")

    # -------------------- SEARCH --------------------

    with db_tab5:

        st.subheader("Search Student by Student ID")

        search_id = st.number_input(
            "Enter Student ID",
            min_value=1,
            step=1,
            key="search_id"
        )

        if st.button("Search Student"):

            result = search_student(search_id)

            if result is not None:

                st.success("Student record found!")

                st.dataframe(
                    result,
                    use_container_width=True
                )

            else:
                st.error("Student ID not found.")

    st.divider()

    st.caption(
        "Student Performance Analytics and Management System | "
        "Developed using Python, NumPy, Pandas, Matplotlib, SQLite and Streamlit"
    )
