import os
import threading
import logging
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.flask import SlackRequestHandler
from flask import Flask, request

from llm_sql import generate_sql
from db import run_query


load_dotenv()

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET")

if not SLACK_BOT_TOKEN or not SLACK_SIGNING_SECRET:
    raise ValueError("Slack tokens not found in environment variables!")


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


slack_app = App(token=SLACK_BOT_TOKEN, signing_secret=SLACK_SIGNING_SECRET)
flask_app = Flask(__name__)
handler = SlackRequestHandler(slack_app)


def format_table(columns, rows):
    if not rows:
        return "No rows found."

    header = " | ".join(columns)
    separator = "-" * len(header)

    body_lines = []
    for row in rows:
        body_lines.append(" | ".join(str(cell) for cell in row))

    table = f"{header}\n{separator}\n" + "\n".join(body_lines)

    
    return table[:2800]



def generate_insight_summary(rows, columns):
    if not rows:
        return "No data returned for this query."

    summary = f"- Total rows analyzed: {len(rows)}\n"
    summary += f"- Total columns: {len(columns)}\n"

    try:
        numeric_values = []
        for row in rows:
            for cell in row:
                if isinstance(cell, (int, float)):
                    numeric_values.append(cell)

        if numeric_values:
            summary += f"- Highest numeric value: {max(numeric_values)}\n"
            summary += f"- Lowest numeric value: {min(numeric_values)}"

    except Exception:
        pass

    return summary



def process_query(question, respond):

    try:
        logger.info(f"Received question: {question}")

        
        sql = generate_sql(question)
        logger.info(f"Generated SQL: {sql}")

        if not sql.lower().strip().startswith("select"):
            respond("I can only execute SELECT queries.")
            return

        
        columns, rows = run_query(sql)

        total_rows = len(rows)
        logger.info(f"Query returned {total_rows} rows.")

        MAX_ROWS_SLACK = 20

        if total_rows > MAX_ROWS_SLACK:
            display_rows = rows[:MAX_ROWS_SLACK]
            truncated = True
        else:
            display_rows = rows
            truncated = False

        formatted_table = format_table(columns, display_rows)

        if truncated:
            formatted_table += f"\n\nShowing first {MAX_ROWS_SLACK} rows out of {total_rows} rows."

        insight_summary = generate_insight_summary(rows, columns)

        respond(
            blocks=[
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "Data Analytics Report"
                    }
                },

                {"type": "divider"},

                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Query*\n{question}"
                    }
                },

                {"type": "divider"},

                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*AI Insight Summary*"
                    }
                },

                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": insight_summary
                    }
                },

                {"type": "divider"},

                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Results*"
                    }
                },

                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"```{formatted_table}```"
                    }
                },

                {"type": "divider"},

                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": "AI-powered data assistant • SELECT queries only"
                        }
                    ]
                }
            ]
        )

    except Exception as e:
        logger.exception("Error processing query")

        respond(
            f"Error processing your query:\n{str(e)}"
        )



@slack_app.command("/ask-data")
def handle_ask_data(ack, respond, command):

    
    ack()

    question = command.get("text", "").strip()

    if not question:
        respond("Please provide a question.\nExample:\n`/ask-data total revenue per region`")
        return

    
    respond("Analyzing your data... please wait")

    
    threading.Thread(
        target=process_query,
        args=(question, respond)
    ).start()



@flask_app.route("/slack/commands", methods=["POST"])
def slack_commands():
    return handler.handle(request)



if __name__ == "__main__":

    port = int(os.getenv("PORT", 3000))

    logger.info(f"Starting Flask server on port {port}")

    flask_app.run(
        host="0.0.0.0",
        port=port
    )