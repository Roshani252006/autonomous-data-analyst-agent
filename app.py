
import io
from xml.sax.saxutils import escape

import streamlit as st
import pandas as pd
import plotly.express as px

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from modules.ai_agent import (
    generate_sql,
    generate_insights,
    generate_executive_summary,
    generate_cleaning_suggestions,
    detect_anomalies
)

from modules.database import load_data_to_duckdb, execute_query


# --------------------------------------------------
# PDF REPORT GENERATION
# --------------------------------------------------

def create_pdf_report(
    question,
    sql_query,
    result_df,
    insights,
    executive_summary
):

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(
        Paragraph(
            "Autonomous Data Analyst Agent",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph("Analysis Question", styles["Heading2"])
    )

    story.append(
        Paragraph(
            escape(str(question)),
            styles["BodyText"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Generated SQL Query", styles["Heading2"])
    )

    story.append(
        Paragraph(
            escape(str(sql_query)),
            styles["Code"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Analysis Results", styles["Heading2"])
    )

    table_data = [result_df.columns.tolist()]

    table_data.extend(
        result_df.head(30).fillna("").astype(str).values.tolist()
    )

    report_table = Table(
        table_data,
        repeatRows=1
    )

    report_table.setStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 5)
    ])

    story.append(report_table)
    story.append(Spacer(1, 15))

    story.append(
        Paragraph("AI-Generated Insights", styles["Heading2"])
    )

    story.append(
        Paragraph(
            escape(str(insights)).replace("\n", "<br/>"),
            styles["BodyText"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Executive Summary", styles["Heading2"])
    )

    story.append(
        Paragraph(
            escape(str(executive_summary)).replace("\n", "<br/>"),
            styles["BodyText"]
        )
    )

    document.build(story)

    buffer.seek(0)

    return buffer


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Autonomous Data Analyst Agent",
    page_icon="📊",
    layout="wide"
)

# --------------------------------------------------
# CHAT HISTORY INITIALIZATION
# --------------------------------------------------

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
# --------------------------------------------------
# CHAT HISTORY SIDEBAR
# --------------------------------------------------

st.sidebar.title("💬 Chat History")

if st.session_state.chat_history:

    for index, chat in enumerate(st.session_state.chat_history):

        with st.sidebar.expander(
            f"Chat {index + 1}: {chat['question']}"
        ):

            st.write("**Generated SQL Query:**")
            st.code(chat["sql"], language="sql")

            st.write("**Analysis Result:**")
            st.text(chat["result"])

else:

    st.sidebar.info("No previous conversations yet.")

if st.sidebar.button("🗑️ Clear Chat History"):

    st.session_state.chat_history = []
    st.rerun()
# --------------------------------------------------
# APPLICATION TITLE
# --------------------------------------------------

st.title("📊 Autonomous Data Analyst Agent")

st.write(
    "Upload your dataset and ask questions "
    "to analyze your data using AI."
)


# --------------------------------------------------
# FILE UPLOADER
# --------------------------------------------------

uploaded_file = st.file_uploader(
    "Upload your CSV or Excel file",
    type=["csv", "xlsx", "xls"],
    key="dataset_uploader"
)


if uploaded_file is not None:

    st.success("File uploaded successfully!")

    # --------------------------------------------------
    # READ DATASET
    # --------------------------------------------------

    try:

        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file)

        else:
            df = pd.read_excel(uploaded_file)

    except Exception as e:

        st.error(f"Unable to read the uploaded file: {e}")
        st.stop()

    if df.empty or len(df.columns) == 0:

        st.error("The uploaded dataset is empty.")
        st.stop()

    # --------------------------------------------------
    # ACTUAL DATA CLEANING
    # --------------------------------------------------

    st.subheader("🧹 Actual Data Cleaning")

    remove_duplicates = st.checkbox(
        "Remove duplicate rows",
        key="remove_duplicates"
    )

    missing_option = st.selectbox(
        "How should missing values be handled?",
        [
            "Keep as they are",
            "Remove rows with missing values",
            "Fill missing values"
        ],
        key="missing_values_option"
    )

    if remove_duplicates:
        df = df.drop_duplicates()

    if missing_option == "Remove rows with missing values":

        df = df.dropna()

    elif missing_option == "Fill missing values":

        for column in df.columns:

            if df[column].isnull().any():

                if pd.api.types.is_numeric_dtype(df[column]):

                    median_value = df[column].median()

                    if pd.notna(median_value):

                        df[column] = df[column].fillna(
                            median_value
                        )

                else:

                    mode_value = df[column].mode()

                    if not mode_value.empty:

                        df[column] = df[column].fillna(
                            mode_value[0]
                        )

    st.write("Rows after cleaning:", len(df))

    if df.empty:

        st.warning(
            "No rows remain after cleaning. "
            "Please change your cleaning options."
        )
        st.stop()

    # --------------------------------------------------
    # DATA FILTERING
    # --------------------------------------------------

    st.subheader("🔎 Data Filtering")

    filterable_columns = [
        col for col in df.columns
        if df[col].nunique(dropna=True) <= 50
    ]

    if filterable_columns:

        filter_column = st.selectbox(
            "Select a column to filter",
            ["None"] + filterable_columns,
            key="filter_column"
        )

        if filter_column != "None":

            filter_values = sorted(
                df[filter_column]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )

            selected_value = st.selectbox(
                "Select a value",
                ["All"] + filter_values,
                key="filter_value"
            )

            if selected_value != "All":

                df = df[
                    df[filter_column].astype(str) == selected_value
                ]

                st.success("Data filtered successfully!")

    else:

        st.info(
            "No suitable columns available for filtering."
        )

    if df.empty:

        st.warning("No data available after filtering.")
        st.stop()

    # --------------------------------------------------
    # DUCKDB CONNECTION
    # --------------------------------------------------

    connection = load_data_to_duckdb(df)

    # --------------------------------------------------
    # DATASET PREVIEW
    # --------------------------------------------------

    st.subheader("Dataset Preview")

    st.dataframe(
        df.head(10),
        use_container_width=True
    )

    # --------------------------------------------------
    # DATASET INFORMATION
    # --------------------------------------------------

    st.subheader("Dataset Information")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Rows", df.shape[0])

    col2.metric("Total Columns", df.shape[1])

    col3.metric(
        "Missing Values",
        int(df.isnull().sum().sum())
    )

    # --------------------------------------------------
    # ADVANCED DATA PROFILING
    # --------------------------------------------------

    st.subheader("🔍 Advanced Data Profiling")

    profiling_df = pd.DataFrame({

        "Column Name": df.columns,

        "Data Type": df.dtypes.astype(str).values,

        "Missing Values": df.isnull().sum().values,

        "Missing Percentage": (
            df.isnull().mean().values * 100
        ).round(2),

        "Unique Values": df.nunique().values

    })

    st.write(
        "Total Duplicate Rows:",
        int(df.duplicated().sum())
    )

    st.dataframe(
        profiling_df,
        use_container_width=True
    )

    # --------------------------------------------------
    # STATISTICAL SUMMARY
    # --------------------------------------------------

    st.subheader("Statistical Summary")

    st.write(
        df.describe(include="all")
    )

    # --------------------------------------------------
    # INTERACTIVE DASHBOARD
    # --------------------------------------------------

    st.subheader("📊 Interactive Dashboard")

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    if numeric_columns:

        selected_metric = st.selectbox(
            "Select a numerical metric",
            numeric_columns,
            key="dashboard_metric"
        )

        dashboard_chart = st.selectbox(
            "Select chart type",
            ["Histogram", "Box Plot"],
            key="dashboard_chart_type"
        )

        if dashboard_chart == "Histogram":

            fig = px.histogram(
                df,
                x=selected_metric,
                title=f"Distribution of {selected_metric}"
            )

        else:

            fig = px.box(
                df,
                y=selected_metric,
                title=f"Box Plot of {selected_metric}"
            )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="interactive_dashboard_chart"
        )

    else:

        st.info(
            "No numerical columns available for dashboard charts."
        )

    # --------------------------------------------------
    # AI DATA ANALYST
    # --------------------------------------------------

    st.subheader("🤖 Ask Your Data Analyst")

    user_question = st.text_input(
        "Ask a question about your dataset",
        placeholder="Example: Which product has the highest sales?",
        key="analyst_question"
    )

    analyze_button = st.button(
        "Analyze Data",
        key="analyze_data_button"
    )

    if analyze_button and user_question.strip():

        try:

            # ------------------------------------------
            # GENERATE SQL
            # ------------------------------------------

            with st.spinner(
                "Gemini is analyzing your question..."
            ):

                sql_query = generate_sql(
                    user_question,
                    df
                )

            st.subheader("Generated SQL Query")

            st.code(
                sql_query,
                language="sql"
            )

            # ------------------------------------------
            # EXECUTE SQL
            # ------------------------------------------

            result_df = execute_query(
                connection,
                sql_query
            )
            # Save conversation to Chat History
            st.session_state.chat_history.append({
                "question": user_question,
                "sql": sql_query,
                "result": result_df.head(10).to_string(index=False)
            })

            st.subheader("📊 Analysis Result")

            st.dataframe(
                result_df,
                use_container_width=True
            )

            # ------------------------------------------
            # DOWNLOAD CSV
            # ------------------------------------------

            st.subheader("📥 Download Analysis Results")

            csv_data = result_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="Download CSV",
                data=csv_data,
                file_name="analysis_results.csv",
                mime="text/csv",
                on_click="ignore",
                key="download_csv"
            )

            # ------------------------------------------
            # DOWNLOAD EXCEL
            # ------------------------------------------

            excel_buffer = io.BytesIO()

            with pd.ExcelWriter(
                excel_buffer,
                engine="openpyxl"
            ) as writer:

                result_df.to_excel(
                    writer,
                    index=False,
                    sheet_name="Analysis Results"
                )

            st.download_button(
                label="Download Excel",
                data=excel_buffer.getvalue(),
                file_name="analysis_results.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                on_click="ignore",
                key="download_excel"
            )

            # ------------------------------------------
            # AI-GENERATED INSIGHTS
            # ------------------------------------------

            st.subheader("🧠 AI-Generated Insights")

            insights = "AI insights could not be generated."

            try:

                with st.spinner("Generating insights..."):

                    insights = generate_insights(
                        user_question,
                        result_df
                    )

                st.markdown(insights)

            except Exception as e:

                st.warning(
                    f"AI Insights unavailable: {e}"
                )

            # ------------------------------------------
            # EXECUTIVE SUMMARY
            # ------------------------------------------

            st.subheader(
                "📋 AI-Generated Executive Summary"
            )

            executive_summary = (
                "Executive summary could not be generated."
            )

            try:

                with st.spinner(
                    "Preparing executive summary..."
                ):

                    executive_summary = generate_executive_summary(
                        user_question,
                        result_df
                    )

                st.markdown(executive_summary)

            except Exception as e:

                st.warning(
                    f"Executive Summary unavailable: {e}"
                )

            # ------------------------------------------
            # PDF REPORT
            # ------------------------------------------

            st.subheader("📄 Download PDF Report")

            try:

                pdf_buffer = create_pdf_report(
                    user_question,
                    sql_query,
                    result_df,
                    insights,
                    executive_summary
                )

                st.download_button(
                    label="Download PDF Report",
                    data=pdf_buffer,
                    file_name="data_analysis_report.pdf",
                    mime="application/pdf",
                    key="download_pdf"
                )

            except Exception as e:

                st.warning(
                    f"PDF Report unavailable: {e}"
                )

            # ------------------------------------------
            # AI DATA CLEANING SUGGESTIONS
            # ------------------------------------------

            st.subheader(
                "🧹 AI-Powered Data Cleaning Suggestions"
            )

            try:

                with st.spinner(
                    "Checking dataset quality..."
                ):

                    cleaning_suggestions = (
                        generate_cleaning_suggestions(df)
                    )

                st.markdown(cleaning_suggestions)

            except Exception as e:

                st.warning(
                    f"Data Cleaning Suggestions unavailable: {e}"
                )

            # ------------------------------------------
            # ANOMALY DETECTION
            # ------------------------------------------

            st.subheader("🚨 Anomaly Detection")

            try:

                with st.spinner(
                    "Detecting unusual values..."
                ):

                    anomaly_report = detect_anomalies(df)

                if anomaly_report:

                    anomaly_df = pd.DataFrame.from_records(
                        anomaly_report
                    )

                    st.write(
                        "Total unusual values detected:",
                        len(anomaly_df)
                    )

                    st.dataframe(
                        anomaly_df,
                        use_container_width=True
                    )

                else:

                    st.success(
                        "No significant numerical anomalies detected."
                    )

            except Exception as e:

                st.warning(
                    f"Anomaly Detection unavailable: {e}"
                )

            # ------------------------------------------
            # CORRELATION ANALYSIS
            # ------------------------------------------

            st.subheader("📊 Correlation Analysis")

            try:

                numeric_df = df.select_dtypes(
                    include="number"
                )

                if numeric_df.shape[1] >= 2:

                    correlation = numeric_df.corr()

                    correlation_fig = px.imshow(
                        correlation,
                        text_auto=True,
                        color_continuous_scale="RdBu_r",
                        title="Correlation Between Numerical Columns"
                    )

                    st.plotly_chart(
                        correlation_fig,
                        use_container_width=True,
                        key="correlation_analysis_chart"
                    )

                else:

                    st.info(
                        "At least two numerical columns are required."
                    )

            except Exception as e:

                st.warning(
                    f"Correlation Analysis unavailable: {e}"
                )

            # ------------------------------------------
            # INTELLIGENT DATA VISUALIZATION
            # ------------------------------------------

            st.subheader(
                "📈 Intelligent Data Visualization"
            )

            try:

                if len(result_df) == 0:

                    st.info(
                        "No data available to generate a chart."
                    )

                else:

                    result_numeric_columns = (
                        result_df.select_dtypes(
                            include="number"
                        ).columns.tolist()
                    )

                    result_categorical_columns = [
                        col for col in result_df.columns
                        if col not in result_numeric_columns
                    ]

                    question = user_question.lower()

                    intelligent_fig = None

                    # Scatter Chart

                    if (
                        any(
                            word in question
                            for word in [
                                "relationship",
                                "correlation",
                                "compare relationship"
                            ]
                        )
                        and len(result_numeric_columns) >= 2
                    ):

                        intelligent_fig = px.scatter(
                            result_df,
                            x=result_numeric_columns[0],
                            y=result_numeric_columns[1],
                            title="Relationship Between Variables"
                        )

                    # Pie Chart

                    elif (
                        any(
                            word in question
                            for word in [
                                "distribution",
                                "share",
                                "proportion",
                                "percentage"
                            ]
                        )
                        and result_categorical_columns
                        and result_numeric_columns
                    ):

                        intelligent_fig = px.pie(
                            result_df,
                            names=result_categorical_columns[0],
                            values=result_numeric_columns[0],
                            title="Data Distribution"
                        )

                    # Line Chart

                    elif (
                        any(
                            word in question
                            for word in [
                                "trend",
                                "over time",
                                "monthly",
                                "yearly"
                            ]
                        )
                        and result_categorical_columns
                        and result_numeric_columns
                    ):

                        intelligent_fig = px.line(
                            result_df,
                            x=result_categorical_columns[0],
                            y=result_numeric_columns[0],
                            title="Trend Analysis",
                            markers=True
                        )

                    # Bar Chart

                    elif (
                        result_categorical_columns
                        and result_numeric_columns
                    ):

                        intelligent_fig = px.bar(
                            result_df,
                            x=result_categorical_columns[0],
                            y=result_numeric_columns[0],
                            title="Comparison Analysis"
                        )

                    # Fallback: Two Numerical Columns

                    elif len(result_numeric_columns) >= 2:

                        intelligent_fig = px.scatter(
                            result_df,
                            x=result_numeric_columns[0],
                            y=result_numeric_columns[1],
                            title="Data Relationship"
                        )

                    # Fallback: One Numerical Column

                    elif len(result_numeric_columns) == 1:

                        intelligent_fig = px.histogram(
                            result_df,
                            x=result_numeric_columns[0],
                            title="Numerical Data Distribution"
                        )

                    # Fallback: One Categorical Column

                    elif len(result_categorical_columns) == 1:

                        intelligent_fig = px.histogram(
                            result_df,
                            x=result_categorical_columns[0],
                            title="Category Distribution"
                        )

                    if intelligent_fig is not None:

                        st.plotly_chart(
                            intelligent_fig,
                            use_container_width=True,
                            key="intelligent_visualization_chart"
                        )

                    else:

                        st.info(
                            "No suitable chart could be generated."
                        )

            except Exception as e:

                st.warning(
                    f"Intelligent Visualization unavailable: {e}"
                )

        except Exception as e:

            st.error(f"Error: {e}")


else:

    st.info(
        "Please upload a CSV or Excel dataset to begin."
    )
