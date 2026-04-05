# FTC Fraud Detection System

A Python-based rule engine designed to detect various types of fraudulent transactions in financial datasets. Building on top of common behavioral patterns and transaction heuristics, this system flags suspicious activities to alert financial institutions.

## Features

The system implements a comprehensive set of fraud detection rules, categorizing suspicious transactions into the following types:

- **Device Sharing**: Multiple sender accounts linked to a single device within a short window (8+ unique accounts in 45 mins).
- **Account Takeover (ATO)**: Suspicious logins from unfamiliar cities during off-peak hours (2-5 AM) for high-risk categories like ATM withdrawals.
- **Pension Fraud**: Targeting high-age accounts with late-night/early-morning ATM withdrawals using NetBanking.
- **Velocity Fraud**: Unusually high transaction frequency (6+ transactions) for the same merchant category within 45 minutes.
- **Structuring & Smurfing**: Detection of transactions just below reporting thresholds and small amounts sent to multiple receivers in a short period.
- **Laundering Patterns**: Identification of round-trip laundering cycles (A -> B -> C -> A) and split transactions.
- **Geo-Jump Fraud**: Real-time location analysis to detect physically impossible travel between consecutive transactions.
- **Insider Threat**: Tracking branch transfers where a single account initiates multiple transfers to unique recipients.

## Requirements

The project uses standard Python data science libraries:

- `pandas`
- `numpy`

To install dependencies, run:
```bash
pip install pandas numpy
```

## Usage

The system expects transaction data in CSV format. The `main.py` script is pre-configured to run on `TEST_DATASET_1.csv` and `TEST_DATASET_2.csv`.

1.  Place your dataset files in the project root directory.
2.  Execute the main script:
    ```bash
    python main.py
    ```

## Outputs

The script generates two output files:
- `output_dataset1.csv`
- `output_dataset2.csv`

Each output file includes the following columns:
| Column | Description |
| :--- | :--- |
| `txn_id` | Unique transaction identifier |
| `fraud_flag` | `1` if fraudulent, `0` otherwise |
| `fraud_type` | Categorization of the detected fraud (e.g., `VELOCITY_FRAUD`, `GEO_JUMP_FRAUD`) |

## Detected Fraud Categories

Below is the full list of fraud types detected by the system:

| Fraud Type | Description |
| :--- | :--- |
| `DEVICE_SHARING_FRAUD` | 8+ unique accounts on one device in 45 mins. |
| `ACCOUNT_TAKEOVER` | NetBanking login in unfamiliar city + 2-5 AM ATM withdrawal. |
| `PENSION_FRAUD` | High-age account + late-night NetBanking ATM withdrawal. |
| `VELOCITY_FRAUD` | 6+ merchant-specific transactions in 45 mins. |
| `GEO_JUMP_FRAUD` | Impossible travel between distant cities (e.g., Mumbai to Delhi in <90 mins). |
| `LATE_NIGHT_HIGH_VALUE` | High-value ATM withdrawals (50k+) between 1-4 AM. |
| `NEW_ACCOUNT_HIGH_VALUE` | High-value transactions (50k+) on accounts < 25 days old. |
| `INSIDER_FRAUD` | Branch transfer to 3+ unique receivers. |
| `STRUCTURING` | Transactions just below threshold (e.g., 9,900 or 49,900). |
| `SMURFING` | 4+ unique receivers in 30 mins via NetBanking. |
| `SPLIT_TRANSACTION` | Multiple transfers between same parties in 120 mins. |
| `ROUND_TRIP_LAUNDERING` | Detection of three-party cycles (A -> B -> C -> A). |
| `DORMANT_REACTIVATION` | 40k+ transaction from an account with low prior activity. |
| `BEC_WIRE_FRAUD` | 100k+ wire transfer to a recipient with no prior send history. |
| `CROSS_BORDER_SUSPICIOUS`| Repeated high-value (90k+) forex transactions. |
