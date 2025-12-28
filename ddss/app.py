import os
import uuid
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from utils import calculate_frequency, read_file_content, ANALYSIS_PROGRESS

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024 * 1024  # Increase to 64MB

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/progress/<request_id>', methods=['GET'])
def get_progress(request_id):
    """Get analysis progress for a specific request ID"""
    if request_id in ANALYSIS_PROGRESS:
        return jsonify(ANALYSIS_PROGRESS[request_id])
    return jsonify({"status": "unknown", "progress": 0, "message": "Waiting..."})

@app.route('/analyze', methods=['POST'])
def analyze():
    print("[INFO] Analyze request received")
    
    # Get request ID from form data or headers
    request_id = request.form.get('request_id')
    if not request_id:
        request_id = request.headers.get('X-Request-ID')
    
    # Initialize progress
    if request_id:
        ANALYSIS_PROGRESS[request_id] = {
            "status": "starting", 
            "progress": 0, 
            "message": "Starting analysis..."
        }
    
    text = ""
    top_k = 20  # Default value

    # Check if file part is present
    if 'file' in request.files:
        file = request.files['file']
        print(f"[INFO] File received: {file.filename}")
        if file and file.filename != '':
            # Use UUID to safely save file, preserving extension
            ext = os.path.splitext(file.filename)[1]
            filename = f"{uuid.uuid4().hex}{ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            print(f"[INFO] Saving file to {filepath}")
            try:
                file.save(filepath)
                size_mb = os.path.getsize(filepath) / (1024 * 1024)
                print(f"[INFO] File saved successfully. Size: {size_mb:.2f} MB")
                print("[INFO] Upload complete. Starting content reading...")
                
                # Pass request_id to read_file_content
                text = read_file_content(filepath, request_id)
                print(f"[INFO] File content read. Length: {len(text)}")
                
                # Check for warning message from PDF reader
                if text.startswith("警告："):
                    return jsonify({'status': 'error', 'message': text}), 400
                    
            except Exception as e:
                print(f"[ERROR] File processing error: {e}")
                return jsonify({'status': 'error', 'message': f'文件读取失败: {str(e)}'}), 500
            finally:
                # Clean up uploaded file
                if os.path.exists(filepath):
                    os.remove(filepath)
                    print(f"[INFO] Temp file removed: {filepath}")
    
    # If no file, check for text input and other params
    if request.is_json:
        data = request.get_json()
        if not text:
            text = data.get('text', '')
        top_k = int(data.get('top_k', 20))
    else:
        if not text:
            text = request.form.get('text', '')
        try:
            top_k = int(request.form.get('top_k', 20))
        except ValueError:
            top_k = 20

    if not text:
        return jsonify({'error': '未提供文本内容'}), 400
    
    try:
        # Pass request_id to calculate_frequency
        result = calculate_frequency(text, top_k=top_k, request_id=request_id)
        
        # Cleanup progress after success
        if request_id and request_id in ANALYSIS_PROGRESS:
            del ANALYSIS_PROGRESS[request_id]
            
        return jsonify({'status': 'success', 'data': result})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
