import os
from datetime import datetime, timezone

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

import deepl

load_dotenv()

app = Flask(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

DEEPL_API_KEY = os.getenv("DEEPL_API_KEY")

if not DEEPL_API_KEY:
    raise RuntimeError("DEEPL_API_KEY is not set")

translator = deepl.Translator(DEEPL_API_KEY)

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/")
def serve_frontend():
    return send_from_directory("frontend", "index.html")


@app.route("/<path:filename>")
def serve_static_files(filename):
    return send_from_directory("frontend", filename)


@app.route("/api/diaries", methods=["GET"])
def get_diaries():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
          SELECT id, title, content, created_at
          FROM diaries
          ORDER BY created_at DESC
        """)

        diaries = cur.fetchall()

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

    result = []
    for diary in diaries:
        result.append({
            "id": diary["id"],
            "title": diary["title"],
            "content": diary["content"],
            "created_at": diary["created_at"].isoformat() if diary["created_at"] else None
        })

    return jsonify(result), 200


@app.route("/api/diaries", methods=["POST"])
def create_diary():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400
    
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()

    if not title or not content:
        return jsonify({"error": "Title and content are required"}), 400
    
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        now = datetime.now(timezone.utc)

        cur.execute(
          """
          INSERT INTO diaries (title, content, created_at, updated_at)
          VALUES (%s, %s, %s, %s)
          RETURNING id, title, content, created_at
          """,
          (title, content, now, now)
        )

        new_diary = cur.fetchone()
        conn.commit()

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

    return jsonify({
        "message": "Diary created successfully",
        "diary": {
            "id": new_diary["id"],
            "title": new_diary["title"],
            "content": new_diary["content"],
            "created_at": new_diary["created_at"].isoformat() if new_diary["created_at"] else None
        }
    }), 201


@app.route("/api/diaries/<int:diary_id>/delete", methods=["POST"])
def delete_diary(diary_id):
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("DELETE FROM diaries WHERE id = %s", (diary_id,))
        deleted_count = cur.rowcount
        conn.commit()

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

    if deleted_count == 0:
        return jsonify({"error": "Diary not found"}), 404
    
    return jsonify({"message": "Diary deleted successfully"}), 200


@app.route("/api/translate", methods=["POST"])
def translate_text():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400
    
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"error": "Text is required"}), 400
    
    target_lang = "JA"

    for char in text:
        if "\u3040" <= char <= "\u30ff" or "\u4e00" <= char <= "\u9fff":
            target_lang = "EN-US"
            break

    try:
        result = translator.translate_text(
            text,
            target_lang=target_lang
        )

        return jsonify({
            "translated_text":result.text
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
        

if __name__ == "__main__":
    app.run(debug=True)