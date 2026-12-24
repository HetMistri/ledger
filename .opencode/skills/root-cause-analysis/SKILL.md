---
name: root-cause-analysis
description: Step-by-step protocol for reproducing failures, reading stack traces, and isolating regressions in Twodots
---

# Root Cause Analysis Skill — Twodots

## When to Use
- Test failures (CI or local)
- Production incidents
- Performance regressions
- Flaky tests
- Race conditions

## Protocol: 4 Steps (Mandatory)

### Step 1: Reproduce (Minimal, Deterministic)
```bash
# 1. Capture exact failure
pytest path/to/test.py::TestClass::test_name -xvs 2>&1 | tee failure.log

# 2. Isolate variables
# - Single test (no parallel)
# - Fixed seed if random
# - Fresh DB: pytest --create-db
# - No cache: pytest -p no:cacheprovider

# 3. Document reproduction
# Test: <path::name>
# Command: <exact command>
# Environment: <branch, commit, deps>
# Frequency: Always / Flaky (X/Y runs)
```

### Step 2: Read Stack Trace (Bottom-Up)
```
Traceback (most recent call last):
  File "apps/employers/views.py", line 142, in checkout
    purchase = Purchase.objects.create(...)
  File "django/db/models/manager.py", line 85, in create
    return self.get_queryset().create(...)
  File "django/db/models/query.py", line 453, in create
    obj.save(force_insert=True, using=self.db)
  File "django/db/models/base.py", line 812, in save
    self.full_clean()
  File "django/db/models/base.py", line 1254, in full_clean
    raise ValidationError(errors)
django.core.exceptions.ValidationError: {'amount_paise': ['Ensure this value is greater than or equal to 1.']}
```

**Analysis**:
1. **Root frame**: `ValidationError` on `amount_paise` ≥ 1
2. **Caller**: `Purchase.objects.create()` at `views.py:142`
3. **Cause**: `amount_paise=0` passed to create
4. **Upstream**: Cart total calculation returned 0

### Step 3: Isolate Hypotheses (2-3, Falsifiable)

| # | Hypothesis | Test | Evidence Location |
|---|---|---|---|
| 1 | Cart total calculation bug | `Cart.get_total_paise()` returns 0 | `apps/employers/models.py` |
| 2 | CartItem price_paise not set | `CartItem.price_paise` is None/0 | `apps/employers/models.py` |
| 3 | ProfilePrice lookup failed | `ProfilePrice.objects.get()` returns None | `apps/pricing/models.py` |

### Step 4: Verify & Fix

```bash
# Test hypothesis 1
cd server && python manage.py shell -c "
from apps.employers.models import Cart, CartItem
cart = Cart.objects.get(id=1)
print(cart.get_total_paise())
for item in cart.items.all():
    print(item.price_paise, item.employee_profile_id)
"

# Test hypothesis 2
cd server && python manage.py shell -c "
from apps.employers.models import CartItem
items = CartItem.objects.filter(cart_id=1)
for i in items:
    print(i.id, i.price_paise, i.category_snapshot)
"

# Test hypothesis 3
cd server && python manage.py shell -c "
from apps.pricing.models import ProfilePrice
from apps.catalog.models import Category
cat = Category.objects.get(slug='backend')
price = ProfilePrice.objects.filter(category=cat, is_active=True).first()
print(price)
"
```

## Twodots-Specific Failure Patterns

### 1. Test Failures
| Pattern | Common Cause | Location |
|---|---|---|
| `IntegrityError: duplicate key` | Missing `unique_together` or race in test setup | `models.py`, test factory |
| `AssertionError: 403 != 200` | Permission class missing/incorrect | `views.py`, `permissions.py` |
| `KeyError: 'field'` | Serializer field missing or renamed | `serializers.py` |
| `DoesNotExist` in test | Factory not creating related objects | `factories.py` |

### 2. Race Conditions (Financial)
| Symptom | Root Cause | Fix |
|---|---|---|
| Duplicate CartItem | `get_or_create` without `select_for_update()` | Add lock |
| Double entitlement | Webhook replay, no idempotency | `payment_id` unique + `get_or_create` |
| Negative balance | Concurrent debit without lock | `select_for_update()` + atomic |

### 3. N+1 Queries (Performance)
| Detection | Location | Fix |
|---|---|---|
| `connection.queries` > 50 in list view | `views.py` queryset | `prefetch_related('skills', 'category')` |
| Serializer `SerializerMethodField` hits DB | `serializers.py` | Annotate in queryset |

### 4. ML Extraction Failures
| Symptom | Root Cause | Location |
|---|---|---|
| `extracted_data = {}` | Model not loaded / timeout | `services/extraction.py` |
| Wrong category | Confidence threshold logic | `services/extraction.py`, OQ-028 |
| `CUDA out of memory` | Batch size too large | `ML_MODEL_BATCH_SIZE` env |

### 5. Migration Issues
| Error | Cause | Fix |
|---|---|---|
| `InconsistentMigrationHistory` | Applied out of order | `migrate --fake` + reapply |
| `Cannot reverse` | `RunSQL` without reverse | Add reverse SQL or `RunPython` |
| `Field does not exist` | Dependency order wrong | Fix `dependencies` in migration |

## Debugging Commands Reference

### Django
```bash
# Shell with context
python manage.py shell -c "from apps.employers.models import *; ..."

# Query inspection
python manage.py shell -c "
from django.db import connection
from apps.employers.views import CandidateViewSet
view = CandidateViewSet()
qs = view.get_queryset()
print(qs.query)
print(len(connection.queries))
for q in connection.queries: print(q['sql'][:200])
"

# Migration status
python manage.py showmigrations --plan
```

### Celery
```bash
# Inspect workers
celery -A server inspect active
celery -A server inspect reserved
celery -A server inspect scheduled

# Events (real-time)
celery -A server events

# Purge stuck tasks
celery -A server purge
```

### Redis
```bash
# Monitor commands
redis-cli MONITOR

# Check queues
redis-cli LRANGE celery 0 -1

# Keys
redis-cli KEYS "twodots:*"
```

### Database
```bash
# Explain query
EXPLAIN ANALYZE SELECT * FROM employers_cartitem WHERE cart_id = 1;

# Locks
SELECT * FROM pg_locks WHERE NOT granted;

# Long queries
SELECT * FROM pg_stat_activity WHERE state = 'active';
```

## Output Format
```
## Summary
<1-sentence: root cause identified / not identified>

## Reproduction
- Test: <path::name>
- Command: <exact>
- Frequency: Always / Flaky (X/Y)

## Hypotheses Tested
| # | Hypothesis | Result | Evidence |
|---|---|---|---|
| 1 | <description> | ✅ Confirmed / ❌ Eliminated | `file:line` |
| 2 | <description> | ✅ Confirmed / ❌ Eliminated | `file:line` |

## Root Cause
`file:line` — <exact mechanism>

## Minimal Fix
`file:line` — <code change>

## Verification
- Test: <path::name>
- Command: `pytest <path::name> -xvs`
- Expected: PASS
```