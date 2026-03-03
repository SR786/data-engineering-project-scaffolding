{{ config(materialized='incremental', unique_key='awb_number', incremental_strategy='merge') }}

with source as (
    select * from {{ source('ecom_express_raw', 'ndr') }}
    {% if is_incremental() %}
        where ndr_date > (select max(ndr_date) from {{ this }})
    {% endif %}
),

renamed as (
    select
        awb_number,
        order_number,
        ndr_date::date      as ndr_date,
        ndr_reason,
        attempt_count::int  as attempt_count,
        _loaded_at
    from source
    where awb_number is not null
)

select * from renamed
