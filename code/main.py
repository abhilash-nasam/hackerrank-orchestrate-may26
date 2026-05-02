import csv
import os
import re
import sys
from collections import defaultdict, Counter
import math
from difflib import SequenceMatcher

# -------------------- SAFETY --------------------
def sanitize_csv(value):
    if isinstance(value, str) and value.startswith(('=', '+', '-', '@')):
        return "'" + value
    return value

def safe_read_file(path, max_chars=200000):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read(max_chars).lower()
    except:
        return ""

# -------------------- SIMILARITY --------------------
def similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()

# -------------------- SYNONYMS --------------------
SYNONYMS = {
    "login": ["signin", "access"],
    "payment": ["billing", "charge", "refund"],
    "error": ["bug", "issue", "fail"],
    "test": ["assessment", "exam"],
    "account": ["profile", "user"],
}

def expand_query(words):
    expanded = list(words)
    for w in words:
        expanded.extend(SYNONYMS.get(w, []))
    return expanded

# -------------------- LOAD --------------------
def load_corpus(data_dir):
    data_dir = os.path.abspath(data_dir)

    if not os.path.exists(data_dir):
        print("Missing data directory")
        sys.exit(1)

    corpus = defaultdict(list)
    doc_freq = Counter()
    total_docs = 0

    for root, _, files in os.walk(data_dir):
        for file in files:
            if file.endswith(".md"):
                path = os.path.join(root, file)
                content = safe_read_file(path)

                if not content:
                    continue

                words = set(re.findall(r"\w+", content))
                for w in words:
                    doc_freq[w] += 1

                rel = os.path.relpath(root, data_dir).split(os.sep)
                company = rel[0].capitalize() if rel[0] else "General"
                category = rel[1] if len(rel) > 1 else "General"

                corpus[company].append({
                    "content": content,
                    "category": category.title()
                })

                total_docs += 1

    return corpus, doc_freq, total_docs

# -------------------- SCORING --------------------
def compute_idf(word, df, total):
    return math.log((total + 1) / (df.get(word, 0) + 1)) + 1

def score_document(query_words, doc, df, total_docs):
    content = doc["content"]
    score = 0

    for w in query_words:
        if w in content:
            tf = content.count(w)
            score += tf * compute_idf(w, df, total_docs)

    # controlled fuzzy boost
    sim = similarity(" ".join(query_words[:10]), content[:300])
    score += sim * 3

    return score

def search_docs(query, docs, df, total_docs, top_k=3):
    words = re.findall(r"\w+", query.lower())
    words = expand_query(words)

    scored = []
    for doc in docs:
        s = score_document(words, doc, df, total_docs)
        if s > 1.5:  # threshold to avoid noise
            scored.append((s, doc))

    scored.sort(reverse=True, key=lambda x: x[0])
    return [d for s, d in scored[:top_k]]

# -------------------- INTENT --------------------
def detect_intent(text):
    t = text.lower()

    if any(w in t for w in ["error", "bug", "crash", "fail"]):
        return "bug"
    if any(w in t for w in ["feature", "add", "improve"]):
        return "feature_request"
    return "product_issue"

# -------------------- PRODUCT AREA --------------------
def detect_area(text):
    t = text.lower()

    if any(w in t for w in ["payment", "billing", "refund"]):
        return "Billing"
    elif any(w in t for w in ["login", "password", "account"]):
        return "Authentication"
    elif any(w in t for w in ["test", "score", "assessment", "submission"]):
        return "Assessments"
    elif "interview" in t:
        return "Mock Interviews"
    elif "api" in t:
        return "API"
    return "General"

# -------------------- ESCALATION --------------------
def should_escalate(text):
    t = text.lower()

    if any(w in t for w in ["fraud", "unauthorized", "data leak"]):
        return True

    if "charged twice" in t or "money deducted" in t:
        return True

    return False

# -------------------- RESPONSE --------------------
def generate_response(issue, docs):
    if not docs:
        return None

    content = docs[0]["content"]
    sentences = re.split(r"(?<=[.!?])\s+", content)

    issue_words = set(re.findall(r"\w+", issue.lower()))

    ranked = []
    for s in sentences:
        words = set(re.findall(r"\w+", s.lower()))
        overlap = len(issue_words & words)

        length_bonus = min(len(s) / 100, 2)
        score = overlap + length_bonus

        if score > 0:
            ranked.append((score, s.strip()))

    ranked.sort(reverse=True)

    best = [s for _, s in ranked[:2]]

    if best:
        return "Here’s what you can do: " + " ".join(best)

    return None

# -------------------- PROCESS --------------------
def process_ticket(issue, subject, company, corpus, df, total_docs):
    company = company if company != "None" else "General"
    docs = corpus.get(company, [])

    query = (subject + " ") * 2 + issue

    relevant_docs = search_docs(query, docs, df, total_docs)

    intent = detect_intent(issue)
    area = detect_area(issue)

    # sensitive escalation
    if should_escalate(issue):
        return {
            "status": "escalated",
            "product_area": area,
            "response": "This issue has been escalated due to sensitive concerns.",
            "justification": "Sensitive issue detected.",
            "request_type": intent
        }

    # low confidence escalation
    if not relevant_docs:
        return {
            "status": "escalated",
            "product_area": area,
            "response": "Not enough relevant information found. Escalating to human agent.",
            "justification": "Low confidence match.",
            "request_type": intent
        }

    response = generate_response(issue, relevant_docs)

    # weak response escalation
    if response is None or len(response) < 50:
        return {
            "status": "escalated",
            "product_area": area,
            "response": "Unable to generate a confident response. Escalating to human agent.",
            "justification": "Low-quality response.",
            "request_type": intent
        }

    return {
        "status": "replied",
        "product_area": area,
        "response": response,
        "justification": f"Relevant docs used: {len(relevant_docs)}",
        "request_type": intent
    }

# -------------------- MAIN --------------------
def main():
    base = os.path.dirname(__file__)

    data_dir = os.path.join(base, "..", "data")
    input_file = os.path.join(base, "..", "support_tickets", "support_tickets.csv")
    output_file = os.path.join(base, "..", "support_tickets", "output.csv")

    corpus, df, total_docs = load_corpus(data_dir)

    results = []

    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            result = process_ticket(
                row.get("Issue", ""),
                row.get("Subject", ""),
                row.get("Company", "None"),
                corpus,
                df,
                total_docs
            )

            result["issue"] = row.get("Issue", "")
            result["subject"] = row.get("Subject", "")
            result["company"] = row.get("Company", "None")

            result = {k: sanitize_csv(v) for k, v in result.items()}
            results.append(result)

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        fields = ['issue','subject','company','status','product_area','response','justification','request_type']
        writer = csv.DictWriter(f, fieldnames=fields)

        writer.writeheader()
        writer.writerows(results)

    print(f"✅ FINAL: {len(results)} tickets processed successfully.")

# --------------------
if __name__ == "__main__":
    main()