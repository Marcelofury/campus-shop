# Module dependency graph (used in Task 5)

An arrow `A --> B` means "A depends on B" (A calls B).

```mermaid
graph TD
    app["app.py (REST layer)"] --> service["service.py (OrderService)"]
    app --> errors["errors.py"]
    service --> pricing["pricing.py (PricingCalculator)"]
    service --> coupons["coupons.py (CouponRepository)"]
    service --> gateways["gateways.py (PaymentGateway, InventoryService)"]
    service --> models["models.py (Order)"]
    service --> errors
    models --> pricing
    gateways --> errors
```

Plain-text version:

```
app.py      -> service.py, errors.py
service.py  -> pricing.py, coupons.py, gateways.py, models.py, errors.py
models.py   -> pricing.py
gateways.py -> errors.py
pricing.py  -> (none)
coupons.py  -> (none)
errors.py   -> (none)
```
