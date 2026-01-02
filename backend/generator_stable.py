import os
import pandas as pd
from backend.utils import traverse_directory, count_files
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
import hashlib
from xml.sax.saxutils import escape

# Custom DocTemplate to handle TOC
class MyDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        """Registers TOC entries."""
        if flowable.__class__.__name__ == 'Paragraph':
            text = flowable.getPlainText()
            style = flowable.style.name
            if style == 'Heading1':
                self.notify('TOCEntry', (0, text, self.page))
            elif style == 'Heading2':
                self.notify('TOCEntry', (1, text, self.page))
            elif style == 'Heading3':
                self.notify('TOCEntry', (2, text, self.page))
            elif style == 'Heading4': 
                self.notify('TOCEntry', (1, text, self.page)) 

def get_anchor_name(path):
    """Generates a safe anchor name from a path."""
    return hashlib.md5(path.encode('utf-8')).hexdigest()

def parse_markdown_to_flowables(item, styles):
    file_path = item['path']
    flowables = []
    
    # Date Metadata
    date_text = f"Created: {item.get('created', '?')} | Modified: {item.get('modified', '?')}"
    flowables.append(Paragraph(date_text, ParagraphStyle('MetaData', parent=styles['Normal'], fontSize=8, textColor=colors.gray)))
    flowables.append(Spacer(1, 0.5*cm))

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.startswith('# '):
            flowables.append(Paragraph(escape(line[2:]), styles['Heading1']))
        elif line.startswith('## '):
            flowables.append(Paragraph(escape(line[3:]), styles['Heading2']))
        elif line.startswith('### '):
            flowables.append(Paragraph(escape(line[4:]), styles['Heading3']))
        elif line.startswith('- '):
            flowables.append(Paragraph(f"• {escape(line[2:])}", styles['BodyText']))
        elif line.startswith('1. '): 
            flowables.append(Paragraph(f"{escape(line)}", styles['BodyText']))
        elif line.startswith('!['): 
             # Image skipped in safe rollback
             flowables.append(Paragraph(f"<i>[Image: {escape(line)}]</i>", styles['Italic']))
        else:
            flowables.append(Paragraph(escape(line), styles['BodyText']))
        
        flowables.append(Spacer(1, 0.2*cm))
        
    return flowables

def parse_csv_to_flowables(item, styles):
    file_path = item['path']
    flowables = []
    
    # Date Metadata
    date_text = f"Created: {item.get('created', '?')} | Modified: {item.get('modified', '?')}"
    flowables.append(Paragraph(date_text, ParagraphStyle('MetaData', parent=styles['Normal'], fontSize=8, textColor=colors.gray)))
    flowables.append(Spacer(1, 0.5*cm))
    
    try:
        df = pd.read_csv(file_path)
        df = df.iloc[:, :8] 
        data = [df.columns.tolist()] + df.values.tolist()
        
        t = Table(data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        flowables.append(Paragraph(f"CSV: {os.path.basename(file_path)}", styles['Heading4']))
        flowables.append(Spacer(1, 0.5*cm))
        flowables.append(t)
        flowables.append(Spacer(1, 1*cm))
    except Exception as e:
        flowables.append(Paragraph(f"Error reading CSV: {e}", styles['BodyText']))
        
    return flowables

def build_pdf_content(structure, styles, toc, level=1):
    story = []
    
    for item in structure:
        if item['type'] == 'directory':
            # Add to TOC
            key = get_anchor_name(item['path'])
            display_name = escape(item['name'])
            story.append(Paragraph(f"{display_name}<a name='{key}'/>", styles[f'Heading{min(level, 3)}']))
            toc.addEntry(level - 1, display_name, 1, key) 
            
            story.append(Spacer(1, 0.5*cm))
            story.extend(build_pdf_content(item['children'], styles, toc, level + 1))
            story.append(PageBreak())
            
        elif item['type'] == 'file':
            key = get_anchor_name(item['path'])
            display_name = escape(item['name'])
            
            story.append(Paragraph(f"File: {display_name}<a name='{key}'/>", styles['Heading4']))
            toc.addEntry(level, display_name, 1, key)
            
            story.append(Spacer(1, 0.2*cm))
            
            if item['extension'] == '.md':
                story.extend(parse_markdown_to_flowables(item, styles))
            elif item['extension'] == '.csv':
                story.extend(parse_csv_to_flowables(item, styles))
            
            story.append(Spacer(1, 1*cm))
            
    return story

def generate_pdf(input_dir, output_path, progress_callback=None):
    if progress_callback: progress_callback(0.1, "Initializing PDF engine...")
    
    structure = traverse_directory(input_dir)
    total_files = count_files(structure)
    if progress_callback: progress_callback(0.2, f"Found {total_files} files. Processing content...")
    
    doc = MyDocTemplate(output_path, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
                            
    styles = getSampleStyleSheet()
    
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(fontName='Helvetica', fontSize=12, name='TOCHeading1', leftIndent=20, firstLineIndent=-20, spaceBefore=5, leading=12),
        ParagraphStyle(fontName='Helvetica', fontSize=10, name='TOCHeading2', leftIndent=40, firstLineIndent=-20, spaceBefore=0, leading=12),
        ParagraphStyle(fontName='Helvetica', fontSize=10, name='TOCHeading3', leftIndent=60, firstLineIndent=-20, spaceBefore=0, leading=12),
        ParagraphStyle(fontName='Helvetica', fontSize=10, name='TOCHeading4', leftIndent=80, firstLineIndent=-20, spaceBefore=0, leading=12),
    ]
    
    story = []
    story.append(Paragraph("Table of Contents", styles['Title']))
    story.append(toc)
    story.append(PageBreak())
    
    story.append(Paragraph("Notion Export", styles['Title']))
    story.append(Spacer(1, 1*cm))
    
    story.extend(build_pdf_content(structure, styles, toc))
    
    if progress_callback: progress_callback(0.8, "Writing PDF...")
    
    try:
        print(f"DEBUG: Starting multiBuild with {len(story)} flowables to {output_path}")
        doc.multiBuild(story)
        
        # Verify file existence
        if os.path.exists(output_path):
            size = os.path.getsize(output_path)
            print(f"DEBUG: SUCCESS - File created at {output_path} (Size: {size} bytes)")
            if progress_callback: progress_callback(1.0, f"Done! Saved to {output_path}")
        else:
            print(f"DEBUG: FAILURE - File NOT found at {output_path}")
            if progress_callback: progress_callback(1.0, "Error: File was not created on disk.")
            
    except Exception as e:
        if progress_callback: progress_callback(1.0, f"Error: {e}")
        print(f"PDF Generation Error: {e}")
        import traceback
        traceback.print_exc()
