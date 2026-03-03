{{ config(materialized='view') }}

with source as (
    select * from {{ source('vinculum_raw', 'inventory') }}
),

renamed as (
    select
        sku,
        warehouse_code,
        available_quantity::int   as available_quantity,
        reserved_quantity::int    as reserved_quantity,
        snapshot_date::date       as snapshot_date,
        _loaded_at
    from source
)

select * from renamed
