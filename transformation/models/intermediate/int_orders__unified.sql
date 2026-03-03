{{
  config(
    materialized='ephemeral',
    tags=['intermediate']
  )
}}

-- Joins Shopify and Vinculum orders on a common order reference.
-- Shopify is the system of record for financial data; Vinculum for fulfilment status.

with shopify_orders as (
    select * from {{ ref('stg_shopify__orders') }}
),

vinculum_orders as (
    select * from {{ ref('stg_vinculum__orders') }}
),

unified as (
    select
        s.order_id                                         as shopify_order_id,
        v.order_id                                         as vinculum_order_id,
        s.created_at,
        s.updated_at,
        s.customer_id,
        s.customer_email,
        s.total_price,
        s.currency_code,
        s.financial_status,
        coalesce(v.order_status, s.fulfillment_status)     as fulfillment_status,
        s.shipping_city,
        s.shipping_state,
        s.shipping_country_code,
        s.line_items_count
    from shopify_orders s
    left join vinculum_orders v
        on s.order_id::varchar = v.order_id
)

select * from unified
