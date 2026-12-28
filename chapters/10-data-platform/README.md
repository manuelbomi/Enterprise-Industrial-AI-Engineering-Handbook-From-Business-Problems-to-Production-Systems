# Enterprise data engineering

Reliable predictions start with reliable data products.

**Expanded volume:** [Complete engineering guide, 15 executed labs, architecture, mathematical foundations, deployment and industrial operations](../../projects/data_engineering/README.md). [Observed validation](../../reports/volume-10-validation.md).

## What you will learn

Python, SQL, Scala, Spark, Kafka, Flink, Delta Lake, Databricks, Snowflake, AWS, Azure, medallion, data contracts.

## When to use it

Bronze retains source events; silver validates units and deduplicates; gold exposes point-in-time features. Use event time and watermarks, tenant isolation, schema evolution and replay-safe sinks. Avoid future information in features.

## Industrial example

Unify ERP, CRM, MES, QMS, CMMS, IoT and warranty data without crossing restricted boundaries.

## Try it

`See examples/data-platform.sql and examples/optional-recipes.md`

## Architecture

![Reference architecture](../../images/10-data-platform.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
