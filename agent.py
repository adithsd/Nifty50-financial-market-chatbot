import os
import json
import sqlite3
import pandas as pd
from langchain_community.utilities import SQLDatabase
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

def get_db_and_llm(api_key: str):
    # Connect to the SQLite database
    db = SQLDatabase.from_uri("sqlite:///market_data.db")
    
    os.environ["GOOGLE_API_KEY"] = api_key
    
    # Initialize the LLM
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, google_api_key=api_key)
    
    return db, llm

def run_query(query: str, api_key: str):
    try:
        db, llm = get_db_and_llm(api_key)
        schema = db.get_table_info()
        
        # 1. Custom Prompt to bypass Langchain's missing Chains library completely
        prompt = PromptTemplate.from_template(
            """You are a SQLite expert. Given an input question, create a syntactically correct SQLite query to run.
            Only return the raw SQL code wrapped in ```sql ``` blocks. Do not add any conversational text.
            Here is the table schema:
            {schema}
            
            IMPORTANT RULES:
            - If the user asks for "LIVE", "CURRENT", "REALTIME", or "LATEST" prices, you MUST use the `live_prices` table.
            - If the user asks for historical trends, high/low of the day, or volume on a specific date, use the `daily_prices` table.
            - The `live_prices` table has columns: symbol, last_price, change_pct, last_updated.
            
            Question: {question}
            SQL Query:"""
        )
        
        # Format prompt
        formatted_prompt = prompt.format(schema=schema, question=query)
        
        # 2. Get SQL Query from Gemini
        response = llm.invoke(formatted_prompt)
        sql_query = response.content
        
        # clean markdown formatting from the SQL code
        sql_query = sql_query.replace('```sql', '').replace('```sqlite', '').replace('```', '').strip()
        
        # 3. Execute the Query via pandas for easy dataframe returning
        conn = sqlite3.connect('market_data.db')
        try:
            df_result = pd.read_sql(sql_query, conn)
            # Fetch raw list result for LLM interpolation
            raw_data = df_result.to_dict('records')
        except Exception as query_err:
            return {
                "answer": f"Generated SQL was invalid: {sql_query}\n\nError: {query_err}",
                "sql": sql_query,
                "data": None
            }
        finally:
            conn.close()
        
        # 4. Format the final output sentence
        final_prompt = f"Based on the user's question: '{query}', the database returned this exact data: {raw_data}. Write a single, brief, conversional sentence answering the user's question using the data. Do not add any internal thoughts, just output the sentence."
        final_answer = llm.invoke(final_prompt)
        
        return {
            "answer": final_answer.content,
            "sql": sql_query,
            "data": df_result
        }
        
    except Exception as e:
        return f"Error executing query: {str(e)}"
