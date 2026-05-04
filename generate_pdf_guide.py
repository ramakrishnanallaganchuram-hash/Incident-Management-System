#!/usr/bin/env python3
"""
Generate a comprehensive PDF guide for the Incident Management System project
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime

# Create PDF
pdf_path = "IMS_Project_Guide.pdf"
doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                        rightMargin=0.75*inch, leftMargin=0.75*inch,
                        topMargin=0.75*inch, bottomMargin=0.75*inch)

# Container for PDF elements
story = []

# Define styles
styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Heading1'],
    fontSize=28,
    textColor=colors.HexColor('#1f77b4'),
    spaceAfter=6,
    alignment=TA_CENTER,
    fontName='Helvetica-Bold'
)

heading_style = ParagraphStyle(
    'CustomHeading',
    parent=styles['Heading2'],
    fontSize=14,
    textColor=colors.HexColor('#1f77b4'),
    spaceAfter=12,
    spaceBefore=12,
    fontName='Helvetica-Bold'
)

code_style = ParagraphStyle(
    'CodeStyle',
    parent=styles['Normal'],
    fontName='Courier',
    fontSize=9,
    textColor=colors.HexColor('#333333'),
    leftIndent=20,
    rightIndent=20,
    backColor=colors.HexColor('#f5f5f5'),
    borderColor=colors.HexColor('#cccccc'),
    borderWidth=1,
    borderPadding=10,
    spaceAfter=10
)

normal_style = ParagraphStyle(
    'CustomNormal',
    parent=styles['Normal'],
    fontSize=11,
    alignment=TA_JUSTIFY,
    spaceAfter=12
)

# Title Page
story.append(Spacer(1, 1.5*inch))
story.append(Paragraph("Incident Management System", title_style))
story.append(Spacer(1, 0.2*inch))
story.append(Paragraph("Complete Project Setup & Usage Guide", styles['Heading2']))
story.append(Spacer(1, 0.5*inch))
story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", normal_style))
story.append(Spacer(1, 0.3*inch))
story.append(Paragraph("<b>GitHub Repository:</b><br/>https://github.com/ramakrishnanallaganchuram-hash/Incident-Management-System.git", normal_style))
story.append(PageBreak())

# Table of Contents
story.append(Paragraph("Table of Contents", heading_style))
toc_items = [
    "1. Project Overview",
    "2. Prerequisites & Installation",
    "3. Project Structure",
    "4. Running the Project",
    "5. API Endpoints",
    "6. Using the Dashboard",
    "7. Docker Deployment",
    "8. Testing & Sample Data",
    "9. Troubleshooting",
    "10. Advanced Configuration"
]
for item in toc_items:
    story.append(Paragraph(item, normal_style))
story.append(PageBreak())

# Section 1: Project Overview
story.append(Paragraph("1. Project Overview", heading_style))
story.append(Paragraph(
    """The Incident Management System (IMS) is a mission-critical monitoring platform designed to handle 
    distributed infrastructure incidents. It provides real-time signal ingestion, intelligent debouncing, 
    state management, and comprehensive root cause analysis (RCA) capabilities.<br/><br/>
    <b>Key Features:</b><br/>
    • Real-time incident ingestion and monitoring<br/>
    • Intelligent signal debouncing (10-second window)<br/>
    • Rate limiting (1000 requests/minute)<br/>
    • State machine-based incident lifecycle (OPEN → INVESTIGATING → RESOLVED → CLOSED)<br/>
    • Root Cause Analysis (RCA) tracking with mandatory completion before closure<br/>
    • Automatic MTTR (Mean Time To Resolution) calculation<br/>
    • FastAPI backend with async/await support<br/>
    • HTMX-based real-time dashboard<br/>
    • Docker containerization with PostgreSQL, MongoDB, Redis<br/>
    • SQLite for development, PostgreSQL for production""",
    normal_style
))
story.append(PageBreak())

# Section 2: Prerequisites & Installation
story.append(Paragraph("2. Prerequisites & Installation", heading_style))
story.append(Paragraph("<b>System Requirements:</b>", styles['Normal']))
story.append(Paragraph(
    "• Python 3.10+<br/>"
    "• Git<br/>"
    "• Docker & Docker Compose (optional, for containerized deployment)<br/>"
    "• pip (Python package manager)",
    normal_style
))
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph("<b>Step 1: Clone the Repository</b>", styles['Normal']))
story.append(Paragraph(
    "git clone https://github.com/ramakrishnanallaganchuram-hash/Incident-Management-System.git<br/>"
    "cd Incident-Management-System",
    code_style
))

story.append(Paragraph("<b>Step 2: Create Virtual Environment</b>", styles['Normal']))
story.append(Paragraph(
    "python -m venv venv<br/>"
    "# On Windows:<br/>"
    "venv\\Scripts\\activate<br/>"
    "# On macOS/Linux:<br/>"
    "source venv/bin/activate",
    code_style
))

story.append(Paragraph("<b>Step 3: Install Dependencies</b>", styles['Normal']))
story.append(Paragraph(
    "cd backend<br/>"
    "pip install -r requirements.txt",
    code_style
))
story.append(PageBreak())

# Section 3: Project Structure
story.append(Paragraph("3. Project Structure", heading_style))
story.append(Paragraph(
    """<b>Directory Layout:</b><br/>
    ims-system/<br/>
    ├── backend/<br/>
    │   ├── main.py                 # FastAPI application (core)<br/>
    │   ├── models.py               # SQLAlchemy ORM models<br/>
    │   ├── database.py             # Database configuration<br/>
    │   ├── requirements.txt        # Python dependencies<br/>
    │   ├── test_signal.py          # Test script for API<br/>
    │   ├── Dockerfile             # Docker configuration<br/>
    │   └── ims.db                 # SQLite database<br/>
    ├── frontend/<br/>
    │   └── index.html             # HTMX dashboard<br/>
    ├── docker-compose.yml         # Docker Compose configuration<br/>
    ├── sample_signals.json        # Sample incident data<br/>
    ├── README.md                  # Quick start guide<br/>
    ├── ARCHITECTURE.md            # Technical architecture<br/>
    ├── API_SPECIFICATION.md       # API documentation<br/>
    ├── IMPLEMENTATION_NOTES.md    # Design decisions<br/>
    ├── ASSIGNMENT_SPEC.md         # Assignment requirements<br/>
    ├── SAMPLE_DATA.md             # Test data & examples<br/>
    └── PROJECT_SUMMARY.md         # Project overview""",
    normal_style
))
story.append(PageBreak())

# Section 4: Running the Project
story.append(Paragraph("4. Running the Project", heading_style))
story.append(Paragraph("<b>Option A: Local Development (Recommended)</b>", styles['Normal']))
story.append(Paragraph(
    "# From the backend directory<br/>"
    "python main.py",
    code_style
))
story.append(Paragraph(
    "The server will start on <b>http://localhost:8080</b><br/>"
    "Dashboard available at: <b>http://localhost:8080/</b>",
    normal_style
))
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph("<b>Option B: Using Docker Compose</b>", styles['Normal']))
story.append(Paragraph(
    "# From the project root<br/>"
    "docker-compose up -d",
    code_style
))
story.append(Paragraph(
    "This starts:<br/>"
    "• Backend API on port 8080<br/>"
    "• PostgreSQL database on port 5432<br/>"
    "• MongoDB on port 27017<br/>"
    "• Redis on port 6379",
    normal_style
))
story.append(Spacer(1, 0.2*inch))

story.append(Paragraph("<b>Verify Installation</b>", styles['Normal']))
story.append(Paragraph(
    "curl http://localhost:8080/health",
    code_style
))
story.append(Paragraph(
    "Expected response: <b>{\"status\": \"healthy\"}</b>",
    normal_style
))
story.append(PageBreak())

# Section 5: API Endpoints
story.append(Paragraph("5. API Endpoints", heading_style))

endpoints_data = [
    ['Endpoint', 'Method', 'Description'],
    ['/', 'GET', 'Serve dashboard (HTMX)'],
    ['/health', 'GET', 'Health check'],
    ['/signals', 'POST', 'Ingest new signal (Rate limited)'],
    ['/incidents', 'GET', 'List all incidents'],
    ['/incidents/{id}', 'GET', 'Get incident details'],
    ['/incidents/{id}/status', 'PUT', 'Update incident status'],
    ['/incidents/{id}/rca', 'POST', 'Submit RCA (Root Cause Analysis)'],
]

t = Table(endpoints_data, colWidths=[2*inch, 1*inch, 2.5*inch])
t.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f77b4')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 10),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ('FONTNAME', (0, 1), (-1, -1), 'Courier'),
    ('FONTSIZE', (0, 1), (-1, -1), 9),
]))
story.append(t)
story.append(Spacer(1, 0.3*inch))

story.append(Paragraph("<b>Example: Ingest Signal</b>", styles['Normal']))
story.append(Paragraph(
    "curl -X POST http://localhost:8080/signals \\\n"
    "  -H \"Content-Type: application/json\" \\\n"
    "  -d '{\"component_id\": \"api-gateway-01\", \"status\": \"down\", \"severity\": \"critical\"}'",
    code_style
))

story.append(Paragraph("<b>Example: Get Incidents</b>", styles['Normal']))
story.append(Paragraph(
    "curl http://localhost:8080/incidents",
    code_style
))
story.append(PageBreak())

# Section 6: Using the Dashboard
story.append(Paragraph("6. Using the Dashboard", heading_style))
story.append(Paragraph(
    "<b>Accessing the Dashboard:</b><br/>"
    "Open your browser and navigate to: http://localhost:8080/<br/><br/>"
    "<b>Features:</b><br/>"
    "• Real-time incident feed with auto-refresh every 5 seconds<br/>"
    "• Submit signals directly from the dashboard<br/>"
    "• View incident details and status<br/>"
    "• Submit Root Cause Analysis (RCA) for resolved incidents<br/>"
    "• Update incident status through dropdown<br/>"
    "• View MTTR (Mean Time To Resolution) metrics",
    normal_style
))
story.append(PageBreak())

# Section 7: Docker Deployment
story.append(Paragraph("7. Docker Deployment", heading_style))
story.append(Paragraph("<b>Building Docker Image</b>", styles['Normal']))
story.append(Paragraph(
    "docker build -t ims-backend:latest ./backend",
    code_style
))

story.append(Paragraph("<b>Running with Docker Compose</b>", styles['Normal']))
story.append(Paragraph(
    "# Start all services<br/>"
    "docker-compose up -d<br/><br/>"
    "# View logs<br/>"
    "docker-compose logs -f backend<br/><br/>"
    "# Stop services<br/>"
    "docker-compose down",
    code_style
))

story.append(Paragraph(
    "<b>Environment Variables:</b><br/>"
    "• DATABASE_URL: PostgreSQL connection string (default: sqlite:///./ims.db)<br/>"
    "• REDIS_URL: Redis connection string<br/>"
    "• MONGODB_URL: MongoDB connection string",
    normal_style
))
story.append(PageBreak())

# Section 8: Testing & Sample Data
story.append(Paragraph("8. Testing & Sample Data", heading_style))
story.append(Paragraph("<b>Run Test Script</b>", styles['Normal']))
story.append(Paragraph(
    "cd backend<br/>"
    "python test_signal.py",
    code_style
))

story.append(Paragraph(
    "This script:<br/>"
    "• Sends multiple signal samples<br/>"
    "• Creates incidents<br/>"
    "• Verifies API responses<br/>"
    "• Displays all incidents",
    normal_style
))

story.append(Paragraph("<b>Load Sample Data</b>", styles['Normal']))
story.append(Paragraph(
    "The sample_signals.json file contains 10 realistic incident scenarios covering:<br/>"
    "• RDBMS failures<br/>"
    "• Cache issues<br/>"
    "• MCP problems<br/>"
    "• Queue bottlenecks<br/>"
    "• API Gateway errors<br/>"
    "• Elasticsearch issues<br/>"
    "• Kubernetes failures<br/>"
    "• Grafana monitoring problems",
    normal_style
))
story.append(PageBreak())

# Section 9: Troubleshooting
story.append(Paragraph("9. Troubleshooting", heading_style))

story.append(Paragraph("<b>Port Already in Use</b>", styles['Normal']))
story.append(Paragraph(
    "<b>Issue:</b> Port 8080 is already in use<br/>"
    "<b>Solution:</b> Kill the process or modify the port in main.py",
    normal_style
))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph("<b>Database Connection Error</b>", styles['Normal']))
story.append(Paragraph(
    "<b>Issue:</b> SQLite database file not found<br/>"
    "<b>Solution:</b> The database is auto-created on first run. Verify backend directory has write permissions.",
    normal_style
))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph("<b>Import Errors</b>", styles['Normal']))
story.append(Paragraph(
    "<b>Issue:</b> ModuleNotFoundError for fastapi, sqlalchemy, etc.<br/>"
    "<b>Solution:</b> Ensure virtual environment is activated and requirements.txt is installed: pip install -r requirements.txt",
    normal_style
))
story.append(Spacer(1, 0.1*inch))

story.append(Paragraph("<b>Rate Limit Error</b>", styles['Normal']))
story.append(Paragraph(
    "<b>Issue:</b> HTTP 429 error when posting signals<br/>"
    "<b>Solution:</b> Rate limit is 1000 requests/minute. Wait a minute or modify the limit in main.py",
    normal_style
))
story.append(PageBreak())

# Section 10: Advanced Configuration
story.append(Paragraph("10. Advanced Configuration", heading_style))

story.append(Paragraph("<b>Use PostgreSQL Instead of SQLite</b>", styles['Normal']))
story.append(Paragraph(
    "# Set environment variable<br/>"
    "set DATABASE_URL=postgresql://user:password@localhost:5432/ims<br/>"
    "# Then start the application<br/>"
    "python main.py",
    code_style
))

story.append(Paragraph("<b>Modify Debouncing Window</b>", styles['Normal']))
story.append(Paragraph(
    "Edit backend/main.py and change:<br/>"
    "DEBOUNCE_WINDOW = 10  # seconds",
    code_style
))

story.append(Paragraph("<b>Change Rate Limit</b>", styles['Normal']))
story.append(Paragraph(
    "Edit backend/main.py and modify:<br/>"
    "@limiter.limit(\"1000/minute\")",
    code_style
))

story.append(Spacer(1, 0.3*inch))
story.append(Paragraph(
    "<b>For More Information:</b><br/>"
    "• README.md: Quick start guide<br/>"
    "• ARCHITECTURE.md: Technical details<br/>"
    "• API_SPECIFICATION.md: Complete API reference<br/>"
    "• IMPLEMENTATION_NOTES.md: Design decisions<br/>",
    normal_style
))

# Build PDF
doc.build(story)
print(f"✅ PDF generated successfully: {pdf_path}")
