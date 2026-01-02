import PyInstaller.__main__
import os
import shutil

# Clean previous builds
if os.path.exists('dist'): shutil.rmtree('dist')
if os.path.exists('build'): shutil.rmtree('build')

# Define paths
backend_path = os.path.join(os.getcwd(), 'backend')
templates_path = os.path.join(backend_path, 'templates')

# PyInstaller args
args = [
    'run.py',
    '--name=NotionToPDF',
    '--onefile',  # Single executable (inside the .app)
    '--windowed', # No terminal window on Mac
    f'--add-data={templates_path}:backend/templates', # Include templates
    '--clean',
    '--icon=backend/templates/icon.icns' if os.path.exists('backend/templates/icon.icns') else '--noconsole',
    # Hidden imports often needed for reportlab or flask
    '--hidden-import=reportlab.graphics.barcode.common',
    '--hidden-import=reportlab.platypus',
]

print("Building macOS App...")
PyInstaller.__main__.run(args)
print("Build Complete! Check the 'dist' folder.")
