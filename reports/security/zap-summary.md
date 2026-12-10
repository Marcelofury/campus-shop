# ZAP DAST alert summary

Generated: 2026-12-10T19:42:26+00:00
Target: http://127.0.0.1:54366
ZAP: 2.17.1
Alert instances: 20
Unique alerts: 5

| Alert | Risk | Confidence | Count | URLs |
|---|---|---|---|---|
| Content Security Policy (CSP) Header Not Set | Medium | High | 1 | http://127.0.0.1:54366/ui |
| Missing Anti-clickjacking Header | Medium | Medium | 1 | http://127.0.0.1:54366/ui |
| Modern Web Application | Informational | Medium | 1 | http://127.0.0.1:54366/ui |
| Server Leaks Version Information via "Server" HTTP Response Header Field | Low | High | 10 | http://127.0.0.1:54366/health, http://127.0.0.1:54366/orders, http://127.0.0.1:54366/orders/ORD-1001, http://127.0.0.1:54366/orders/ORD-1001/pay, http://127.0.0.1:54366/orders/ORD-9999, http://127.0.0.1:54366/products, http://127.0.0.1:54366/robots.txt, http://127.0.0.1:54366/sitemap.xml, http://127.0.0.1:54366/ui |
| X-Content-Type-Options Header Missing | Low | Medium | 7 | http://127.0.0.1:54366/health, http://127.0.0.1:54366/orders, http://127.0.0.1:54366/orders/ORD-1001, http://127.0.0.1:54366/orders/ORD-1001/pay, http://127.0.0.1:54366/products, http://127.0.0.1:54366/ui |

## Seeded requests

| Method | Path | Status |
|---|---|---|
| GET | /ui | 200 |
| GET | /health | 200 |
| GET | /products | 200 |
| GET | /products | 200 |
| POST | /orders | 201 |
| GET | /orders/ORD-1001 | 200 |
| GET | /orders/ORD-1001 | 200 |
| POST | /orders/ORD-1001/pay | 200 |
| POST | /orders | 201 |
| GET | /orders/ORD-9999 | 404 |

## Console

```
target=http://127.0.0.1:54366
zap_api=http://127.0.0.1:8090
zap_version=2.17.1
GET /ui -> 200
GET /health -> 200
GET /products -> 200
GET /products -> 200
POST /orders -> 201
GET /orders/ORD-1001 -> 200
GET /orders/ORD-1001 -> 200
POST /orders/ORD-1001/pay -> 200
POST /orders -> 201
GET /orders/ORD-9999 -> 404
spider 0 finished at 100%
passive scan finished, recordsToScan=0
alert_instances=20 unique_alerts=5
```
