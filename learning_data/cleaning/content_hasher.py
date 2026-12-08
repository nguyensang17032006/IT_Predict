import hashlib,json
def content_hash(record):
    return hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()
