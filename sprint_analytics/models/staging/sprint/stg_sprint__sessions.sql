SELECT
    SESSION_ID AS session_id,
    TRAINING_DATE AS training_date,
    EVENT AS event,
    LOWER(TRIM(STATUS)) AS status

FROM {{ source('sprint_raw', 'sessions_raw') }}
