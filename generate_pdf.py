from fpdf import FPDF
import os

class UserManualPDF(FPDF):
    def header(self):
        # Logo or Company Name
        self.set_font('Helvetica', 'B', 10)
        self.cell(0, 10, 'Campus Activewear - Production Planning Dashboard', align='R')
        self.ln(15)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', align='C')

    def chapter_title(self, title):
        self.set_font('Helvetica', 'B', 16)
        self.set_fill_color(240, 240, 240)
        self.cell(0, 12, title, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(5)

    def chapter_body(self, text):
        self.set_font('Helvetica', '', 11)
        self.multi_cell(0, 6, text)
        self.ln(5)
        
    def section_title(self, title):
        self.set_font('Helvetica', 'B', 13)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def add_image(self, image_path, caption):
        if os.path.exists(image_path):
            # Calculate width to fit page (A4 width 210mm - margins)
            # Margins default 10mm left/right -> 190mm max width
            self.image(image_path, w=170, x=20)
            self.ln(2)
            self.set_font('Helvetica', 'I', 9)
            self.cell(0, 5, caption, align='C', new_x="LMARGIN", new_y="NEXT")
            self.ln(10)
        else:
            print(f"Warning: Image not found at {image_path}")
            self.cell(0, 10, f"[Image missing: {caption}]", align='C', new_x="LMARGIN", new_y="NEXT")

def create_manual():
    pdf = UserManualPDF()
    pdf.add_page()
    
    # Title Page
    pdf.set_font('Helvetica', 'B', 24)
    pdf.ln(60)
    pdf.cell(0, 20, 'End User Manual', align='C', new_x="LMARGIN", new_y="NEXT")
    pdf.set_font('Helvetica', '', 16)
    pdf.cell(0, 10, 'Production Planning Dashboard', align='C', new_x="LMARGIN", new_y="NEXT")
    pdf.ln(20)
    pdf.set_font('Helvetica', '', 12)
    pdf.cell(0, 10, 'Target Audience: Factory Schedule Planners', align='C', new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 10, 'Date: November 28, 2024', align='C', new_x="LMARGIN", new_y="NEXT")
    pdf.add_page()

    # 1. Introduction
    pdf.chapter_title('1. Introduction')
    pdf.chapter_body(
        "Welcome to the Campus Activewear Production Planning Dashboard. "
        "This tool is designed to assist Factory Schedule Planners in optimizing production schedules for the Dehradun Plant.\n\n"
        "Key Capabilities:\n"
        "- Automated Optimization: Uses advanced algorithms to schedule orders respecting capacity.\n"
        "- Material Constraints: Automatically checks BOM against inventory.\n"
        "- Visual Scheduling: Interactive Gantt chart (PPDS View).\n"
        "- SAP Integration: Seamless confirmation of schedules to SAP S/4HANA."
    )

    # 2. Dashboard Overview
    pdf.chapter_title('2. Dashboard Overview')
    pdf.chapter_body(
        "Upon logging in, you are presented with the Orders Overview page. "
        "This is your command center for managing production orders."
    )
    pdf.add_image(
        r'C:/Users/Administrator/.gemini/antigravity/brain/c6ddd982-ca23-44c7-b356-320c2aafe2b3/manual_01_dashboard_1764333643592.png',
        'Figure 1: Dashboard Overview'
    )
    pdf.section_title('Key Features:')
    pdf.chapter_body(
        "1. KPI Cards: Real-time metrics for Total Orders, OTIF, Utilization, and Material Availability.\n"
        "2. Filters: Filter by Month, Status, or Search.\n"
        "3. Orders List: Detailed table of production orders."
    )

    # 3. Generating Schedule
    pdf.add_page()
    pdf.chapter_title('3. Generating an Optimized Schedule')
    pdf.chapter_body(
        "The core function is to turn 'Released' orders into a 'Scheduled' plan.\n\n"
        "Step-by-Step Guide:\n"
        "1. Select Orders: Check boxes or leave empty to select all.\n"
        "2. Choose Objective: 'Minimize Cost' or 'Maximize OTIF'.\n"
        "3. Run Optimization: Click 'Generate Optimized Schedule'."
    )
    pdf.add_image(
        r'C:/Users/Administrator/.gemini/antigravity/brain/c6ddd982-ca23-44c7-b356-320c2aafe2b3/manual_02_optimization_result_1764333703634.png',
        'Figure 2: Optimization Result'
    )
    pdf.chapter_body(
        "The system will confirm how many orders were scheduled and flag any material shortages."
    )

    # 4. Reviewing Details
    pdf.add_page()
    pdf.chapter_title('4. Reviewing Order Details')
    pdf.chapter_body(
        "Click on any Order ID to view its detailed plan."
    )
    
    pdf.section_title('A. BOM Analysis')
    pdf.chapter_body(
        "Checks material availability. Green rows indicate sufficient stock. Red rows indicate shortages."
    )
    pdf.add_image(
        r'C:/Users/Administrator/.gemini/antigravity/brain/c6ddd982-ca23-44c7-b356-320c2aafe2b3/uploaded_image_1764334852365.png',
        'Figure 3: BOM Analysis'
    )

    pdf.add_page()
    pdf.section_title('B. Production Schedule Board')
    pdf.chapter_body(
        "The Gantt chart visualizes the timeline. Orange bars are the current order. Grey bars are other orders."
    )
    pdf.add_image(
        r'C:/Users/Administrator/.gemini/antigravity/brain/c6ddd982-ca23-44c7-b356-320c2aafe2b3/manual_04_schedule_board_1764333763985.png',
        'Figure 4: Schedule Board (PPDS View)'
    )

    # 5. Confirming
    pdf.add_page()
    pdf.chapter_title('5. Confirming to SAP')
    pdf.chapter_body(
        "Once satisfied, click 'Confirm & Update SAP Schedule'. The system will update SAP S/4HANA and return a transaction ID."
    )

    # 6. Troubleshooting
    pdf.chapter_title('6. Troubleshooting')
    pdf.chapter_body(
        "Q: Why are some orders not scheduled?\n"
        "A: Check for material shortages (Red in BOM).\n\n"
        "Q: Why do I see grey bars?\n"
        "A: These are other scheduled orders blocking capacity."
    )

    output_path = r'C:/Users/Administrator/.gemini/antigravity/brain/c6ddd982-ca23-44c7-b356-320c2aafe2b3/Campus_Activewear_User_Manual.pdf'
    pdf.output(output_path)
    print(f"PDF generated at: {output_path}")

if __name__ == '__main__':
    create_manual()
