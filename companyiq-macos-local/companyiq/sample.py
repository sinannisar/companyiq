"""Small, reproducible fictional handbook. No real company policies."""

from functools import lru_cache

import pymupdf

SAMPLE_NAME = "CompanyIQ_Sample_Employee_Handbook.pdf"

POLICIES = [
    ("Annual leave", "Time to recharge",
     "Employees receive 30 calendar days of annual leave per year.\n\n"
     "Submit annual leave requests through the HR portal at least 14 calendar days "
     "before the proposed start date. Your line manager reviews the request and "
     "confirms coverage before approval.\n\n"
     "Wait for written approval before making non-refundable travel arrangements. "
     "Contact the People team if you need help submitting a request."),
    ("Working hours", "A consistent working day",
     "Standard working hours are 9 AM to 6 PM, Monday to Friday, including a one-hour lunch break.\n\n"
     "Be available for scheduled meetings during working hours. Agree on any temporary "
     "schedule changes with your line manager in advance.\n\n"
     "This handbook does not specify a remote-work entitlement. Consult the People "
     "team for guidance rather than assuming a policy."),
    ("Sick leave", "Let your team know",
     "Notify your line manager and the People team by email before 9 AM on the "
     "first day of sickness, or as soon as reasonably possible in an emergency.\n\n"
     "State your expected absence duration without sharing unnecessary medical details. "
     "Provide a medical certificate when the absence exceeds two consecutive working days.\n\n"
     "Record the absence in the HR portal on your return. This sample does not define "
     "a paid sick-leave allowance."),
    ("Expense reimbursement", "Keep a clear record",
     "Obtain your manager's approval before incurring a business expense. Retain the "
     "itemized receipt and a short explanation of the business purpose.\n\n"
     "Submit the receipt and expense claim through the finance portal within "
     "30 calendar days of the expense date. Your manager reviews the claim, "
     "then Finance checks the supporting documents.\n\n"
     "Approved claims are reimbursed in the next monthly payment cycle. "
     "This sample does not specify per-diem rates or spending limits."),
    ("Employee onboarding", "Start with the essentials",
     "Before the first day, the People team sends a welcome email and collects the "
     "signed offer, identity verification documents, and emergency contact details.\n\n"
     "On the first day, IT provisions the laptop, company email, and required system "
     "access. The People team conducts an orientation and explains this handbook.\n\n"
     "During the first week, the line manager introduces the team, assigns an "
     "onboarding buddy, and agrees on initial goals. Complete information-security "
     "training within the first week."),
]


@lru_cache(maxsize=1)
def sample_pdf() -> bytes:
    with pymupdf.open() as document:
        for index, (title, subtitle, text) in enumerate(POLICIES, start=1):
            page = document.new_page(width=595, height=842)
            page.draw_rect(pymupdf.Rect(0, 0, 595, 14), color=None, fill=(0.12, 0.24, 0.53))
            page.insert_text((48, 62), "CompanyIQ  /  SAMPLE HANDBOOK", fontsize=11, color=(0.12, 0.24, 0.53))
            page.insert_text((48, 104), "FICTIONAL SAMPLE DATA - FOR DEMONSTRATION ONLY", fontsize=9, color=(0.60, 0.27, 0.12))
            page.insert_text((48, 180), title, fontsize=28, color=(0.07, 0.12, 0.22))
            page.insert_text((48, 211), subtitle, fontsize=12, color=(0.35, 0.40, 0.49))
            page.draw_line((48, 238), (547, 238), color=(0.83, 0.87, 0.93))
            page.insert_textbox(
                pymupdf.Rect(48, 268, 535, 680), text, fontsize=12,
                lineheight=1.6, color=(0.15, 0.20, 0.29),
            )
            page.insert_text((48, 752), "Not legal advice. Not a real company's employee policy.", fontsize=9, color=(0.4, 0.45, 0.52))
            page.insert_text((48, 788), f"CompanyIQ  |  Fictional employee handbook  |  Page {index} of {len(POLICIES)}", fontsize=9)
        document.set_metadata({
            "title": "CompanyIQ - Fictional Sample Employee Handbook",
            "author": "CompanyIQ Demo",
            "subject": "Fictional sample data for RAG demonstrations",
        })
        return document.tobytes(garbage=4, deflate=True)
