-- Australian energy market analytics
-- regional price summary
SELECT
    region_id,
    ROUND(AVG(rrp), 2) AS average_price,
    ROUND(MIN(rrp), 2) AS minimum_price,
    ROUND(MAX(rrp), 2) AS maximum_price,
    ROUND(AVG(total_demand), 2) AS average_demand
FROM regional_prices
GROUP BY region_id
ORDER BY average_price DESC;
-- negative price analysis
SELECT
    region_id,
    COUNT(*) AS negative_price_intervals,
    ROUND(MIN(rrp), 2) AS lowest_price,
    ROUND(AVG(rrp), 2) AS average_negative_price
FROM regional_prices
WHERE rrp < 0
GROUP BY region_id
ORDER BY negative_price_intervals DESC;
-- top 10 pric spikes

SELECT
    settlement_date,
    region_id,
    rrp,
    total_demand
FROM regional_prices
ORDER BY rrp DESC
LIMIT 10;
-- peak demand by region
SELECT
    region_id,
    MAX(total_demand) AS peak_demand
FROM regional_prices
GROUP BY region_id
ORDER BY peak_demand DESC;
-- price volatility
SELECT
    region_id,
    ROUND(STDDEV(rrp), 2) AS price_volatility
FROM regional_prices
GROUP BY region_id
ORDER BY price_volatility DESC;
-- negative price percentage
SELECT
    region_id,

    COUNT(*) AS total_intervals,

    COUNT(*) FILTER (
        WHERE rrp < 0
    ) AS negative_intervals,

    ROUND(
        100.0
        * COUNT(*) FILTER (WHERE rrp < 0)
        / COUNT(*),
        2
    ) AS negative_price_percentage

FROM regional_prices
GROUP BY region_id
ORDER BY negative_price_percentage DESC;
-- hourly market summary
SELECT
    DATE_TRUNC(
        'hour',
        settlement_date
    ) AS hour,

    region_id,

    ROUND(
        AVG(rrp),
        2
    ) AS average_price,

    ROUND(
        AVG(total_demand),
        2
    ) AS average_demand

FROM regional_prices

GROUP BY
    hour,
    region_id

ORDER BY
    hour,
    region_id;
-- most epensive interval per region
-- window function example

WITH ranked_prices AS (

    SELECT
        settlement_date,
        region_id,
        rrp,
        total_demand,

        ROW_NUMBER() OVER (
            PARTITION BY region_id
            ORDER BY rrp DESC
        ) AS price_rank

    FROM regional_prices

)

SELECT
    settlement_date,
    region_id,
    rrp,
    total_demand

FROM ranked_prices

WHERE price_rank = 1

ORDER BY rrp DESC;