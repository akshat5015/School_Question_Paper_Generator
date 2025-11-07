# AI-Powered Question Paper Generator for Schools

This project is an **automated question paper generator** built to assist teachers in creating well-structured examination papers efficiently.  
It allows users to generate question papers based on:
- **Class**
- **Subject**
- **Chapter selection**
- **Difficulty level (Easy / Medium / Hard)**
- **Marks distribution**
- **Previous year paper patterns**

---

## 🎯 Key Features

| Feature | Description |
|--------|-------------|
| Question Bank Management | Store questions categorized by chapter & difficulty |
| Adaptive Difficulty | System adjusts paper difficulty based on past patterns |
| Auto Marks Distribution | Ensures total marks match selected exam pattern |
| Multiple Paper Formats | Unit Test / Half Yearly / Final Exam |
| Reusable & Expandable | New questions can be imported easily |
| Export Support | Generate question papers in PDF or Word format |

---

## 🧠 How It Works

1. The system reads from a **structured question bank** (CSV / Excel / Database).
2. User selects:
   - Class, Subject, Chapters
   - Total Marks and Exam Type
   - Difficulty preference
3. The generator algorithm selects questions proportionally:
   - **60% Easy - 30% Medium - 10% Hard** *(default ratio configurable)*
4. Final question paper is formatted and exported.

---

## 🏗️ Tech Stack

| Component | Technology |
|----------|------------|
| Language | Python |
| Data Storage | Excel / CSV / SQLite (depending on your version) |
| Processing | Pandas, NumPy |
| ML Model (Optional Difficulty Prediction) | Scikit-Learn |
| Output Format | PDF / DOCX |

---

## 📂 Project Structure

School_project/
│── data/
│ ├── question_bank.xlsx
│ └── previous_year_papers/
│
│── src/
│ ├── generator.py
│ ├── difficulty_classifier.py
│ ├── format_exporter.py
│ └── utils.py
│
│── output/
│ └── generated_papers/
│
│── app.ipynb (Jupyter UI / Demo)
│── requirements.txt
│── README.md


🚀 Future Enhancements

Integrate Web UI for Teachers

Add AI-based Question Difficulty Predictor

Support for MCQ + Short + Long answer balancing

Generate multiple sets (A/B/C) automatically