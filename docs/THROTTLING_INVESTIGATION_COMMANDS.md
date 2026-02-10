# Throttling Investigation Commands

**Created:** 2026-01-16  
**Purpose:** SSH commands to investigate API rate limiting issues

---

## 🔍 **Investigation Commands**

### **1. Check Which Users Are Being Throttled**

```bash
docker exec -it form-builder python manage.py shell << 'EOF'
from django.contrib.auth import get_user_model
from django.core.cache import cache
import json

User = get_user_model()

print("\n" + "="*80)
print("🚦 THROTTLE STATUS - USER ANALYSIS")
print("="*80 + "\n")

throttled_users = []

for user in User.objects.all().order_by('-last_login'):
    # Check throttle cache key
    key = f'throttle_user_{user.id}'
    throttle_data = cache.get(key)
    
    if throttle_data:
        request_count = len(throttle_data)
        throttled_users.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_staff': user.is_staff,
            'is_superuser': user.is_superuser,
            'requests': request_count,
            'last_login': str(user.last_login),
        })

if throttled_users:
    print(f"Found {len(throttled_users)} user(s) with active throttle counters:\n")
    for u in throttled_users:
        status = "🔓 EXEMPT" if (u['is_staff'] or u['is_superuser']) else "⚠️  THROTTLED" if u['requests'] >= 1000 else "✅ OK"
        print(f"{status} | User: {u['username']:20s} | ID: {u['id']:3d} | Requests: {u['requests']:4d}/1000 | Staff: {u['is_staff']} | Super: {u['is_superuser']}")
        print(f"       Email: {u['email']}")
        print(f"       Last Login: {u['last_login']}")
        print()
else:
    print("✅ No users currently throttled or near limits\n")

print("="*80)
EOF
```

---

### **2. Analyze Request Patterns (Last 1000 Lines)**

```bash
echo "📊 ANALYZING API REQUEST PATTERNS..."
echo "=================================="
echo ""

docker logs form-builder --tail 1000 2>&1 | grep -E "(GET|POST|PUT|PATCH|DELETE) /api/" | awk '{
    # Extract HTTP method and endpoint
    if (match($0, /(GET|POST|PUT|PATCH|DELETE) (\/api\/[^ ?]+)/, arr)) {
        endpoint = arr[2]
        endpoints[endpoint]++
    }
} 
END {
    print "Top 20 Most Requested Endpoints:\n"
    n = asorti(endpoints, sorted_endpoints, "@val_num_desc")
    for (i = 1; i <= (n > 20 ? 20 : n); i++) {
        printf "%4d requests → %s\n", endpoints[sorted_endpoints[i]], sorted_endpoints[i]
    }
}'
```

---

### **3. Check for Rapid-Fire Requests (Potential Loop)**

```bash
echo "🔥 CHECKING FOR RAPID-FIRE REQUESTS..."
echo "======================================"
echo ""

docker logs form-builder --tail 2000 --timestamps 2>&1 | \
grep -E "(GET|POST|PUT|PATCH|DELETE) /api/" | \
awk '{print $1, $2}' | \
uniq -c | \
sort -rn | \
head -20 | \
awk '{
    if ($1 > 10) {
        print "⚠️  " $1 " identical requests at " $2 " " $3 " (possible infinite loop)"
    } else {
        print "✅ " $1 " requests at " $2 " " $3
    }
}'

echo ""
echo "Note: More than 10 identical timestamps = possible JS loop/polling issue"
```

---

### **4. Find Dashboard Polling Frequency**

```bash
echo "📡 DASHBOARD POLLING ANALYSIS..."
echo "==============================="
echo ""

docker logs form-builder --tail 1000 --timestamps 2>&1 | \
grep "GET /api/forms/?page=1" | \
awk '{print $2}' | \
awk '{
    if (NR == 1) {
        prev = $1
        next
    }
    
    split(prev, t1, ":")
    split($1, t2, ":")
    
    # Calculate seconds difference
    diff = (t2[3] - t1[3]) + ((t2[2] - t1[2]) * 60) + ((t2[1] - t1[1]) * 3600)
    
    if (diff < 0) diff = diff * -1
    
    if (diff > 0 && diff < 60) {
        intervals[int(diff)]++
    }
    
    prev = $1
}
END {
    print "Dashboard request intervals (last 1000 logs):\n"
    for (i in intervals) {
        printf "Every %2d seconds: %d occurrences\n", i, intervals[i]
    }
    print "\nRecommended polling: Every 30-60 seconds for dashboards"
}'
```

---

### **5. Check User Agent (Identify Culprit)**

```bash
docker logs form-builder --tail 500 2>&1 | \
grep -E "HTTP.*429" -B 2 | \
grep -i "user-agent" | \
sort | uniq -c | sort -rn | head -10

echo ""
echo "Note: 429 = Rate limit exceeded. Check which browser/client is responsible."
```

---

### **6. Real-Time Request Monitoring**

```bash
echo "🔴 LIVE REQUEST MONITORING (Ctrl+C to stop)"
echo "==========================================="
echo ""

docker logs form-builder -f --tail 20 2>&1 | \
grep --line-buffered -E "(GET|POST|PUT|PATCH|DELETE) /api/" | \
while read line; do
    echo "[$(date '+%H:%M:%S')] $line"
done
```

---

### **7. Check Frontend JavaScript Errors**

```bash
# Check for failed fetch() calls that might be retrying
docker logs form-builder --tail 1000 2>&1 | \
grep -i "failed to load\|error.*api\|429" | \
tail -20
```

---

### **8. Summary Report (All-in-One)**

```bash
docker exec -it form-builder python manage.py shell << 'EOF'
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

print("\n" + "="*80)
print("📊 THROTTLING INVESTIGATION SUMMARY")
print("="*80 + "\n")

# 1. Throttled users
print("1️⃣  THROTTLED USERS:")
print("-" * 40)
throttled = []
for user in User.objects.all():
    key = f'throttle_user_{user.id}'
    data = cache.get(key)
    if data and len(data) >= 900:  # Within 100 of limit
        throttled.append(f"   User {user.username} (ID {user.id}): {len(data)}/1000 requests")

if throttled:
    for t in throttled:
        print(t)
else:
    print("   ✅ No users near throttle limit")

# 2. Recent active users
print("\n2️⃣  RECENTLY ACTIVE USERS:")
print("-" * 40)
recent = User.objects.filter(last_login__gte=timezone.now() - timedelta(hours=1)).order_by('-last_login')
for user in recent[:5]:
    print(f"   {user.username} - Last login: {user.last_login.strftime('%Y-%m-%d %H:%M:%S')}")
if not recent:
    print("   No users logged in within last hour")

# 3. Cache stats
print("\n3️⃣  CACHE STATUS:")
print("-" * 40)
try:
    all_keys = cache.keys('throttle_*')
    print(f"   Active throttle keys: {len(all_keys) if all_keys else 0}")
except:
    print("   Cache keys: Unable to enumerate (Redis may not support keys())")

print("\n" + "="*80 + "\n")
EOF
```

---

## 🛠️ **Quick Fixes**

### **Clear All User Throttles (Immediate Relief)**

```bash
docker exec -it form-builder python manage.py shell -c "from django.core.cache import cache; cache.delete_pattern('throttle_user_*'); print('✅ All throttles cleared')"
```

### **Clear Specific User (If You Know ID)**

```bash
# Replace '5' with actual user ID
docker exec -it form-builder python manage.py shell -c "from django.core.cache import cache; cache.delete('throttle_user_5'); print('✅ User 5 throttle cleared')"
```

---

## 📋 **Common Issues & Solutions**

| Issue | Likely Cause | Solution |
|-------|--------------|----------|
| Same user repeatedly throttled | Dashboard auto-refreshing too fast | Slow down frontend polling interval |
| Multiple 429 errors in seconds | Infinite retry loop in JS | Fix error handling in frontend |
| High `/api/forms/` requests | Dashboard loading on every page | Implement proper caching or state management |
| Throttle after long idle time | Cache persisting across sessions | Clear cache or reduce throttle window |

---

## 📝 **After Investigation**

Based on your findings:

1. **If staff users are being throttled** → v1.24 fixes this (already deployed)
2. **If frontend is polling too fast** → Adjust polling interval in JavaScript
3. **If legitimate high usage** → Increase `user` rate limit in settings
4. **If suspicious activity** → Consider IP-based blocking or stricter anon limits

---

## 🚀 **Next Steps**

1. Run commands 1-4 above to identify the issue
2. Check the output for patterns
3. Apply appropriate fix based on findings
4. Monitor logs after changes

---

**Need Help?**
- Check Django logs: `docker logs form-builder -f`
- Check Redis: `docker exec -it form-builder redis-cli monitor` (if Redis container exists)
- Review frontend network tab in browser DevTools
