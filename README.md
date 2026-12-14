# Marketplace Delivery SLA Analysis

Calculates the on-time delivery rate by courier for orders delivered in May 2026.

## What it does
- Cleans the raw data: standardises courier names, parses dates, removes duplicate orders
- Excludes test orders, cancelled orders, invalid promised days, and orders not delivered in May 2026
- Marks each order On Time or Late using delivered_at - shipped_at <= promised_days
- Builds a courier-level summary and 3 charts

## Result
| courier | eligible_orders | on_time_orders | on_time_rate |
|---|---|---|---|
| BlueDart | 1 | 1 | 1.00 |
| FastBee | 1 | 1 | 1.00 |
| ShipQuick | 2 | 1 | 0.50 |

## Run
python3 task1_delivery_sla.py

Built with Python, pandas and matplotlib.
