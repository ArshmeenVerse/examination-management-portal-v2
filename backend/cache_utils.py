import json
from redis import Redis, RedisError

cache_redis = Redis.from_url(
    "redis://127.0.0.1:6379/2",
    decode_responses=True
)

CACHE_TTL = 60


def get_cache(key):
    try:
        data = cache_redis.get(key)

        if data is not None:
            return json.loads(data)

        return None

    except RedisError:
        return None

def set_cache(key, data, ttl=CACHE_TTL):
    try:
        cache_redis.setex(key, ttl, json.dumps(data))

    except RedisError:
        pass

def clear_cache():
    try:
        for key in cache_redis.scan_iter("emp:*"):
            cache_redis.delete(key)

    except RedisError:
        pass