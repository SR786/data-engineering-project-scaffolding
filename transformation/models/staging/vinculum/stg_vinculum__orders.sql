{{ config(materialized='incremental', unique_key='order_id', incremental_strategy='merge') }}

with source as (
    select * from {{ source('vinculum_raw', 'orders') }}
    {% if is_incremental() %}
        where order_date > (select max(order_date) from {{ this }})
    {% endif %}
),

renamed as (
    select
        order_id,
        order_date::date             as order_date,
        channel,
        status                       as order_status,
        total_amount::decimal(18,2)  as total_amount,
        _loaded_at
    from source
    where order_id is not null
)

select * from renamed
