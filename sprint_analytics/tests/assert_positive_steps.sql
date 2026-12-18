SELECT
    attempt_id,
    steps_to_complete

FROM {{ ref('stg_sprint__attempts') }}

WHERE steps_to_complete <= 0