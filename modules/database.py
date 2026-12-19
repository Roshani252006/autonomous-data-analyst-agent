
import duckdb
import pandas as pd
import sqlglot
from sqlglot import exp


def load_data_to_duckdb(df: pd.DataFrame):
    """
    Load the uploaded DataFrame into an in-memory DuckDB table.
    """
    connection = duckdb.connect(database=":memory:")

    connection.register("dataframe_view", df)

    connection.execute(
        "CREATE TABLE uploaded_data AS SELECT * FROM dataframe_view"
    )

    return connection


def validate_sql(query: str):
    """
    Allow only SELECT queries that access uploaded_data.
    """

    if not query or not query.strip():
        raise ValueError("SQL query cannot be empty.")

    statements = [
        statement
        for statement in sqlglot.parse(query, read="duckdb")
        if statement is not None
    ]

    if len(statements) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]

    if not isinstance(parsed, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    # Check every referenced table.
    for table in parsed.find_all(exp.Table):

        if not isinstance(table.this, exp.Identifier):
            raise ValueError("Table functions are not allowed.")

        if table.name.lower() != "uploaded_data":
            raise ValueError(
                "You can only query the uploaded_data table."
            )

        if table.db or table.catalog:
            raise ValueError("External database references are not allowed.")

    return True


def execute_query(connection, query: str):
    """
    Validate and execute a read-only SQL query.
    """

    validate_sql(query)

    return connection.execute(query).fetchdf()
