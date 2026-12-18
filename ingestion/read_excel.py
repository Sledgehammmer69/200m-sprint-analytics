import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

excel_file = PROJECT_ROOT / "data" / "200m_training_records.xlsx"

sessions_raw = pd.read_excel(excel_file, sheet_name="Sessions")

print("SESSION DATA")
print(sessions_raw)

attempts_raw = pd.read_excel(excel_file, sheet_name="Attempts")

##attempts_df.loc[0, "session_id"] = "S999" # temporary test

print("\nATTEMPTS DATA")
print(attempts_raw)

print("\nSESSIONS DATA TYPES")
print(sessions_raw.dtypes)

print("\nATTEMPTS DATA TYPES")
print(attempts_raw.dtypes)

print("\nSESSIONS INFORMATION")
sessions_raw.info()

print("\nATTEMPTS INFORMATION")
attempts_raw.info()



print("\n========== DATA QUALITY CHECKS ==========")

# 1. Missing values
print("\nSESSIONS - MISSING VALUES")
print(sessions_raw.isnull().sum())

print("\nATTEMPTS - MISSING VALUES")
print(attempts_raw.isnull().sum())


# 2. Duplicate rows
print("\nSESSIONS - DUPLICATE ROWS")
print(sessions_raw.duplicated().sum())

print("\nATTEMPTS - DUPLICATE ROWS")
print(attempts_raw.duplicated().sum())


# 3. Duplicate primary keys
print("\nDUPLICATE SESSION IDs")
print(sessions_raw["session_id"].duplicated().sum())

print("\nDUPLICATE ATTEMPT IDs")
print(attempts_raw["attempt_id"].duplicated().sum())


# 4. Invalid values
print("\nINVALID SESSION STATUS")
print((~sessions_raw["status"].isin(["normal", "slightly injured"])).sum())

print("\nINVALID STEP COUNTS")
print((attempts_raw["steps_to_complete"] <= 0).sum())


# 5. REFERENTIAL INTEGRITY CHECK
print("\n========== REFERENTIAL INTEGRITY ==========")

invalid_sessions = attempts_raw[
    ~attempts_raw["session_id"].isin(sessions_raw["session_id"])
]

print("\nATTEMPTS WITH INVALID SESSION IDs")
print(invalid_sessions)

print("\nNUMBER OF INVALID REFERENCES")
print(len(invalid_sessions))



sessions_clean = sessions_raw.copy()
attempts_clean = attempts_raw.copy()


# STANDARDISE SESSION STATUS
sessions_clean["status"] = (
    sessions_clean["status"]
    .str.strip()    # remove whitespace from begining to the end
    .str.lower()    # converts text to lowercase
)

print("\n\n========== CLEANED SESSION STATUS ==========")
print(sessions_clean["status"])




print("\n\n========== RAW VS CLEAN ==========")

print("Raw sessions:", len(sessions_raw))
print("Clean sessions:", len(sessions_clean))

print("Raw attempts:", len(attempts_raw))
print("Clean attempts:", len(attempts_clean))



# REVALIDATE CLEAN DATA
print("\n\n========== CLEAN DATA VALIDATION ==========")

print("\nClean session statuses:")
print(sessions_clean["status"].unique())

print("\nInvalid cleaned statuses:")
print(
    (~sessions_clean["status"].isin(
        ["normal", "slightly injured"]
    )).sum()
)

print("\nClean attempts with invalid step counts:")
print((attempts_clean["steps_to_complete"] <= 0).sum())



# CLEAN DATA REFERENTIAL INTEGRITY

print("\n\n========== CLEAN REFERENTIAL INTEGRITY ==========")

invalid_clean_attempts = attempts_clean[
    ~attempts_clean["session_id"].isin(
        sessions_clean["session_id"]
    )
]

print(invalid_clean_attempts)

print("\nInvalid clean references:", len(invalid_clean_attempts))



# FINAL DATA QUALITY GATE

print("\n========== FINAL DATA QUALITY GATE ==========")

quality_errors = []

# Required columns
required_sessions = {
    "session_id", "training_date", "event", "status"
}

required_attempts = {
    "attempt_id", "session_id", "set_number", "steps_to_complete"
}

if not required_sessions.issubset(sessions_clean.columns):
    quality_errors.append("Missing required Sessions columns")

if not required_attempts.issubset(attempts_clean.columns):
    quality_errors.append("Missing required Attempts columns")

# Missing values
if sessions_clean.isnull().any().any():
    quality_errors.append("Sessions contain missing values")

if attempts_clean.isnull().any().any():
    quality_errors.append("Attempts contain missing values")

# Duplicate records and IDs
if sessions_clean.duplicated().any():
    quality_errors.append("Duplicate session rows")

if attempts_clean.duplicated().any():
    quality_errors.append("Duplicate attempt rows")

if sessions_clean["session_id"].duplicated().any():
    quality_errors.append("Duplicate session IDs")

if attempts_clean["attempt_id"].duplicated().any():
    quality_errors.append("Duplicate attempt IDs")

# Valid status
if not sessions_clean["status"].isin(
    ["normal", "slightly injured"]
).all():
    quality_errors.append("Invalid session status")

# Valid step counts
attempts_clean["steps_to_complete"] = pd.to_numeric(
    attempts_clean["steps_to_complete"],
    errors="coerce"
)

if (
    attempts_clean["steps_to_complete"].isnull().any()
    or (attempts_clean["steps_to_complete"] <= 0).any()
):
    quality_errors.append("Invalid step counts")

# Referential integrity
if not attempts_clean["session_id"].isin(
    sessions_clean["session_id"]
).all():
    quality_errors.append("Invalid session references in Attempts")

# Stop pipeline if anything fails
if quality_errors:
    for error in quality_errors:
        print("FAILED:", error)

    raise ValueError("Data quality validation failed. Snowflake load aborted.")

print("All data quality checks passed!")

# EXPORT CLEAN DATA TO CSV

processed_dir = PROJECT_ROOT / "data" / "processed"
processed_dir.mkdir(parents=True, exist_ok=True)

sessions_clean.to_csv(
    processed_dir / "sessions_clean.csv",
    index=False
)

attempts_clean.to_csv(
    processed_dir / "attempts_clean.csv",
    index=False
)

print("\n========== CSV EXPORT ==========")
print("Clean sessions exported successfully!")
print("Clean attempts exported successfully!")