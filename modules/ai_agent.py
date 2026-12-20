
import os
import pandas as pd
import time
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Initialize Google Gemini
def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets["GEMINI_API_KEY"]
        except (KeyError, FileNotFoundError):
            api_key = None

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY not found. Please configure your API key."
        )

    return genai.Client(api_key=api_key)
# Generate SQL from natural language

def generate_sql(question, df):

    client = get_gemini_client()

    columns = list(df.columns)

    sample_data = df.head(5).to_string(index=False)

    prompt = f"""
    You are an expert Data Analyst.

    Convert the user's question into a DuckDB SQL query.

    Database table name: uploaded_data

    Available columns: {columns}

    Sample dataset:
    {sample_data}

    User question: {question}

    Rules:
    1. Generate only SELECT queries.
    2. Never generate INSERT, UPDATE, DELETE or DROP.
    3. Use only the available columns.
    4. Use valid DuckDB SQL syntax.
    5. Use APPROX_QUANTILE(column, 0.5) for approximate median.
    6. Never use APPROX_QUANTILES (plural).
    7. Use MEDIAN(column) when an exact median is needed.
    8. Use AVG(), SUM(), MIN(), MAX(), COUNT() and STDDEV_SAMP()
       for supported aggregate calculations.
    9. Put column names containing spaces or special characters
       inside double quotes.
    10. Use uploaded_data as the only table.
    11. Return only the SQL query.
    12. Do not include markdown or explanations.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text.strip()

    
def generate_insights(question, result_df):

    client = get_gemini_client()

    result_sample = result_df.head(20).to_string(index=False)

    prompt = f"""
    You are an expert Data Analyst.

    Analyze the SQL query results and provide useful insights.

    User question: {question}

    Analysis results:
    {result_sample}

    Instructions:
    1. Explain the main findings in simple English.
    2. Highlight important patterns.
    3. Mention useful observations.
    4. Do not invent facts or numbers.
    5. Do not claim causation from correlation.
    6. Use clear bullet points.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text.strip()

def generate_executive_summary(question, result_df):

    client = get_gemini_client()

    result_sample = result_df.head(20).to_string(index=False)

    prompt = f"""
    You are a professional business data analyst.

    Create an executive summary based on the analysis results.

    User question: {question}

    Analysis results:
    {result_sample}

    Include:
    1. Overall summary
    2. Key findings
    3. Important patterns
    4. Business recommendations

    Use simple, professional English.
    Use bullet points.
    Do not invent facts, numbers, or conclusions.
    Do not claim causation without evidence.
    """

    for attempt in range(3):

        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            return response.text.strip()

        except Exception as e:

            error_message = str(e)

            if ("503" in error_message or "UNAVAILABLE" in error_message) and attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                raise

def generate_cleaning_suggestions(df):

    client = get_gemini_client()

    data_quality_report = f"""
    Dataset shape: {df.shape}

    Missing values:
    {df.isnull().sum().to_string()}

    Duplicate rows:
    {df.duplicated().sum()}

    Column data types:
    {df.dtypes.to_string()}
    """

    prompt = f"""
    You are an expert Data Quality Analyst.

    Review this dataset quality report:

    {data_quality_report}

    Provide:
    1. Missing value observations
    2. Duplicate record observations
    3. Data type issues
    4. Potential data quality concerns
    5. Recommended cleaning actions

    Use simple English and bullet points.
    Do not claim that an issue exists unless the report supports it.
    Do not invent data.
    """

    for attempt in range(3):

        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            return response.text.strip()

        except Exception as e:

            error_message = str(e)

            if ("503" in error_message or "UNAVAILABLE" in error_message) and attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                raise


def detect_anomalies(df):

    numeric_df = df.select_dtypes(
        include="number"
    ).reset_index(drop=True)

    anomaly_report = []

    for column in numeric_df.columns:

        mean = numeric_df[column].mean()
        std = numeric_df[column].std()

        if pd.notna(std) and std > 0:

            z_scores = (
                (numeric_df[column] - mean) / std
            )

            for position in range(len(numeric_df)):

                if abs(z_scores.iloc[position]) > 3:

                    anomaly_report.append({
                        "Row Number": position + 1,
                        "Column": column,
                        "Unusual Value": round(
                            float(numeric_df[column].iloc[position]), 2
                        ),
                        "Z-Score": round(
                            float(z_scores.iloc[position]), 2
                        )
                    })

    return anomaly_report