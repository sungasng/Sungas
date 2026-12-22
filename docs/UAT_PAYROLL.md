# Sungas Payroll UAT

Version 1.0 · 22 December 2026 · ERPNext HR & Payroll (Sungas app to 0087c)

**Set-up for the test month**
- Use the **test site** with a copy of live staff data, or on live a payroll for a test department with 3–5 volunteers.
- Prepare these test staff and changes:
  - one joiner mid-month;
  - one leaver mid-month;
  - one pay rise;
  - one one-off allowance and one deduction (Additional Salary);
  - one staff member in another state (PAYE state);
  - one with rent relief;
  - one with a duplicate bank account (to test the duplicate check).
- Approval route: **HR → Internal Control → COO → Finance pays**.

| Code | Role |
|---|---|
| HR | HR User / HR Manager |
| IC | Internal Control |
| COO | COO |
| HOF | Head of Finance |
| ACC | Accounts User / Accounts Manager |
| EMP | Employee |

## P1. Staff master data

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P1.1 | HR | Create the joiner: Employee, date of joining, state of residence, bank, BVN, TIN, pension RSA PIN + administrator, NHF, mobile number, user ID. | Saved. Bank account name vs staff name: a warning shows if they differ. | |
| P1.2 | HOF / Finance desk | Approve the bank, BVN, TIN, pension, NHF and rent relief details. | Approved; the change is recorded. | |
| P1.3 | HR | **Salary Structure Assignment** (Sungas Standard) for the joiner from the joining date. | Active from that date. | |
| P1.4 | HR | Pay rise: a new Salary Structure Assignment from the 1st. | The old one stays for history. | |
| P1.5 | HR | Leaver: status **Left** + relieving date. | Pay is pro-rated in the month; there is no pay next month. | |
| P1.6 | HR | **Additional Salary**: one allowance and one deduction. | Shown on that staff member's slip only. | |
| P1.7 | EMP | Log in and open Employee. | Sees only their own record (0086). | |

## P2. Building the payroll

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P2.1 | HR | HR > **Payroll Entry** > New: company, posting date, Monthly, start and end dates, payroll payable account. | Saved. | |
| P2.2 | HR | **Get Employees** → Save → **Create Salary Slips** (blue button, draft entry; patch 0091). Wait a minute, refresh. | One slip per active staff member; the joiner and leaver are pro-rated. | |
| P2.3 | HR | Put two staff on the same bank account (test). | **Duplicate-staff warning** to Finance: shared mobile / NIN / BVN / bank account (0080). | |
| P2.4 | HR | **Run Accuracy Check**. | Indicator Passed / Passed with warnings / Failed. PAYE is checked independently against the NTAA 2025 bands (gross pay, pension, rent relief). | |
| P2.5 | HR | Change a slip amount by hand (should not be done). | The accuracy check fails. The fix is to correct the source (Employee / assignment / Additional Salary) and recreate the slips. | |
| P2.6 | HR | Try to forward before the check has passed. | Refused. | |
| P2.7 | HR | Forward once it has passed. | IC is notified: bell, e-mail, WhatsApp. | |

## P3. Approvals

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P3.1 | IC | Read the accuracy comment; **Review → Download Review Sheet** (one row per slip, every earning and deduction, last month's net, change and flags; patch 0092); filter the Flags column; open at least 10 slips; check the joiner, leaver, pay rise and deductions. | Approve or reject with a comment. | |
| P3.2 | IC | Reject once with a reason. | Back to HR with the reason; HR is notified. | |
| P3.3 | COO | Approve. | The Payroll Entry is submitted; HOF is told to pay. | |
| P3.4 | Anyone | Try to edit after approval. | Not possible. Corrections go into next month as Additional Salary. | |

## P4. Paying and posting

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P4.1 | HR / ACC | **Submit Salary Slip** on the approved Payroll Entry. | The slips are submitted and the salary accrual journal is posted. | |
| P4.2 | HOF | Generate the **bank upload file** (Bank Upload menu; shows only after COO approval and only for Finance, patch 0091). HR trying it: not shown / refused. | XLSX; bank codes and account numbers keep their leading zeros; the total equals net pay. | |
| P4.3 | HOF | Upload to the bank; a second bank signatory authorises. | Paid at the bank. | |
| P4.4 | ACC | **Make Bank Entry** → Actions > **Release Payment**. | The payroll shows Paid; the bank GL is credited. | |
| P4.5 | TRS | Import the paying account's statement (e.g. Fidelity 5610049710). | **R7**: the salary debits are matched to the payroll bank Journal Entry by the day total. Any salary debit not covered → R7 case. | |
| P4.6 | TRS | Stanbic → Fidelity funding transfer for the payroll. | **R6**: both legs paired. | |
| P4.7 | TRS | Week end. | **R8**: the Fidelity statement balance = the Fidelity GL balance. | |

## P5. Payslips and statutory deductions

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P5.1 | HR | E-mail payslips from the Salary Slip list (Sungas Payslip format). | Each staff member receives their own slip only; the format is correct. | |
| P5.2 | EMP | Open the payslip. | Gross, PAYE, pension (employee 8 %), NHF and net agree with the slip. | |
| P5.3 | ACC | Prepare the remittances: PAYE per state, pension per administrator (within 7 working days), NHF, NSITF (1 % employer), HMO. | The totals agree with the payroll summary per state / administrator. | |
| P5.4 | ACC | Post the remittance payments. | The liabilities clear; R7 matches the bank debits to the Payment Entries. | |

## P6. Controls and audit trail

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| P6.1 | IC | Payroll Entry comment trail. | Shows who built, checked, approved and paid, with times. | |
| P6.2 | IC | Compare head count with HR records. | Joiners and leavers explain the difference from last month. | |
| P6.3 | HR | Next month: an arrears Additional Salary for a mistake found after approval. | Paid in the next payroll; this month's payroll is untouched. | |
| P6.4 | HOF | An approval waiting more than 24 h. | It appears in the 08:00 briefing of the approver and the heads. | |

**Sign-off**

| Area | Tester | Date | Result | Open defects |
|---|---|---|---|---|
| P1–P2 Master data and build | | | | |
| P3 Approvals | | | | |
| P4 Paying and reconciliation | | | | |
| P5–P6 Payslips, statutory deductions, audit | | | | |
| **Sign-off (HR Manager / IC / HOF / COO)** | | | | |
