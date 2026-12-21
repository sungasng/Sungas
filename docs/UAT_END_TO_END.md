# Sungas End-to-End UAT — Purchase to Reconciliation

Version 1.0 · 22 December 2026 · ERPNext (Sungas app to 0087c), POS Awesome (to posa-0056), LMD Desk (desk.sungas.org)

**How to use this script**
- Run on the **test site first**, then repeat the starred (★) steps on live with real but small values.
- One **UAT day** = one plant (suggested: **Ikeja - SCL**) with one cashier, one Plant Manager, and Finance / Operations / Sales approvers logged in at the same time.
- For each step record **Pass / Fail**, the document number and, for a fail, a screenshot. A step passes only if **every** expected result is seen.
- Use test items and amounts that are easy to trace (for example ₦1,234 and 12.5 kg).
- Prerequisites: every tester has their own login and the correct role, their mobile number is on their Employee record (for WhatsApp), and Collection Accounts / Payment Channels for the test plant are set up.

## What the reconciliation checks are called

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


| Code | Role used in the steps |
|---|---|
| CSH | Cashier (LPG POS User) |
| PM | Plant Manager (LPG Plant Manager) |
| HOO | Head of Operations |
| HOF | Head of Finance |
| COO | COO |
| CPL | Central Procurement Lead (Purchase Manager) |
| TRS | Treasury and Plant Cash Control (account officers, Treasury) |
| IC | Internal Control |
| HOS | Head of Sales / sales officer |
| DSK | LMD Desk staff (PTL / CSE) |
| RDR | LMD rider |

---

## A. Purchase and stock receipt

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| A1 | PM | Raise a **Material Request** for LPG to the plant. | Saved; visible only to the plant and Procurement. | |
| A2 | CPL | Make a **Purchase Order** from it: 30,000 kg (above the 25,000 kg tier-2 trigger). | PO goes to **HOO + HOF** approval. Both get a bell, an e-mail and a **WhatsApp** message with a one-tap **Open to approve** button. | |
| A3 | HOO | Approve **from the WhatsApp link without logging in**. | The /approve page shows the PO; Approve works once; the link then shows "already used". | |
| A4 | HOF | Approve from ERPNext. | PO status Approved; approval stamps (HOO / HOF) filled. | |
| A5 | CPL | Repeat with a PO above ₦100m or above 100,000 kg. | COO is added to the ladder. | |
| A6 ★ | PM | Truck arrives: **Purchase Receipt** into Goods in Transit, then submit the move to the plant. | Stock appears in the plant warehouse; the GIT line clears. | |
| A7 | PM | Receive a short quantity (outside the transit variance %). | A **Transit Loss Variance Case** opens and routes to the approvers. | |
| A8 | — | Leave a GIT receipt unsubmitted for more than 72 h (test site: change the time). | HOO gets a GIT ageing review task. | |
| A9 | Accounts | **Purchase Invoice**, then a **Payment Entry** from the bank account. | The supplier ledger clears. The payment posting check (R7) will match it to the bank debit (step K5). | |

## B. Intra-company transfer

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| B1 | PM (from) | Single-step **Stock Entry (Material Transfer)** Ikeja → Oworo, 500 kg. | Stock moves at once; both plants' stock balances update. | |
| B2 | PM (from) | **Two-step (GIT)** transfer: send 1,000 kg. | Stock sits in Goods in Transit until received. | |
| B3 | PM (to) | Receive 990 kg. | The 10 kg difference opens an **Inter-Outlet Variance Case** (if above threshold); both PMs see only their own plant's cases. | |
| B4 | CSH | Try to sell more than the stock available now. | The till refuses: "not enough stock". There is no overselling across POS, Sales Order and LMD. | |

## C. Product pricing

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| C1 | HOS | Raise a **Price Change Request** for the test plant (new ₦/kg). | Routed for approval; approvers get WhatsApp with one-tap approval. | |
| C2 | Approver | Approve from WhatsApp. | Price active from the effective time. | |
| C3 | CSH | Ring a sale after the effective time. | The till uses the new tier price; the receipt shows the price and VAT correctly (0 % VAT template on LPG where set). | |
| C4 | HOS | **Bulk Price Upload** with one price 20 % off the current price. | The line is flagged above the threshold; it needs approval before applying. | |
| C5 | CSH | Try to sell an item with no price. | Blocked (zero-price rule). | |

## D. Plant opening (start of day)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| D1 ★ | PM | **Plant Reading – Opening**: every tank (gauge %, density, temperature or load cell) and every dispenser totaliser. | Saved with kg per tank; the reading is confirmed by a second person if required. | |
| D2 ★ | CSH | Log in to POS Awesome, **open the shift** with the opening cash voucher (float). | Shift open on the right POS Profile; the cashier sees only her plant. | |
| D3 | — | No opening reading by the cut-off (test site). | The plant appears in the daily missing-readings summary. | |

## E. Sales via POS Awesome

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| E1 ★ | CSH | Cash sale 12.5 kg. | Receipt printed (FIRS-compliant); stock reduces. | |
| E2 ★ | CSH | **Card** sale on the plant terminal. | Saved with the card mode of payment for the till. | |
| E3 ★ | CSH | **Transfer** sale: choose the transfer payment. | The **Transfer reference** pop-up opens: enter the last 6 digits of the Session ID (or the payer name). The chip shows "Transfer ref: 123456". | |
| E4 | CSH | Transfer sale: press Skip. | The sale saves; R3 will try to match by amount and payer later (step K3). | |
| E5 | CSH | Split payment (cash + transfer). | Both modes are saved; the totals agree. | |
| E6 | CSH | Ask to cancel a receipt. | A **Cancellation Request** goes to Finance; the cashier cannot cancel alone. | |

## F. Sales via Sales Order (bulk / account customers)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| F1 | HOS | Request a customer group change for a test customer (Customer Group Change Request). | Routed to Head of Sales / Deputy; the decision is notified. | |
| F2 | Sales | **Sales Order** 2,000 kg at the customer's price. | Price from the tier / customer group; stock available now is checked. | |
| F3 | PM | **Delivery Note** from the Sales Order. | Stock leaves the plant; the over-delivery is blocked. | |
| F4 | Accounts | **Sales Invoice**, then the customer pays by transfer; **Payment Entry**. | The receivable clears; the bank credit is matched in reconciliation. | |
| F5 | HOS | Check the Commercial Accounts Performance kg target. | The customer's kg shows against the monthly target (pro-rata On Track / Behind). | |

## G. Sales via LMD (home delivery)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| G1 ★ | Customer | Order on WhatsApp (Ikeja). | One delivery quote for the full refill loop (pickup empty + return full), the correct vehicle (bike / tricycle) and the v2 rate card. | |
| G2 ★ | Customer | Pay by the link (Squad / ALAT). | The order is Paid; the Desk shows it. | |
| G3 ★ | DSK | Auto / manual assignment to an on-shift rider. | The order drawer shows the assigned rider; Change Rider lists the others. | |
| G4 ★ | RDR | QA/QC hand-over at the plant, then Depart. | The customer gets **one** "on the way" WhatsApp card: rider photo, name, phone, ETA, delivery code, **Track order** button. | |
| G5 ★ | RDR | Deliver; enter the customer's delivery code. | The order is Delivered; the customer gets the **receipt** with a **View receipt** button. | |
| G6 ★ | DSK | Open the order → **WhatsApp messages to customer**. | Each message shows Delivered / Read (or the failure reason). | |
| G7 ★ | Finance | ERPNext: the LMD order appears as a sale on the LMD POS Profile (e.g. "LMD - Ikeja"). | The amount and items agree with the LMD receipt; stock reduces at the plant. | |

## H. Plant closing (end of day)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| H1 ★ | CSH | Count the cash; **close the shift** in POS Awesome. | Expected vs counted cash is shown. Within tolerance it closes; outside it the close is blocked (warn / block / critical bands). | |
| H2 | CSH | Close with a ₦5,000 shortage (test site). | A **Variance Case** opens → Cashier → PM → HOO → HOF (as configured); the variance journal is posted to the right account. | |
| H3 ★ | CSH → PM | **Cash handover** to the PM (Bank Deposit Handover). | The PM confirms receipt. | |
| H4 ★ | PM | Bank the cash; record a **Sungas Bank Deposit** with the teller number or deposit-agent reference; attach the slip. | Saved; the slip can be rejected by Finance with a resubmit deadline. | |
| H5 ★ | PM | **Plant Reading – Closing** (tanks + dispensers). | The **Daily Stock Check** compares opening + received − sold with closing; within tolerance = OK, else a stock check case. | |
| H6 ★ | PM | Next morning: My Plant → **Close My Day** for yesterday; tick the confirmation. | Saved with the case snapshot. A second close for the same day is refused. If the PM holds an overdue case, a note is required. | |
| H7 | PM | Do not do Close My Day for yesterday (test site) until after 11:00, then until after 15:00. | 11:00: reminder to the PM. 15:00: the Treasury desk and the Head of Finance get the list of plants whose Plant Manager has not closed yesterday. | |

## I. Statements in (Treasury)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| I1 ★ | TRS | By 10:00: **Statement Import** for Stanbic 0019677175 (XLSX). | Imported: N new lines; the period is filled. | |
| I2 ★ | TRS | Import the same file again. | 0 new lines, all duplicates. | |
| I3 | TRS | Import the Stanbic file against the GTBank account by mistake. | Refused: "This file is the statement for account 0019677175…". | |
| I4 ★ | TRS | Import GTBank 0001830144 and Fidelity 5610049710. | Fidelity dates read correctly (11/27/2026 = 27 Nov); REV/BT reversals are not matched as sales. | |
| I5 | TRS | Set up the **Bank Statements** e-mail account; ask one bank to e-mail a statement. | Within 15 minutes a Statement Import is created and imported by itself. | |
| I6 | TRS | Open **Codes Not in Register**; assign a plant to one code. | The code goes into the register; its bank lines get the plant. | |

## J. Sales-to-bank reconciliation (card sales, card payout, transfer and cash deposit checks)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| J1 ★ | TRS | Reconciliation Cases → **Run matching now** (or wait for the nightly run). | Run summary: opened / cleared counts. | |
| J2 ★ | TRS | **Card sales check (R1)**: card sales per till vs the provider report. | Equal = no case. Differ = case to the account officer (2 working days). | |
| J3 ★ | TRS | **Card payout check (R2)**: provider payout vs sales − refunds − agreed charge. | A short payout or a wrong charge opens a case. | |
| J4 ★ | TRS | **Transfer check (R3)**: the E3 transfer is matched by its Session ID digits. | The bank line is Matched to the POS Invoice. A transfer with no credit after 1 working day → case to the **PM**. | |
| J5 ★ | TRS | **Cash deposit check (R4)**: the H4 deposit is matched by teller / agent reference. | Matched; a missing credit after 1 working day → case to the PM, escalating to HOF + IC. | |
| J6 | PM | Take a case → Investigating → write the explanation → put up for approval. | Status Awaiting approval; approvers are notified. | |
| J7 | Same PM / TRS | Try to approve your own case. | Refused (no self-approval). | |
| J8 | Second TRS / HOF | Approve. | Cleared (or Written off) with who / when. | |
| J9 | PM | Open Reconciliation Cases and Reconciliation Daily. | Only her own plants are visible. | |

## K. Own-account reconciliation (statement gap, own-transfer, payment posting, bank balance and unknown account checks; patch 0087c)

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| K1 | TRS | Import Stanbic for 14–15 Dec and 17 Dec (skip the 16th). | **Statement gap check: gap or balance jump** case for 17 Dec. Import the 16th → the case clears by itself. | |
| K2 ★ | TRS | Stanbic → Fidelity internal transfer (e.g. ₦2.7m on 16 Dec), both statements imported. | Both legs are marked Matched to each other. | |
| K3 | TRS | Import only Stanbic (not Fidelity) for a day with an internal transfer out. | After 1 working day: **Own-transfer check: transfer not received**. | |
| K4 | TRS | A plant (tier B) with transfer sales but no sweep the next working day. | **Own-transfer check: plant sweep missing** for that plant. | |
| K5 ★ | Accounts | A bank debit (e.g. haulage payment) with **no** Payment Entry / Journal Entry on the bank GL. | After 2 working days: **Payment posting check: payment out not in ERPNext**. Post the Payment Entry → the case clears on the next run. | |
| K6 ★ | Payroll | Fidelity salary debits vs the payroll bank Journal Entry. | Matched by the day total (one JE for many salary lines). | |
| K7 ★ | TRS | Week end: the statement closing balance vs the ERPNext bank GL balance. | Equal = no case. Different = **Bank balance check: bank and ledger differ** for that account and week. | |
| K8 | TRS | An internal transfer narration with an account number not in the register. | **Unknown account check: own account not in register**. | |
| K9 | TRS | Set a legacy account to "C Monthly", then import a line on it. | The account moves to **A Daily** and TRS + HOF are told. | |

## L. Finance oversight

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| L1 ★ | HOF | **Reconciliation Daily**. | Per plant: day closed by PM, open / overdue, R1–R4, own-account R5–R9, unmatched credits; the top line lists late statements by tier. | |
| L2 ★ | HOF | **Day Close Scorecard** (Finance page). | The on-time rate per plant for the month. | |
| L3 | HOF | Monday 08:00 pack e-mail (test site: run `sungas.recon_pack.send_pack`). | Sections 1–7, including plant days not closed and statements not imported. | |
| L4 | HOF / IC | A case past its due date. | An escalation bell / e-mail / WhatsApp once to the escalation roles. | |
| L5 | HOF | Finance page **Sungas · Bank Balance** chart. | Shows the Naira bank balances. | |
| L6 | IC | Try to edit a case or a day close. | Read-only for IC; day closes cannot be changed by anyone. | |

## M. Access and notifications

| # | Who | Step | Expected result | P/F |
|---|---|---|---|---|
| M1 | Any non-HR staff | Open Employee. | Only their own record. | |
| M2 | PM | Pick an employee in a form's employee box. | Names listed; opening the record is refused. | |
| M3 | Approver with mobile on Employee | Any approval (leave, expense, PO, price, variance, cash). | WhatsApp arrives even if they have not messaged Sungas in 24 h (Direct Send); the button opens the document (one-tap approve for PO / price requests / bulk price uploads). | |
| M4 | System Manager | WhatsApp health check (`sungas.utils.whatsapp.health`). | Lists users missing a mobile number. | |

**Sign-off**

| Area | Tester | Date | Result | Open defects |
|---|---|---|---|---|
| A–C Purchase, transfer, pricing | | | | |
| D–H Plant day, POS, Sales Order, LMD | | | | |
| I–L Reconciliation and Finance | | | | |
| M Access and notifications | | | | |
| **Business sign-off (COO / HOF)** | | | | |
