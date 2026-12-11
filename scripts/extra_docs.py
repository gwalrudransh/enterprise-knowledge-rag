"""Additional synthetic documents. Each section carries one question/fact pair so the
generated golden set has exact ground truth. (file, kb, tags, title, [(heading, text, question, fact)])"""
EXTRA = [
 ("hr_onboarding.docx", "hr", ["all_employees"], "Onboarding Guide", [
  ("Probation", "New employees serve a probation period of 6 months, during which notice is 2 weeks.", "How long is the probation period for new employees?", "6 months"),
  ("Mentorship", "Every new hire is assigned a mentor for their first 12 weeks.", "How long does a new hire's mentor assignment last?", "12 weeks"),
  ("Training", "Mandatory compliance training must be completed within 30 days of the start date.", "Within how many days must compliance training be completed?", "30 days")]),
 ("hr_performance_reviews.html", "hr", ["all_employees"], "Performance Review Process", [
  ("Cycle", "Performance reviews take place twice a year, in June and December.", "In which months do performance reviews happen?", "June and December"),
  ("Ratings", "Ratings use a 5 point scale, where 3 means meets expectations.", "What rating means meets expectations?", "3 means meets expectations"),
  ("Appeals", "Employees may appeal a rating within 14 days by contacting HR.", "How long do employees have to appeal a rating?", "14 days")]),
 ("it_vpn_sop.pdf", "it", ["all_employees"], "VPN Access SOP", [
  ("Access", "VPN access requires a company laptop and a hardware token issued by IT.", "What is required for VPN access?", "hardware token"),
  ("Sessions", "VPN sessions expire after 12 hours of inactivity and must be re-authenticated.", "When do VPN sessions expire?", "12 hours"),
  ("Support", "VPN outages are handled by the network team with a response target of 30 minutes.", "What is the response target for VPN outages?", "30 minutes")]),
 ("it_backup_policy.docx", "it", ["all_employees"], "Backup and Recovery Policy", [
  ("Frequency", "Production databases are backed up every 6 hours and retained for 35 days.", "How long are production database backups retained?", "35 days"),
  ("Recovery", "The recovery time objective for critical systems is 4 hours.", "What is the recovery time objective for critical systems?", "4 hours"),
  ("Testing", "Restore tests are performed quarterly by the infrastructure team.", "How often are restore tests performed?", "quarterly")]),
 ("legal_nda_template.pdf", "legal", ["legal", "executives"], "Mutual NDA Template", [
  ("Duration", "Confidentiality obligations under this NDA last for 5 years after disclosure.", "How long do NDA confidentiality obligations last?", "5 years"),
  ("Jurisdiction", "This NDA is governed by the laws of the State of Delaware.", "Which state's laws govern the NDA?", "Delaware"),
  ("Remedies", "The disclosing party may seek injunctive relief without posting a bond.", "What relief may the disclosing party seek under the NDA?", "injunctive relief")]),
 ("legal_employment_contract.docx", "legal", ["legal", "executives"], "Standard Employment Contract", [
  ("Notice", "Either party may terminate employment with 60 days written notice.", "How much notice is needed to terminate the standard employment contract?", "60 days"),
  ("Non-compete", "The non-compete clause applies for 12 months within a 50 kilometre radius.", "How long does the non-compete clause apply?", "12 months"),
  ("IP", "All work product created during employment is assigned to the company.", "Who owns work product created during employment?", "assigned to the company")]),
 ("finance_procurement_policy.html", "finance", ["all_employees"], "Procurement Policy", [
  ("Quotes", "Purchases above 10000 USD require three competitive quotes.", "How many quotes are needed for purchases above 10000 USD?", "three competitive quotes"),
  ("Approval", "Purchases above 50000 USD require approval from the CFO.", "Who approves purchases above 50000 USD?", "CFO"),
  ("Vendors", "New vendors must pass a security review before the first purchase order.", "What must new vendors pass before the first purchase order?", "security review")]),
 ("finance_close_calendar.pdf", "finance", ["finance", "executives"], "Quarterly Close Calendar", [
  ("Deadline", "The books for each quarter close on business day 8 after quarter end.", "On which business day do the books close each quarter?", "business day 8"),
  ("Accruals", "Accrual entries must be submitted by business day 3.", "By which business day must accrual entries be submitted?", "business day 3"),
  ("Review", "The controller reviews all journal entries above 25000 USD.", "Who reviews journal entries above 25000 USD?", "controller")]),
]
