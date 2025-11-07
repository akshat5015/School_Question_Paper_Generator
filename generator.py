import os
import re
import pandas as pd
import google.generativeai as genai
import datetime
from dotenv import load_dotenv

def get_question_counts(duration, class_level):
    # Strictly follow the specified pattern without class-level adjustments
    config_45 = {'MCQ': 5, 'FILL': 3, 'TF': 3, 'VERY_SHORT': 3, 'SHORT': 2, 'LONG': 1}
    config_90 = {'MCQ': 8, 'FILL': 5, 'TF': 5, 'VERY_SHORT': 5, 'SHORT': 4, 'LONG': 2}
    config_180 = {'MCQ': 12, 'FILL': 8, 'TF': 8, 'VERY_SHORT': 8, 'SHORT': 6, 'LONG': 4}

    if duration == 45:
        return config_45
    elif duration == 90:
        return config_90
    elif duration == 180:
        return config_180
    else:
        return config_90  # Default to 90 minutes config

def read_questions(csv_path):
    try:
        df = pd.read_csv(csv_path)
        if 'question' not in df.columns:
            return None, "CSV must have a 'question' column."
        return df['question'].dropna().tolist(), None
    except Exception as e:
        return None, f"Error reading CSV: {e}"

def remove_mcq_asterisks(question_content):
    lines = question_content.split('\n')
    cleaned_lines = []
    for line in lines:
        if re.match(r'^[a-d]\)', line.strip()):
            line = line.replace('*', '')
        cleaned_lines.append(line)
    return '\n'.join(cleaned_lines)

def parse_generated_content(response_text):
    """Parse the generated content and organize by question types"""
    lines = response_text.split('\n')
    questions = {}
    current_type = None
    current_question = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Skip section headers and separators
        if line.lower().startswith(('multiple choice', 'fill in', 'true/false', 'very short', 'short answer', 'long answer')):
            continue
        if line.startswith(('-----', '=====', '_____')):
            continue
            
        # Match question type tags
        match = re.match(r'^\[(\w+)\](.*)', line)
        if match:
            # Save previous question if exists
            if current_type and current_question:
                if current_type not in questions:
                    questions[current_type] = []
                question_content = '\n'.join(current_question).strip()
                if current_type == 'MCQ':
                    question_content = remove_mcq_asterisks(question_content)
                questions[current_type].append(question_content)
            
            # Start new question
            current_type = match.group(1)
            question_text = match.group(2).strip()
            current_question = [question_text] if question_text else []
        else:
            # This is a continuation (like MCQ options)
            if current_question is not None:
                current_question.append(line)
    
    # Add the last question
    if current_type and current_question:
        if current_type not in questions:
            questions[current_type] = []
        question_content = '\n'.join(current_question).strip()
        if current_type == 'MCQ':
            question_content = remove_mcq_asterisks(question_content)
        questions[current_type].append(question_content)
    
    return questions

def generate_exam_paper(csv_path, class_level, duration, api_key=""):
    # Load API key properly
    if not api_key:
        load_dotenv()
        api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return {'error': "API key not found in environment variables"}

    prev_questions, error = read_questions(csv_path)
    if error:
        return {'error': error}
    if not prev_questions:
        return {'error': "No valid questions found in the CSV file"}

    question_counts = get_question_counts(duration, class_level)

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("models/gemini-1.5-flash")

    if class_level <= 5:
        class_category = "primary school"
        difficulty_context = "simple language and basic concepts"
    elif class_level <= 8:
        class_category = "middle school"
        difficulty_context = "moderate difficulty with clear instructions"
    else:
        class_category = "high school"
        difficulty_context = "more complex concepts requiring deeper understanding"

    prompt = (
        "You are an experienced exam question setter.\n\n"
        "Below is a list of previous year questions for our subject:\n"
        + "\n".join(f"- {q}" for q in prev_questions)
        + (
            f"\n\nCreate a comprehensive exam paper for {class_category} students (Class {class_level}) "
            f"with difficulty appropriate for their level ({difficulty_context}).\n\n"
            "Requirements:\n"
            f"1. Generate exactly the following number of questions for each type:\n"
            f"   - Multiple Choice Questions (MCQs): {question_counts['MCQ']}\n"
            f"   - Fill in the blanks: {question_counts['FILL']}\n"
            f"   - True/False questions: {question_counts['TF']}\n"
            f"   - Very short answer questions: {question_counts['VERY_SHORT']}\n"
            f"   - Short answer questions: {question_counts['SHORT']}\n"
            f"   - Long answer questions: {question_counts['LONG']}\n"
            "2. Overall difficulty distribution:\n"
            "   - 60% Easy questions\n"
            "   - 25% Medium questions\n"
            "   - 15% Hard questions\n\n"
            "3. Format each question strictly with its type tag as shown below:\n"
            "   - [MCQ] <question text>\n"
            "     a) <Option A>\n"
            "     b) <Option B>\n"
            "     c) <Option C>\n"
            "     d) <Option D>\n"
            "   - [FILL] <question with blank>\n"
            "   - [TF] <true/false statement>\n"
            "   - [VERY_SHORT] <one-word answer question>\n"
            "   - [SHORT] <brief explanation question>\n"
            "   - [LONG] <detailed explanation question>\n\n"
            "4. Strictly follow the exact number of questions for each type.\n"
            "5. DO NOT add section headings, separators, or any extra text.\n"
            "6. Order questions within each type from easiest to hardest.\n"
            "7. Base all questions strictly on the given previous questions.\n"
            "8. Output ONLY the questions in the required format."
        )
    )

    try:
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        parsed_questions = parse_generated_content(response_text)

        if not parsed_questions:
            return {'error': "No valid questions generated by the API"}

        paper_content = format_paper_content(parsed_questions, class_level, duration)
        validation = validate_generated_paper(parsed_questions, question_counts)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Class_{class_level}_{duration}min_questions_{timestamp}"

        return {
            'paper_content': paper_content,
            'filename': filename,
            'validation_report': validation
        }

    except Exception as e:
        return {'error': f"API error: {e}"}

def format_paper_content(parsed_questions, class_level, duration):
    content = []
    content.append(f"Generated Exam Questions - Class {class_level} ({duration} minutes)")
    content.append("=" * 70)
    content.append("Difficulty Distribution: 60% Easy | 25% Medium | 15% Hard")
    content.append("")

    sections = {
        "MCQ": "Multiple Choice Questions",
        "FILL": "Fill in the Blanks",
        "TF": "True/False Questions",
        "VERY_SHORT": "Very Short Answer Questions",
        "SHORT": "Short Answer Questions",
        "LONG": "Long Answer Questions"
    }

    # Maintain the required order of question types
    for q_type in ["MCQ", "FILL", "TF", "VERY_SHORT", "SHORT", "LONG"]:
        if q_type in parsed_questions and parsed_questions[q_type]:
            content.append("")
            content.append(f"{sections[q_type]}:")
            content.append("-" * 70)
            
            for i, question in enumerate(parsed_questions[q_type], 1):
                content.append(f"{i}. {question}")
                content.append("")  # Add space after each question

    return "\n".join(content)

def validate_generated_paper(parsed_questions, expected_counts):
    summary = []
    summary.append("Validation Summary:")
    total_mcq_format_errors = 0

    # Check counts for each question type
    for qtype, expected_count in expected_counts.items():
        actual_count = len(parsed_questions.get(qtype, []))
        summary.append(f"- {qtype}: Expected {expected_count}, Found {actual_count}")
        
        # Validate MCQ format
        if qtype == 'MCQ':
            for question in parsed_questions.get(qtype, []):
                options = question.split('\n')[1:]
                option_count = sum(1 for line in options if re.match(r'^[a-d]\)', line.strip()))
                if option_count < 4:
                    total_mcq_format_errors += 1

    if total_mcq_format_errors > 0:
        summary.append(f"- ⚠️ MCQ Format issues: {total_mcq_format_errors} question(s) with missing options")
    else:
        summary.append("- ✅ All MCQs formatted correctly with 4 options")
    
    return "\n".join(summary)