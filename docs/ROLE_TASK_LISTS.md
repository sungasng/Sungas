# Sungas Daily, Weekly and Monthly Task Lists by Role

Version 1.1 · 22 December 2026 · matches ERPNext (Sungas app to 0087d), POS Awesome and LMD Desk.

**How to read this list**
- Times are Lagos time. Tasks in **bold** have a system deadline: if they are missed, the system alerts a manager or opens a reconciliation case.
- **[UM §x]** = section x of the Sungas User Manual (Sungas_User_Manual_v1.3.1.docx, also docs/USER_MANUAL.md on GitHub).
- **[RG §x]** = section x of the Reconciliation Guide (Sungas_Reconciliation_Guide_v1.2.docx).
- **[HR]** = the HR Manual. **[LMD]** = the LMD User Manual.
- Only roles that use the system are listed. A plant supervisor deputising for the Plant Manager follows the Plant Manager list, using the PM role given to them for that period by the System Manager.

### What the reconciliation checks are called

Since patch 0087f, screens and alerts show the plain name of each check (for example "Transfer check: bank credit with no sale"). The old short codes are kept here because older reports and emails use them.

| Old code | Plain name (on screen) | What it checks |
|---|---|---|
| R1 | **Card sales check** | Card sales on each till = the card provider's report |
| R2 | **Card payout check** | The money the provider paid us = card sales − refunds − the agreed charge |
| R3 | **Transfer check** | Every transfer sale has its bank credit (found by the Session ID digits or payer name), and every credit has a sale |
| R4 | **Cash deposit check** | Every cash deposit recorded by the plant reached the bank |
| R5 | **Statement gap check** | No days or lines are missing between imported statements |
| R6 | **Own-transfer check** | Money moved between our own accounts (including the nightly plant sweep) arrived |
| R7 | **Payment posting check** | Every payment out of the bank is recorded in ERPNext |
| R8 | **Bank balance check** | The bank statement balance = the ERPNext bank ledger balance (weekly) |
| R9 | **Unknown account check** | No own account is missing from the register |

**How often each bank account is checked:** main accounts **daily**, plant accounts swept every night **weekly**, old (legacy) accounts **monthly**. On screen these show as "A Daily", "B Weekly" and "C Monthly" [RG §3a].

---

## a. Cashier (LPG POS User) — collects payment for every sale

**Daily**
1. Log in to POS Awesome on your own till. Count the float and **open the shift** with the opening cash voucher [UM §2.1, §2.2, §4.1].
2. Check the prices on screen agree with the price board. Report any difference to the Plant Manager [UM §3.2].
3. Collect payment for every sale: cash, card on the plant terminal, or transfer [UM §2.3, §4.2].
4. **For every transfer, type the last 6 digits of the Session ID (or the payer's name) in the Transfer reference pop-up.** Without it the transfer check cannot match the money [RG §3].
5. Never cancel a receipt yourself: raise a cancellation request with the reason [UM §12.10].
6. End of shift: count the cash and **close the shift**. Explain any shortage or overage in the remarks [UM §4.3, §5.2].
7. Hand the cash to the Plant Manager (cash handover) and get it confirmed [UM §12.10].

**Weekly**
- Answer any variance case waiting for you (home page and WhatsApp) [UM §5.2].

**Monthly**
- Check your payslip and leave balance [HR].

## b. Plant Manager (LPG Plant Manager) — owns the plant's stock, cash and reconciliation

The Plant Manager is responsible for the **whole plant reconciliation**: stock, cash, card, transfers and deposits. The supervisor may do the stock and filling tasks below, but the Plant Manager signs off the day.

**Daily**
1. **Before the first sale:** confirm the day open Plant Reading for every tank and dispenser [UM §12.26].
2. Receive deliveries: post the Purchase Receipt and move the stock from Goods in Transit into the plant the same day. Check the kg against the waybill [UM §9.1, §9.3].
3. Receive transfers from other plants the same day. A shortfall opens a variance case [UM §9.2, §9.3, §12.9].
4. Manage the fillers' rota and the filling bays. Log dispenser, pump and tank faults and maintenance.
5. Confirm each cashier's cash handover [UM §12.10]. **Bank the cash and record the Sungas Bank Deposit with the teller or agent reference and the slip the same day** [UM §12.10; RG §3, cash deposit check].
6. **After the last sale:** enter the day close Plant Reading and read the Daily Stock Check result [UM §12.26].
7. **By 11:00 the next day, close yesterday:** My Plant → Close My Day. Tick the confirmation, and add a note if you have an overdue case [RG §5; UM §12.20].
   - If not done by 11:00 you get a reminder.
   - If still not done by **15:00**, the Treasury desk and the Head of Finance are told your plant has not been closed.
8. **Work your reconciliation cases within 1 working day** [RG §4]:
   - **transfer check** cases where a transfer sale has no bank credit;
   - **cash deposit check** cases where a deposit has not reached the bank.
9. Clear your Waiting for My Approval list (variance cases, cash handovers, stock checks) [UM §5.3, §12.12].

**Weekly**
- Open the Reconciliation Daily report for your plant: no overdue cases, and the day closed every day [RG §6].
- Review the week's stock check results; investigate repeated gaps [UM §12.26].
- If your plant runs home delivery: review late deliveries and failed customer messages [LMD].
- Raise Material Requests for the next week's stock [UM §9.1].

**Monthly**
- Physical stock count and stock reconciliation with Operations [UM §9.4].
- Review your Day Close Scorecard (your on-time rate) with the Head of Operations and Finance [RG §6; UM §12.21].
- Check the calibration dates of the scale and gauges, and the maintenance log.
- Send the rota, leave and appraisal inputs to HR [HR].

## c. Finance team

### Treasury and Plant Cash Control (account officers, Treasury)
**Daily**
1. **By 10:00, import yesterday's statements** for every account checked daily, plus the card provider reports. Where banks e-mail statements, check they have imported by themselves (Statement Imports list) [RG §2, §2a, §3a; UM §12.16, §12.23].
2. **11:00:** read the import alert and chase any missing files [RG §2].
3. Work the reconciliation cases assigned to you or to the desk [RG §3, §3a, §4]:
   - **card sales check:** 2 working days;
   - **card payout check:** 3 working days, or 5 if only the charge differs;
   - **transfer check** where a credit has no sale: 5 working days;
   - **statement gap**, **own-transfer**, **payment posting**, **bank balance** and **unknown account** checks: within 1–3 working days.
4. Approve other people's cases. You can never approve your own [RG §4].
5. Give a plant to each new code in the Codes Not in Register report [UM §12.17].
6. Accept or reject the Plant Managers' deposit slips [RG §3].

**Weekly**
- Import the statements for the plant accounts checked weekly [RG §3a].
- Explain or clear every **bank balance check** difference for the week [RG §3a].
- Check the provider refunds, and the charges against the agreed rates [RG §7].
- Monday: read the Monday pack e-mail and act on the overdue items under your name [RG §6; UM §12.18].

**Monthly**
- Import the statements for the old (legacy) accounts checked monthly. Reclassify accounts unused for 30 days. Propose closures; the Head of Finance approves after checking 90 days for credits [RG §7].
- Check every active account has its bank ledger and how-often-checked setting on its Collection Account [RG §7].

### Accounts (Accounts User / Accounts Manager)
**Daily**
- Post supplier and expense payments in ERPNext **before or on the day they leave the bank** [UM §12.25].
- **12:00:** clear the payment posting nudge list. Anything still missing on the date shown becomes a payment posting check case [UM §12.25; RG §2].
- Sales invoices and receipts for account customers; Purchase Invoices against receipts [UM §9.1].
- Decide receipt cancellation requests within 2 hours [UM §12.10].

**Weekly**
- Supplier statement reconciliations; ageing of receivables and payables.

**Monthly**
- Post the payroll and pay the remittances: PAYE per state, pension within 7 working days, NHF, NSITF, HMO [HR; UAT_PAYROLL P4–P5].
- VAT and WHT returns, depreciation, accruals and prepayments.
- Month-end close: every bank balance difference explained, and the bank and ledger agree [RG §3a].

### Head of Finance
**Daily**
- Approve the purchase orders, price changes and other approvals waiting for you, on WhatsApp or in ERPNext [UM §3.5, §12.12, §12.24].
- Act on escalations: overdue cases, plants whose Plant Manager has not closed yesterday by 15:00, and late statements [RG §2, §4].
- Authorise bank payments as signatory.

**Weekly**
- Read the Monday pack and the Day Close Scorecard [RG §6].

**Monthly**
- Payroll payment: bank upload file and second signatory [HR].
- Approve account closures; review the provider charge rates [RG §7].
- Sign off the management accounts.

### Internal Control
- **Daily:** watch the cash deposit, own-transfer and payment posting escalations [RG §3, §3a].
- **Weekly:** read the Monday pack (write-offs, refunds released and signed by the same person); spot-check 5 cleared cases [RG §6].
- **Monthly:** check the payroll before COO approval [HR]; surprise cash count at one plant; access review of who holds which role [UM §1, §12.19].

## d. Operations team

### Head of Operations
- **Daily:**
  - approve the purchase orders on your tier, variance cases and transit loss cases [UM §5.3, §12.12];
  - review deliveries in transit more than 72 h [UM §9.3];
  - follow up missing readings and stock checks [UM §12.10, §12.26].
- **Weekly:** stock losses by plant; the transfer plan between plants; home-delivery service (late deliveries, rider availability) [LMD].
- **Monthly:** stock counts; the Day Close Scorecard with the Plant Managers [RG §6]; supplier performance.

### Procurement (Central Procurement Lead)
- **Daily:** Material Requests → Purchase Orders; follow the PO approvals; supplier delivery schedule [UM §9.1, §12.12].
- **Weekly:** open POs, late deliveries, and stock in transit not yet received [UM §9.3].
- **Monthly:** supplier price and performance review.

### LMD Desk (delivery desk staff)
- **Daily:**
  - riders clocked in and on shift before opening;
  - paid orders assigned, and deliveries closed with the customer's code [LMD];
  - open the order panel for any complaint; the WhatsApp messages box shows delivered, read or failed. **Call the customer when a message failed** [LMD].
- **Weekly:** rider performance and delivery times; customer complaints.
- **Monthly:** delivery rate review with Finance. Changes go through the ERPNext Delivery Pricing Rule [UM §12.14].

## e. Sales team

### Head of Sales / Deputy
- **Daily:** decide customer group change requests; raise or approve Price Change Requests [UM §3.5]; follow up large account orders.
- **Weekly:** approve Weekly Engagement Plans; kg actual vs plan per sales officer.
- **Monthly:** Commercial Accounts Performance (kg targets, On Track / Behind); price review by plant [UM §3].

### Sales officers
- **Daily:** Sales Orders for account customers (price and stock available now are checked) [UM §9.6]; delivery follow-up; collections.
- **Weekly:** submit the Weekly Engagement Plan on time; update visits and outcomes.
- **Monthly:** account reviews; overdue receivables with Accounts.

## f. HR team
- **Daily:**
  - keep Employee records complete: **mobile number** (needed for WhatsApp alerts), user ID, bank, BVN, TIN, pension, NHF [HR; UM §12.24];
  - process leave and attendance [HR];
  - joiners: Employee record + Salary Structure Assignment; leavers: status Left + relieving date [HR].
- **Weekly:** chase missing mobile numbers; onboarding and exit checklists; probation reviews [HR].
- **Monthly:**
  - **payroll**: build → accuracy check → forward → Internal Control → COO → Finance pays → payslips e-mailed [HR; UM §12.13; UAT_PAYROLL];
  - Additional Salary for arrears and recoveries;
  - access review with Internal Control: only HR sees employee records [UM §12.19].
