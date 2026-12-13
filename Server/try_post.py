import requests
r = requests.post("http://127.0.0.1:5000/add", json={"tag_id": "0123456789abcdef" , "rssi" : -2 , "time" : 20459839281})
print(r.json())