"""
tests/create_test_docs.py
--------------------------
Generates three ready-to-use test files for the Streamlit pipeline tester:
  - test_data/stakeholder_feedback.csv   ← 10 rows, column: 'comment'
  - test_data/public_consultation.txt    ← multi-paragraph legislative feedback
  - test_data/policy_report.pdf          ← multi-page formatted PDF

Run: python tests/create_test_docs.py
"""

import os
import csv
from fpdf import FPDF

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "test_data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── 1. CSV ─────────────────────────────────────────────────────────────────────
CSV_ROWS = [
    {
        "id": 1,
        "stakeholder": "Citizens for Clean Air",
        "region": "North",
        "comment": (
            "The proposed Environmental Protection Amendment Bill is a long-overdue step "
            "toward reducing industrial emissions. We strongly support the mandatory caps "
            "on carbon output for manufacturing units. However, we urge the government to "
            "include stricter enforcement mechanisms and independent monitoring boards to "
            "ensure compliance. Without real accountability, these regulations will remain "
            "ineffective."
        ),
        "date": "2024-03-15",
    },
    {
        "id": 2,
        "stakeholder": "National Farmers Alliance",
        "region": "Central",
        "comment": (
            "We are deeply concerned about the Agricultural Land Acquisition Policy. "
            "Allowing corporations to purchase agricultural land will displace thousands "
            "of smallholder farmers who depend on this land for their livelihoods. The "
            "government must prioritize food security over commercial interests. We demand "
            "that this clause be removed from the bill entirely."
        ),
        "date": "2024-03-16",
    },
    {
        "id": 3,
        "stakeholder": "Tech Industry Council",
        "region": "Urban",
        "comment": (
            "The Digital Privacy and Data Protection Bill is a welcome development for "
            "consumers and businesses alike. Clear guidelines on data ownership, consent "
            "frameworks, and cross-border data transfer will create a more predictable "
            "regulatory environment. We recommend aligning the bill with GDPR standards "
            "to facilitate international trade partnerships."
        ),
        "date": "2024-03-17",
    },
    {
        "id": 4,
        "stakeholder": "Rural Health Network",
        "region": "South",
        "comment": (
            "The Healthcare Infrastructure Bill fails to address the critical shortage of "
            "medical personnel in rural areas. While urban hospitals receive significant "
            "funding, villages with populations under 5,000 remain without basic primary "
            "care facilities. This is unacceptable. The bill must allocate at least 40 "
            "percent of the healthcare budget to underserved rural communities."
        ),
        "date": "2024-03-18",
    },
    {
        "id": 5,
        "stakeholder": "Women Empowerment Forum",
        "region": "East",
        "comment": (
            "The Gender Equality in Workplace Bill is a positive step, but the proposed "
            "penalties for pay discrimination are too low to act as effective deterrents. "
            "We recommend tripling the fine amounts and introducing mandatory gender pay "
            "gap reporting for companies with more than 50 employees. These changes would "
            "meaningfully advance workplace equality."
        ),
        "date": "2024-03-19",
    },
    {
        "id": 6,
        "stakeholder": "Infrastructure Developers Association",
        "region": "West",
        "comment": (
            "The National Infrastructure Development Plan provides a solid framework for "
            "modernizing roads, bridges, and public transport. We fully support the "
            "investment targets outlined in Section 4. Streamlining the environmental "
            "clearance process, as proposed in Section 7, will significantly reduce "
            "project delays without compromising ecological standards."
        ),
        "date": "2024-03-20",
    },
    {
        "id": 7,
        "stakeholder": "Education Reform Coalition",
        "region": "National",
        "comment": (
            "The National Education Policy Reform Bill must increase the public education "
            "budget from 3.5 percent to at least 6 percent of GDP, as recommended by "
            "UNESCO. Teacher salaries have stagnated for over a decade, leading to a "
            "talent drain from the profession. Without competitive compensation and "
            "improved working conditions, the quality of public education will continue "
            "to deteriorate."
        ),
        "date": "2024-03-21",
    },
    {
        "id": 8,
        "stakeholder": "Renewable Energy Association",
        "region": "National",
        "comment": (
            "The Renewable Energy Transition Act represents an ambitious and necessary "
            "commitment to achieving net-zero emissions by 2050. The 50 percent renewable "
            "energy target by 2035 is achievable with the right policy support. We "
            "particularly welcome the solar subsidy scheme for rural households, which "
            "will simultaneously address energy poverty and drive clean energy adoption."
        ),
        "date": "2024-03-22",
    },
    {
        "id": 9,
        "stakeholder": "Small Business Federation",
        "region": "Urban",
        "comment": (
            "The proposed Corporate Tax Reform Bill disproportionately burdens small and "
            "medium enterprises while providing excessive relief to large corporations. "
            "The flat tax rate increase of 3 percent will force many small businesses "
            "into closure during an already difficult economic period. We urge the finance "
            "committee to introduce a tiered tax structure that protects businesses with "
            "annual revenues below 5 million."
        ),
        "date": "2024-03-23",
    },
    {
        "id": 10,
        "stakeholder": "Defense Veterans Council",
        "region": "National",
        "comment": (
            "The Veterans Benefits Enhancement Act is a fair and reasonable acknowledgment "
            "of the sacrifices made by our armed forces. The proposed pension increases "
            "and expanded healthcare coverage for veterans and their families are justified "
            "and necessary. We fully support the bill and urge its swift passage through "
            "parliament without further delays."
        ),
        "date": "2024-03-24",
    },
]

csv_path = os.path.join(OUTPUT_DIR, "stakeholder_feedback.csv")
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "stakeholder", "region", "comment", "date"])
    writer.writeheader()
    writer.writerows(CSV_ROWS)
print(f"[+] Created: {csv_path}")


# ── 2. TXT ─────────────────────────────────────────────────────────────────────
TXT_CONTENT = """PUBLIC CONSULTATION RESPONSE — NATIONAL LEGISLATIVE REVIEW 2024
Submitted by: Coalition of Civil Society Organizations
Date: March 25, 2024

SECTION 1: ENVIRONMENTAL POLICY

The proposed amendments to the Environmental Conservation Act represent a significant
step forward in aligning national policy with international climate commitments. We
commend the government for introducing binding emission reduction targets. However,
we express serious concern over the exemptions granted to heavy industries during the
transitional period. These exemptions undermine the spirit of the legislation and must
be reduced from ten years to a maximum of three years.

The introduction of a carbon pricing mechanism is strongly supported by our coalition.
Economic instruments that reflect the true cost of environmental damage are essential
for driving behavioral change at scale. We recommend that revenue generated from
carbon taxes be ring-fenced exclusively for renewable energy development and climate
adaptation programs in vulnerable communities.

SECTION 2: HEALTHCARE LEGISLATION

The Universal Healthcare Coverage Bill is among the most important pieces of
legislation proposed this decade. Access to affordable healthcare is a fundamental
right, not a privilege. The proposed expansion of public health insurance to cover
all citizens below the poverty line is a morally imperative step.

We are disappointed, however, that mental health services remain inadequately funded
under the current bill. Mental health conditions affect one in four individuals, yet
mental health receives less than two percent of the healthcare budget. We strongly
urge the government to allocate a minimum of fifteen percent of the healthcare
expansion budget specifically to mental health infrastructure, personnel training,
and community outreach programs.

SECTION 3: EDUCATION AND YOUTH DEVELOPMENT

The Education Modernization Bill correctly identifies digital literacy as a national
priority. Equipping students with technology skills is essential for economic
competitiveness. We support the mandatory coding curriculum for secondary schools
and the expansion of vocational training centers.

However, we are concerned that the focus on technology overshadows foundational
literacy and numeracy. Rural schools continue to report that a significant proportion
of students reach secondary level without adequate reading comprehension skills.
The government must ensure that technology initiatives supplement, rather than
replace, core academic skill development programs.

SECTION 4: ECONOMIC POLICY AND EMPLOYMENT

The Labor Rights Amendment Bill addresses long-standing gaps in worker protections.
The extension of paid parental leave, the right to flexible working arrangements,
and stronger protections against wrongful dismissal are all welcome provisions.

We call on the government to additionally implement a living wage policy that ensures
no full-time worker earns below the poverty line. The current minimum wage has not
kept pace with inflation and fails to reflect the actual cost of living in urban areas.
A transparent, evidence-based mechanism for annual minimum wage review is urgently needed.

CONCLUSION

Our coalition urges all members of parliament to engage seriously with public
feedback during this consultation process. Legislation that reflects the genuine
needs and concerns of citizens will be more effective, more durable, and more
legitimate. We remain committed to constructive dialogue and look forward to
continued engagement with the legislative process.
"""

txt_path = os.path.join(OUTPUT_DIR, "public_consultation.txt")
with open(txt_path, "w", encoding="utf-8") as f:
    f.write(TXT_CONTENT)
print(f"[+] Created: {txt_path}")


# ── 3. PDF ─────────────────────────────────────────────────────────────────────
class PolicyPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(50, 50, 120)
        self.cell(0, 10, "STAKEHOLDER POLICY FEEDBACK REPORT - 2024", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(50, 50, 120)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(30, 30, 100)
        self.set_fill_color(235, 235, 255)
        self.cell(0, 8, title, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6, text)
        self.ln(4)


PDF_SECTIONS = [
    (
        "PAGE 1: CLIMATE AND ENVIRONMENT POLICY FEEDBACK",
        [
            (
                "1.1 Carbon Emission Reduction Targets",
                "The Climate Action Framework Bill proposes a 45 percent reduction in national "
                "carbon emissions by 2035. Environmental advocacy groups broadly support this "
                "target, citing scientific consensus that more aggressive action is required to "
                "limit global temperature rise to 1.5 degrees Celsius. Industry stakeholders "
                "express concern about implementation timelines, arguing that a phased approach "
                "with interim targets every two years would be more realistic for heavy "
                "manufacturing sectors that require capital-intensive upgrades."
            ),
            (
                "1.2 Biodiversity Protection Measures",
                "The proposed expansion of protected natural areas from 12 percent to 25 percent "
                "of national territory has received strong support from conservation organizations. "
                "Critics from the mining and agricultural sectors warn that reclassifying land "
                "as protected areas without adequate compensation mechanisms will create legal "
                "disputes and economic hardship for affected communities. A balanced compensation "
                "framework, developed in consultation with impacted groups, is recommended."
            ),
            (
                "1.3 Water Resource Management",
                "Stakeholders consistently identify water security as a critical concern linked "
                "to climate change. The National Water Policy Amendment must address groundwater "
                "depletion, river pollution from agricultural runoff, and the equitable "
                "distribution of water resources between industrial, agricultural, and domestic "
                "users. Community water user associations should be formally recognized in "
                "the legislation as legitimate stakeholders in water governance decisions."
            ),
        ]
    ),
    (
        "PAGE 2: SOCIAL POLICY AND WELFARE FEEDBACK",
        [
            (
                "2.1 Universal Basic Income Pilot Program",
                "The proposed Universal Basic Income pilot in five economically distressed "
                "districts has generated significant public debate. Proponents argue that "
                "a guaranteed income floor will reduce poverty, stimulate local economies, "
                "and provide a safety net during economic transitions caused by automation. "
                "Fiscal conservatives raise concerns about long-term affordability and "
                "potential disincentives to formal employment. A rigorously evaluated "
                "pilot with clear success metrics is essential before any national rollout."
            ),
            (
                "2.2 Housing Affordability Crisis",
                "The Housing Accessibility Bill must address the root causes of the housing "
                "crisis, including speculative real estate investment, inadequate social housing "
                "stock, and exclusionary zoning policies. Tenant organizations report that "
                "average rent increases of 18 percent over the past two years have forced "
                "low-income families out of urban centers. Introducing rent stabilization "
                "measures, expanding public housing construction, and regulating short-term "
                "rental platforms are all necessary components of a comprehensive housing policy."
            ),
            (
                "2.3 Child Welfare and Early Childhood Development",
                "Investment in early childhood development yields returns of up to 13 dollars "
                "for every dollar invested, according to longitudinal research. The Early "
                "Childhood Education Expansion Bill, which proposes universal access to "
                "subsidized childcare for children aged 0 to 5, is strongly supported by "
                "child welfare organizations, pediatricians, and working parents alike. "
                "Adequate funding for educator training and facility standards must accompany "
                "the expansion to ensure quality outcomes."
            ),
        ]
    ),
    (
        "PAGE 3: ECONOMIC GOVERNANCE AND INFRASTRUCTURE FEEDBACK",
        [
            (
                "3.1 Public Procurement Reform",
                "The Public Procurement Transparency Act addresses chronic inefficiencies and "
                "corruption risks in government contracting. Mandatory open tendering for all "
                "contracts above a defined threshold, combined with real-time publication of "
                "contract awards and performance data, will significantly improve accountability. "
                "Small and medium enterprise associations welcome provisions that reserve a "
                "percentage of government contracts for local businesses, promoting economic "
                "inclusion and reducing dependence on large multinational contractors."
            ),
            (
                "3.2 Digital Infrastructure Investment",
                "High-speed internet connectivity has become essential infrastructure for "
                "economic participation, education, and public service delivery. The Digital "
                "Connectivity Bill's target of achieving 90 percent broadband coverage by 2028 "
                "is ambitious but achievable with dedicated spectrum allocation and public-private "
                "partnerships. Rural and remote communities must be prioritized, as digital "
                "exclusion compounds existing economic disadvantage in these areas."
            ),
            (
                "3.3 Financial Inclusion and Banking Access",
                "An estimated 15 percent of the adult population remains unbanked, limiting "
                "their access to credit, savings, and formal employment. The Financial Inclusion "
                "Act's provisions for mobile banking licenses and community-level microfinance "
                "institutions are progressive steps toward universal financial access. "
                "Regulatory frameworks must balance innovation with consumer protection to "
                "prevent predatory lending practices that disproportionately harm vulnerable "
                "populations seeking credit for the first time."
            ),
        ]
    ),
]

pdf = PolicyPDF()
pdf.set_auto_page_break(auto=True, margin=15)

for page_title, sections in PDF_SECTIONS:
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(20, 20, 80)
    pdf.cell(0, 10, page_title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for section_title, section_body in sections:
        pdf.section_title(section_title)
        pdf.body_text(section_body)

pdf_path = os.path.join(OUTPUT_DIR, "policy_report.pdf")
pdf.output(pdf_path)
print(f"[+] Created: {pdf_path}")

print("\n[OK] All test documents created in:", OUTPUT_DIR)
print("\nCSV column to use in the app: 'comment'")
