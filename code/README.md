# 🧠 Multi-Domain Support Triage Agent

## 📌 Overview

This project implements a **terminal-based AI Support Triage Agent** that processes customer support tickets across multiple domains:

* HackerRank
* Claude
* Visa

The system analyzes each ticket and produces a structured response including:

* **status** → replied / escalated
* **product_area** → category (billing, authentication, assessments, etc.)
* **request_type** → bug / feature_request / product_issue
* **response** → generated answer
* **justification** → reasoning for decision

---

## ⚙️ Approach

### 1. 📂 Corpus Loading

* Loads `.md` support documents from the `data/` directory
* Organizes them by **company** and **category**
* Applies safe file reading (size-limited, UTF-8)

---

### 2. 🔍 Intelligent Retrieval (Core Engine)

The system uses a **hybrid retrieval approach**:

#### ✅ TF-IDF Scoring

* Measures importance of query words across documents

#### ✅ Synonym Expansion

* Expands queries using predefined mappings
  (e.g., `login → signin, access`)

#### ✅ Weighted Keywords

* Important terms like *login, payment, account* are boosted

#### ✅ Fuzzy Matching

* Uses string similarity to capture partial semantic meaning

👉 This combination simulates **semantic search without external APIs**

---

### 3. 🧠 Classification

#### Request Type Detection:

* `bug` → errors, crashes
* `feature_request` → improvements
* `product_issue` → default

#### Product Area Detection:

* Authentication
* Billing
* Assessments
* API
* Mock Interviews

---

### 4. ⚠️ Smart Escalation Logic

The system escalates tickets when:

* Sensitive issues are detected
  (fraud, unauthorized access, payment disputes)

* No relevant documents are found
  → low confidence

* Generated response quality is weak

👉 Ensures **balanced automation + safety**

---

### 5. 💬 Response Generation

* Extracts relevant sentences from top-ranked documents

* Scores them using:

  * keyword overlap
  * sentence quality

* Produces **human-like guidance responses**

Example:

> "Here’s what you can do: Contact your workspace admin to restore access."

---

### 6. 🔒 Security Measures

* CSV Injection Protection
* Safe file reading (bounded input size)
* No external API calls
* Deterministic outputs (important for evaluation)

---

## 📁 Project Structure

```
project/
│
├── data/
│   ├── hackerRank/
│   ├── claude/
│   └── visa/
│
├── support_tickets/
│   ├── support_tickets.csv
│   └── output.csv
│
├── src/
│   └── triage_agent.py
│
└── README.md
```

---

## 🚀 Setup Instructions

### 1. Install Requirements

No external dependencies required (uses standard Python libraries).

Make sure Python 3.8+ is installed:

```bash
python --version
```

---

### 2. Run the Agent

```bash
python src/triage_agent.py
```

---

### 3. Output

After execution:

```
support_tickets/output.csv
```

This file contains structured results for all tickets.

---

## 📊 Output Format

| Field         | Description         |
| ------------- | ------------------- |
| issue         | Original issue text |
| subject       | Ticket subject      |
| company       | Source platform     |
| status        | replied / escalated |
| product_area  | Category            |
| response      | Generated answer    |
| justification | Reasoning           |
| request_type  | Classification      |

---

## 🎯 Key Features

* ✅ Hybrid semantic retrieval (no ML APIs)
* ✅ Balanced escalation strategy
* ✅ High-quality response generation
* ✅ Fully secure and deterministic
* ✅ Multi-domain support

---

## 🏁 Conclusion

This solution provides a **robust, safe, and intelligent support triage system** that:

* Minimizes unnecessary escalations
* Generates relevant responses
* Handles real-world support scenarios effectively

---

## 🔮 Future Improvements

* Embedding-based semantic search
* Learning-based classification
* Feedback-driven response improvement

---
