from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
OUT.mkdir(exist_ok=True)
DOCX = OUT / 'NegotiaAI_Mini_Project_Report.docx'
PSIT = Path(r'C:\Users\sk652\AppData\Local\Temp\codex-clipboard-bf85f4f8-ace6-4967-9618-b8468958ff23.jpg')
AKTU = Path(r'C:\Users\sk652\AppData\Local\Temp\codex-clipboard-bcf598a0-f251-4edd-beb9-e4216fe699cf.jpg')
ASSETS = OUT / 'report_assets'; ASSETS.mkdir(exist_ok=True)

TEAM = ['Ayushi Singh Gaur - 2501640140032', 'Mansi Dwivedi - 2501640140064', 'Tarushi Verma - 2501640140109', 'Divyanshu Srivastava - 2501640140043', 'Krati Yadav - 2501640140057']
TITLE = 'NegotiaAI - An LLM-Powered Autonomous Vendor Negotiation and Decision Support System'

def font(run, size=12, bold=False, italic=False, name='Times New Roman'):
    run.font.name = name; run._element.rPr.rFonts.set(qn('w:ascii'), name); run._element.rPr.rFonts.set(qn('w:hAnsi'), name)
    run.font.size = Pt(size); run.bold = bold; run.italic = italic; run.font.color.rgb = RGBColor(0,0,0)

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def page_field(p):
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('Page '); font(r, 10)
    fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE'); p._p.append(fld)

def setup(doc):
    sec=doc.sections[0]; sec.page_width=Cm(21); sec.page_height=Cm(29.7)
    sec.left_margin=Cm(3); sec.right_margin=Cm(2); sec.top_margin=Cm(2.54); sec.bottom_margin=Cm(2.54)
    sec.header_distance=Cm(1.0); sec.footer_distance=Cm(1.25); page_field(sec.footer.paragraphs[0])
    st=doc.styles['Normal']; st.font.name='Times New Roman'; st._element.rPr.rFonts.set(qn('w:ascii'),'Times New Roman'); st.font.size=Pt(12)
    pf=st.paragraph_format; pf.line_spacing=2; pf.space_before=Pt(6); pf.space_after=Pt(6); pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY

def para(doc, text='', align=None, bold=False, size=12, italic=False, space_before=None, space_after=None):
    if isinstance(bold, (int, float)):
        size = bold; bold = False
    p=doc.add_paragraph();
    if align is not None: p.alignment=align
    if space_before is not None: p.paragraph_format.space_before=Pt(space_before)
    if space_after is not None: p.paragraph_format.space_after=Pt(space_after)
    r=p.add_run(text); font(r,size,bold,italic)
    return p

def chapter(doc, title):
    doc.add_page_break(); p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(30); p.paragraph_format.space_after=Pt(30)
    r=p.add_run(title); font(r,20,True); return p

def heading(doc, text):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_before=Pt(12); p.paragraph_format.space_after=Pt(12)
    r=p.add_run(text); font(r,14,True); r.underline=True; return p

def bullet(doc, text):
    p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.line_spacing=2; p.paragraph_format.space_before=Pt(6); p.paragraph_format.space_after=Pt(6)
    font(p.add_run(text),12); return p

def table(doc, headers, rows, widths=None):
    t=doc.add_table(rows=1, cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'
    for i,h in enumerate(headers):
        c=t.rows[0].cells[i]; c.text=''; set_cell_shading(c,'1F4E79'); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=c.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(p.add_run(h),10,True)
        for run in p.runs: run.font.color.rgb=RGBColor(255,255,255)
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row):
            cells[i].text=''; cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if len(t.rows)%2==0: set_cell_shading(cells[i],'EAF2F8')
            p=cells[i].paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER if i==0 else WD_ALIGN_PARAGRAPH.LEFT; font(p.add_run(str(v)),10)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Cm(w)
    doc.add_paragraph()
    return t

def diagram(filename, title, lanes):
    W,H=1500,260+150*len(lanes); im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    try: f=ImageFont.truetype('arial.ttf',34); small=ImageFont.truetype('arial.ttf',24)
    except: f=small=None
    d.text((W//2,30),title,fill='black',anchor='ma',font=f)
    y=110
    for labels in lanes:
        n=len(labels); gap=(W-150)//n; x=75
        for i,label in enumerate(labels):
            box=(x,y,x+gap-55,y+70); d.rounded_rectangle(box,15,fill='#EAF2F8',outline='#1F4E79',width=3)
            d.multiline_text(((box[0]+box[2])//2,(box[1]+box[3])//2),label,fill='black',anchor='mm',align='center',font=small,spacing=4)
            if i<n-1:
                d.line((box[2]+8,(box[1]+box[3])//2,x+gap-15,(box[1]+box[3])//2),fill='#1F4E79',width=4)
                d.polygon([(x+gap-15,(box[1]+box[3])//2),(x+gap-35,(box[1]+box[3])//2-10),(x+gap-35,(box[1]+box[3])//2+10)],fill='#1F4E79')
            x+=gap
        y+=130
    path=ASSETS/filename; im.save(path); return path

def add_figure(doc, path, caption):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(path), width=Cm(15.4))
    para(doc,caption,WD_ALIGN_PARAGRAPH.CENTER,italic=True,size=10)

def cover(doc):
    for _ in range(3): para(doc,'',space_after=4)
    para(doc,'A Mini Project Report Submitted in Partial Fulfillment of',WD_ALIGN_PARAGRAPH.CENTER,True,16)
    para(doc,'The Requirements for the Degree of Master Of Computer Applications',WD_ALIGN_PARAGRAPH.CENTER,True,16)
    para(doc,'On',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=18)
    para(doc,TITLE,WD_ALIGN_PARAGRAPH.CENTER,True,17,space_before=20,space_after=18)
    para(doc,'of',WD_ALIGN_PARAGRAPH.CENTER,italic=True,size=14)
    para(doc,'Mini Project CA-353',WD_ALIGN_PARAGRAPH.CENTER,True,16)
    para(doc,'MCA-II Year / III Semester',WD_ALIGN_PARAGRAPH.CENTER,True,15)
    para(doc,'Submitted to the Department of Master of Computer Applications by',WD_ALIGN_PARAGRAPH.CENTER,True,14,space_before=25)
    for x in TEAM: para(doc,x,WD_ALIGN_PARAGRAPH.CENTER,True,13,space_after=2)
    para(doc,'Under the Supervision of',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=22)
    para(doc,'Mr. Mohan Rao Mudradi',WD_ALIGN_PARAGRAPH.CENTER,True,15)
    para(doc,'Assistant Professor, MCA',WD_ALIGN_PARAGRAPH.CENTER,True,13)
    para(doc,'PRANVEER SINGH INSTITUTE OF TECHNOLOGY, KANPUR',WD_ALIGN_PARAGRAPH.CENTER,True,14,space_before=18)
    if PSIT.exists():
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(PSIT),width=Cm(5.2))
    para(doc,'To the',WD_ALIGN_PARAGRAPH.CENTER,12,space_before=8)
    if AKTU.exists():
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(AKTU),width=Cm(4.0))
    para(doc,'Dr. A.P.J. Abdul Kalam Technical University, Lucknow',WD_ALIGN_PARAGRAPH.CENTER,True,14)
    para(doc,'(2026-2027)',WD_ALIGN_PARAGRAPH.CENTER,True,14,space_before=12)

def front(doc):
    doc.add_page_break(); para(doc,'CERTIFICATE',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=30,space_after=28)
    para(doc,f'This is to certify that the work entitled "{TITLE}" being presented in this project by {", ".join(TEAM)} for the partial fulfillment of Master of Computer Applications from Pranveer Singh Institute of Technology, Kanpur, affiliated to Dr. A.P.J. Abdul Kalam Technical University, Lucknow, is a bonafide record of their own work carried during the academic year 2026-2027.')
    para(doc,'Name and Signature Mentor                                      Name and Signature of HOD, MCA',WD_ALIGN_PARAGRAPH.CENTER,True,12,space_before=120)
    para(doc,'Assistant Professor, MCA                                      Dr. Rahul Deo Shukla, Head of Department, MCA',WD_ALIGN_PARAGRAPH.CENTER,12)
    doc.add_page_break(); para(doc,'DECLARATION',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=30,space_after=28)
    para(doc,f'We hereby declare that the project work entitled "{TITLE}" submitted to the MCA Department, PSIT, Kanpur, is a record of original work carried out by us under the guidance of Mr. Mohan Rao Mudradi. This work is submitted in partial fulfillment of the requirements for the award of the degree of Master of Computer Applications. The results embodied in this report have not been submitted to any other university or institute for the award of any degree or diploma.')
    para(doc,'Ayushi Singh Gaur and Team Members                                      Date: __________',WD_ALIGN_PARAGRAPH.RIGHT,12,space_before=100)
    doc.add_page_break(); para(doc,'ACKNOWLEDGEMENT',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=30,space_after=28)
    para(doc,'We express our sincere gratitude to the Department of Master of Computer Applications at Pranveer Singh Institute of Technology, Kanpur, for providing the academic environment and resources needed for this mini project. We are thankful to our mentor, Mr. Mohan Rao Mudradi, Assistant Professor, MCA, for guidance during the planning, implementation, and review of the project. We also thank Dr. Rahul Deo Shukla, Head of Department, MCA, the faculty members, our parents, and everyone who supported the work.')
    doc.add_page_break(); para(doc,'ABSTRACT',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=30,space_after=28)
    para(doc,'NegotiaAI is a web-based vendor negotiation and decision-support system for procurement teams. The system records business requirements, vendor profiles, and quotations, then compares quotations using price, delivery time, vendor rating, and warranty information. The application provides a transparent weighted score along with the lowest-price and fastest-delivery alternatives. A Gemini-backed service interprets natural-language requirements, produces a grounded recommendation, provides quotation question answering, and helps choose a negotiation focus. The server sends Gemini only data fetched from the selected requirement and its stored quotations. It validates the returned identifiers and preserves budget and delivery limits as hard constraints whenever compliant quotations exist. If Gemini is unavailable, deterministic scoring and a template-based negotiation draft keep the application usable. The solution uses React and Vite for the client, Node.js and Express for the server, MySQL for storage, and Chart.js for visual analytics. The project demonstrates how an LLM can enrich procurement analysis without replacing verifiable business data or human approval.')
    para(doc,'Keywords: procurement analytics, vendor quotation, decision support, Gemini API, grounded LLM, negotiation assistance, MySQL.',size=12,italic=True)

def contents(doc):
    doc.add_page_break(); para(doc,'CONTENTS AT A GLANCE',WD_ALIGN_PARAGRAPH.CENTER,True,16,space_before=25,space_after=18)
    entries=['Certificate','Declaration','Acknowledgement','Abstract','CHAPTER 1: INTRODUCTION','1.1 Problem Definition','1.2 Purpose','1.3 Hardware and Software Specification','1.4 Problem Statement','1.5 Proposed Solution','1.6 Scope','CHAPTER 2: PROJECT ANALYSIS','2.1 Study of Existing System','2.2 Gap in Existing System','2.3 Feasibility Study','2.4 Tools Used to Gather Information','CHAPTER 3: PROJECT DESIGN','3.1 Software Requirement Specification','3.2 Software Functional Specification','3.3 Data Flow Diagram','3.4 E-R Diagram','3.5 UML Diagrams','CHAPTER 4: SYSTEM IMPLEMENTATION','4.1 Brief Description','4.2 Coding','CHAPTER 5: TESTING','CHAPTER 6: CONCLUSION AND FUTURE SCOPE','6.1 System Input and Output Screens','6.2 Limitations and Scope of Project','6.3 Conclusion','References','Appendix A: Source Code Listing']
    table(doc,['CONTENTS','PAGE NO.'],[[x,'See footer'] for x in entries],[13,3.4])

def add_chapters(doc):
    chapter(doc,'CHAPTER 1: INTRODUCTION')
    sections=[
    ('1.1 Problem Definition','Procurement teams often receive multiple vendor quotations for the same requirement. Comparing these offers manually is time-consuming because commercial price, promised delivery, warranty, vendor rating, and textual notes must be considered together. A decision based on one attribute alone can produce an unsuitable result. The problem addressed by NegotiaAI is to provide a single workspace where these records can be stored, compared, and explained before a human procurement user makes the final choice.'),
    ('1.2 Purpose','The purpose of the project is to simplify vendor quotation analysis while retaining a transparent decision trail. The system lets a user register vendors, define requirements, enter quotations, and request a recommendation. It also supports a natural-language requirement assistant and contextual quotation questions through Gemini. The purpose is decision support, not autonomous purchasing: the procurement user reviews the recommendation and sends any negotiation communication manually.'),
    ('1.3 Hardware and Software Specification','The implementation requires a computer capable of running Node.js and a MySQL server. The frontend is built with React 18 and Vite. The backend uses Node.js, Express, mysql2, cors, and dotenv. Axios connects the browser client to the API; Chart.js and react-chartjs-2 render analytics. Google Gemini is accessed through a server-side REST request using a backend environment variable. MySQL stores vendors, requirements, and quotations.'),
    ('1.4 Problem Statement','The project must compare quotations against the approved budget and maximum delivery days while considering vendor rating and warranty. It must identify a suitable vendor, reveal trade-offs such as a cheaper but later offer, generate negotiation assistance, and prevent an LLM from inventing commercial facts. The system therefore needs structured data storage, deterministic evaluation, validation, and a controlled LLM integration.'),
    ('1.5 Proposed Solution','NegotiaAI uses a layered web architecture. The React dashboard provides data-entry forms, a quotation register, visual charts, and an analysis view. Express exposes REST endpoints and reads records from MySQL. A scoring function computes compliance flags and a weighted score. Gemini receives a sealed context created from those records and returns structured identifiers and permitted decision tags. The server validates the response, then creates the user-facing explanation and suggestions from stored data.'),
    ('1.6 Scope','The current scope includes vendor and requirement creation, quotation recording, dashboard counts, transparent ranking, AI-assisted requirement interpretation, grounded analysis, quotation Q&A, and negotiation draft generation. The system does not send purchase orders, execute payments, scrape vendor sites, or make final procurement approvals. Those actions remain outside the current academic prototype.')]
    for h,t in sections: heading(doc,h); para(doc,t)
    chapter(doc,'CHAPTER 2: PROJECT ANALYSIS')
    for h,t in [
      ('2.1 Study of Existing System','Manual quotation comparison is usually carried out in spreadsheets, emails, and separate documents. This creates duplicate entry, inconsistent interpretation of requirements, and difficulty tracing why one vendor was preferred. A simple lowest-price approach also ignores delivery and quality-related attributes.'),
      ('2.2 Gap in Existing System','The existing manual process lacks a consolidated quotation register, an auditable compliance check, a consistent score, and a controlled natural-language assistant. It does not provide a single place to inspect the lowest-price and fastest-delivery alternatives or to identify missing quotation notes.'),
      ('2.3 Feasibility Study','Technical feasibility is achieved using a browser client, Express server, MySQL database, and Gemini REST API. Operational feasibility is supported by simple forms and a human-approved workflow. Economic feasibility is supported by commonly available open-source web technologies; Gemini usage is optional because the deterministic fallback continues to work if the service is unavailable.'),
      ('2.4 Tools Used to Gather Information','Project information was gathered from the actual source files, database schema, seed records, API routes, package manifests, and executed verification checks. The database schema provides the vendor, requirement, and quotation attributes. The backend service defines the score, hard constraints, API validation, Gemini request schema, and fallback behavior.')]: heading(doc,h); para(doc,t)
    table(doc,['Feasibility Dimension','Project Evidence'],[['Technical','React, Express, MySQL, and REST API are implemented.'],['Operational','Forms and dashboard support a procurement user workflow.'],['Economic','No new client-side AI dependency; fallback is available.'],['Schedule','Modular frontend, backend, and database structure supports incremental work.']],[4.5,11.9])
    chapter(doc,'CHAPTER 3: PROJECT DESIGN')
    heading(doc,'3.1 Software Requirement Specification'); para(doc,'Functional requirements include vendor management, requirement creation, quotation entry, dashboard aggregation, vendor comparison, recommendation generation, negotiation assistance, natural-language requirement interpretation, and contextual quotation Q&A. Non-functional requirements include data grounding, server-side secret handling, response validation, graceful fallback, responsive presentation, and maintainable modular services.')
    table(doc,['ID','Requirement'],[['FR-01','Create and list vendor profiles.'],['FR-02','Create and list purchasing requirements.'],['FR-03','Record quotations linked to a vendor and requirement.'],['FR-04','Compare price, delivery, rating, and warranty.'],['FR-05','Expose verified recommendation and alternatives.'],['FR-06','Interpret natural-language requirement text for review.'],['FR-07','Generate grounded Gemini recommendations and Q&A.'],['NFR-01','Keep Gemini API key in backend environment variables.'],['NFR-02','Use deterministic fallback during LLM failure.']],[2,14.4])
    heading(doc,'3.2 Software Functional Specification'); para(doc,'The frontend calls the backend API at localhost:5000/api. The API uses parameterized MySQL statements for create and read operations. The recommendation endpoint joins quotations with vendors, computes score and compliance flags, and then invokes the grounded decision service. The AI endpoint validates the Gemini JSON response against existing quotation and vendor identifiers. The user interface displays the recommendation, comparison table, charts, insights, negotiation suggestions, and a Q&A input.')
    add_figure(doc,diagram('architecture.png','NegotiaAI High Level Architecture',[['Procurement User','React and Vite Client','Express REST API'],['MySQL Database','Decision Service','Gemini API']]),'Figure 3.1 High level architecture of NegotiaAI')
    heading(doc,'3.3 Data Flow Diagram'); para(doc,'The context diagram shows the procurement user supplying vendor, requirement, and quotation data. The system stores structured records in MySQL and returns analysis, negotiation assistance, and a human-reviewable recommendation. The LLM receives only the selected requirement and associated quotations after the server structures them.')
    add_figure(doc,diagram('dfd.png','Data Flow Diagram',[['User Input','NegotiaAI Processing','Vendor Analysis'],['Requirement and Quotations','MySQL','Grounded Gemini Context']]),'Figure 3.2 Data flow diagram')
    heading(doc,'3.4 E-R Diagram'); para(doc,'The database has three entities. A vendor can provide many quotations. A requirement can receive many quotations. Each quotation belongs to exactly one vendor and one requirement. The quotations table stores the commercial attributes used by the decision workflow.')
    add_figure(doc,diagram('er.png','Entity Relationship Diagram',[['Vendors','Quotations','Requirements'],['id, vendor_name, rating','vendor_id, requirement_id, quoted_price','id, item_name, budget']]),'Figure 3.3 Entity relationship diagram')
    heading(doc,'3.5 UML Diagrams'); para(doc,'The use cases are Manage Vendors, Define Requirements, Record Quotations, Analyze Quotations, Ask Quotation Question, and Generate Negotiation Draft. The sequence begins when the user requests analysis. Express reads MySQL records, computes transparent fields, optionally obtains a structured Gemini response, validates it, and returns the decision payload to React.')
    add_figure(doc,diagram('sequence.png','Recommendation Sequence',[['User','React Client','Express API','MySQL'],['Request Analysis','Fetch Records','Score and Validate','Return Recommendation']]),'Figure 3.4 Recommendation sequence diagram')
    chapter(doc,'CHAPTER 4: SYSTEM IMPLEMENTATION')
    for h,t in [
      ('4.1 Brief Description','The backend starts an Express application, configures CORS and JSON parsing, and creates a MySQL promise pool. Vendor, requirement, quotation, dashboard, recommendation, negotiation, and AI routes are implemented. The frontend maintains React state for records, analysis, drafts, forms, notifications, and loading status. It uses Axios to load data and submit user actions.'),
      ('4.2 Transparent Decision Logic','The scoring function calculates withinBudget and withinDelivery flags from the stored requirement. It gives price, delivery, rating, and warranty contributions and bounds the score from 0 to 100. The response also identifies the lowest-price and fastest-delivery alternatives. This visible score is retained even when Gemini is enabled.'),
      ('4.3 Grounded Gemini Integration','The Gemini service makes a server-side generateContent request with responseMimeType application/json and a response schema. The decision service sends a compact context of the current requirement and quotations. Gemini may select only an existing vendor identifier. If any quotation satisfies both budget and delivery limits, the validator restricts selection to those compliant offers. Output tags are checked before the backend constructs explanations and suggestions from database values.'),
      ('4.4 Failure Handling and Security','The Gemini key is loaded from GEMINI_API_KEY in the backend environment. It is not included in React code. Requests use an AbortController timeout and validate HTTP responses and JSON parsing. If Gemini is unavailable, the recommendation and negotiation routes return deterministic fallback results. The requirement interpretation route reports unavailable configuration rather than inventing fields.')]: heading(doc,h); para(doc,t)
    table(doc,['Component','Implemented Responsibility'],[['React and Vite','Dashboard, forms, charts, comparison, AI interaction.'],['Express','REST endpoints, input validation, orchestration.'],['MySQL','Stores vendor, requirement, and quotation records.'],['Decision service','Scores quotations, validates AI output, builds suggestions.'],['Gemini service','Server-side JSON generation with timeout and errors.']],[4.5,11.9])
    chapter(doc,'CHAPTER 5: TESTING')
    heading(doc,'5.1 Testing Approach'); para(doc,'Testing focused on the core decision workflow, data validation, LLM fallback behavior, and output grounding. The project was checked using backend syntax checks, production frontend build, deterministic hard-constraint checks, MySQL connectivity, live Gemini grounded analysis, and natural-language interpretation. Test cases also cover required input fields and invalid route conditions defined by the API.')
    table(doc,['Test ID','Scenario','Expected Result'],[['TC-01','Load dashboard','Counts and recent quotations are returned.'],['TC-02','Add valid vendor','Vendor record is created.'],['TC-03','Add incomplete requirement','API returns validation message.'],['TC-04','Analyze seeded laptop quotations','Existing vendor is recommended with visible comparison.'],['TC-05','At least one compliant quote exists','Non-compliant quote is not selected by AI.'],['TC-06','Gemini unavailable','Transparent fallback remains available.'],['TC-07','Interpret natural language','Reviewable fields are returned without database write.'],['TC-08','Ask empty question','API returns validation message.'],['TC-09','Generate negotiation draft','Draft uses stored vendor and requirement values.']],[2,5.5,8.9])
    heading(doc,'5.2 Observed Verification'); para(doc,'The MySQL connectivity check completed successfully and retrieved the seed quotations for a selected requirement. The live Gemini analysis returned gemini-grounded mode and selected an existing vendor. A sample natural-language request for 50 Dell or Lenovo business laptops with 16 GB RAM, a budget of INR 25 lakh, and delivery within 10 days returned the stated quantity, budget, delivery limit, and specification details. The required-value extraction was reviewed before persistence.')
    heading(doc,'5.3 Test Result Summary'); para(doc,'The tests support that the stored-data recommendation workflow, deterministic fallback, server-only Gemini configuration, and input validation operate together. The test scope is limited to the locally configured project environment and sample data. Final procurement decisions and real supplier communication remain human responsibilities.')
    chapter(doc,'CHAPTER 6: CONCLUSION AND FUTURE SCOPE')
    heading(doc,'6.1 System Input and Output'); para(doc,'System input consists of vendor records, a business requirement, and one or more quotations. The primary output is a transparent vendor comparison showing price, delivery, rating, warranty, budget compliance, delivery compliance, and score. The analysis view adds a grounded recommendation, missing-information checks, trade-off notices, and negotiation suggestions. The negotiation output is an editable email draft for human review.')
    heading(doc,'6.2 Limitations and Scope of Project'); para(doc,'The prototype relies on manually entered quotation data and does not independently verify vendor claims. Preferred brands and mandatory specifications can be entered in a description, but their confirmation depends on the recorded quotation notes. The Gemini integration is bounded by API availability and the quality of provided data. The current system does not integrate with ERP systems, email sending, purchase-order approval, or vendor portals.')
    heading(doc,'6.3 Conclusion'); para(doc,'NegotiaAI demonstrates a practical combination of deterministic business rules and LLM-assisted decision support. The system makes vendor comparison repeatable and visible while preserving a human approval step. Its grounding and validation approach helps prevent unsupported vendor recommendations and commercial details. The project can be extended with document extraction, role-based access, historical vendor performance, configurable scoring weights, and procurement-system integration.')
    heading(doc,'6.4 Future Scope');
    for x in ['Upload and extract structured data from supplier quotation documents.','Add configurable weights and mandatory specification checklists.','Integrate role-based access control and decision audit logs.','Use historical vendor performance and delivery records for richer evaluation.','Connect approved drafts with supervised email and purchase-order workflows.']: bullet(doc,x)

def code_appendix(doc):
    chapter(doc,'REFERENCES')
    refs=['React Documentation. https://react.dev/','Vite Documentation. https://vite.dev/','Express Documentation. https://expressjs.com/','MySQL Reference Manual. https://dev.mysql.com/doc/','Google AI for Developers. Gemini API Documentation. https://ai.google.dev/','Chart.js Documentation. https://www.chartjs.org/docs/','Node.js Documentation. https://nodejs.org/docs/latest/api/']
    for i,x in enumerate(refs,1): para(doc,f'{i}. {x}')
    chapter(doc,'APPENDIX A: SOURCE CODE LISTING')
    para(doc,'The following listing contains the implementation files used in the submitted prototype. Environment files and secret values are intentionally excluded.',italic=True)
    files=[('Backend server',ROOT/'backend'/'server.js'),('Decision service',ROOT/'backend'/'services'/'decision.js'),('Gemini service',ROOT/'backend'/'services'/'gemini.js'),('Database script',ROOT/'backend'/'database.sql'),('Frontend application',ROOT/'frontend'/'src'/'App.jsx'),('Frontend styles',ROOT/'frontend'/'src'/'index.css'),('Frontend package manifest',ROOT/'frontend'/'package.json'),('Backend package manifest',ROOT/'backend'/'package.json')]
    for label,path in files:
        doc.add_page_break(); heading(doc,label)
        p=doc.add_paragraph(); p.paragraph_format.line_spacing=1; p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(0)
        for line in path.read_text(encoding='utf-8').splitlines():
            r=p.add_run(line+'\n'); font(r,10,False,False,'Courier New')

def evidence_appendices(doc):
    shots=[
      ('System dashboard','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-914c845c-b46b-4cbc-adc4-69fa5adbd248.png','The dashboard presents the registered vendors, open requirements, quotation count, budget alignment, and recommendation entry point.'),
      ('Vendor management screen','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-015782cd-0896-4040-9a89-935acf418718.png','The vendor screen contains a form for supplier data and a directory that displays the stored supplier profiles and ratings.'),
      ('Requirement entry with Gemini','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-d010670f-af3b-452b-a686-208267dc8615.png','The requirement screen shows natural-language input for Gemini and reviewable structured fields before saving.'),
      ('Quotation register','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-20bb68dc-ca0d-499c-9309-ba3720f630ef.png','The quotation register displays vendor, requirement, price, delivery, and warranty values used by the decision service.'),
      ('Grounded recommendation','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-0037b1fc-a407-489d-9eb4-caf6a2532bfc.png','The analysis screen identifies a Gemini-grounded recommendation and displays score, price, delivery, rating, warranty, and the data-grounding notice.'),
      ('Comparison and AI suggestions','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-c9773006-705d-42db-a149-3522a7435f1a.png','The comparison screen exposes ranked quotation data, compliance badges, negotiation suggestions, and the quotation question interface.'),
      ('Grounded quotation question','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-a3e8dc51-293a-4830-8a0e-693ff3358d15.png','The contextual Q&A response identifies FastTrack Traders as the fastest offer and states the stored budget trade-off with quotation reference #3.'),
      ('Negotiation assistant','C:\\Users\\sk652\\AppData\\Local\\Temp\\codex-clipboard-1feb568e-4101-4e69-b21a-c40b65d995aa.png','The negotiation assistant creates a human-reviewed commercial revision draft using stored vendor, price, quantity, and delivery values.')]
    chapter(doc,'APPENDIX B: SYSTEM INPUT AND OUTPUT SCREENS')
    for i,(name,path,desc) in enumerate(shots,1):
        if i>1: doc.add_page_break()
        heading(doc,f'B.{i} {name}')
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(path,width=Cm(15.4))
        para(doc,f'Figure B.{i} {name}',WD_ALIGN_PARAGRAPH.CENTER,italic=True,size=10)
        para(doc,desc)
    chapter(doc,'APPENDIX C: DETAILED TEST CASES')
    cases=[
      ('C.1 Dashboard Loading','Open the application after the backend and database are available.','The dashboard should display counts for four vendors, two requirements, and seven quotation records from the seed data.','The supplied dashboard screen displays these values and the 86 percent budget-alignment metric.'),
      ('C.2 Vendor Data Entry','Enter a vendor name and optional contact fields in the vendor form.','The backend validates the vendor name and creates a vendor record using a parameterized MySQL statement.','The vendor screen shows the required form fields and the stored directory.'),
      ('C.3 Requirement Validation','Attempt to save a requirement with missing item, quantity, budget, or delivery limit.','The requirement route should reject incomplete or non-positive fields with a validation message.','The server source checks all required values before insertion.'),
      ('C.4 Gemini Requirement Interpretation','Enter a natural-language laptop requirement and select Fill form with Gemini.','Gemini should return only stated values for review; the route does not persist the result.','The screen presents a reviewable Gemini input area and the service returns structured nullable fields.'),
      ('C.5 Quotation Recording','Select a vendor and requirement, then enter price, delivery days, warranty, and notes.','The quotation must be linked to existing vendor and requirement identifiers.','The quotation register displays linked records with commercial fields.'),
      ('C.6 Transparent Comparison','Run analysis for the Business Laptop requirement.','Each quotation should show score, price, delivery, rating, warranty, budget status, and deadline status.','The supplied comparison screen shows four ranked laptop quotations.'),
      ('C.7 Hard Constraint Guard','Provide a compliant quotation and another quotation that is late or over budget.','When a compliant quotation exists, the LLM validation must not select a non-compliant offer.','The decision service filters LLM selections against compliant stored quotations.'),
      ('C.8 Gemini Grounded Recommendation','Run analysis with GEMINI_API_KEY configured.','The response should have gemini-grounded mode and reference an existing vendor.','The supplied analysis screen labels the recommendation Gemini-grounded and names TechSource Solutions.'),
      ('C.9 Fallback Behavior','Temporarily remove or invalidate Gemini configuration and run analysis.','The system should retain deterministic score, comparison, and negotiation support.','The decision service catches Gemini failure and returns deterministic-fallback mode.'),
      ('C.10 Contextual Q&A','Ask which vendor is fastest and the trade-off.','Gemini should answer only from sealed stored quotation data and cite supplied quotation identifiers.','The supplied answer identifies FastTrack Traders, six days, and its budget trade-off with reference #3.'),
      ('C.11 Negotiation Draft','Generate a draft for the selected recommendation.','The draft should use the stored vendor, item, quantity, price, budget, delivery, and warranty inputs.','The supplied draft shows TechSource Solutions, Business Laptop, 50 units, INR 24,50,000, and eight days.'),
      ('C.12 Invalid AI Output','Simulate an unavailable model, timeout, invalid JSON, or unsupported identifier.','The server should avoid displaying unverified facts and retain safe deterministic operation.','The Gemini service validates responses and the decision service filters identifiers and tags.')]
    for title,steps,expected,observed in cases:
        doc.add_page_break(); heading(doc,title); para(doc,'Procedure: '+steps); para(doc,'Expected result: '+expected); para(doc,'Observed evidence: '+observed); para(doc,'Traceability: The related frontend view, Express route, and decision-service logic are included in the source-code appendix. The test checks behavior that is visible to the procurement user or enforced by the server before the response is displayed.')
    chapter(doc,'APPENDIX D: API AND DATA DICTIONARY')
    apis=[('D.1 Vendor API','GET /api/vendors lists stored vendor profiles. POST /api/vendors validates vendor_name and inserts a profile with optional contact information and rating.'),('D.2 Requirement API','GET /api/requirements lists stored requirements. POST /api/requirements requires item_name, quantity, budget, and max_delivery_days.'),('D.3 Quotation API','GET /api/quotations joins quotation, vendor, and requirement values. POST /api/quotations requires valid IDs, price, and delivery days.'),('D.4 Dashboard API','GET /api/dashboard returns vendor, requirement, and quotation counts and the percentage of stored quotations within budget.'),('D.5 Recommendation API','GET /api/recommendations/:requirementId loads related quotations, calculates comparison data, invokes the grounded decision service, and returns alternatives.'),('D.6 Requirement Interpretation API','POST /api/requirements/interpret accepts natural-language text and returns reviewable structured fields. It does not insert a database row.'),('D.7 Quotation Question API','POST /api/ai/query/:requirementId sends a sealed record context to Gemini and filters citation IDs against stored quotations.'),('D.8 Negotiation API','POST /api/ai/negotiate accepts IDs, reloads database values, obtains a safe strategy where possible, and constructs a reviewable draft.')]
    for title,desc in apis:
        doc.add_page_break(); heading(doc,title); para(doc,desc); para(doc,'Data contract: all externally supplied values are checked by the route before storage or analysis. Sensitive Gemini credentials are not accepted from the browser and are read only from backend environment configuration. The response is JSON and the client uses Axios to handle it.');
    for title,rows in [('D.9 Vendors Table',[['id','Primary key'],['vendor_name','Supplier name'],['contact_person','Supplier contact'],['email and phone','Contact channels'],['rating','Stored rating from 1 to 5']]),('D.10 Requirements Table',[['id','Primary key'],['item_name','Requested item'],['quantity','Requested units'],['budget','Approved budget'],['max_delivery_days','Maximum delivery'],['description','Specifications and notes']]),('D.11 Quotations Table',[['id','Primary key'],['vendor_id','Foreign key to vendors'],['requirement_id','Foreign key to requirements'],['quoted_price','Commercial offer'],['delivery_days','Committed delivery'],['warranty_months','Warranty period'],['notes','Quotation notes']])]:
        doc.add_page_break(); heading(doc,title); table(doc,['Field','Meaning'],rows,[5,11.4]); para(doc,'The relationship between vendors and requirements is implemented through quotations. This design allows multiple vendors to quote for one requirement and one vendor to quote for multiple requirements.')
    chapter(doc,'APPENDIX E: IMPLEMENTATION TRACEABILITY')
    trace=[('E.1 Client Layer','App.jsx maintains view state, form data, analysis data, draft text, notifications, and actions that call the API.'),('E.2 Server Layer','server.js defines routes, MySQL access, request validation, dashboard aggregation, recommendation orchestration, and error handling.'),('E.3 Decision Layer','decision.js implements scoreQuotation, compactContext, fallbackDecision, Gemini response validation, flags, and negotiation focus.'),('E.4 Gemini Layer','gemini.js sends a structured JSON generateContent request, enforces a timeout, parses content, and reports reachable or unavailable service states.'),('E.5 Persistence Layer','database.sql creates vendors, requirements, and quotations with foreign keys and supplies the seed records shown in the screenshots.')]
    for title,desc in trace:
        doc.add_page_break(); heading(doc,title); para(doc,desc); para(doc,'This traceability section connects the project objective to a concrete implementation artifact. It is included to help a reviewer locate the logic responsible for each visible feature and to distinguish the deterministic procurement controls from the optional LLM assistance.')

def main():
    doc=Document(); setup(doc); cover(doc); front(doc); contents(doc); add_chapters(doc); code_appendix(doc); evidence_appendices(doc); doc.save(DOCX); print(DOCX)
if __name__=='__main__': main()
