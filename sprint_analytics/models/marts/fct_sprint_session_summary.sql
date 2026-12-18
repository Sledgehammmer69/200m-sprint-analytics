WITH sessions AS (

    SELECT *
    FROM {{ ref('stg_sprint__sessions') }}

),

attempts AS (

    SELECT *
    FROM {{ ref('stg_sprint__attempts') }}

),

attempt_summary AS (

    SELECT
        session_id,
        COUNT(*) AS total_attempts,
        ROUND(AVG(steps_to_complete), 2) AS avg_steps,
        MIN(steps_to_complete) AS lowest_steps,
        MAX(steps_to_complete) AS highest_steps

    FROM attempts
    GROUP BY session_id

),

first_attempt AS (

    SELECT
        session_id,
        steps_to_complete AS first_attempt_steps

    FROM attempts

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY session_id
        ORDER BY set_number ASC
    ) = 1

),

last_attempt AS (

    SELECT
        session_id,
        steps_to_complete AS last_attempt_steps

    FROM attempts

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY session_id
        ORDER BY set_number DESC
    ) = 1

)

SELECT
    s.session_id,
    s.training_date,
    s.event,
    s.status,

    COALESCE(a.total_attempts, 0) AS total_attempts,
    a.avg_steps,
    a.lowest_steps,
    a.highest_steps,

    f.first_attempt_steps,
    l.last_attempt_steps,

    l.last_attempt_steps - f.first_attempt_steps
        AS final_minus_first_steps

FROM sessions s

LEFT JOIN attempt_summary a
    ON s.session_id = a.session_id

LEFT JOIN first_attempt f
    ON s.session_id = f.session_id

LEFT JOIN last_attempt l
    ON s.session_id = l.session_id
