SELECT
    ATTEMPT_ID AS attempt_id,
    SESSION_ID AS session_id,
    SET_NUMBER AS set_number,
    STEPS_TO_COMPLETE AS steps_to_complete

FROM {{ source('sprint_raw', 'attempts_raw') }}