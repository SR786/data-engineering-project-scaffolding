{{ config(materialized='incremental', unique_key='product_id', incremental_strategy='merge') }}

with source as (
    select * from {{ source('shopify_raw', 'products') }}
    {% if is_incremental() %}
        where updated_at > (select max(updated_at) from {{ this }})
    {% endif %}
),

renamed as (
    select
        id::bigint                as product_id,
        title                     as product_title,
        vendor,
        product_type,
        status,
        created_at::timestamp_tz  as created_at,
        updated_at::timestamp_tz  as updated_at,
        _loaded_at
    from source
    where id is not null
)

select * from renamed
