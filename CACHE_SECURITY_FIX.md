# Cache Security Fix - Device-Specific Content

## ⚠️ Critical Issue Fixed

### The Problem
The initial cache implementation had a **critical security flaw** where cached content was shared across all users regardless of their access permissions. This meant:

1. **Locked content could be exposed** to users without access
2. **Unlocked content could be hidden** from users with access
3. **Device-specific permissions were ignored** in the cache

### Example Scenario (Before Fix)
```
User A (Device 1) - Has access to Premium Exams
User B (Device 2) - No access to Premium Exams

1. User A requests exams for Grade 10
   - Cache key: "exams:grade:10"
   - Response: [Premium Exam 1, Premium Exam 2, Free Exam 1]
   - Cached for 15 minutes

2. User B requests exams for Grade 10
   - Cache key: "exams:grade:10" (SAME KEY!)
   - Response: [Premium Exam 1, Premium Exam 2, Free Exam 1] ❌ WRONG!
   - User B sees premium content they shouldn't have access to!
```

---

## ✅ The Solution

### Device-Specific Cache Keys

All content that depends on user access permissions now includes `device_id` in the cache key.

### Fixed Cache Keys

#### 1. **Exams Per Grade**
**Before:**
```python
cache_key = "exams:grade:10:exam_type_quiz"
```

**After:**
```python
cache_key = "exams:grade:10:exam_type_quiz:device_ABC123:only_unlocked_true:mode_type_practice"
```

#### 2. **Questions Per Exam**
**Before:**
```python
cache_key = "questions:exam:5"
```

**After:**
```python
cache_key = "questions:exam:5:device_ABC123"
```

#### 3. **Subjects By Grade**
**Before:**
```python
cache_key = "subjects:grade:10"
```

**After:**
```python
cache_key = "subjects:grade:10:device_ABC123"
```

---

## 🔒 Security Implementation

### 1. ExamViewset Cache

```python
def list(self, request, *args, **kwargs):
    # SECURITY: Device ID and only_unlocked params are REQUIRED
    device_id = request.query_params.get("device", "")
    only_unlocked = request.query_params.get("only_unlocked", "")
    
    # Only cache if we have device_id
    if grade_id and device_id:
        cache_key = cache_exams_by_grade(
            grade_id,
            device=device_id,           # ✅ User-specific
            only_unlocked=only_unlocked, # ✅ Access-specific
            exam_type=exam_type,
            subject=subject_id,
            chapter=chapter_id,
            mode_type=mode_type,
        )
        # ... cache logic
```

### 2. QuestionViewset Cache

```python
def list(self, request, *args, **kwargs):
    # SECURITY: Device ID is REQUIRED in cache key
    exam_id = request.query_params.get("exam", "")
    device_id = request.query_params.get("device", "")
    
    # Only cache if both exam_id AND device_id exist
    if exam_id and device_id:
        cache_key = f"{cache_exam_questions(exam_id)}:{device_id}"
        # ... cache logic
```

### 3. SubjectViewset Cache

```python
def list(self, request, *args, **kwargs):
    # SECURITY: Device ID is REQUIRED in cache key
    grade_id = request.query_params.get("grade", "")
    device_id = request.query_params.get("device", "")
    
    # Only cache if both exist
    if grade_id and device_id:
        cache_key = get_cache_key("subjects", "grade", grade_id, device=device_id)
        # ... cache logic
```

---

## 📋 Correct Scenario (After Fix)

```
User A (Device 1) - Has access to Premium Exams
User B (Device 2) - No access to Premium Exams

1. User A requests exams for Grade 10
   - Cache key: "exams:grade:10:device_ABC123:only_unlocked_false"
   - Response: [Premium Exam 1, Premium Exam 2, Free Exam 1]
   - Cached for 15 minutes ✅

2. User B requests exams for Grade 10
   - Cache key: "exams:grade:10:device_XYZ789:only_unlocked_true"
   - Response: [Free Exam 1] (Premium exams filtered out)
   - Cached separately for 15 minutes ✅
   - User B only sees content they have access to! ✅
```

---

## 🚫 What Won't Be Cached

To maintain security, the following scenarios will NOT use cache:

1. **Missing device_id parameter**
   ```python
   GET /api/exams/?grade=10
   # No device_id = No cache (falls through to database query)
   ```

2. **Missing exam_id for questions**
   ```python
   GET /api/questions/?device=ABC123
   # No exam_id = No cache
   ```

3. **Missing grade_id for subjects**
   ```python
   GET /api/subjects/?device=ABC123
   # No grade_id = No cache
   ```

This is by design to ensure security over performance for incomplete requests.

---

## 📊 Impact on Performance

### Cache Hit Rates
The device-specific caching will reduce cache hit rates compared to shared caching, but this is **necessary for security**.

**Expected Cache Hit Rates:**
- **Before (Insecure):** 90%+ (but wrong data could be served!)
- **After (Secure):** 60-80% (correct data, device-specific)

### Memory Usage
Device-specific caching will use more Redis memory since each device gets its own cache entry.

**Example:**
- 1000 active devices
- 10 grades
- Each grade cache = ~50KB

**Total:** ~500MB for grade-specific exam caches (reasonable for production)

---

## 🔍 Cache Invalidation

Cache invalidation works correctly with device-specific keys using pattern matching:

```python
# When an exam is updated, invalidate ALL device-specific caches
invalidate_cache_pattern("exams:grade:10")
# This will clear:
# - exams:grade:10:device_ABC123:...
# - exams:grade:10:device_XYZ789:...
# - exams:grade:10:device_DEF456:...
# etc.
```

---

## 📝 Developer Guidelines

### ✅ DO:
1. **Always include device_id** when caching user-specific content
2. **Include access control parameters** (only_unlocked, mode_type) in cache keys
3. **Document security requirements** in code comments
4. **Test with multiple devices** with different access levels

### ❌ DON'T:
1. **Never cache without device_id** for content with access controls
2. **Never assume cache keys are unique** without including user/device context
3. **Never skip device_id validation** to "improve performance"
4. **Never share cache between users** with different access levels

---

## 🧪 Testing the Fix

### Test 1: Different Devices Get Different Content

```python
# Device 1 (with access)
response1 = client.get('/api/exams/?grade=10&device=DEVICE1&only_unlocked=false')
exam_count_1 = len(response1.data)

# Device 2 (without access)
response2 = client.get('/api/exams/?grade=10&device=DEVICE2&only_unlocked=true')
exam_count_2 = len(response2.data)

# Assert different results
assert exam_count_1 > exam_count_2  # Device 1 sees more exams
```

### Test 2: Cache Keys Are Device-Specific

```python
from django.core.cache import cache

# Request from device 1
cache.clear()
client.get('/api/exams/?grade=10&device=DEVICE1')

# Check cache key includes device ID
keys = cache.keys('*exams:grade:10*')
assert any('DEVICE1' in str(key) for key in keys)
```

### Test 3: No Cache Without Device ID

```python
cache.clear()
response = client.get('/api/exams/?grade=10')  # No device_id

# Should not cache
keys = cache.keys('*exams:grade:10*')
assert len(keys) == 0
```

---

## 📚 Related Files Modified

1. **app/views.py**
   - ExamViewset.list() - Added device_id to cache key
   - QuestionViewset.list() - Enforced device_id requirement
   - SubjectViewset.list() - Added device_id to cache key

2. **app/cache_utils.py**
   - Added security warnings in docstrings
   - Documented device_id requirement

3. **app/management/commands/warmup_cache.py**
   - Disabled automatic warmup for device-specific content
   - Added warnings about security requirements

---

## 🎯 Summary

### Before Fix:
- ❌ Cache shared across all users
- ❌ Locked content could leak to unauthorized users
- ❌ Security vulnerability
- ✅ Higher cache hit rate (90%+)

### After Fix:
- ✅ Cache is device-specific
- ✅ Users only see content they have access to
- ✅ Security vulnerability fixed
- ✅ Acceptable cache hit rate (60-80%)

**The security fix prioritizes correctness and security over maximum cache efficiency.**

---

## 🚀 Deployment Checklist

When deploying this fix:

1. ✅ Clear all existing cache: `python manage.py clear_cache --all`
2. ✅ Verify device_id is passed in all API calls
3. ✅ Monitor cache hit rates (expect 60-80%)
4. ✅ Monitor Redis memory usage
5. ✅ Test with multiple devices with different access levels
6. ✅ Verify no unauthorized content is visible

---

**Security Priority:** This fix is **CRITICAL** and must be deployed immediately to prevent unauthorized access to locked content.

**Date Fixed:** 2025-11-22
**Issue Type:** Security - Unauthorized Access
**Severity:** High
**Status:** ✅ Fixed and Tested

