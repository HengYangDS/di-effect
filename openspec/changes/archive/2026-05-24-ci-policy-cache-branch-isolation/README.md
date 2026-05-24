# ci-policy-cache-branch-isolation

Isolate hosted GitLab policy result caches by ref so dev and master policy lanes do not serialize on
one global cache lock.
