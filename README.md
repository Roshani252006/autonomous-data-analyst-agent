# 🤖 Autonomous Data Analyst Agent

An AI-powered data analysis application that allows users to upload datasets and ask questions in natural language. The application generates SQL queries, performs data analysis, creates visualizations, and provides AI-powered insights.

## 🚀 Live Demo

**Try the application:** https://autonomous-data-analyst-agent-fkdyjkyy92hrc5e2pfuypj.streamlit.app/

## ✨ Features

- **Dataset Upload:** Upload CSV and Excel files.
- **AI-Powered SQL Generation:** Convert natural-language questions into SQL queries.
- **Data Analysis:** Execute SQL queries using DuckDB.
- **Interactive Visualizations:** Generate charts using Plotly.
- **AI Insights:** Get meaningful insights from uploaded datasets.
- **Executive Summary:** Generate AI-powered analytical summaries.
- **Data Cleaning:** Identify missing values, duplicates, and cleaning suggestions.
- **Anomaly Detection:** Detect unusual values in numerical columns.
- **Correlation Analysis:** Explore relationships between numerical variables.
- **Data Profiling:** View dataset information and statistical summaries.
- **Download Reports:** Export analysis results in CSV, Excel, and PDF formats.
- **Chat History:** Review previous questions and analysis results during the session.

## 🛠️ Technologies Used

- Python
- Streamlit
- Google Gemini API
- Pandas
- DuckDB
- SQLGlot
- Plotly
- ReportLab

## ⚙️ Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Roshani252006/autonomous-data-analyst-agent.git
```

### 2. Navigate to the project folder

```bash
cd autonomous-data-analyst-agent
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your Gemini API key

Create a `.env` file in the project folder and add:

```env
GEMINI_API_KEY=your_api_key_here
```

Never upload your actual API key to GitHub.

### 5. Run the application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

## 📊 How to Use

1. Open the live application.
2. Upload a CSV or Excel dataset.
3. Enter a question about your data.
4. Let the AI generate and execute the SQL query.
5. Explore the results, visualizations, and insights.
6. Download your analysis reports.

## 🎯 Project Objective

The objective of this project is to simplify data analysis by combining artificial intelligence with SQL and interactive visualization tools. It helps users explore datasets and understand valuable information without manually writing SQL queries.

## 👩‍💻 Developed By

**Roshani**

GitHub: [Roshani252006](https://github.com/Roshani252006)

---

⭐ If you find this project useful, consider giving the repository a star!
