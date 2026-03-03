{{
  config(
    materialized='incremental',
    unique_key='order_id',
    incremental_strategy='merge',
    on_schema_change='sync_all_columns'
  )
}}

with source as (
    select * from {{ source('shopify_raw', 'orders') }}
    {% if is_incremental() %}
        where updated_at > (select max(updated_at) from {{ this }})
    {% endif %}
),

renamed as (
    select
        id::bigint                              as order_id,
        email                                  as customer_email,
        created_at::timestamp_tz               as created_at,
        updated_at::timestamp_tz               as updated_at,
        total_price::decimal(18, 2)            as total_price,
        subtotal_price::decimal(18, 2)         as subtotal_price,
        total_tax::decimal(18, 2)              as total_tax,
        currency                               as currency_code,
        financial_status,
        fulfillment_status,
        customer:id::bigint                    as customer_id,
        shipping_address:city::varchar         as shipping_city,
        shipping_address:province::varchar     as shipping_state,
        shipping_address:country_code::varchar as shipping_country_code,
        array_size(line_items)                 as line_items_count,
        _loaded_at                             as _loaded_at
    from source
    where id is not null
)

select * from renamed
