import json
from art import paths,topics
print('window.illustrations='+json.dumps(dict(paths=paths,topics=topics),ensure_ascii=False))
