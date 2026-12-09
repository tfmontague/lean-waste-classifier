"""Writes the invented process maps used for the demo and the evaluation.

Every step is invented. `label` is the answer key (one of the 8 Lean wastes or
Value-adding); `also_ok` lists a second label a Lean expert could defend.
The held-out maps were written before any prompt was tuned.
Run: python data/make_process_maps.py
"""
import json
from pathlib import Path

W, O, I, M, T, D, X, N, V = ("Waiting", "Overproduction", "Inventory", "Motion", "Transportation",
                             "Defects", "Extra-processing", "Non-utilized talent", "Value-adding")

MAPS = [
 {"id": "checkin", "name": "Patient check-in at an outpatient clinic", "heldout": False, "steps": [
  ("Patient waits in the lobby an average of 18 minutes until their number is called.", W),
  ("Front desk staff ask for name, date of birth, address and insurance, the same details the patient entered during online pre-registration.", X),
  ("Staff photocopy the insurance card even though a scan was uploaded at pre-registration.", X),
  ("Clipboards and pens are kept at the nurse station, so the receptionist walks to the back to get them for each patient.", M),
  ("Completed paper forms are carried in batches to the records room down the hall every hour.", T, I),
  ("A medical assistant re-types the paper medical history form into the electronic record.", X),
  ("About 1 in 8 check-ins has the wrong insurance plan selected, which causes a claim to be rejected later.", D),
  ("The clinic prints visit summaries for the whole day's schedule each morning, though most are never read.", O),
  ("A stack of unscanned referral letters builds up in a tray until Friday.", I),
  ("Experienced medical assistants spend 20 minutes a day stapling and sorting paperwork instead of caring for patients.", N),
  ("A medical assistant takes the patient's vital signs.", V),
  ("The patient waits in the exam room for the provider after vitals.", W),
  ("The provider examines the patient and agrees a treatment plan with them.", V)]},
 {"id": "invoice", "name": "Invoice approval", "heldout": False, "steps": [
  ("The accounts payable clerk prints each emailed invoice to put it in a paper folder.", X),
  ("Printed invoices wait in the approver's in-tray for an average of 6 days.", W, I),
  ("The clerk takes invoices to the department manager's office on another floor for signature.", T, M),
  ("One clerk keys the invoice into the accounting system, then a second clerk re-keys it into a spreadsheet tracker.", X),
  ("About 5% of invoices are paid twice because duplicates aren't caught.", D),
  ("Invoices under $100 need the same three signatures as invoices over $50,000.", X),
  ("The clerk searches several shared folders to find the matching purchase order.", M),
  ("Finance produces a 40-page weekly aging report that no one has opened in months.", O),
  ("Over 300 approved invoices sit unpaid until the monthly payment run.", I, W),
  ("A senior accountant with audit experience spends most of her week chasing signatures by email.", N),
  ("Payment is sent to the supplier for an approved, matched invoice.", V),
  ("An invoice with a pricing error is sent back to the supplier, who issues a corrected one.", D)]},
 {"id": "onboarding", "name": "New-hire onboarding", "heldout": False, "steps": [
  ("The new hire fills in the same personal details on four separate forms.", X),
  ("The laptop is ordered only after the start date, so the new hire waits 3 days without equipment.", W),
  ("IT staff drive each laptop from the warehouse building to headquarters.", T),
  ("HR keeps 200 printed welcome binders in stock, and most are recycled when policies change.", O, I),
  ("The new hire walks between three floors to get a badge, a parking pass and a photo taken.", M),
  ("System access is set up with the wrong role for about 1 in 5 hires and must be redone.", D),
  ("Hiring managers' request forms queue up in HR until a weekly batch review.", I, W),
  ("An engineer hired for cloud architecture spends the first two weeks doing data entry because no project is ready.", N),
  ("The manager walks the new hire through the team's goals and their first project.", V),
  ("The new hire completes role-specific training with a mentor.", V),
  ("Payroll asks for a bank details form that was already submitted to HR.", X),
  ("The new hire waits for a manager's signature before training modules unlock.", W)]},
 # ---- held-out: written before prompt tuning ----
 {"id": "repair", "name": "IT laptop repair request", "heldout": True, "steps": [
  ("The employee walks to the IT help desk on another floor to report a broken laptop because there is no online form.", M),
  ("The ticket sits in an unassigned queue for 2 days.", W),
  ("A technician re-enters the employee's details from the paper ticket into the tracking system.", X),
  ("Every broken laptop is shipped to a central depot in another city, even for simple repairs.", T),
  ("Spare parts for every laptop model are ordered in bulk and kept for years.", I, O),
  ("About 1 in 6 repaired laptops comes back within a week with the same fault.", D),
  ("A senior network engineer spends afternoons replacing keyboards.", N),
  ("The technician replaces the failed part and tests the laptop.", V),
  ("The help desk prints a daily ticket report for managers who read it on screen.", O, X),
  ("The employee waits without a loaner laptop until the repair is complete.", W)]},
 {"id": "catering", "name": "Catering order", "heldout": True, "steps": [
  ("An order taken by phone is written on paper, then typed into the system by another employee.", X),
  ("The kitchen makes 50 extra sandwiches for every order just in case.", O),
  ("Cooks walk to a storage room at the far end of the building for each ingredient.", M),
  ("Finished trays sit on the counter for 40 minutes until the delivery driver arrives.", W),
  ("Trays are moved from the kitchen to a staging room, then to the loading dock, then to the van.", T),
  ("Dry goods are bought in six-month quantities and some expire before use.", I),
  ("About 1 in 10 orders arrives missing an item.", D),
  ("A chef with pastry training is assigned to wash dishes during catering rushes.", N),
  ("A cook assembles and garnishes the trays to the customer's order.", V),
  ("The driver delivers the order and sets it up at the customer's event.", V)]},
]

out = []
for m in MAPS:
    steps = [{"n": i + 1, "text": s[0], "label": s[1], "also_ok": list(s[2:])} for i, s in enumerate(m["steps"])]
    out.append({**m, "steps": steps})
p = Path(__file__).parent / "process_maps.json"
p.write_text(json.dumps({"note": "Invented process maps. `label` is the answer key.", "maps": out}, indent=1))
print(len(out), "maps,", sum(len(m["steps"]) for m in out), "steps ->", p.name)
