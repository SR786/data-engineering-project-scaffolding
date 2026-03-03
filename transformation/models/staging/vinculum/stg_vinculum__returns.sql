{{ config(materialized='incremental', unique_key='return_id', incremental_strategy='merge') }}

with source as (
    select * from {{ source('vinculum_raw', 'returns') }}
    {% if is_incremental() %}
        where return_date > (select max(return_date) from {{ this }})
    {% endif %}
),

renamed as (
    select
        return_id,
        order_id,
        return_date::date             as return_date,
        reason                        as return_reason,
        status                        as return_status,
        refund_amount::decimal(18,2)  as refund_amount,
        _loaded_at
    from source
    where return_id is not null
)

select * from renamed
