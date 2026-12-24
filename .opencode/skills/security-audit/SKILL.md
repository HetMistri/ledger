---
name: security-audit
description: Checklist for auth, input validation, injection, secret exposure, and data-leakage checks tailored to Twodots stack
---

# Security Audit Skill — Twodots

## When to Use
- Pre-merge review (mandatory for `@reviewer`)
- New feature implementation
- Dependency updates
- Infrastructure changes

## Twodots-Specific Threat Model

### Assets to Protect
1. **CV Files** — PII, work history, contact info (MinIO/S3, private)
2. **Candidate Contact Info** — Email, phone, address (DB, encrypted at rest)
3. **Financial Records** — Orders, payments, purchases, entitlements (DB, immutable)
4. **Auth Credentials** — Session tokens, Razorpay keys, ML model cache
5. **Admin Config** — Categories, pricing, permission groups

### Attack Vectors
| Vector | Mitigation |
|---|---|
| Employer IDOR → CV download | Entitlement check in **queryset** |
| Candidate enumeration | Cursor pagination, no sequential IDs |
| Razorpay webhook spoofing | Signature verification + raw body |
| ML model extraction | Output = suggestions only, confidence logged |
| Subadmin privilege escalation | Permission groups, not role-based |
| File upload RCE | `python-magic` validation, no execute perms |

## Audit Checklist

### 1. Authentication & Session
- [ ] `SESSION_COOKIE_SECURE = not DEBUG` (base.py:168)
- [ ] `SESSION_COOKIE_HTTPONLY = True` (base.py:169)
- [ ] `CSRF_COOKIE_SECURE = not DEBUG` (base.py:160)
- [ ] `CSRF_COOKIE_SAMESITE = "Lax"` (base.py:167)
- [ ] `django-axes` configured: `AXES_FAILURE_LIMIT=5`, `AXES_COOLOFF_TIME=1` (base.py:269-270)
- [ ] `AxesStandaloneBackend` in `AUTHENTICATION_BACKENDS` (base.py:274-277)

### 2. Authorization (Critical)
- [ ] **Default deny**: `REST_FRAMEWORK.DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` (base.py:125-126)
- [ ] **Object-level checks**: Every employer endpoint validates `Entitlement` in queryset
- [ ] **No IDOR**: `get_queryset()` filters by ownership, not `get_object()` alone
- [ ] **Subadmin permissions**: `HasPermissionGroup` checks specific permission, not role
- [ ] **CV download**: `Entitlement.objects.filter(purchase__employer=..., employee_profile=...).exists()`

### 3. Input Validation
- [ ] **File uploads**: `python-magic` MIME validation (not extension)
- [ ] **Size limits**: `DATA_UPLOAD_MAX_MEMORY_SIZE`, `FILE_UPLOAD_MAX_MEMORY_SIZE`
- [ ] **Allowed types**: PDF, DOCX only for CVs
- [ ] **Serializers**: All fields declared, `extra_kwargs` for read-only
- [ ] **No mass assignment**: `read_only_fields` on sensitive fields (user, price_paise, status)

### 4. Injection Prevention
- [ ] **ORM only**: No `raw()`, `extra()`, `execute()` in app code
- [ ] **Parameterized queries**: Django ORM handles this
- [ ] **Template injection**: No user input in template context without escaping
- [ ] **Shell commands**: No `subprocess` with user input; `celery` tasks only

### 5. Secrets Management
- [ ] **No secrets in code**: `django-environ` for all secrets
- [ ] **Razorpay**: `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` from env
- [ ] **Database**: `DATABASE_URL` from env
- [ ] **MinIO**: `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY` from env
- [ ] **DJANGO_SECRET_KEY** from env, never committed
- [ ] **`.env` in `.gitignore`**

### 6. Data Leakage (Privacy)
- [ ] **Candidate serializer**: No `email`, `phone`, `address`, `cv_file`, `cv_extracted_data`
- [ ] **Employer serializer**: No sensitive fields in list/detail
- [ ] **Logs**: `python-json-logger`, no PII in structured logs
- [ ] **Error responses**: `custom_exception_handler` strips stack traces
- [ ] **ML logs**: Confidence + model version only, never full extracted text

### 7. Financial Integrity
- [ ] **Money**: `PositiveBigIntegerField` for paise, `currency = "INR"` constant
- [ ] **Atomicity**: `transaction.atomic()` on order/payment/purchase/entitlement
- [ ] **Locking**: `select_for_update()` on Cart, Purchase creation
- [ ] **Idempotency**: Checkout `idempotency_key`, Webhook `payment_id` unique
- [ ] **Snapshots**: CartItem/Purchase store `price_paise` at creation
- [ ] **Audit log**: `apps.core.audit` on every financial state change

### 8. Razorpay Security
- [ ] **Order creation**: Server-side amount calculation (integer paise)
- [ ] **Signature verification**: `razorpay_client.utility.verify_webhook_signature()` with raw body
- [ ] **Webhook idempotency**: `Payment.objects.get_or_create(payment_id=...)`
- [ ] **Status mapping**: Only `captured` → entitlement; `failed`/`expired` → mark failed
- [ ] **No client trust**: Never grant access on frontend success callback alone

### 9. Infrastructure
- [ ] **CORS**: `CORS_ALLOWED_ORIGINS` explicit, no `*` in prod
- [ ] **CSRF trusted origins**: `CSRF_TRUSTED_ORIGINS` matches CORS
- [ ] **ALLOWED_HOSTS**: Explicit list, no `*`
- [ ] **SECURE_SSL_REDIRECT**: True in prod
- [ ] **MinIO**: Local dev only; prod uses AWS S3 with IAM roles
- [ ] **Redis**: Auth enabled in prod, TLS

### 10. Dependencies
- [ ] `pip-audit` in CI (backend)
- [ ] `npm audit` in CI (frontend)
- [ ] Pinned versions in `requirements.txt`, `package-lock.json`
- [ ] No unpinned `>=` or `*` in production deps

## Quick Commands
```bash
# Backend security scan
cd server && pip-audit

# Frontend security scan
cd client && npm audit

# Check for secrets in code
git log --all --full-history --oneline --source --remotes -S "RAZORPAY" -- "*.py"

# Verify migrations safe
cd server && python manage.py makemigrations --check --dry-run
```

## Output Format
```
## Summary
<PASS/FAIL with count>

## Findings
### [BLOCKER]
- `file:line` — <issue> — <fix>

### [MAJOR]
- `file:line` — <issue> — <fix>

### [MINOR]
- `file:line` — <issue> — <fix>
```