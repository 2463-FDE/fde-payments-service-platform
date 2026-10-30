"""Local event-bus fixture service.

This is a SQLite-backed, HTTP-polled event fixture for synthetic local training.
It is deliberately not Kafka: no partitions, no consumer-group rebalancing,
no broker replication. Week 6 replaces it with real eventing infrastructure.
"""
