# Validation Proof

This file records the main validation checks for the Retail SOP Assistant.

## Automated Test Command

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Latest Test Result

```text
test_cashier_can_access_billing_with_citations ... ok
test_customer_cannot_access_stock_sop ... ok
test_feedback_saves_and_dashboard_returns_summary ... ok
test_home_endpoint ... ok
test_manager_can_access_stock_with_citations ... ok

Ran 5 tests

OK
```

## Test Cases Covered

| Test Case | Expected Result | Status |
|---|---|---|
| Backend health check | API returns running message | Pass |
| Customer asks for stock SOP | Access denied with no citations | Pass |
| Cashier asks billing exception | Billing answer with billing citation | Pass |
| Manager asks stock process | Stock answer with stock citation | Pass |
| Bad feedback submitted | Feedback saved and appears in dashboard data | Pass |

## Manual Demo Validation

| Manual Check | Steps | Expected Result |
|---|---|---|
| Customer access restriction | Select Customer and ask `stock process` | Access notice is shown |
| Cashier billing answer | Login as Cashier using `cash123`, ask `billing exception` | Answer includes billing SOP citations |
| Manager stock answer | Login as Manager using `manager123`, ask `stock process` | Answer includes stock SOP citations |
| Feedback logging | Click Bad, choose reason, rating, and suggestion | Feedback is saved as Pending Review |
| Admin dashboard | Login as Admin using `admin123` | Feedback metrics and table are visible |
| CSV export | Click Download Feedback CSV | CSV file downloads |
| Document versioning | Admin uploads `.txt` SOP and syncs | Version history updates and index refreshes |

## Known Limitations

- PDF parsing is not included yet; current upload workflow supports `.txt` SOP documents.
- Authentication is demo-level with hardcoded role passwords.
- The app is designed for local/demo deployment unless hosted separately.
