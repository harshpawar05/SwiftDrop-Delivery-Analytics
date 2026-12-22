-- 1. Overall KPIs: Total Orders, Delivered vs Cancelled, Delay Rate & Revenue at Risk
SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN order_status = 'Delivered' AND is_delayed = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END), 0),
        2
    ) AS delivered_delay_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Cancelled' THEN order_value_inr ELSE 0 END), 2) AS cancelled_gmv_inr
FROM swiftdrop_clean_orders;

-- 2. Zone-wise Performance (Mira Road, Borivali, Andheri, Bandra, Thane)
SELECT
    zone,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancellation_rate_pct,
    ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN total_time_min END), 1) AS avg_delivered_min,
    ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN delay_mins END), 1) AS avg_delay_min,
    ROUND(SUM(order_value_inr), 2) AS total_gmv_inr
FROM swiftdrop_clean_orders
GROUP BY zone
ORDER BY cancellation_rate_pct DESC;

-- 3. Time-Slot Bottleneck (Lunch Peak vs Dinner Peak vs Normal Slots)
SELECT
    time_slot,
    COUNT(*) AS total_orders,
    ROUND(AVG(prep_time_min), 1) AS avg_prep_min,
    ROUND(AVG(rider_wait_min), 1) AS avg_rider_wait_min,
    ROUND(AVG(transit_time_min), 1) AS avg_transit_min,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancellation_rate_pct
FROM swiftdrop_clean_orders
GROUP BY time_slot
ORDER BY cancellation_rate_pct DESC;

-- 4. Cancellation Reasons Breakdown
SELECT
    cancel_reason,
    payment_mode,
    COUNT(*) AS cancelled_count,
    ROUND(SUM(order_value_inr), 2) AS lost_value_inr
FROM swiftdrop_clean_orders
WHERE order_status = 'Cancelled'
GROUP BY cancel_reason, payment_mode
ORDER BY cancelled_count DESC;

-- 5. Primary Bottleneck Source for Delivered Orders
SELECT
    primary_bottleneck,
    COUNT(*) AS order_count,
    ROUND(AVG(total_time_min), 1) AS avg_total_min,
    ROUND(AVG(delay_mins), 1) AS avg_delay_min
FROM swiftdrop_clean_orders
WHERE order_status = 'Delivered'
GROUP BY primary_bottleneck
ORDER BY order_count DESC;