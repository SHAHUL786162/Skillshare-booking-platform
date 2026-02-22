from flask import Flask, send_from_directory
from app import create_app
import os

app = create_app()

# Serve static frontend files
@app.route('/')
def serve_index():
    return send_from_directory(os.path.join(app.root_path, '../frontend'), 'index.html')

@app.route('/<path:path>')
def serve_file(path):
    return send_from_directory(os.path.join(app.root_path, '../frontend'), path)

if __name__ == '__main__':
    app.run(debug=True)
