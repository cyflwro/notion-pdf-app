from flask import Flask, request, jsonify, Response, stream_with_context, render_template
from flask_cors import CORS
import os
import json
import time
from backend.generator import generate_pdf
import tkinter as tk
from tkinter import filedialog
import threading

app = Flask(__name__)
CORS(app)

@app.route('/')
def index():
    return render_template('index.html')

# Helper to run tkinter dialogs in the main thread is tricky with Flask.
# Since this is a local app, we'll try to run a separate simple script or just assume
# the user is okay with the server potentially blocking or using a workaround.
# For simplicity in this 'mini app' agentic context, we'll use a hidden root window for dialogs.

import subprocess
import sys

def run_dialog_script(script_type):
    """
    Runs a tiny separate python process to handle the UI dialog.
    This avoids macOS threading issues with Flask + Tkinter.
    """
    code = ""
    if script_type == 'folder':
        code = """
import tkinter as tk
from tkinter import filedialog
import sys
root = tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
path = filedialog.askdirectory()
print(path)
"""
    elif script_type == 'save':
        code = """
import tkinter as tk
from tkinter import filedialog
import sys
root = tk.Tk()
root.withdraw()
root.attributes('-topmost', True)
path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
print(path)
"""
    
    try:
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        return result.stdout.strip()
    except Exception as e:
        print(f"Dialog error: {e}")
        return ""

@app.route('/api/select-folder', methods=['POST'])
def select_folder():
    try:
        path = run_dialog_script('folder')
        if not path:
           return jsonify({"error": "No folder selected"}), 400
        return jsonify({"path": path})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/reveal', methods=['POST'])
def reveal_in_finder():
    data = request.json
    path = data.get('path')
    print(f"DEBUG: Revealing path={path}")
    if not path:
        return jsonify({"error": "No path provided"}), 400
    
    try:
        # macOS specific
        subprocess.run(['open', '-R', path])
        # For Windows it would be 'explorer /select,path'
        # For Linux 'xdg-open' on parent dir
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/convert', methods=['POST'])
def convert():
    data = request.json
    input_path = data.get('inputPath')
    output_path = data.get('outputPath')

    print(f"DEBUG: Input={input_path}")
    print(f"DEBUG: Output={output_path}")

    if not input_path or not output_path:
        return jsonify({"error": "Missing input or output path"}), 400

    def generate():
        yield json.dumps({"progress": 0.0, "message": "Starting..."}) + "\n"
        
        def progress_callback(prog, msg):
            yield json.dumps({"progress": prog, "message": msg}) + "\n"

        try:
            generate_pdf(input_path, output_path, progress_callback)
            yield json.dumps({"progress": 1.0, "message": "Conversion Complete", "complete": True}) + "\n"
        except Exception as e:
            yield json.dumps({"progress": 1.0, "message": f"Error: {str(e)}", "error": True}) + "\n"

    return Response(stream_with_context(generate()), mimetype='application/x-ndjson')

if __name__ == '__main__':
    app.run(port=5000, debug=True)
