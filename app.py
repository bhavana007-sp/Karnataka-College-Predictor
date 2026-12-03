from flask import Flask, render_template, request, jsonify
import sqlite3
from pathlib import Path
from difflib import SequenceMatcher

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "college_predictor.db"
app = Flask(__name__)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS colleges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                branch TEXT NOT NULL,
                category TEXT NOT NULL,
                closing_rank INTEGER,
                kcet_annual_fee REAL,
                management_annual_fee REAL,
                fee_year INTEGER,
                cutoff_year INTEGER,
                website TEXT,
                is_demo INTEGER DEFAULT 1
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM colleges").fetchone()[0]
        if count == 0:
            # DEMO DATA ONLY: replace these illustrative rows with verified official data.
            rows = [
                ("Demo Institute of Technology", "Bengaluru", "CSE", "GM", 12000, 85000, 320000, 2025, 2025, "", 1),
                ("Sample Engineering College", "Mysuru", "ECE", "GM", 18000, 78000, 250000, 2025, 2025, "", 1),
                ("Example College of Engineering", "Hubballi", "CSE", "GM", 22000, 70000, 280000, 2025, 2025, "", 1),
                ("Demo Institute of Technology", "Bengaluru", "ECE", "GM", 24000, 85000, 320000, 2025, 2025, "", 1),
                ("Sample Engineering College", "Mysuru", "CSE", "GM", 15000, 78000, 250000, 2025, 2025, "", 1),
            ]
            conn.executemany("""
                INSERT INTO colleges
                (name, city, branch, category, closing_rank, kcet_annual_fee,
                 management_annual_fee, fee_year, cutoff_year, website, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rows)

def similarity(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

def parse_query(q):
    """Small rule-based parser for natural-language search queries."""
    s = q.lower()
    parsed = {"city": None, "branch": None, "rank": None, "fee_limit": None, "name": None}
    cities = ["bengaluru", "bangalore", "mysuru", "mysore", "hubballi", "dharwad", "mangaluru", "belagavi", "shivamogga", "tumakuru"]
    city_map = {"bangalore": "Bengaluru", "bengaluru": "Bengaluru", "mysore": "Mysuru", "mysuru": "Mysuru"}
    for city in cities:
        if city in s:
            parsed["city"] = city_map.get(city, city.title())
            break
    branches = {
        "cse": ["cse", "computer science", "computer science and engineering"],
        "ece": ["ece", "electronics", "electronics and communication"],
        "eee": ["eee", "electrical"],
        "mechanical": ["mechanical", "mech"],
        "civil": ["civil"],
        "ise": ["ise", "information science"]
    }
    for branch, terms in branches.items():
        if any(term in s for term in terms):
            parsed["branch"] = branch.upper()
            break
    import re
    rank_match = re.search(r"\b(?:rank\s*)?(\d{3,6})\b", s)
    if rank_match:
        parsed["rank"] = int(rank_match.group(1))
    fee_match = re.search(r"(?:under|below|less than|budget(?: of)?|within)\s*₹?\s*([\d,]+)\s*(lakh|lakhs|k)?", s)
    if fee_match:
        amount = int(fee_match.group(1).replace(",", ""))
        unit = fee_match.group(2)
        if unit in ("lakh", "lakhs", "k"):
            amount = amount * (100000 if unit in ("lakh", "lakhs") else 1000)
        parsed["fee_limit"] = amount
    return parsed

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/search")
def search():
    query = request.args.get("q", "").strip()
    city = request.args.get("city", "").strip()
    branch = request.args.get("branch", "").strip().upper()
    rank = request.args.get("rank", "").strip()
    category = request.args.get("category", "GM").strip().upper()
    quota = request.args.get("quota", "kcet").strip().lower()
    sort = request.args.get("sort", "rank_match").strip()
    parsed = parse_query(query)

    city = city or parsed["city"] or ""
    branch = branch or parsed["branch"] or ""
    if not rank and parsed["rank"]:
        rank = str(parsed["rank"])

    sql = "SELECT * FROM colleges WHERE 1=1"
    params = []
    
if city:
    nearby_cities = {
        "bengaluru": ["Bengaluru", "Ramanagara", "Kolar", "Tumakuru", "Chikkaballapur"],
        "bangalore": ["Bengaluru", "Ramanagara", "Kolar", "Tumakuru", "Chikkaballapur"],
        "mysuru": ["Mysuru", "Mandya", "Hassan", "Chamarajanagar"],
        "mysore": ["Mysuru", "Mandya", "Hassan", "Chamarajanagar"],
        "hubballi": ["Hubballi", "Dharwad", "Haveri", "Gadag"],
        "dharwad": ["Hubballi", "Dharwad", "Haveri", "Gadag"],
        "mangaluru": ["Mangaluru", "Udupi", "Puttur"],
        "belagavi": ["Belagavi", "Bagalkot", "Vijayapura"],
    }

    selected_cities = nearby_cities.get(city.lower(), [city])
    placeholders = ",".join(["?"] * len(selected_cities))
    sql += f" AND lower(city) IN ({placeholders})"
    params.extend([c.lower() for c in selected_cities])
 
    if branch:
        sql += " AND upper(branch) = upper(?)"
        params.append(branch)
    if category:
        sql += " AND upper(category) = upper(?)"
        params.append(category)
    if rank.isdigit():
        # Show historical options whose closing rank is at least as large as the student's rank.
        sql += " AND closing_rank >= ?"
        params.append(int(rank))
    fee_field = "kcet_annual_fee" if quota == "kcet" else "management_annual_fee"
    if parsed["fee_limit"] is not None:
        sql += f" AND {fee_field} <= ?"
        params.append(parsed["fee_limit"])
    sql += " ORDER BY closing_rank ASC"
    with get_db() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

    # Search names using fuzzy matching after structured filters, without excluding normal results.
    name_terms = query.lower()
    known_tokens = ["cse", "ece", "eee", "civil", "mechanical", "ise", "computer science",
                    "bengaluru", "bangalore", "mysuru", "mysore", "hubballi", "rank",
                    "under", "below", "less than", "fees", "fee", "college", "colleges"]
    for token in known_tokens:
        name_terms = name_terms.replace(token, " ")
    name_terms = " ".join(name_terms.split())
    if name_terms and len(name_terms) >= 3:
        for row in rows:
            row["_name_score"] = similarity(name_terms, row["name"])
        rows.sort(key=lambda r: r.get("_name_score", 0), reverse=True)

    if sort == "name":
        rows.sort(key=lambda r: r["name"].lower())
    elif sort == "city":
        rows.sort(key=lambda r: (r["city"].lower(), r["name"].lower()))
    elif sort == "fee_low":
        rows.sort(key=lambda r: (r[fee_field] is None, r[fee_field] or float("inf")))
    elif sort == "rank_match" and rank.isdigit():
        student_rank = int(rank)
        rows.sort(key=lambda r: (max(0, r["closing_rank"] - student_rank), r["closing_rank"]))

    for row in rows:
        row.pop("_name_score", None)
        if rank.isdigit():
            student_rank = int(rank)
            if student_rank <= row["closing_rank"] * 0.7:
                row["match_label"] = "Historically more favourable"
            elif student_rank <= row["closing_rank"]:
                row["match_label"] = "Possible"
            else:
                row["match_label"] = "Ambitious"
        else:
            row["match_label"] = "Preference match"
        row["demo_warning"] = bool(row["is_demo"])
    return jsonify({"query": query, "filters": {"city": city, "branch": branch, "rank": rank, "category": category, "quota": quota},
                    "results": rows, "demo_data": any(r["is_demo"] for r in rows)})

@app.route("/api/colleges")
def colleges():
    with get_db() as conn:
        rows = conn.execute("SELECT DISTINCT name, city FROM colleges ORDER BY name").fetchall()
    return jsonify([dict(r) for r in rows])

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
