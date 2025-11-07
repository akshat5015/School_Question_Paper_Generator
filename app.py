from flask import Flask, render_template, request, send_file, session
import os
import datetime
import uuid
import io

from generator import generate_exam_paper  # Your custom question generator
from fpdf import FPDF
from docx import Document
from docx.shared import Pt

app = Flask(__name__)
app.secret_key = 'your_secret_key'

paper_cache = {}

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    # Get form data
    csv_file = request.files['csv_file']
    class_level = int(request.form['class_level'])
    duration = int(request.form['duration'])
    api_key = request.form.get('api_key', '').strip()

    # Save uploaded file
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_filename = f"upload_{timestamp}.csv"
    csv_path = os.path.join('uploads', csv_filename)
    os.makedirs('uploads', exist_ok=True)
    csv_file.save(csv_path)

    # Generate exam paper
    result = generate_exam_paper(csv_path, class_level, duration)
    os.remove(csv_path)  # Cleanup

    if 'error' in result:
        return render_template('index.html', error=result['error'])

    # Generate unique ID and cache result
    paper_id = str(uuid.uuid4())
    paper_cache[paper_id] = {
        'paper_content': result['paper_content'],
        'filename': result['filename']
    }
    session['paper_id'] = paper_id

    return render_template('result.html',
                           paper_content=result['paper_content'],
                           class_level=class_level,
                           duration=duration)


@app.route('/download/<format>')
def download(format):
    paper_id = session.get('paper_id')
    if not paper_id:
        return "No paper generated", 400

    paper_data = paper_cache.get(paper_id)
    if not paper_data:
        return "Paper not found or expired", 404

    filename = paper_data['filename']
    content = paper_data['paper_content']

    if format == 'txt':
        file_obj = io.BytesIO(content.encode('utf-8'))
        file_obj.seek(0)
        return send_file(
            file_obj,
            as_attachment=True,
            download_name=f"{filename}.txt",
            mimetype='text/plain'
        )

    elif format == 'pdf':
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Courier", size=12)
        pdf.multi_cell(0, 10, content)

        output = io.BytesIO()
        pdf_bytes = pdf.output(dest='S').encode('latin1')
        output.write(pdf_bytes)
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name=f"{filename}.pdf",
            mimetype='application/pdf'
        )

    elif format == 'docx':
        doc = Document()
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Courier New'
        font.size = Pt(12)

        for line in content.splitlines():
            doc.add_paragraph(line)

        output = io.BytesIO()
        doc.save(output)
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name=f"{filename}.docx",
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )

    else:
        return "Invalid format", 400


if __name__ == '__main__':
    os.makedirs('uploads', exist_ok=True)
    app.run(debug=True)
