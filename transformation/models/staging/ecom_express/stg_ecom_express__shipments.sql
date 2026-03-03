{{ config(materialized='incremental', unique_key='awb_number', incremental_strategy='merge') }}

with source as (
    select * from {{ source('ecom_express_raw', 'shipments') }}
    {% if is_incremental() %}
        where dispatch_date > (select max(dispatch_date) from {{ this }})
    {% endif %}
),

renamed as (
    select
        awb_number,
        order_number,
        status                      as shipment_status,
        consignee_name,
        consignee_city,
        dispatch_date::date         as dispatch_date,
        delivery_date::date         as delivery_date,
        datediff('day', dispatch_date::date, coalesce(delivery_date::date, current_date()))
                                    as transit_days,
        _loaded_at
    from source
    where awb_number is not null
)

select * from renamed
