{{ config(materialized='view') }}

with source as (
    select * from {{ source('shopify_raw', 'inventory') }}
),

renamed as (
    select
        inventory_item_id::bigint   as inventory_item_id,
        location_id::bigint         as location_id,
        available::int              as available_quantity,
        updated_at::timestamp_tz    as updated_at,
        _loaded_at
    from source
)

select * from renamed
