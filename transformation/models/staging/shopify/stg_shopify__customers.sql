{{ config(materialized='incremental', unique_key='customer_id', incremental_strategy='merge') }}

with source as (
    select * from {{ source('shopify_raw', 'customers') }}
    {% if is_incremental() %}
        where updated_at > (select max(updated_at) from {{ this }})
    {% endif %}
),

renamed as (
    select
        id::bigint                  as customer_id,
        email,
        first_name,
        last_name,
        phone,
        created_at::timestamp_tz   as created_at,
        updated_at::timestamp_tz   as updated_at,
        orders_count::int          as orders_count,
        total_spent::decimal(18,2) as total_spent,
        tags,
        _loaded_at
    from source
    where id is not null
)

select * from renamed
