# Sungas Bank & POS Reconciliation — Complete Guide

Version 1.2 · 22 December 2026 · patches 0082–0085b, 0087–0087c (Sungas ERPNext), posa-0054–0056 (POS Awesome).
Agreed in Reconciliation Plan v1.1 (BA response in Requirements Brief v0.13 §21; Head of Finance and COO concurred 20 December 2026).

ERPNext is the record for reconciliation. LMD Desk is not involved, except that LMD orders reach ERPNext as POS / Sales Invoices like any other sale.

## 0. What the reconciliation checks are called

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

## 1. Who does what

| Person / role | ERPNext role | What they do |
|---|---|---|
| Treasury desk: Omodolapo (Dolapo) Adebayo and the plant account officers | **Treasury and Plant Cash Control** | Import statements and provider reports every working day by 10:00. Work R1, R2 and R3-credit cases. Approve other people's cases. Keep the registers. Map unknown codes. |
| Account officer for a plant (Sungas Account Officer register) | Treasury and Plant Cash Control | Owns that plant's R1 / R2 / R3-credit cases. A covering officer takes them when the officer is away or not set up. |
| Plant Manager | LPG Plant Manager | Records cash deposits (Sungas Bank Deposit) with the teller or agent reference. Owns R3 "transfer with no bank credit" and R4 cash cases. **Closes the plant's day** (Plant Day Close). Sees **only their own plants**. |
| Cashier | LPG POS User | On a transfer sale, the till asks for the last 6 digits of the Session ID or the payer's name (pop-up). |
| Head of Finance | LPG Head of Finance | Receives escalations and the Monday pack. Approves account closures. Can approve cases. |
| Internal Control | Internal Control | Copied on cash-deposit escalations and the Monday pack. Read-only. |

Rules that always apply:
- **Tolerance is ₦0** for R1, R3 and R4. R2 compares charges with the agreed rate.
- **No self-approval.** The person who puts a case up for approval can never approve it.
- Matching is against **individual bank lines** (Sungas Bank Event), never ledger balances.
- Transfers match on **Session ID digits first**, then payer name. They never match on amount and date alone.

## 2. The daily timeline

| When (site time) | What happens | Who |
|---|---|---|
| During the day | Sales are rung on POS Awesome. Transfer sales get the Session ID digits / payer name. Cash is lodged and banked. | Cashier, Plant Manager |
| By 10:00 next working day | Import yesterday's bank statements (CSV / XLSX) and provider reports into **Statement Imports**. Re-importing the same file adds nothing. | Treasury desk |
| 11:00 working days | **Import alert:** any account or provider report not imported up to the last working day, or never imported, goes to the Treasury desk and the Head of Finance. | System |
| 11:00 daily | **Day close reminder** to each Plant Manager whose plant has no Plant Day Close for yesterday. | System |
| 12:00 working days | **Payment posting nudge:** Accounts get the bank payments not yet in ERPNext, each with the date it becomes an R7 case (patch 0087d) | System |
| 15:00 daily | **Day not closed:** if a Plant Manager still has not done Close My Day for yesterday by 15:00 today, the Treasury desk and the Head of Finance get the list of those plants. | System |
| Nightly | **Matching run** over the last 10 days (R1–R4). New exceptions open cases. Items that now match clear their case automatically. Overdue cases escalate. | System |
| Monday 08:00 | **Monday pack** e-mail to the Head of Finance, the Treasury desk and Internal Control. | System |

Treasury can also run the match at once from the **Reconciliation Cases** list (Run matching now), for example right after an import.

## 2a. Statement formats the importer reads (checked on real exports, Dec 2026)

Pick the **Collection Account** on the Statement Import, attach the file (CSV / XLSX / XLS) and save. If the file shows an account number (Stanbic, GTBank) and it is not the account picked, the import is refused.

| Bank | File | Columns | Notes |
|---|---|---|---|
| Stanbic (0019677175) | AccountStatement .xlsx | S/N, Posting Date, Value Date, Description, Debit, Credit, Balance | Card settlements per terminal (NIBSS-NIP-POS/terminal), Interswitch bulk settlements (merchant 2039ED001967717), plant sweeps. 286 lines for 14–20 Dec, balances agree line by line. |
| GTBank (0001830144, Squad) | Customer statement .xlsx | Trans Date, Reference, Value Date, Debit, Credit, Balance, Remarks | Squad auto-payouts (terminal or merchant code), customer transfers with Session ID and payer name (payer read on 95% of transfers). 17,140 lines for 1 Nov–19 Dec, balances agree. |
| Fidelity (5610049710) | Fidelity-Statement .xlsx | Transaction Date, Value Date, Posted Date, Channel, Details, Pay In, Pay Out, Balance | No account number in the file, so pick the account carefully. Dates are month-first (11/27/2026); the importer detects this per file. "REV/BT…" reversals of bulk payments are kept out of matching. |

The same file, or an overlapping period, can be imported again safely: lines already in the log are skipped.

## 3. The four matches

| Match | Compares | Case owner | Days to clear | Escalates to |
|---|---|---|---|---|
| **Card sales check (R1)** | Card sales per till (POS) vs the card provider's report for its terminals | Account officer | 2 | Head of Finance |
| **Card payout check (R2)** | Provider payout received vs sales − known refunds − agreed charges, on the expected settlement day | Account officer | 3 (charge differs: 5) | Head of Finance |
| **Transfer check (R3)** | Transfer sales per plant per day vs bank credits (virtual accounts, provider transfer lines, and transfers matched by Session ID / payer name) | No credit: **Plant Manager** (1 day). Credit with no sale: account officer (5 days) | 1 / 5 | Head of Finance |
| **Cash deposit check (R4)** | Each Sungas Bank Deposit vs a bank credit within 3 days with the teller / deposit-agent reference | **Plant Manager** on the deposit | 1 | Head of Finance + Internal Control |

Working days skip Saturday and Sunday. A match is not judged until one working day after the item's date, so normal next-day credits don't raise cases.

## 3a. Own-account checks: no loss hidden between our accounts (patch 0087c)

The nightly run also proves that money moving between our own accounts, or leaving them, is accounted for. All these cases go to the **Treasury desk**.

| Check | What it proves | Case | Days | Escalates to |
|---|---|---|---|---|
| **Statement gap check (R5)** | Each day opens at the balance the last imported day closed at (works even when lines are out of order) | Statement gap check: gap or balance jump | 1 | Head of Finance |
| **Own-transfer check (R6)** | Money out of one of our accounts arrives in another (same amount, within 3 days). Both legs are marked Matched. | Own-transfer check: transfer not received (after 1 working day) | 1 | Head of Finance + Internal Control |
| **Own-transfer check (R6): plant sweeps** | A plant whose account is swept nightly (tier B) and took transfers shows its sweep by the next working day | Own-transfer check: plant sweep missing | 1 | Head of Finance |
| **Payment posting check (R7)** | Every bank debit (not charges, reversals or own transfers) has a Payment Entry or Journal Entry on the account's bank GL: one to one, or by day total (e.g. one salary JE for many salary lines) | Payment posting check: payment out not in ERPNext (after 2 working days) | 2 | Head of Finance + Internal Control |
| **Bank balance check (R8)** | The statement closing balance on the last day of each week equals the ERPNext bank GL balance | Bank balance check: bank and ledger differ (one per account per week) | 3 | Head of Finance |
| **Unknown account check (R9)** | A 10-digit account number on an own-account transfer is in the Collection Account register | Unknown account check: own account not in register | 2 | Head of Finance |

R8 is the closing proof: a loss anywhere makes the bank and ledger disagree. R5–R7 show where the difference came from. R9 keeps every account in the proof. R7 and R8 need the account's **Bank account (GL)** to be linked.

### How often each account is checked (tiers)

| Tier | Accounts | Statement due | Note |
|---|---|---|---|
| **Checked daily** (A Daily) | Central / multi-plant / non-plant accounts (Stanbic 0019677175, GTBank 0001830144, Fidelity 5610049710 …) | Last working day | Default for non-plant accounts |
| **Checked weekly** (B Weekly) | Plant accounts swept nightly | 7 days | The sweep into the main account is checked every day (R6) |
| **Checked monthly** (C Monthly) | Legacy / retired accounts | 31 days | Moves to **A Daily** by itself, with an alert, if it shows any line in the last 31 days |

The tier is on each Collection Account (**How often checked**). Blank = set automatically from the account type. The 11:00 import alert and the Monday pack use each account's tier.

### Statements e-mailed by the bank (automatic import)

1. Ask each bank's relationship manager for a **daily statement e-mail (CSV or XLSX)** to one address, e.g. `statements@sungas.org`.
2. System Manager: set up an incoming **Email Account** named **Bank Statements** for that address (or set site config `recon_statement_inbox`).
3. For files without an account number (Fidelity), fill **Statement e-mail sender** (and optionally the subject text) on the Collection Account.
4. Every 15 minutes each new attachment is placed on its account, imported and matched. A file that cannot be placed is sent to the Treasury desk to import by hand.

## 4. Reconciliation cases

1. **Opened** by the nightly run. There is one case per item (rule + till/plant/deposit + date), so re-running never duplicates. The owner gets a bell, e-mail and WhatsApp alert. If no owner is set, the case goes to the Treasury desk.
2. **Take**: the owner (or anyone on the desk) marks it **Investigating** under their name.
3. **Put up for approval**: choose a resolution (Explained: timing, Bank or provider corrected it, Posting error corrected in ERPNext, Write off) and write what was found (at least a sentence). The status becomes **Awaiting approval** and approvers are alerted.
4. **Approve** or **Send back**: a **different** Finance person (Treasury desk, Head of Finance, Accounts Manager) approves it, giving **Cleared** or **Written off**, or sends it back with a reason.
5. **Auto-clear**: if the missing credit arrives later, the next run clears the case as "Matched on a later run".
6. **Overdue**: past the due date, the escalation roles above are alerted once.

A case can only be closed through Approve. Every case keeps who raised it, who explained it, who approved it and when.

## 5. Plant Day Close (patch 0087)

Each Plant Manager confirms their plant's day once it has ended (normally yesterday):
1. My Plant workspace → **Close My Day** → New.
2. Pick the plant and the day, then tick the confirmation: *"I have checked the day's cash banked, transfers and card sales for this plant, and every open case with me is being worked on."*
3. On save, the system records who closed it and when, the open cases at the plant, the open cases with you, and the overdue cases with you.
4. If you have an **overdue** case, you must write a note saying what is holding it up.
5. Only that plant's Plant Manager (or Treasury desk / Head of Finance for cover) can close it. There is **one close per plant per day**, and it **cannot be changed** after saving (add a comment instead).

Plants that need a close are those on the Account Officer register with a Plant Manager set on the Warehouse.

## 6. How it is tracked

| Where | What it shows | Who sees it |
|---|---|---|
| **Reconciliation Daily** (report) | Per plant: whether the PM closed the day, open, overdue, awaiting approval, oldest case age, R1–R4 counts, own-account R5–R9 (row "(no plant)"), open differences, unmatched credits. Top line: statements / reports not imported. | Finance, Internal Control, COO (all plants); Plant Manager (own plants only) |
| **Reconciliation Cases** (list) | Every case with status, owner, due date and difference | Finance (all); Plant Manager (own plants plus cases assigned to them) |
| **Plant Day Closes** (list) | Who closed which plant and day, with the case snapshot | Finance (all); Plant Manager (own plants) |
| **Plant Day Close Scorecard** (report, Finance page) | Per plant for the chosen month: Plant Manager, **on-time rate %**, days due, closed on time (before 15:00 the next day), late, not closed, closed by cover, average close time. Worst first, with a chart. Counting starts from the first day close ever recorded. | Finance, Internal Control, COO |
| **Codes Not in Register** (report) | Terminals, virtual accounts and Squad codes on imported lines that are not in the register, with a plant to fill in | Finance |
| **Legacy Account Use** (report) | Transfers into legacy / shared accounts, by payer | Finance, COO |
| **Card Sales vs Provider** (report) | The R1 detail per till per day | Finance |
| **Monday pack** (e-mail) | 1 open cases by age · 2 overdue cases and who holds them · 3 closed and written off last week · 4 legacy / shared account transfers · 5 refunds released and signed by the same person · 6 plant days the Plant Manager did not close · 7 statements not imported | Head of Finance, Treasury desk, Internal Control |

## 7. Registers to keep up to date

- **Collection Accounts**: each bank / virtual account with status (Active / Legacy / Retired), plants, provider and **Bank account (GL)**. R4 needs the GL link. Reclassify after 30 days unused. Closing needs Head of Finance approval after a 90-day check for credits.
- **Payment Channels**: terminals, virtual accounts and Squad codes, each with its plant and till.
- **Payment Providers**: settlement days, agreed charge rate and cap, payout scope.
- **Account Officers**: one per plant with an officer and a covering officer. The officer needs a phone on their Employee record for alerts.
- **Provider Refunds**: refunds are netted from the expected payout. The same person releasing and signing off a refund is flagged in the Monday pack.

## 8. Patch history

| Patch | What it added |
|---|---|
| 0082 | Registers, Treasury and Plant Cash Control role, account officers |
| 0083 | Statement / provider-report import, Bank Event log, R1 card match |
| 0084 | R2 payout (charges and refunds), R3 transfers (Session ID / payer), R4 cash deposits, cases with second-person approval, unknown codes |
| 0085 | Reconciliation Daily, Legacy Account Use, Monday pack |
| 0085a | Treasury officer Omodolapo Deborah Adebayo linked to her plants and the desk role |
| 0085b | Finance page Sungas · Bank Balance chart; collection accounts linked to bank GLs |
| posa-0054 / 0055 / 0056 | Till asks for the transfer Session ID digits / payer name in a pop-up |
| **0087a** | Plant Day Close Scorecard on the Finance page |
| **0087d** | 12:00 payment posting nudge to Accounts (bank debits not yet in ERPNext, before R7) |
| **0087c** | Own-account checks R5–R9 (statement continuity, own transfers and sweeps, payments out vs ERPNext, weekly bank = ledger proof, unknown own accounts), account tiers A/B/C, automatic import of e-mailed statements; plant sweeps no longer counted as unmatched credits |
| **0087b** | Statement readers fixed on real exports: Fidelity Pay In / Pay Out and month-first dates, GTBank payer names, reversals kept out of matching, SMS / token charges, wrong-account file refused, Okhuoromi sweep spelling |
| **0087** | Plant Day Close, import alert, missing-close escalation, PM sees only own plants' cases and dashboard rows, day close in the dashboard and Monday pack |

## 9. Open items

- Treasury to map the codes found in the December sample statements that are not in the register: Interswitch merchant **2039ED001967717** (Stanbic, ₦73.6m in 7 days), Squad merchant **2058ED021182202** (₦308.3m), Squad codes **NHVL7ECV, GTPONV6D9B, GTPO2UDV1X, VBDZEW4M, GTPOABX5YS, 85T3TNHY, GTPOSTFPJ2**. Also say which plant the sweeps marked **CS / CS 118**, **BULK SALES** and the unnamed GT standing-instruction sweep come from.
- Treasury to link the collection accounts still missing a **Bank account (GL)**. Confirm 0663669342 is GT Bank, and Zenith 0104539407 vs 1014539407.
- Provider-report importers for ALAT, Moniepoint, Keystone and First Bank once samples arrive.
- First real Stanbic statement and Squad report import to confirm the readers on live exports.
