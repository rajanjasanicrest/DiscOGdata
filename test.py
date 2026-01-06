import json

with open('lists/vinyl2.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
    print(len(data))