{{ config(materialized='incremental', unique_key='manifest_id', incremental_strategy='merge') }}

with source as (
    select * from {{ source('ecom_express_raw', 'manifests') }}
    {% if is_incremental() %}
        where manifest_date > (select max(manifest_date) from {{ this }})
    {% endif %}
),

renamed as (
    select
        manifest_id,
        manifest_date::date  as manifest_date,
        total_shipments::int as total_shipments,
        _loaded_at
    from source
    where manifest_id is not null
)

select * from renamed
