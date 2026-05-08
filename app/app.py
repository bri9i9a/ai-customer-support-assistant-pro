from flask import Flask, render_template, request, jsonify
from database import init_db, get_connection
from support_engine import get_support_response

app = Flask(__name__)
app.secret_key = "change-this-secret-key"


@app.before_request
def setup():
    init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    message = data.get("message", "").strip()

    if not message:
        return jsonify({
            "response": "Please type a support question.",
            "category": "Input Error",
            "confidence": 0
        })

    result = get_support_response(message)
    return jsonify(result)


@app.route("/knowledge-base")
def knowledge_base():
    search = request.args.get("search", "").strip()
    conn = get_connection()

    if search:
        like = f"%{search}%"
        faqs = conn.execute(
            """
            SELECT * FROM faqs
            WHERE question LIKE ? OR category LIKE ? OR keywords LIKE ? OR answer LIKE ?
            ORDER BY category
            """,
            (like, like, like, like),
        ).fetchall()
    else:
        faqs = conn.execute("SELECT * FROM faqs ORDER BY category").fetchall()

    conn.close()
    return render_template("knowledge_base.html", faqs=faqs, search=search)


@app.route("/history")
def history():
    conn = get_connection()
    conversations = conn.execute(
        "SELECT * FROM conversations ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return render_template("history.html", conversations=conversations)


if __name__ == "__main__":
    app.run(debug=True)
